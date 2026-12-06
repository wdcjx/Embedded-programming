# USB 多类设备 + FatFS + Shell 桌面外设（STM32F103RCTx HAL）

> 实测工程：星火计划 PCB 板 2.0（多媒体音量旋钮/桌面外设，spark-plan_-app，作者 Sheep）。
> **实测状态声明**：仓库当前 HEAD 的 `main()` 是 WS2812 六彩测试循环（printf "Sheep1/Sheep2"），
> 完整应用（USB 三类+FatFS+OLED+编码器）整段以注释形式保留在 `main.c`——设计完整可提取，
> 但「应用态上板」不可考，引用本工程结论时按注释代码理解（坑 46 家族：仓库≠文档）。
> 文档来源：全量读码 14 个用户文件 + validator 1.1.0 实测（--density hd）。

## 1. 工程档案与选型要点

| 项 | 值 |
|---|---|
| 用途 | 桌面多媒体旋钮：旋转编码器→USB HID 音量/切歌，OLED 交互界面，WS2812 环 |
| MCU | STM32F103**RC**Tx（HD 256KB/48KB，64 脚） |
| 时钟 | HSE 8MHz /1 ×PLL9 = 72MHz，APB1 36M，APB2 72M（全标准） |
| 工具链 | CubeMX + Keil（HAL） |
| 结构 | 自研 MulTask 链表时间片调度（非 RTOS）+ WouoUI 风格 TestUI |

**选型知识点（F103 家族 USB/SDIO 分档）**：

| 型号档 | USB OTG_FS（设备） | SDIO | 备注 |
|---|---|---|---|
| C8T6（MD 64K 中密度） | ✅ | ❌ | 只有 USB；做 U 盘只能挂 SPI Flash |
| RCTx（HD 256K） | ✅ | ✅ | **SDIO+USB 双齐全的最低价档**，本工程选择 |
| ZETx/ZGTx（XL） | ✅ | ✅ | 引脚多 |

USB 全速时钟 48MHz = PLLCLK/1.5（72M/1.5），CubeMX 自动配。
SDIO 用 `hsd`（4bit 模式），另有 SPI1（W25Q64）+SPI2 双串行 Flash 通道。

## 2. USB 三类共存架构（本工程最大价值）

一个 F103RC 同时挂三种 USB 类，互不干扰：

| USB 类 | 端点 | 用途 | 关键文件 |
|---|---|---|---|
| **CDC 虚拟串口** | 2× Bulk | LetterShell 调试终端+彩色日志 | usbd_cdc_if.c |
| **MSC 大容量存储** | 2× Bulk | 双 LUN U 盘：LUN0=W25Q64、LUN1=SD 卡 | usbd_storage_if.c |
| **CUSTOM HID** | 1× IN | 多媒体消费键（VolUp/VolDown/Next/Pre/Mute） | usbd_customhid_if |

- MSC 双 LUN 由 `UDISK_INCLUDE_W25QXX` 宏开关：LUN0 恒 W25Q64，SD 卡 LUN1 按需。
- FatFS 与 MSC 是**同一介质的两个消费者**（0:/ 卷给固件自己读写配置；U 盘 LUN 给 PC 拷文件）。
- HID 音量键走 `USBD_CUSTOM_HID_CtrlMusicPress(eUSBHID_REPORT)`+10ms 后 Release 的
  「按-放」模拟，报告描述符为 Consumer Control 页（音量/播放控制）。
- 三类共存注意：复合设备的字符串描述符/VID-PID 在 usbd_desc.c 一次定义；
  端点资源各 class 独立分配，CubeMX 生成的 usbd_def 会自动错开。

## 3. CDC 数据链与拼接缓冲（含真 bug）

收发核心（usbd_cdc_if.c）：

```c
uint16_t usb_rx_len = 0;
uint8_t usb_rx_data[512] = {0};

static int8_t CDC_Receive_FS(uint8_t* Buf, uint32_t *Len)
{
  uint32_t temp_len = usb_rx_len;
  USBD_CDC_SetRxBuffer(&hUsbDeviceFS, &Buf[0]);
  USBD_CDC_ReceivePacket(&hUsbDeviceFS);
  usb_rx_len += *Len;
  memcpy(usb_rx_data+temp_len, Buf, usb_rx_len);   // ← bug：长度用累加总值
  return (USBD_OK);
}
```

- 模型：**累加拼接 + 主循环消费后清零**（User_ShellTask 把 `usb_rx_len` 字节逐个喂
  `shellHandler()`，喂完置 0）——单生产者单消费者，但无环形队列。
- **真 bug（潜伏）**：`memcpy` 长度用累加后的 `usb_rx_len` 而非本包 `*Len`。
  主循环来不及消费时第二包到达：`memcpy(usb_rx_data+N, Buf, N+M)`——从 `Buf` 越
  界读 N+M 字节（Buf 只有 M），且 N+M 超过 512 时**写穿 usb_rx_data 尾部**。
  交互式 shell 一行几十字节、消费很快，所以从未触发。正确写法见坑 96。
- 发送：`CDC_Transmit_FS` 查 `TxState != 0` 返回 USBD_BUSY；shell 侧用
  `while(CDC_Transmit_FS(...) && time_out--)` 忙等 60000 次重试（阻塞发送，
  对交互终端可接受）。
- `CDC_Control_FS` 的 LINE_CODING 全空实现（GET_LINE_CODING 不回填）——主机读
  到全 0 波特率，绝大多数终端不校验，「能跑」项。
- **validator 盲区记录**：`usb_rx_len` 中断写/主循环读但非 volatile——
  CDC_Receive_FS 是 HAL 回调（名字不带 IRQHandler、不在 it.c），单文件分析
  无法识别中断上下文，R2/R3 不触发。HAL 回调 ISR 语义是跨文件/跨名盲区。

## 4. LetterShell 移植三件套（shell_port.c 73 行）

LetterShell v3.0.0（作者 Letter，国内嵌入式最流行的 shell）接 CDC 的标准移植：

```c
Shell shell; char shell_buffer[512];

signed short USER_ShellWrite(char *data, unsigned short len)  // ①写函数
{
  uint16_t time_out = 60000;
  while((res = CDC_Transmit_FS(data, len)) && time_out) time_out--;  // BUSY 忙等重试
  return len;
}
void User_ShellTask(void)   // ②主循环喂字节
{
  if(usb_rx_len) {
    for(uint16_t i = 0; i < usb_rx_len; i++)
      shellHandler(&shell, usb_rx_data[i]);
    usb_rx_len = 0;
  }
}
void User_Shell_Init(void)  // ③初始化
{
  shell.write = USER_ShellWrite;
  shellInit(&shell, shell_buffer, 512);
  logRegister(&usbLog, &shell);   // 可选：Log 对象挂 companion
}
```

- **命令导出零注册代码**：`SHELL_EXPORT_CMD(SHELL_CMD_PERMISSION(0)|SHELL_CMD_TYPE
  (SHELL_TYPE_CMD_FUNC), ws_set_pixel, ws2812_SetPixel_CMD, <ws_set_pixel num r g b>);`
  ——链接器段收集（`SHELL_USING_CMD_EXPORT=1`），函数写完命令自动出现在 help 里；
  `SHELL_EXPORT_VAR` 可导出变量为可读写 shell 变量（本工程导出 ws_fsm）。
- **Log 彩色日志**：`logRegister(&usbLog, &shell)` 把 `Log` 对象挂为 shell 伴生对象
  （`SHELL_USING_COMPANION`），`logDebug/logError` 自动走 shell 输出带 ANSI 色；
  本工程 `USB_LogWrite` 里反手调 `shellWriteEndLine`，即 Log→shell→CDC 一条链。
- `shell_cfg.h` 关键开关：`SHELL_TASK_WHILE=0`（裸机主循环模式，不用 RTOS 任务）、
  `SHELL_USING_CMD_EXPORT`、`SHELL_USING_COMPANION`、自加 `SHELL_USING_CMD_LOG`。
- 命令回调返回 `int8_t`/`uint8_t` 状态给 shell 回显（本工程 ws_* 系列均返回 0/1）。

## 5. FatFS 双卷 + W25Q64 磁盘层

挂载（fatfs.c）：

```c
retUSER = FATFS_LinkDriverEx(&USER_Driver, USERPath, 0); // W25Q64 = 0:/
// retSD   = FATFS_LinkDriverEx(&SD_Driver,   SDPath,   1); // SD = 1:/（当前注释态）
```

**双卷介质选择**：W25Q64 固定 0:/（固件配置专用，容量小但恒在），SD 1:/
（大容量数据）。`f_mount(&USERFatFS, "0:/", 1)` 带挂载校验。

user_diskio.c 四函数（Diskio_drvTypeDef 虚表）：

| 函数 | 实现 |
|---|---|
| `USER_initialize` | `W25QXX_ReadID()==W25Q64ID` 探测，清 STA_NOINIT |
| `USER_read` | 逐扇区 `W25QXX_Read(buff, sector*_MIN_SS, _MIN_SS)` 循环 |
| `USER_write` | `W25QXX_Write((uint8_t*)buff, sector*_MIN_SS, count*_MIN_SS)` 整段 |
| `USER_ioctl` | GET_SECTOR_COUNT=`W25Q64_TOTAL_SIZE/_MIN_SS`；SIZE/BLOCK=_MIN_SS |

**W25QXX_Write 的读改写整扇区算法**（W25QXX.c:235）：

```c
uint8_t temp_buff[4096] = {0};            // ← 4KB 栈缓冲（占栈一半，调用链要算）
W25QXX_Read(temp_buff, sector_index*4096, 4096);   // ① 读出整扇区
if(任一字节 != 0xFF) W25QXX_Erase_Sector(sector_index);  // ② 按需擦
memcpy(&temp_buff[offset_addr], buffer, write_num);      // ③ 覆盖要改的段
for(i=0; i<4096; i+=256) W25QXX_Page_Program(&temp_buff[i], ...);  // ④ 整扇区回写
```

- **磨损放大**：FatFS 改一个 512B 扇区 → 底层擦+写满 4KB（8×写放大）。参数文件
  场景无所谓；日志高频写要改映射（F2FS 式追加/多扇区映射表）。
- `_MIN_SS=512` 与 FatFS 配置一致；页程序 256B×16 次。
- 擦除前 0xFF 全检是「干净扇区免擦」优化（新卡首写快）。

**get_fattime 返回 0**（fatfs.c:52）——CubeMX 默认空实现：所有新建文件时间戳
= 1980-00-00（Windows 显示 1980/1/1 0:00），文件按时间排序/增量备份全部失真。
接 RTC 的正确写法见坑 97。

## 6. KeyValue：文本配置文件系统（W25Q64 上的 setting.txt）

W25Q64 当 U 盘后，配置文件直接可被 PC 编辑——固件侧用 KeyValue Dict 解析：

```
0:/setting.txt:
oled_inv=0
volumn_mode=1
```

- API：`Dict_Init/Create/GetValue/SetValue/Del/Dumps/Loads/Clears`——malloc 链表
  节点（运行期动态内存，坑 66 pubsub 同款反模式；参数/配置量小所以存活）。
- `Dict_Loads` 手写逐字符解析（key 到 `=`、value 到 `\r\n`、长度钳制）；
  `Dict_Dumps` 反序列化整串 `sprintf("%s=%s\r\n")` 拼接。
- **使用链（main 注释版）**：f_open setting.txt → f_read 到 g_setting_file_buff[256]
  → Dict_Loads → `Dict_GetValue(&dict,"oled_inv",temp)` 改 OLED 显示方向、
  `volumn_mode` 切换编码器=音量/切歌双模式。
- 价值：**配置格式=人类可读文本+U 盘直改**，省掉上位机/串口协议；代价=解析器
  87 行+运行期 malloc。量小场景（<20 键）可用静态数组版（坑 66 正解）。

## 7. MSC STORAGE 层（双 LUN U 盘）

usbd_storage_if.c 六回调（USBD_Storage_InterfaceTypeDef 虚表）：

| 回调 | 双 LUN 实现 |
|---|---|
| `STORAGE_Init_FS` | LUN0: W25QXX_ReadID 探测；LUN1: SD 恒 OK |
| `STORAGE_GetCapacity_FS` | LUN0: W25Q64_BLK_NBR/BLK_SIZ；LUN1: `HAL_SD_GetCardInfo`（TRANSFER 态才返回） |
| `STORAGE_Read_FS` | LUN0: 逐块 W25QXX_Read；LUN1: `HAL_SD_ReadBlocks(&hsd,...,HAL_MAX_DELAY)`+双 while 忙等（SCSI 线程容忍阻塞） |
| `STORAGE_Write_FS` | LUN0: W25QXX_Write 整段；LUN1: 同 Read 模式 |
| `STORAGE_IsReady_FS` | 恒 OK（无卡不报告——PC 侧表现为读错误，可接受简化） |
| `STORAGE_GetMaxLun_FS` | `STORAGE_LUN_NBR - 1`（0=单盘 1=双盘） |

- MSC 与 FatFS 的同一介质并发：本工程无 RTOS 互斥，靠「U 盘拔插期间固件不写」
  人工约定。产品化需要 `f_sync`/卷锁（挂 MSC 时 f_mount 卸载）。
- GetCapacity 的 LUN1 分支先查 `HAL_SD_GetCardState()==HAL_SD_CARD_TRANSFER`
  再取 info——插拔态容量查询不崩的正确防御。

## 8. WS2812 驱动三版对比（技能库集齐三版）

| 版本 | 出处 | 机制 | 刷新 | 资源占用 |
|---|---|---|---|---|
| A. nop 自旋位拆 | 进阶版时钟 | 纯 GPIO+nop 循环 | 7.7ms 阻塞 | 零外设，CPU 独占 |
| B. PWM+DMA 双缓冲乒乓 | arm32_open | 预解码下一帧进另一 Buf | 60fps 级 | TIM+DMA+2×帧 RAM |
| **C. PWM+DMA CCR 数组（本工程）** | spark-plan | 帧缓冲直接存 **CCR 值** | 单缓冲非乒乓 | TIM+DMA+malloc 帧 RAM |

C 版核心（ws2812.c）：

```c
ws2812->buff = malloc(sizeof(uint16_t) * (RESET_PULSE_NUM + num*24));
// buff 每个元素=一个 bit 的 CCR 值：ONE_PULSE / ZERO_PULSE（uint16_t）
WS2812_SetPixel: color_buff[7-i]=G bit、[15-i]=R bit、[23-i]=B bit  // G R B 序，高位在前
ws2812_Send_Data: WS2812_TIM_PWM_Start_DMA(&htim3, TIM_CHANNEL_2, buff, RESET+num*24);
WS2812_TIM_PWM_PulseFinishedCallback: Stop_DMA + finish_flag=true;  // 传输完成
```

- **CCR 数组方案**：DMA 半字流直接喂 CCR2 预装载——零逐位解码开销；代价=帧 RAM
  是像素数的 24×2 字节（6 灯=288B，30 灯=1.5KB），比 B 版的双缓冲省一半 RAM 但
  不乒乓（连续 Send 会被 finish_flag 丢弃）。
- **ws2812_port.c 的进阶手法**：整段复制 `HAL_TIM_PWM_Start_DMA` 内核改名
  `WS2812_TIM_PWM_Start_DMA`，只为把 DMA 完成回调换成自定义
  `WS2812_DMADelayPulseCplt`——HAL 的 DMA 回调路径闭锁在库内（不可注入），
  复制改造是合法解（需同步维护 HAL 版本升级）。对照 RocketPi 的「别动 HAL，
  用别的外设」策略，两条路都记录。
- **对象化半吊子**（坑 98）：API 全收 `p_ws2812` 对象指针，但 Send/完成回调用
  文件级全局 `temp_ws2812`——多实例是假象，且该指针 ISR 与主循环共享非 volatile。

## 9. MulTask：链表时间片调度器（第五种裸机多任务样本）

MulTask.c（90 行，WouoUI 作者的自研调度器）：

```c
Task *p_head_task;              // idle 任务=链表头（limit=0 专用）
MulTask_Init(&idle_task, idle_cb, ctx);        // ① idle 入链
MulTask_TaskInit(&key_task, 10, key_cb, ctx);  // ② 头插法入链（间隔 tick）
MulTask_Tick();    // ③ SysTick 里调：tick++ 到 limit 置 flag
MulTask_Loop();    // ④ 主循环调：跑所有 flag=true 的任务，最后跑 idle
MulTask_SetTaskStartTick(&task, phase);         // ⑤ 相位错开（防任务扎堆同拍）
```

五任务（main 注释版）：`uart_task`（TestUI 主循环）/`key_task`（KEY_Scan）/
`encoder_pad_task`（编码器→HID 音量）/`breath_led_task`/`idle_task`（Shell 喂食兜底）。

- **Tick 与 Loop 分离**：计时在中断、执行在主循环——与四轴 TIM1 `>N` 清零法
  等价但泛化为链表。
- idle 任务最后跑=「空闲钩子」天然位置（Shell/喂狗/低功耗判断）。
- 错误码防御（NULL 任务/limit=0 保留/未初始化/空回调 OR 累计）。

**裸机多任务五样本对比**（技能库横向）：

| 样本 | 机制 | 适合 |
|---|---|---|
| 四轴遥控/飞控 | TIM1 1ms + `>N` 计数清零 | 固定周期任务、任务数少 |
| 加热台 | 标志位事件驱动 + WFI | 低频+低功耗 |
| OV-Watch | FreeRTOS 13 任务 | 复杂状态+多优先级 |
| WouoUI/spark-plan | **MulTask 链表时间片** | 任务动态增减+相位错开 |
| balance | EXTI 事件驱动（DMP INT） | 外设节拍即控制节拍 |

## 10. bug 清单 + validator 记录 + 生成检查单

### bug 清单（读码发现）

1. **CDC_Receive_FS memcpy 长度用累加总值**（usbd_cdc_if.c:269）：`memcpy
   (usb_rx_data+temp_len, Buf, usb_rx_len)`——第二包起越界读 Buf、可写穿 512B
   缓冲（详见坑 96）。潜伏条件=主循环消费快+交互小包。
2. **get_fattime 返回 0**：全部新文件时间戳 1980（坑 97）。
3. **ws2812 temp_ws2812 全局单实例**：API 对象化假象+ISR 共享非 volatile（坑 98）。
4. **main 注释态**：应用代码整段注释、现行 main=WS2812 测试循环——仓库≠可用
   状态（坑 46 家族，README 仅 74 字节一行）。
5. **KeyValue 运行期 malloc**：Dict 链表节点（坑 66 同款；量小存活）。
6. `USER_status` 无条件清 STA_NOINIT（拔掉 W25Q64 也报就绪）——探测只在 init。
7. MSC `IsReady` 恒 OK + SD 读写 HAL_MAX_DELAY 阻塞：桌面 U 盘场景容忍项。
8. CDC LINE_CODING 空实现：终端不校验，「能跑」项。

### validator 记录（1.1.0，--density hd，14 文件）

| 文件 | 结果 | 备注 |
|---|---|---|
| KeyValue.c | 3V1W FAIL | R8 malloc×3 全真实（坑 66 同款）；R11 printf 有重定向豁免理由（CDC 走 shell） |
| ws2812.c | 3V FAIL | R8 malloc×2 + R3 temp_ws2812 ISR 非 volatile 全真实 |
| 其余 12 文件 | PASS 0V | main.c 1W（R11 printf，工程已配 CDC shell 重定向） |

- **盲区记录**：`usb_rx_len`/`usb_rx_data` 中断写主循环读非 volatile——
  CDC_Receive_FS 是 HAL 回调（无 IRQHandler 名、不在 it.c），单文件分析无法
  识别中断上下文。HAL 回调 ISR 语义=工具边界，生成时靠纪律清单人工兜底。

### 生成检查单（本工程新增条款，并入总清单）

1. USB CDC 接收一律用环形缓冲（head/tail 两个 volatile 索引），禁用整段拼接。
2. `get_fattime` 必须接 RTC 或至少返回固定合法时间戳（见坑 97 公式）。
3. MSC + FatFS 同介质：挂 MSC 期间固件侧写操作需互斥或 f_mount 卸载约定。
4. W25QXX 类读改写整扇区方案：声明栈消耗（4KB 缓冲）+写放大倍数，高频写换映射。
5. 帧缓冲 malloc 改静态数组（编译期尺寸）；对象化 API 必须全链对象或显式单例。
6. 复制 HAL 内核函数改造时：头部注明复制自哪个 HAL 版本函数，升级 HAL 需重对。
7. 任务相位错开（SetTaskStartTick 或交错 limit 起点）避免同拍扎堆。
8. 交付前 grep：`memcpy.*len` 参数是否本包长度；`return 0` 的 get_fattime。
