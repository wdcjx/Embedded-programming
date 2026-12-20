# CAN / CAN-FD / UDS / J1939 速查

> 何时读：用户要写或改 CAN 节点、调总线位时序/过滤器、做 UDS 诊断服务、看 J1939 报文，或问「FDCAN 怎么配」时。
> **实测声明**：Classic CAN（bxCAN，F103/F407）在 `arm32_open-master`、`multi-node-robot-rtos-hal.md`、
> `damiao-motor-can-f4-spl.md`、`canopen-stack-porting.md`（F103 Node3）有真实工程样本；
> **CAN-FD（FDCAN 外设）、UDS（ISO 14229/ISO-TP）、J1939 本库无上板/读码样本**——本文是协议与寄存器级速查，
> 实现前请对照参考手册与 ISO 标准原文；凡标「未实测」的结论不写成「已验证」。

## 1. 家族选择

| 子系统 | 典型外设 | 库内样本 | 何时用 |
|---|---|---|---|
| Classic CAN | bxCAN（F1/F4） | 有（见上） | 500kbps 及以下、传统节点 |
| CAN-FD | FDCAN（G4/H7/L5/U5 等具备该外设的家族，以手册为准） | **无** | 需要 >8 字节负载或更高数据段速率 |
| CANopen | 应用层 | 有（`canopen-stack-porting.md`，CANopenNode） | 设备联网/对象字典 |
| UDS 诊断 | 应用层（ISO 14229 + ISO 15765-2 ISO-TP） | **无** | 车辆/工业诊断仪 |
| J1939 | 应用层（SAE J1939） | **无** | 商用车/农机/工程机械（J1939-22 为 CAN-FD 版） |

## 2. Classic CAN：位时序（最容易配错）

一帧总位数 = 1 同步段 + BS1 + BS2；**位时间 = (1 + BS1 + BS2) 个 tq**；**波特率 = PCLK1 / Prescaler / (1 + BS1 + BS2)**。
采样点 = (1 + BS1) / (1 + BS1 + BS2)。

| 样例 | PCLK1 | Prescaler | SJW | BS1 | BS2 | 波特率 | 采样点 |
|---|---|---|---|---|---|---|---|
| arm32_open F103 | 36 MHz | 4 | 1 | 9 | 8 | 36M / 4 / 18 = **500 kbps** | 10/18 ≈ 55.6% |
| 常见 250k（F103 36M） | 36 MHz | 9 | 1 | 9 | 8 | 36M / 9 / 18 = 250 kbps（自算验证） | 同上 |
| 常见 1M（F407 42M） | 42 MHz | 3 | 1 | 10 | 3 | 42M / 3 / 14 = 1 Mbps（自算验证） | 11/14 ≈ 78.6% |

> 任何位时序数字都先按公式用脚本/心算核对（采样点 75%~87.5% 为宜）；同一总线上所有节点位时序必须一致。
> 库内坑 81：Prescaler 写错 → **能发出但总线无法锁定/通信全败**，不是「完全没反应」。

过滤器（bxCAN）：32 位掩码模式（`CAN_FilterMode_IdMask`）ID 与 Mask；全 0 = 全部通过。
**F1 特有**：PA11（CAN_RX）配 `GPIO_Mode_IPU` 上拉（CubeMX 不配则初始化失败）；CAN 中断向量 F1 是
`USB_LP_CAN1_RX0_IRQn`（共享向量，坑 25 家族：别在 USB 文件里也写同名 ISR）。

HAL 关键：`HAL_CAN_ConfigFilter()` → `HAL_CAN_Start()` → `HAL_CAN_ActivateNotification()`；
发送 `HAL_CAN_AddTxMessage()` 返回 OK 只表示进了邮箱；收 `HAL_CAN_RxFifo0MsgPendingCallback`。
**坑 80**：`AutoRetransmission = DISABLE`（NART=1）时对端未上电发帧失败即丢弃，邮箱永不空 → 之后发送全 `HAL_BUSY`，
现场表现为「上电发一帧后就再也发不出去」。默认应 `ENABLE`，除非你明确需要单次发送语义。
**坑 71/110**：`RxHeader`/`RxData` 在回调里写入、主循环读取时必须是 `volatile` 或经队列传递（库内 arm32 工程两处 validator 真阳性）。

发送邮箱满了怎么办：`HAL_CAN_GetTxMailboxesFreeLevel()` 为 0 时重试/排队；
不要在 ISR 里死等 `HAL_CAN_AddTxMessage()` 成功；tx 计数涨 rx=0 先查 ①对端是否在线/终端电阻 ②NART ③是否只发不收。
（对照 CANopen 坑 103/104：发送忙等死锁。）

## 3. CAN-FD（FDCAN 外设）配置要点（**未实测**，按参考手册速查）

| 项 | 要点 |
|---|---|
| 时钟 | FDCAN 内核对时钟（如 PCLK1/HSE）与位时序计算；帧格式 `FDCAN_FRAME_FD_BRS`（带速率切换）/`FDCAN_FRAME_CLASSIC`；控制 `FDCAN_MODE_NORMAL` 等 |
| 位时序 | 两套：**Arbitration 段**（Nominal）与 **Data 段**（Data Phase）；各自 Prescaler + Sync/BS1/BS2/SJW，数据段位时间更短 |
| 采样点 | 仲裁段建议 75%~80%；数据段（BRS）建议 70%~80%，随数据速率升高需留相位余量 |
| 负载 | FD 帧 12/16/20/24/32/48/64 字节（DLC 编码 9..15 对应 12..64）；须两端与所有节点都支持 FD |
| 过滤器 | FDCAN 用「过滤器元素 + 消息 RAM」：GlobalFilter / 标准帧 ID 过滤（`FDCAN_FILTER_RANGE`/`DUAL`/`MASK`）等；接收 FIFO0/1 + 专用接收缓冲 |
| 发送 | Tx 缓冲/队列（专属缓冲或 FIFO）；`HAL_FDCAN_AddMessageToTxFifoQ()` 等，看 HAL 版本 |
| 收发器与终端 | 需 CAN-FD 收发器（经典 8 字节收发器跑高速数据段会误码）；终端 120Ω×2；线长/拓扑数据段限制更严 |
| 协议支持 | J1939-22 才是 CAN-FD 版 J1939；UDS 可用 ISO-TP over FD（ISO 15765-2:2016 扩展帧长） |

> 本库无 FDCAN 样本，不给出具体 HAL 函数名清单作为「可直接照抄」的代码；需要生成时：先查你手里的 ST HAL 参考手册/头文件
> 与芯片数据手册的 FDCAN 章节，生成后由专家用示波器/矢量 CAN 工具验仲裁段与数据段位时序。

## 4. UDS 诊断（ISO 14229 + ISO-TP/ISO 15765-2）速查（**未实测**）

### 4.1 ISO-TP 帧格式（PCI 字节）

| 帧类型 | PCI 字节 | 说明 |
|---|---|---|
| SF 单帧 | `0x0N`（N=数据长度 1..7） | 单帧最多 7 字节有效数据（经典 CAN） |
| FF 首帧 | `0x1X 0xYY` | 总长度 12 位（低 4 位在 PCI 高半字节 + 第 2 字节）；长度 ≤ 4095 |
| CF 连续帧 | `0x2N`（N=序号 1..15 循环） | 依次发送剩余数据 |
| FC 流控帧 | `0x3F` FS=0 CTS / 1 WAIT / 2 OVFLW | BS（块大小）、STmin（最小间隔 ms 或 µs 编码） |

- 11 位 ID 常用约定：物理请求 `0x7E0`、响应 `0x7E8`、功能寻址请求 `0x7DF`。
- 填充字节常见 `0xCC` 或 `0x00`（需收发双方约定；诊断规范常写 `0xCC`）。
- 超时/性能参数：N_As/N_Ar（发送/接收确认）、N_Bs/N_Br（流控等待/响应）、N_Cs/N_Cr、S3（会话保持 5s，需 TesterPresent 保活）。

### 4.2 常用服务（request SID / positive response SID = SID+0x40）

| 服务 | SID | 请求示例（字节） | 要点 |
|---|---|---|---|
| DiagnosticSessionControl | 0x10 | `02 10 03` → 正响应 `02 50 03` | 01 默认 / 02 编程 / 03 扩展 |
| ECUReset | 0x11 | `02 11 01` → `02 51 01` | 硬件/点火复位 |
| SecurityAccess | 0x27 | `02 27 01`（请求 seed）→ `06 67 01 xx xx xx xx`；再 `… 27 02 key` | 算法 OEM 定义，不写死在通用模板里 |
| CommunicationControl | 0x28 | `03 28 03 01` | 关/开收发 |
| TesterPresent | 0x3E | `02 3E 00` → `02 7E 00` | 功能寻址可抑制正响应（0x80） |
| ReadDataByIdentifier | 0x22 | `03 22 F1 90`（VIN）→ 多帧响应 | 17 字节 VIN（F190）需 FF/CF |
| WriteDataByIdentifier | 0x2E | `… 2E F1 90 …` | 写 DID，须安全访问后 |
| RoutineControl | 0x31 | `… 31 01 <RID>` | 00 start / 01 stop / 02 results |
| ReadDTCInformation | 0x19 | `03 19 01 00`（子功能 01 + 状态掩码） | 读故障码 |
| ClearDiagnosticInformation | 0x14 | `03 14 FF FF FF` | 清全组 DTC |
| RequestDownload / TransferData / RequestTransferExit | 0x34/0x36/0x37 | — | 刷写流程，配合编程会话 |

- 负响应：`03 7F <SID> <NRC>`，如 `03 7F 10 13`（长度/格式错）、`7F 27 35`（密钥无效）、`7F 22 31`（requestOutOfRange），
  `0x78`（requestCorrectlyReceived-ResponsePending）表示还在处理，需继续等待（拉长 P2/P2* 计时）。
- 会话与安全：默认会话超时回到默认会话 → 再请求扩展会话/安全访问；`
  TesterPresent` 周期性发（通常 ≤2s）保活。

### 4.3 诊断栈选型（无样本，按需求自行评估）

- ISO-TP 实现（`isotp-c`/`can-isotp` 等开源库，或自写状态机：SF/FF/CF/FC + 定时器 + 缓冲），配合 UDS 服务分发表；
- 只在单一节点/固定对端时自写最小实现也可；多 ECU 功能寻址需处理响应竞争；
- 与 CAN 主循环的关系：UDS 应答不得在 ISR 里长阻塞（坑 68 家族：ISR 刷屏/回显）；诊断缓冲由独立任务/状态机处理。

## 5. J1939 速查（**未实测**）

- **29 位 ID 结构**：Priority(3) | EDP(1) | DP(1) | PF(8) | PS(8) | SA(8)。PGN = DP+PF+PS（PF<240 时 PGN = DP+PF+0，PS 为目的地址）。
  PGN 24 位低位有效（实际 18 位，高位补 0）。
- **常用 PGN 示例**（以 250 kbps 经典 J1939 为准）：

| PGN | 名称 | 说明 |
|---|---|---|
| 0xF004 | EEC1 | 发动机转速/扭矩（ID 例：`0x0CF00400`，priority=3、PF=0xF0、PS=0x04、SA=0） |
| 0xFEF1 | CCVS | 车速/制动等 |
| 0xFEEE | EEC2 | 加速踏板/载荷 |
| 0xEA00 | Request | 请求 PGN：ID `0x18EA<dest><SA>`，数据=被请求 PGN（LSB 先，3 字节） |
| 0xEC00 | TP.CM | 连接管理：RTS/CTS/EndOfMsgAck/Abort，BAM 广播（首帧含总长度/包数/PGN） |
| 0xEB00 | TP.DT | 传输数据（8 字节/帧，数据首字节为包序号 1..N） |
| 0xEE00 | Address Claimed | 地址声明，ID `0x18EEFF<SA>`，数据 8 字节 NAME |
| 0xE800 | ACK | 应答（ACK/ACKm/NACK，目标 PGN 与 SA） |

- 示例：`04 F0 00` 请求 EEC1（PGN 0xF004，LSB 先）。请求帧 8 字节不足用 0xFF 填充（惯例）。
- 传输协议：数据 >8 字节用 TP.CM/TP.DT（BAM 广播或 RTS/CTS 点对点）；TP.DT PGN 0xEB00，数据首字节为包序号 1..N。
- J1939 与 CAN-FD：**J1939-22** 才定义 CAN-FD 支持；经典 J1939 用 250 kbps 经典帧。
- 地址管理：SA 0..253（0xFE 为空地址，0xFF 为全局）；上电声明地址；建多节点时务必处理地址冲突（参见 NRF 多节点坑 58 的教训）。

## 6. 坑清单（与本主题相关的库内实测坑）

| 坑号 | 一句话 | 本文位置 |
|---|---|---|
| 80 | CAN `AutoRetransmission=DISABLE` 一帧失败后邮箱锁死 | §2 |
| 81 | CAN Prescaler/位时序错误：能发但不通，先按公式重算 | §2 |
| 110 | ISR 写、主循环读的标志裸用 → `volatile` + 工程级 validator | §2、§4.3 |
| 25 | 同名 ISR 出现在两个文件（F1 CAN 与 USB 共用向量） | §2 |
| 68/71 | 回调/ISR 里阻塞、刷屏 | §2、§4.3 |
| 103/104 | CANopen 发送忙等、空锁（同族：总线发送别死等） | §2 |
| 58 | 同地址广播的 ACK 冲突（无线多节点类比） | §5 |

## 7. 验证方式（无板也要说清）

| 层次 | 方法 | 能证明什么 |
|---|---|---|
| 编译级 | 工程模板能过 arm-gcc/Keil | 语法/类型/头文件 |
| 静态级 | `validate_generated.py --dir <工程>`（传齐所有应用 `.c`） | ISR 纪律、volatile、句柄/引脚 |
| 协议级 | 矢量 CAN 工具（PCAN/Vector/USB-CAN 分析仪）抓帧、看位时序与错误帧 | 位时序、帧格式、ISO-TP 交互 |
| 系统级 | 与对端 ECU/节点对测、诊断仪（UDS）/J1939 分析仪 | 服务正确性、时序/超时、TP 分块 |
| 台架级 | 上板实测（示波器看波形、总线负载/错误计数器） | 现场稳定性 |

> 本库对 CAN-FD/UDS/J1939 的全部结论在「编译级/静态级」之外**没有**协议级/系统级实测；生成代码交付时
> 在交付契约的「验证层」里明确写「仅静态/编译，未上总线验证」。

## 8. 检查单

- [ ] 位时序三件套（Prescaler/BS1/BS2）按公式重算并有计算记录；总线两端终端电阻 120Ω×2。
- [ ] F1 CAN_RX 上拉；向量名唯一（别与 USB 重名）；`AutoRetransmission` 已明确设置，默认 ENABLE。
- [ ] CAN 发送有超时/队列，不在 ISR/回调里死等；接收回调只置标志/入队，数据加 `volatile` 或走队列。
- [ ] 若用 CAN-FD：两端均为 FD 收发器；仲裁段与数据段位时序分别计算；所有节点支持 FD；已声明未实测。
- [ ] 若用 UDS：会话保持（S3/TesterPresent）、NRC 处理、多帧 ISO-TP 流控与超时、`0x78` 等待已实现；诊断请求 ISR 外处理。
- [ ] 若用 J1939：29 位 ID 的 Priority/PF/PS/SA 计算正确；多包数据走 TP；地址声明/冲突处理已考虑。
- [ ] 交付契约里写明「未上总线实测 / 未接诊断仪」，并给出建议的协议级验证步骤。
- [ ] 需要跨文档参考：`canopen-stack-porting.md`（CANopenNode 移植+坑 103/104）、`damiao-motor-can-f4-spl.md`（C620 电调 CAN 实测）、
  `arm32_open` 样本（`industrial-comms-modbus-can-hal.md`）。
