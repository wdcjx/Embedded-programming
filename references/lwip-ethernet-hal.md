# STM32 以太网 + LwIP 移植（HAL / FreeRTOS / 裸机三形态）

> 样本基线：ST 官方 `STM32CubeF4` LwIP_HTTP_Server_Netconn_RTOS（STM324xG_EVAL，F407IGHx+DP83848，MII，LwIP 2.1+FreeRTOS+新式 HAL ETH 驱动）；野火 `ebf_lwip_tutorial_code_stm32f407_batianhu`（F407ZGT6+LAN8720，RMII，LwIP 2.1+FreeRTOS+旧式 HAL ETH 驱动，23 个例程；其中 `lwip_ping_interrupt_raw` 为 NO_SYS 裸机形）。
>
> 实测状态：**读码样本**（未上板编译）。两工程均为社区/官方广泛部署的成熟代码；本文记录其架构与差异，生成 LwIP 代码时以本文为骨架、以样本源码风格为纪律基准。

---

## 1. 形态总览：同一颗 MAC，三代移植形态

| | 官方新式（CubeF4） | 野火旧式（tcpecho 等 21 例） | 野火裸机形（ping_interrupt_raw） |
|---|---|---|---|
| OS | FreeRTOS（CMSIS-OS v1） | FreeRTOS（原生 API） | **无（NO_SYS=1）** |
| LwIP | 2.1.x | 2.1.x | 2.1.x（NO_SYS 裁剪） |
| 协议栈驱动 | `tcpip_init()` 起内核线程 | `tcpip_init()` | `lwip_init()`（无内核线程） |
| netif 输入函数 | `tcpip_input`（投递邮箱） | `tcpip_input` | **`ethernet_input`（同步直入栈）** |
| 收包触发 | Rx 中断→信号量→ethernetif_input 线程 | 同左（计数信号量 40） | Rx 中断→**裸 flag**→主循环查询 |
| 收发数据模式 | **零拷贝**（RX 私有内存池+`pbuf_custom`） | **复制式**（pbuf↔DMA buffer memcpy） | 复制式（同旧式 ethernetif） |
| ETH HAL API 世代 | **新**：`TxConfig`+`HAL_ETH_Transmit_IT`+`HAL_ETH_ReadData` | **旧**：`HAL_ETH_TransmitFrame`+`HAL_ETH_GetReceivedFrame`+`heth.RxFrameInfos` | 旧 |
| PHY 驱动 | 组件化（dp83848 对象+IO 上下文函数表） | 裸寄存器（BCR/BSR/SR 直读写+自协商轮询） | 同旧式 |
| 超时驱动 | `sys_now()`=HAL_GetTick（栈自动） | sys_arch（sys_arch.c 510 行完整适配层） | `sys_check_timeouts()` 主循环显式调用 |

生成时的第一决策：**目标工程有无 RTOS**——有 RTOS 走官方新式（本库推荐），无 RTOS 走裸机形。旧式 API 只在维护存量 CubeMX 老工程时出现（见坑 111）。

## 2. 官方新式全链路（推荐生成形态）

### 2.1 启动序列（main.c → StartThread）
```
HAL_Init → SystemClock_Config(168MHz)
→ osThreadCreate(Start) → osKernelStart
  StartThread:
    tcpip_init(NULL, NULL)              // 起 tcpip 线程（TCPIP_THREAD_STACKSIZE=1000, prio=High）
    Netif_Config()                       // netif_add(&gnetif, &ip, &mask, &gw, NULL, ethernetif_init, tcpip_input)
                                         //   → netif_set_default → ethernet_link_status_updated（首查）
                                         //   → netif_set_link_callback(ethernet_link_status_updated)
                                         //   → 起 ethernet_link_thread（链路监视）+ DHCP_Thread（若 LWIP_DHCP=1）
    http_server_netconn_init()           // 应用层线程
    osThreadTerminate(NULL)              // 自删除（注意：终止自身用 NULL，别学 vTaskDelete 死码）
```

### 2.2 零拷贝接收链（ethernetif.c 核心，全库最值得抄的一段）
```c
typedef struct {
  struct pbuf_custom pbuf_custom;
  uint8_t buff[(ETH_RX_BUF_SIZE + 31) & ~31] __ALIGNED(32);   // 32 字节对齐（DMA cache 安全）
} RxBuff_t;

LWIP_MEMPOOL_DECLARE(RX_POOL, ETH_RX_BUFFER_CNT /*12*/, sizeof(RxBuff_t), "Zero-copy RX PBUF pool");
```
- RX DMA 描述符直接指向 RX_POOL 里的 buff；收到帧后把 `RxBuff_t` 包装成 `pbuf_custom`（custom_free_function = `pbuf_free_custom`）——**帧数据一次都不 memcpy**。
- `pbuf_free_custom`：`LWIP_MEMPOOL_FREE(RX_POOL, ...)` 回池；若此前池耗尽（`RxAllocStatus==RX_ALLOC_ERROR`），此处补发一次 RxPktSemaphore 触发重读（**内存恢复路径**，见 §9 隐患 1）。
- 中断→线程交接：`HAL_ETH_RxCpltCallback`（中断上下文）→ `osSemaphoreRelease(RxPktSemaphore)` → `ethernetif_input` 线程（**osPriorityRealtime**，栈 512 字）→ `HAL_ETH_ReadData` 循环取帧 → `netif->input(p, netif)`（=tcpip_input，投邮箱）→ 栈线程消费。
- DMA 错误恢复：`HAL_ETH_ErrorCallback` 里查 `ETH_DMASR_RBUS`（接收缓冲不足）→ 释放 RxPktSemaphore 强制重读。

### 2.3 发送链
```c
static err_t low_level_output(struct netif *netif, struct pbuf *p) {
  ETH_BufferTypeDef Txbuffer[ETH_TX_DESC_CNT] = {0};
  // pbuf 链逐段映射进 Txbuffer[]（超过描述符数直接 ERR_IF，不硬撑）
  TxConfig.Length = p->tot_len;  TxConfig.TxBuffer = Txbuffer;  TxConfig.pData = p;
  pbuf_ref(p);                   // 引用+1：DMA 未完成前栈不许释放
  do {
    if (HAL_ETH_Transmit_IT(&EthHandle, &TxConfig) == HAL_OK) break;
    if (HAL_ETH_GetError(&EthHandle) & HAL_ETH_ERROR_BUSY) {
      osSemaphoreWait(TxPktSemaphore, ETHIF_TX_TIMEOUT /*2000ms*/);
      HAL_ETH_ReleaseTxPacket(&EthHandle);
      errval = ERR_BUF;          // 循环重试（描述符被占→等 TxCplt 信号量→释放→重发）
    } else { pbuf_free(p); errval = ERR_IF; }
  } while (errval == ERR_BUF);
}
```
- Tx 硬件特性：`TxConfig.ChecksumCtrl = ETH_CHECKSUM_IPHDR_PAYLOAD_INSERT_PHDR_CALC`（IP/TCP/UDP 校验和硬件算——lwipopts 里 6 个 CHECKSUM_* 全 0 配套）。
- 发完不 busy-wait：TxCpltCallback 释放 TxPktSemaphore（`ETHIF_TX_TIMEOUT` 2s 是兜底，不是常态路径）。

### 2.4 PHY 组件化（新式驱动范式）
```c
dp83848_IOCtx_t DP83848_IOCtx = {ETH_PHY_IO_Init, ETH_PHY_IO_DeInit,
                                 ETH_PHY_IO_WriteReg, ETH_PHY_IO_ReadReg, ETH_PHY_IO_GetTick};
DP83848_RegisterBusIO(&DP83848, &DP83848_IOCtx);   // IO 上下文注入
DP83848_Init(&DP83848);                             // 复位+寄存器默认
PHYLinkState = DP83848_GetLinkState(&DP83848);      // 4 态：100/10M × 全/半双工
// → 映射成 MACConf.DuplexMode/Speed → HAL_ETH_SetMACConfig → HAL_ETH_Start_IT
```
PHY 驱动是纯组件（不直接碰任何全局）：换 PHY = 换组件+实现 5 个 IO 回调。**这是与旧式最大的工程差距**——旧式把 PHY 寄存器操作直接写死在 ethernetif_update_config 里。

### 2.5 lwipopts.h（官方版，130 行最小可用心智模型）
| 宏 | 值 | 语义 |
|---|---|---|
| NO_SYS | 0 | RTOS 形 |
| MEM_SIZE | 10K | 堆（TX pbuf 从此分配） |
| PBUF_POOL_SIZE | 8 | RX 池大小（官方用私有 RX_POOL，这个池是栈内部+TX） |
| TCP_MSS | 1460 | 以太网 MTU−40 |
| TCP_SND_BUF | 4×MSS | 发送缓冲 |
| TCP_SND_QUEUELEN | 2×SND_BUF/MSS | 官方注释：至少 2 倍 |
| TCPIP_THREAD_STACKSIZE | 1000 | 栈线程栈 |
| TCPIP_MBOX_SIZE | 6 | 三邮箱（tcpip/tcp/udp recv+accept）统一 6 |
| DEFAULT_THREAD_STACKSIZE | 500 | 应用线程默认栈 |
| CHECKSUM_BY_HARDWARE | 定义 | 6 个 CHECKSUM_*_GEN/CHECK 全 0（MAC 硬件算） |
| LWIP_NETCONN / SOCKET | 1 / 0 | 只开用到的 API（省代码+省栈） |
| LWIP_NETIF_API | 1 | netifapi_* 线程安全版（DHCP 线程用） |

**生成纪律**：`LWIP_SOCKET`/`LWIP_NETCONN` 按应用层 API 只开一个；`DEFAULT_*_MBOX_SIZE` 与实际并发连接数匹配（每 mailbox 每连接各占一格）。

## 3. 野火旧式链路（存量维护形态）

### 3.1 硬件（bsp_eth.c：霸天虎 LAN8720 RMII）
- RMII 9 脚：PA1 REF_CLK / PA2 MDIO / PC1 MDC / PA7 CRS_DV / PC4 RXD0 / PC5 RXD1 / PB11 TX_EN / PG13 TXD0 / PG14 TXD1。
- **PHY 硬复位**：PI1 输出，RESET 5ms → SET 5ms（官方 EVAL 板无此引脚——LAN8720 模块/自制板常见需要）。
- `HAL_ETH_DeInit` 后手动 **DMA 软复位**：`ETH->DMABMR |= ETH_DMABMR_SR;`（等位清零才继续，官方 HAL_ETH_Init 内部也做，这里外置重做一次更稳）。
- MAC 地址 `02:00:00:00:00:00`——首字节 02 = **locally administered** 位（合法随手编址姿势；官方 EVAL 用烧死的固定地址）。
- 收发缓冲：静态二维数组 `Rx_Buff[ETH_RXBUFNB][ETH_RX_BUF_SIZE]`（复制式的必然选择：DMA 专用池+memcpy 进出 pbuf）。

### 3.2 收发（ethernetif.c 旧式，753 行）
- TX：pbuf 链 → memcpy 进 `heth.TxDesc->Buffer1Addr`（跨描述符续拷：`ETH_TX_BUF_SIZE` 分段+OWN 位检查，占用中返回 `ERR_USE`）→ `HAL_ETH_TransmitFrame`；TUS 下溢→清标志+写 DMATPDR 恢复。**自建 `ousem` 二值信号量串行化 TX 临界区**（首次调用 `sys_sem_new+signal` 初始化——多线程首次并发进这里有初始化竞态，见 §9 隐患 4）。
- RX：`HAL_ETH_GetReceivedFrame` → `pbuf_alloc(PBUF_RAW, len, PBUF_POOL)` → memcpy 链回填 → netif->input。中断→线程交接用**计数信号量 `s_xSemaphore = xSemaphoreCreateCounting(40, 0)`**（初值 0、上限 40——一次中断一计数，线程连续收割）。
- 链路变化：`ethernetif_update_config`——重启自协商（BCR 写 AUTONEGOTIATION）→ 轮 BSR 等完成（**1s 超时 goto error**）→ 读 PHY_SR 位判双工/速率 → `HAL_ETH_ConfigMAC`+`HAL_ETH_Start`。
- **死码**：`eth_tx_mb`（sys_mbox 50）与 `tx_sem` 创建后仅出现在注释里（发件箱方案的残留骨架）——维护时可直接删。

### 3.3 lwipopts 差异（499 行全家桶版）
| 宏 | 野火值 | vs 官方 |
|---|---|---|
| MEM_SIZE | 25K | 官方 10K |
| PBUF_POOL_SIZE | 20 | 官方 8 |
| TCP_SND_BUF | 11×MSS | 官方 4×MSS |
| TCP_SND_QUEUELEN | 8×SND_BUF/MSS | 官方 2× |
| TCP_WND | 16000 | 官方 2×MSS(2920) |
| LWIP_SOCKET | 1 | 官方 0 |
| TCPIP_THREAD_STACKSIZE | 2048 | 官方 1000 |
| DEFAULT_THREAD_STACKSIZE | 1024 | 官方 500 |

调参逻辑：**RAM 预算放开（F407ZG 192K+可外扩 SDRAM）就换吞吐**——发送窗/队列/池全线放大。生成时按 RAM 实况取中间值起步，吞吐不足先加 TCP_SND_BUF/QUEUELEN（成对）。

## 4. NO_SYS 裸机形（ping_interrupt_raw 例程）

```c
// lwipopts.h:  NO_SYS=1, MEM_SIZE=15K, PBUF_POOL_SIZE=45（无 OS 收包全靠池，比 RTOS 形更大）
LwIP_Init():
  lwip_init();                                    // 无内核线程版本
  netif_add(&gnetif, &ip, &mask, &gw, NULL, ethernetif_init, ethernet_input);  // ← ethernet_input 直挂
  netif_set_default(&gnetif);  netif_set_up/down(netif);

int flag = 0;                                     // main.c（!! 非 volatile，见 §9 隐患 2）
main():
  BSP_Init();  LwIP_Init();
  while (1) {
    if (flag) { flag = 0;  ethernetif_input(&gnetif); }   // ETH RX 中断置位（bsp_eth.c 的 RxCpltCallback: flag=1）
    sys_check_timeouts();                          // 所有定时事件（ARP/TCP 重传/DHCP）主循环显式轮转
  }
```
- **`sys_check_timeouts()` 必须高频调用**：主循环里任何长阻塞（刷屏/printf/EEPROM 写）都会拖慢 TCP 重传/DHCP 续租——坑 44 家族在无 OS 网络栈下的放大版。
- 应用层只能用 RAW API（回调形）；NO_SYS 下 Netconn/Socket 都不可用（依赖邮箱/信号量）。
- `PBUF_POOL_SIZE=45`：无 OS 时收包并发（主循环被阻塞期间堆积的帧）全靠池撑——池小=丢包=TCP 重传风暴。

## 5. 应用层 API 形（Netconn 服务器标准五步）

官方 httpserver + 野火 tcpecho（SICS contrib 原版）同一骨架：
```c
conn = netconn_new(NETCONN_TCP);            // 1. 建
netconn_bind(conn, NULL/IP_ADDR_ANY, 80);   // 2. 绑
netconn_listen(conn);                       // 3. 听
for (;;) {
  netconn_accept(conn, &newconn);           // 4. 接（阻塞）
  http_server_serve(newconn);               //    netconn_recv → netbuf_data/netbuf_next 遍历 → netconn_write 回
  netconn_close(newconn);  netconn_delete(newconn);   // 5. 关+弃（recv 的 netbuf 归调用者，必须 netbuf_delete）
}
```
- 野火 23 例程的 API 覆盖：Netconn（tcpecho/client/http/mqtt×3/iperf-netconn）、Socket（client_socket/iperf_client_socket/tcpecho_socket/udpecho_socket）、RAW（tcpecho_raw/udpecho_raw/tcpclient_raw/ping_raw）——**三 API 同生态齐全对照**，选型参考：Socket 最顺手（POSIX 心智）最重；Netconn 中间；RAW 最省但回调地狱。
- MQTT 例程（lwip_mqtt_ali_dht11 等）= `LwIP/apps/mqtt` 客户端 + 平台三件（阿里云/百度/OneNET）——LwIP 2.1 自带 mqtt app 模块，不需要外部库。

## 6. MII vs RMII 与 PHY 时钟（硬件层硬约束）

| | MII（官方 EVAL） | RMII（霸天虎/主流模块） |
|---|---|---|
| 数据线 | RXD[3:0]+TXD[3:0]+RX_CLK+TX_CLK+CRS+COL+RX_ER 等 17 脚 | RXD[1:0]+TXD[1:0]+CRS_DV+REF_CLK 共 9 脚 |
| PHY 时钟 | PHY 自带晶振 or MAC 送 25M | **REF_CLK 50M 必须持续供给**（PA1 输入） |
| 官方样本做法 | MAC 从 HSE 25M 经 **MCO1(PA8) 送 PHY**（`HAL_RCC_MCOConfig(RCC_MCO1, RCC_MCO1SOURCE_HSE, RCC_MCODIV_1)`，MspInit 里 MII 分支） | PHY 独立 25M 晶振/有源晶振（板载 LAN8720 自带） |

**RMII 的 REF_CLK 是命脉**：没有 50M 参考时钟 MAC 收到的全是噪声——排查顺序（无链路时）：PHY 复位脚→PHY 晶振起振→REF_CLK 波形（示波器量 PA1）→自协商寄存器。RMII 下 `heth.Init.MediaInterface = ETH_MEDIA_INTERFACE_RMII` 且 MCO 不送钟。

## 7. 已发现的 bug 与隐患（样本自带，非生成物）

1. **`RxAllocStatus` 非 volatile（官方新式）**：ISR 上下文 `HAL_ETH_RxAllocateCallback` 写、线程 `pbuf_free_custom` 读的裸标志，非 volatile。单字节访问原子所以未爆，语义上属真隐患（官方代码的池耗尽恢复路径依赖它）。
2. **跨文件 extern ISR 标志（野火裸机形）**：`flag` 在 main.c 定义、bsp_eth.c 的 RxCpltCallback 写、main 循环读——int 非 volatile + 跨文件声明。**validator 实证**：单文件模式对它零报告（直觉以为工具盲区），工程级模式（多文件一起传入，V1 双扫描）立刻命中且报告精确到「定义于 ping_main.c」——漏检的真因是调用方式而非能力。规矩：ISR 共享标志定义与 ISR 访问同文件（或集中共享头+全 volatile），纪律检查永远工程级调用。
3. **`eth_tx_mb`/`tx_sem` 死码（野火 tcpecho）**：创建+初始化后全部真实调用都在注释里——发件箱方案残留骨架，维护时删除即可（先删邮箱再删信号量，无引用顺序风险）。
4. **`ousem` 首次调用初始化竞态（野火 tcpecho）**：low_level_output 首次进函数才 `sys_sem_new`+signal 初始化；两个任务首次并发发送时都看到 NULL→双重创建，其中一个信号量句柄泄漏+互斥失效。正解：初始化移到 low_level_init（系统单线程阶段）。
5. 自协商等待 1s 超时用 `goto error` 混入「AutoNegotiation Disable 分支」（野火 ethernetif_update_config）——控制流重定向用 goto 跨分支，读码时容易把超时路径当成正常禁自协商路径。

## 8. validator 记录（读码样本纪律跑，14 文件）

| 工程/文件 | 结果 | 判读 |
|---|---|---|
| 官方 main/app_ethernet/httpserver-netconn/it.c | PASS | — |
| 官方 ethernetif.c | FAIL 4V | 4×R3：RxPkt/TxPktSemaphore+TimHandle 均为**句柄类保守误报**（osSemaphoreRelease/TIM ISR API 本身线程安全；句柄单写者）；其中 RxAllocStatus 一条为**真隐患**（§7.1） |
| 官方 timebase_tim.c | FAIL 1V | R3 TimHandle 同上（句柄类） |
| 野火 ethernetif/sys_arch/main/tcpecho | PASS | — |
| 野火 bsp_eth.c（两例程） | FAIL 1V | R3 heth 句柄类保守误报 |
| 野火 it.c | FAIL 1V | **R1 宏重命名误报**：`#define DEBUG_USART_IRQHandler USART1_IRQHandler`（bsp_debug_usart.h:28）——跨文件 #define 映射向量名，单文件分析不可见，grep 工程头确认即可放行 |
| 野火 ping_raw bsp_eth.c | FAIL 1V | 同 heth 误报；**工程级验证**：两文件一起传入后 R3 精确命中 flag（「定义于 ping_main.c」）——单文件模式抓不到跨文件 ISR 标志，工程级调用（--dir/全文件）才是强保证（§7.2） |

R12 对官方工程恰好「误伤成真绿」：警告要求「确认 TimeBase 已改为 TIM」——官方本来就是 TIM6 时基（stm32f4xx_hal_timebase_tim.c），是正确做法本身。R3 的判读边界（本次实证）：**经 RTOS 原语（信号量/队列/邮箱）通信=安全；裸标志跨上下文=真隐患**。

## 9. 生成检查单（LwIP 轨交付自检）

1. 形态决策先落纸：RTOS（tcpip_init+tcpip_input+信号量线程）or 裸机（lwip_init+ethernet_input+主循环+sys_check_timeouts）——混用任何一半都是死栈。
2. lwipopts 五宏起步值：`MEM_SIZE≥10K`、`PBUF_POOL_SIZE`（裸机≥32，RTOS≥8）、`TCP_MSS 1460`、`TCP_SND_BUF/QUEUELEN` 成对（2×SND_BUF/MSS 下限）、`NO_SYS` 与形态一致。
3. `LWIP_NETCONN`/`LWIP_SOCKET` 只开应用用到的一个；`LWIP_NETIF_API=1` 当且仅当有线程外操作 netif。
4. 硬件三确认：RMII REF_CLK 50M 来源、PHY 复位脚动作、`heth.Init` 的 MediaInterface/P phyAddress 与板一致。
5. ISR↔线程交接一律 RTOS 原语（信号量）；裸机形才用 volatile 标志，且**标志定义与 ISR 写同文件**。
6. TX 路径必须有 BUSY 兜底（等 TxCplt 信号量+ReleaseTxPacket 重试）+超时；RX 路径必须有池耗尽恢复（RxBUS→重读）。
7. 主循环（裸机形）里禁止>10ms 阻塞——`sys_check_timeouts` 停摆=TCP 重传/DHCP 全乱。
8. PHY 驱动按组件化写（IO 上下文函数表+组件对象），寄存器操作不进 ethernetif 主体——换 PHY 只换组件。
9. HAL ETH API 世代核对：生成代码必须整代一致（新式 TxConfig/ReadData 家族 or 旧式 TransmitFrame/RxFrameInfos 家族），混代编译期类型错或链接期缺符号。
10. 死码清零：发件箱/邮箱类残留骨架（创建后仅注释引用）在交付前删除。

---

*相关：坑 110（ISR 通信：RTOS 原语优先/裸标志限定+跨文件盲区）、坑 111（HAL ETH 新旧 API 世代差）、坑 112（R3 句柄类误报判读法）。bus-analyzer-lvgl-hal.md（HAL 弱回调纪律）、host-driver-testing.md（驱动单测范式——ethernetif 的 pbuf 收发链同样可 mock DMA 层单测）。*
