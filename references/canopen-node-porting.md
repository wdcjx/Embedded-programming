# CANopenNode 协议栈移植（STM32F303 HAL 实测样本）

> 来源：CANopenNode/CANopenNode（v4.0，Apache-2.0，Janez Paternoster）+ myildirim10/CANopenNode-Easy-Port（GPL-3 移植层，STM32/ESP32/TI/Infineon 四平台样例，NUCLEO-F303RE 上板实测）。
> 定位：**协议栈移植类的对照样本**——第一次沉淀「把一个完整开源协议栈接到 HAL 上」需要做对的每一件事，以及一个真实移植里踩空的四个洞（坑 103/104 素材）。
> 与 industrial-comms-modbus-can-hal.md 的分工：那篇讲 FreeModbus 移植与 CAN 位时序；本篇讲 CANopen 协议栈移植范式与 CANopen 帧级最小常识。

## 1. 双仓库关系与目录契约

| 仓库 | 角色 | 关键目录 |
| --- | --- | --- |
| CANopenNode（上游） | 纯协议栈，不含任何芯片代码 | `301/`（应用层核心）`303/`（LED 规范）`304/`（安全 SRDO/GFC）`305/`（LSS）`309/`（ASCII 网关）`storage/` `extra/` `example/`（空壳移植参考） |
| Easy-Port（移植层） | 把上游包装成「三函数接入」 | `stack/`=上游原样复制；`driver/`=按项目改（OD.c/h、CO_driver_blank.c、CO_driver_target.h）；`hardware/`=按硬件改（CANopenHardware.c 收发函数） |

Easy-Port 的 README 明说分工：**stack 永不改、driver 跟项目走、hardware 跟硬件走**。这个三层切法对任何「上游库+移植」都适用（对照 BMS 依赖注入 ops 虚表、Linno 的 BSP 层）。

OD.c/OD.h（对象字典）由外部工具 CANopenEditor 生成，**不手写**；本样例的 OD 同时覆盖 DS301+DS402，OD.h 17KB。

## 2. v4 栈的初始化环（通信复位环）

官方 example/main_blank.c 的骨架（所有 v4 移植共用）：

```
CO_new(分配全部对象，CO_USE_GLOBALS 未定义时走堆)
CO_storageBlank_init(0x1010 存/0x1011 恢复钩子)
while (reset != CO_RESET_APP) {          ← NMT 复位会回到环顶重跑
    CO_CANsetConfigurationMode + CO_CANmodule_disable
    CO_CANinit(CO, CANptr, bitrate)      ← 只配 CAN 外设
    CO_LSSinit(&nodeId, &bitrate)        ← LSS 可改 ID/波特率
    CO_CANopenInit(NMT 控制/首心跳/SDO 超时/nodeId)  ← NMT/EMCY/HB/SDO/LSS
    CO_CANopenInitPDO()                  ← PDO 映射放最后（依赖全部 OD 变量就位）
    CO_CANsetNormalMode()                ← 启动收发
    reset = CO_process(...) 循环         ← 返回 CO_RESET_COMM 时重跑本环
}
```

要点：
- **CO_RESET_COMM ≠ 重启**：NMT「Reset Communication」(0x81) 只要求重跑 CANinit 链；「Reset Node」(0x81 target 0/CO_RESET_APP) 才重启 MCU。
- CO_new 单块分配，打印 heapMemoryUsed 供链接器堆配置核对（CO_driver.h 明说 heap 不够时看链接脚本）。
- storage 条目表 `{addr=&OD_PERSIST_COMM, len, subIndexOD=2, attr=cmd|restore}`——SDO 写 0x1010 存参数、0x1011 恢复默认，正是 EEPROM 25 系列库的挂点。

## 3. v4 官方线程契约（CO_driver.h 原文归纳）

> 「CAN 帧接收用独立线程或高优先级中断做**预过滤**，查 11 位 ID+掩码命中哪个对象后调 CANrx_callback()，后者**只做快速取数**；数据随后**在另一个线程**处理。时间关键对象（PDO/SYNC）在实时线程，其余在普通线程。」

三层线程：
1. **CAN 接收线程/中断**：软件匹配（useCANrxFilters=false 时遍历 rxArray 匹配 ident^mask）或硬件过滤器命中 → CANrx_callback 只拷数据置标志（CO_FLAG_SET）。
2. **RT 线程（1ms）**：CO_process_SYNC/RPDO/TPDO。
3. **普通线程**：CO_process（NMT/心跳/SDO 服务器/EMCY/LSS）。

配套机制（CO_driver_target.h 必填）：
- `CO_LOCK_CAN_SEND/UNLOCK`、`CO_LOCK_EMCY/UNLOCK`、`CO_LOCK_OD/UNLOCK`——三对临界区契约；
- `CO_FLAG_READ/SET/CLEAR` + `CO_MemoryBarrier()`——跨线程消息就绪标志（v4 用 `rxNew` 指针非空表示新消息）；
- `CO_CANrxMsg_t`（收到帧结构）按目标放 target 头。

## 4. Easy-Port 的 STM32F303RET6 落地

硬件（CubeMX .ioc）：HSE 无（HSI 8M×9=72M，APB1 36M）；CAN=PCLK1/PSC8/(1+6+2)TQ=**500kbps**；PA11 RX/PA12 TX AF9，**RX 脚 PULLUP**（与 F1 同款「CubeMX CAN 不上拉初始化不稳」）；USART2 日志；TIM6 1ms 节拍；NVIC=USB_LP_CAN_RX0_IRQn 优先级 0/0。

三函数接入（README 原话）：
- `main()` → `xCANopenNodeInit()` → while(1) `vCANopenNodeProcess()`
- 1ms 定时器中断 → `vCANopenNodeTimerInterrupt()`
- CAN 接收中断 → `vCANopenNodeReceiveInterrupt()`

HAL 挂点：`HAL_CAN_RxFifo0MsgPendingCallback` → receive；`HAL_TIM_PeriodElapsedCallback` → timer。过滤器：32 位 IDMASK 全零 FIFO0 全接收（与 arm32_open CAN 工程同款策略），`useCANrxFilters=false` 走软件匹配。

CANopenHardware.c 收发对：
- 发：`HAL_CAN_AddTxMessage` + **`while(HAL_CAN_IsTxMessagePending(&hcan, mailbox));` 无超时忙等**（见坑 104）。
- 收：`HAL_CAN_GetRxMessage` 失败 → `Error_Handler()`（__disable_irq+while(1)，坑 99 崩溃黑盒家族在收包路径的又一实例）。

## 5. 移植层关键代码导读（读样本时要看的五处）

- **CO_driver_target.h**：类型定义+CO_CANrxMsg_t 结构（v4 允许挪进 target）+ 三对 CO_LOCK 全空展开 + CO_FLAG 宏带空 MemoryBarrier。
- **CO_driver_blank.c 的 CO_CANinterrupt()**：收一帧→软件匹配 rxArray（ident^mask==0）→命中即调 CANrx_callback；发送完成分支维护 firstCANtxMessage/bufferInhibitFlag/CANtxCount 三变量（协议栈靠它们判断「bootup 已发出」「SYNC PDO 是否在途」）。
- **CO_CANsend()**：bufferFull 溢出上报→CO_LOCK_CAN_SEND 临界区→直达硬件或挂 bufferFull 由中断续发；`syncFlag` 标记同步 PDO，CO_CANclearPendingSyncPDOs 会在 SYNC 超时后清。
- **CO_CANmodule_process()**：把 rxErrors/txErrors/overflow 三计数翻成 CANerrorStatus 位（bus-off/warning/passive 阈值 256/128/96）——本样本三计数是 static 桩值恒 0，**bxCAN 的 REC/TEC/error 寄存器根本没读**（bug 清单）。
- **CANopenNode.c wrapper**：xCANopenNodeInit 把 §2 的环压平成一次调用（丢了 CO_RESET_COMM 重跑语义）；vCanopenNodeProcess 收到任何非 NOT 的 reset → `vResetModule()`，而它在 STM32 下是**空函数**（只有 ESP32 实现了 esp_restart）→ NMT 复位命令被无声丢弃（bug 清单）。

## 6. 本移植与官方契约的偏差表（教学价值最高的部分）

| 契约点 | 官方 v4 要求 | Easy-Port 实际 | 后果 |
| --- | --- | --- | --- |
| 消息处理线程 | CANrx_callback 只取数，处理放另一线程 | CO_CANinterrupt 在 RX ISR 里直调 callback，**SDO 服务器状态机在优先级 0 的 ISR 里跑** | ISR 时长不可控；叠加下条=死锁 |
| 临界区 | 三对 CO_LOCK 按目标实现 | 全部空展开 | 三上下文（RX ISR/1ms ISR/主循环）共享栈对象无互斥，高流量偶发错乱（坑 103） |
| 发送路径 | 挂起等中断续发 | xCANTransmitMessage 忙等 TX 完成 | RX ISR → SDO 回包 → 忙等；bus-off（AutoBusOff=DISABLE）时 TXRQ 永不完成 → 优先级 0 ISR 死循环全系统冻结（坑 104） |
| NMT 复位 | CO_RESET_COMM 重跑初始化环 | 压平成 if + vResetModule 空壳 | 复位命令无效 |
| 错误计数 | 移植层喂真实 REC/TEC | static 桩值恒 0 | 总线错误对栈完全不可见 |

结论（写进生成规矩）：**演示级移植「三函数接入」跑得动，生产级移植必须补齐线程契约**。凡引入带线程模型的协议栈，先列它的临界区/挂点清单再动第一行代码。

## 7. CANopen 帧级最小常识（生成业务节点用）

不移植整栈、手写帧级从机时至少要对的表：

| 功能 | CAN ID | 数据 |
| --- | --- | --- |
| NMT 主→从 | 0x000 | cmd(01 启动/02 停止/81 复位/82 复位通信)+node-id(0=广播) |
| 节点心跳 | 0x700+node-id | 1 字节状态：0x00 Boot-up / 0x04 Stopped / 0x05 Operational / 0x7F Pre-operational |
| EMCY 告警 | 0x080+node-id | 错误码 2B+错误寄存器 1B+厂商区 5B |
| TPDO1..4 | 0x180/0x280/0x380/0x480+node-id | ≤8B 过程数据（RPDO 同 ID 段收） |
| SDO 请求 | 0x600+node-id | 快传：cmd(40/23/2B..)+index 2B LE+subindex 1B |
| SDO 响应 | 0x580+node-id | 对应 cmd（60 成功/50 快传数据/80 失败码） |

- 心跳周期 = OD 0x1017（ms），生产心跳 0x700+ID 是从机义务项；主站靠它判失联（对应本库 quad-drone 心跳双窗的自家协议版）。
- 0x1018 身份对象（vendor/product/revision/serial）是 LSS 与 EDS 文件的锚点。
- NMT 状态机：上电 Boot-up(0x00)→Pre-operational(0x7F)；收 0x01 进 Operational(0x05) 才允许 PDO，SDO 在 Pre-op 即可用——**「为什么我的 PDO 收不到」第一检查项就是忘了发 0x01 启动命令**。

## 8. bug 清单（读码实测，含编号引用）

1. xCANTransmitMessage 忙等无超时，且处于 RX ISR 可达路径（坑 104 正主）。
2. CO_LOCK 三对宏全空（坑 103 正主）。
3. vResetModule() STM32 空壳：NMT 复位静默丢弃。
4. rxErrors/txErrors/overflow 桩值恒 0：CO_CANmodule_process 空转，bus-off 后栈不知道。
5. AutoRetransmission=DISABLE（CubeMX 默认）：丢帧不重发，CANopen 的 SDO 依赖重试语义时上层超时才补救（arm32_open CAN 工程同款，那边是工业场景更不该关）。
6. HAL_CAN_GetRxMessage 失败→Error_Handler 死循环：收包异常=整机黑盒（坑 99 家族）。
7. CAN RX 中断优先级 0/0：高于一切（含 HAL 时基），放大第 1 条的死锁面。
8. CO_CANtx_t.data[8] 循环固定拷 8 字节不看 DLC（发空字节无害但浪费总线）。

## 9. validator 记录

`validate_generated.py --density md`：CO_driver_blank.c / CANopenNode.c / main.c 均 **PASS 0V0W**；CANopenHardware.c **PASS 0V2W**——R11（ESP32 分支的 printf 触发，STM32 分支实际走 HAL_UART_Transmit）、R12（RTOS+HAL 误报，本工程无 RTOS）。两条都源自**多平台 #ifdef 同文件**：单文件静态分析天然看不到条件编译的另一分支，属已知边界（与桌宠 A/B 两版对照时记录的跨文件盲区同族）。

## 10. 生成检查单（要求 CANopen 从机时）

1. **先问量级**：单从机+固定数据 → 手写帧级（§7 表+心跳+NMT 启动处理 ~200 行）；要 SDO 参数读写/PDO 映射可配/LSS → 才值得移植整栈（体量对比如实给出：整栈 301 目录 ~20 源文件+OD 生成工具链）。
2. 手写帧级交付必含：帧 ID 表（§7）、心跳发送（0x700+ID+0x1017 周期）、NMT 0x000 订阅（至少响应 0x01/0x81）、启动后先发 Boot-up(0x00) 再进 Pre-op。
3. 移植整栈：**接入前先列线程契约清单**——CAN RX 上下文、1ms 上下文、主循环各跑哪些函数；CO_LOCK 三对宏逐个给出实现（裸机=关中断，RTOS=mutex）；把清单写进交付文档。
4. 发送一律非忙等：FreeRTOS 从任务发（队列+发送任务）或裸机挂 TX 空中断续发；**任何 CAN 发送路径不得出现在 RX ISR 调用链上**。
5. 错误计数必须读真实寄存器（F1/F3 bxCAN：PSR 页 REC/TEC，或 error interrupt+LEC），喂给栈或自己的健康状态。
6. AutoRetransmission 生产场景 ENABLE；bus-off 恢复策略（中断+软件重入初始化）明确写出。
7. 声明样本边界：本 skill 的 CANopen 知识来自 F303RET6 读码+官方 v4 契约，未含上板联调记录；304 安全/SRDO、305 LSS master、309 网关未深读。
