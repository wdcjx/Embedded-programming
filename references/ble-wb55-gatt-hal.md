# STM32WB 双核 BLE（GATT 自定义服务 / WB15 裸机 / WB55 FreeRTOS）——两仓库实测沉淀

> 来源（均为第三方实测样本，非本人生成，2026-12 下载核验）：
> - abluethinginthecloud/STM32WB-custom-ble-examples（STM32WB15 裸机 + STM32WB55 FreeRTOS 双版本同构工程，BLE UART 式回声服务；无 LICENSE 文件——引用需自担责）
> - stm32-hotspot/STM32WB55_BLE_P2PServer_EXT_ATT（CubeWB V1.19.0 基线的扩展 ATT 样例：常规/扩展通知、扩展读写）
>
> 定位：**STM32WB 双核 BLE 全栈的「骨架怎么搭」+ 自定义 GATT 服务「三步范式」+ 扩展 ATT 长数据路径**。
> 生成 WB 代码时先读本文；SPL/HAL 单核经验不可直接平移（M0+ 无线核协议、MB_MEM 专段、ACI 命令族）。

## 1. 双核模型：你在 M4 上写应用，BLE 协议栈跑在 M0+ 上

STM32WB = Cortex-M4（应用核 CPU1）+ Cortex-M0+（无线核 CPU2，跑 ST 封闭固件 stm32wb5x_BLE_Stack）。应用**不含 BLE 栈**，全部通过两套接口驱动它：

- **ACI 命令族**（`aci_gatt_*` / `aci_gap_*` / `aci_hal_*`）：应用发给栈的请求（GATT 加服务加特征、广播控制、写配置数据）
- **HCI/SHCI 事件**：栈回给应用的异步事件（连接/断连/特征被写/系统就绪）

两核通信走 **IPCC 硬件邮箱 + 共享 SRAM2**。启动顺序（app_entry.c 实测）：

```
MX_APPE_Config()            // 清 OPTVERR（上电误置位，不清后续 FLASH API 出错）→ Reset_Device
                             //   Reset_BackupDomain: PINRST 非软复位时 BackupDomain 重置
                             //   Reset_IPCC: C1/C2 双向 6 通道全清全禁（脏信道清零）
                             // Config_HSE: OTP_Read(0) 读 hse_tuning 电容校准写 RCC
MX_APPE_Init()
  System_Init                // SMPS 1.4V（RF 限 3.7dBm 档）→ EXTI IPCC(36)+HSEM(38) 唤醒 → RTC wakeup
  SystemPower_Config         // STOP 醒来时钟=HSI；C2 预置 SHUTDOWN 再 C2BOOT；UTIL_LPM_Init
  HW_TS_Init                 // TimerServer（RTC 唤醒定时器服务，hw_timerserver.c）
  appe_Tl_Init()             // ↓传输层三步
  [等待 VS_HCI_C2_Ready 系统事件]  // M0+ 固件就绪标志（走 SHCI 通道）
  → APPE_SysEvtReadyProcessing
      if WIRELESS_FW_RUNNING:
        SHCI_C2_Config(EvtMask1 全开 + RevisionID=LL_DBGMCU_GetRevisionID())
        APP_BLE_Init()          // ← BLE 应用真正初始化（Ble_Tl_Init→SHCI_C2_BLE_Init→GAP/GATT→服务）
        UTIL_LPM_SetOffMode(ENABLE)
      if FUS_FW_RUNNING:        // M0+ 跑的是 FUS（无线栈没装/没跳转）
        flow Disable（FUS 不支持 packet 释放）
```

**MB_MEM 专段**（链接器 SRAM2 分区，全部 `PLACE_IN_SECTION + ALIGN(4)`）：
- `MB_MEM1`：BleCmdBuffer（ACI/HCI 命令缓冲）
- `MB_MEM2`：EvtPool[POOL_SIZE]、SystemCmdBuffer、SystemSpareEvtBuffer[+255]、BleSpareEvtBuffer[+255]（池大小=CFG_TLBLE_EVT_QUEUE_LENGTH×4×DIVC(sizeof(TL_PacketHeader)+TL_BLE_EVENT_FRAME_SIZE,4)）
- `BLE_DRIVER_CONTEXT`：栈侧上下文（Service_UART 的 handle 全放这）
- `BLE_APP_CONTEXT`：应用侧上下文

## 2. 传输层（TL）与事件泵：两种调度的同构映射

TL 初始化三件套（`appe_Tl_Init`）：`TL_Init()` → `shci_init(APPE_SysUserEvtRx, cmdBuffer+StatusNotCallBack)` → `TL_MM_Init(三池) + TL_Enable()`。

关键设计：**栈事件到达 → TL 回调 `shci_notify_asynch_evt` → 唤醒泵 → 泵线程调 `shci_user_evt_proc()` 分发**。BLE 侧同构（`hci_notify_asynch_evt`→`hci_user_evt_proc`）。两种调度把同一回调映射成不同原语：

| 机制 | WB55 FreeRTOS | WB15/p2p 裸机 sequencer |
|---|---|---|
| 通知回调 | `osThreadFlagsSet(HciUserEvtProcessId, 1)` | `UTIL_SEQ_SetTask(1<<CFG_TASK_…_ID, CFG_SCH_PRIO_0)` |
| 泵主体 | 专用线程 for(;;){osThreadFlagsWait; hci_user_evt_proc()} | 主循环 `MX_APPE_Process()→UTIL_SEQ_Run()` 注册任务执行 |
| 命令同步 | `osSemaphoreAcquire(SemHciId, osWaitForever)` | `UTIL_SEQ_WaitEvt(EVT…_ID)`（等待时可嵌套 Run 跑别的任务，不空转） |
| 空闲 | —（线程阻塞自然让出） | `UTIL_SEQ_Idle()→UTIL_LPM_EnterLowPower()` |

三泵清单（WB55）：SHCI 系统事件泵、HCI BLE 事件泵、广播管理泵（Adv_Mgr 由 TimerServer ISR 调 `osThreadFlagsSet`——ISR 只置标志，纪律正确）。

**HAL_Delay 被接管**（app_entry.c 用户区重定义）：等待循环里 `LL_LPM_EnableSleep()+__WFI()`——HAL 毫秒延时在 WB 上「睡着等」而非忙等。

## 3. BLE 栈启动参数（SHCI_C2_BLE_Init）与 GAP 初始化

`SHCI_C2_BLE_Init(&packet)` 一张参数表装栈配置：CFG_BLE_NUM_GATT_ATTRIBUTES/SERVICES/ATT_VALUE_ARRAY_SIZE/NUM_LINK/DATA_LENGTH_EXTENSION/PREPARE_WRITE_LIST_SIZE/MBLOCK_COUNT/**MAX_ATT_MTU**/SLAVE_SCA/MSE/LSE_SOURCE/HSE_STARTUP_TIME/VITERBI_MODE/…（全在 app_conf.h）。**改 MTU 上限、连接数、GATT 表规模都改这里，不是改 ACI 调用**。

`Ble_Hci_Gap_Gatt_Init()` 序列：
1. `hci_reset()` 同步栈
2. `aci_hal_write_config_data(CONFIG_DATA_PUBADDR…)` 写 BD 地址（来源见 §5）
3. `aci_hal_write_config_data(IR/ER…)` 写 LTK/CSRK 根密钥（16B 常量）
4. 随机地址分支（RNG+HSI48+HSEM 信号量借 RNG→拼静态随机地址，两高位必须 1）
5. `aci_hal_set_tx_power_level(1, CFG_TX_POWER)`
6. `aci_gatt_init()` / `aci_gap_init(role, name_len, &svcHdle, &nameHdle, &appearHdle)` → GAP 设备名/Appearance 两特征即得（用 `aci_gatt_update_char_value` 填）
7. `hci_le_set_default_phy(ALL_PHYS, TX_2M_PREFERRED, RX_2M_PREFERRED)`（2M PHY 默认偏好）
8. `aci_gap_set_io_capability` + `aci_gap_set_authentication_requirement`（bonding/MITM/SC/keysize 7~16/fixed pin/地址类型——安全参数一次性下发）
9. `aci_gap_configure_whitelist()`（bonding 开启时）

## 4. 自定义 GATT 服务三步范式（Service_UART.c 实测，可直接当模板）

```
①注册回调：SVCCTL_RegisterSvcHandler(Service_UART_Handler_Event)
②加服务：aci_gatt_add_service(UUID_TYPE_128, (Service_UUID_t*)&uuid, PRIMARY_SERVICE,
            SERVICE_UART_MAX_ATRIBUTOS /*6：值+描述符等属性数*/, &ServiceUARTHandle)
③加特征：aci_gatt_add_char(svcHdle, UUID_TYPE_128, &uuid, 64 /*max_len*/,
            CHAR_PROP_WRITE, ATTR_PERMISSION_NONE,
            GATT_NOTIFY_ATTRIBUTE_WRITE /*写事件上报*/, /*GATT_DONT_NOTIFY_EVENTS*/
            0 /*ENCRIPTED_KEY_SIZE*/, CHAR_VALUE_LEN_VARIABLE, &RxHandle)
```

- **RX 特征**（Central→设备）：`CHAR_PROP_WRITE + GATT_NOTIFY_ATTRIBUTE_WRITE`（写要上报应用）
- **TX 特征**（设备→Central）：`CHAR_PROP_READ|CHAR_PROP_NOTIFY + GATT_DONT_NOTIFY_EVENTS`
- 事件分发：`aci_gatt_attribute_modified_event_rp0` 的 `Attr_Handle == RxHandle + SERVICE_UART_OFFSET_1_ATTRIBUTE(=1)` 判哪个特征被写；返回 `SVCCTL_EvtAckFlowEnable/NotAck` 控流。
- 更新值：`aci_gatt_update_char_value(svcHdle, charHdle, 0, len, data)`；长度守卫 `nData < 64`（等于 64 被拒——含边界保守派）。
- **UUID 128 位倒序**：`COPY_UUID_128(uuid, 0x00,0x00,…,0xAA,0x01)` 宏从高往低逐字节填（uuid[0]=参数最后一个字节）；服务 0xAA00 / TX 0xAA01 / RX 0xAA02 全零填充成 128 位。
- p2p 对照：`max_attr_record=6` 同值；Notify 特征 `CHAR_PROP_NOTIFY + GATT_NOTIFY_ATTRIBUTE_WRITE`；`0x10` 位置传了 `ENCRIPTED_KEY_SIZE=0x10`（语义=16 字节 key，与 UART 版 0=不加密不同）。

## 5. BD 地址三级回退 + 广播管理

`BleGetBdAddress()`：
1. `LL_FLASH_GetUDN()`≠0xFFFFFFFF → `UDN 低 2B + DeviceID 1B + CompanyID 3B` 拼 48 位公共地址（ST 芯片唯一号，免费防撞）
2. UDN 空 → `OTP_Read(0)` 的 bd_address
3. OTP 空 → `M_bd_addr[]`（CFG_ADV_BD_ADDRESS 静态回退，量产撞号）

广播（Adv_Request）：
- `ADV_IND` 可连接；两档间隔：FAST（AdvIntervalMin/Max）与 LP（CFG_LP_CONN_ADV_*）；进 LP 前先 `aci_gap_set_non_discoverable()` 停当前广播
- `aci_gap_set_discoverable(类型/Min/Max/地址类型/白名单/local_name/服务 UUID 表)` → `aci_gap_update_adv_data(14B manuf_data)`（含 SDK 版本+MAC 供扫码识别）
- FAST 档挂 HW_TS 单发定时器 INITIAL_ADV_TIMEOUT(60s) 到期 Adv_Mgr 切 LP；**断连事件直接重启 LP 广播**（永不进不可发现态）

## 6. 扩展 ATT：509B 长数据路径（p2p EXT_ATT 实测）

**前置条件链（顺序不能倒）**：`aci_att_exchange_mtu`（SW3 触发，Client/Server 协商）成功 → Server_RX_MTU 提升 → 才可用扩展读写/通知。MTU 没协商（默认 23）时扩展操作失败/截断——**能力协商是前置条件，不是可选项**。

扩展通知 = **手动分段三次 `aci_gatt_update_char_value_ext`**（custom_stm.c 实测，509B 拆 243+243+23）：

```
aci_gatt_update_char_value_ext(connHdle, svcHdle, charHdle,
    0x00 /*flags: 非*/, 509 /*总长*/, 0 /*offset*/, 243 /*byte_count*/, pPayload+0)
… 第二段 offset=243, byte_count=243, pPayload+243
… 第三段 flags=0x01 /*最后段*/, offset=486, byte_count=23, pPayload+486
```

- `byte_count=243` 与协商 MTU 强相关（247-4），**协商值变化时分段尺寸要重算**，不是写死常数
- 扩展写接收（custom_app.c）：事件里 `pNotification->Offset & 0x8000` 高位=continuation 标志，应用用 `index` 手动推进重组缓冲——**应用层重组全手动**
- 常规通知（<250B）走 `aci_gatt_update_char_value` 即可（无需 EXT 版）
- 扩展写路径里 `HAL_Delay(10)`（打印缓冲）：事件泵线程内阻塞 10ms，会拖慢全部 BLE 事件分发——样本如此，生成时改为置标志/队列

## 7. 传输层纪律与低功耗钩子

- ACI 命令是**阻塞式**（信号量/事件等待完成）——只准在任务上下文调；`shci_notify_asynch_evt`/`hci_notify_asynch_evt` 回调在 IPCC 中断上下文，只准 `osThreadFlagsSet`/`UTIL_SEQ_SetTask`
- TimerServer（hw_timerserver.c）：HW_TS_Create(CFG_TIM_PROC_ID_ISR, …) 的 ISR 模式回调里也只置标志（Adv_Mgr 实测）
- 低功耗：`UTIL_LPM_SetOffMode(bit, DISABLE/ENABLE)` 按 bit 门控（初始化期间 DISABLE，栈起来后 ENABLE）；STOP 醒来时钟回 HSI（SystemPower_Config 预设）——**WB 工程不手写 STOP 进出**，`UTIL_LPM_EnterLowPower` 统一处理，自己管的是「哪些模块允许 Off」
- HSE 电容校准（Config_HSE）与 SMPS 档位（1.4V→RF 限 3.7dBm）是出厂/OTP 事务，不要手拍

## 8. 工程结构与版本坐标

- wb_custom（UART 服务）：CubeIDE 1.9.0 + CubeWB 1.13.2；WB55 版=FreeRTOS CMSIS_V2/heap_4/ARM_CM4F port；WB15 版=裸机 sequencer+standby_stm32wb15.c（裸机待机）
- WB15 时钟：HSE 32MHz 直做 SYSCLK 无 PLL；SMPS 时钟=HSE；RF 唤醒=LSE；FLASH_LATENCY_1
- p2p EXT_ATT：CubeWB V1.19.0 基线（无线栈版本与之配套，README 强调烧栈+应用版本对齐）
- **双核无线栈版本匹配是硬约束**：M0+ 无线固件（stm32wb5x_BLE_Stack_*_fw.bin）与 CubeWB/App 层版本不匹配→SHCI 就绪事件不来或 ERR_BLE_INIT（APPE_SysEvtError 的 ERR_BLE_INIT 分支）
- 两仓库均含 Binary/ 预编译 hex + stm32wb5x_Stack_full 复位映像；调试口=USART1（CFG_DEBUG_TRACE_UART）

## 9. bug 清单（实测发现，非官方列表）

1. **西班牙语粘贴残留**（wb_custom 两版同源 8 处，Service_UART.c:135/155/180/185）：错误日志参数用了 `resultado`/`SUARTContexto.fechaHoraHandle`——全工程零定义，因空调试宏洗白未编译报错（见坑 105）
2. 用户区函数也是西语残留：`APP_BLE_Disconnect`/`APP_BLE_Enter_Standby_Mode` 注释西语；`APP_BLE_Enter_Standby_Mode` 名不副实（实际 `hci_reset()` 全栈复位，非 RF standby）
3. `aci_gatt_update_char_value` 长度守卫 `nData < 64`：等于 64 拒（含=保守）；与 p2p 的 `Length<=509` 边界约定不同派
4. p2p 扩展写回调里 `HAL_Delay(10)`：事件泵线程阻塞（见 §6）
5. Service_UART 事件回调里直调 `Service_UART_Update_Characteristic + Test_Echo`：BLE 事件线程直接做 GATT 更新+业务，可行但生成时建议拆「置标志→任务处理」
6. BLE_DBG_DIS_MSG 复用 DIS 服务的调试开关（懒适配：自定义服务没建自己的 BLE_DBG_SUART_MSG，蹭 DIS 的）
7. wb_custom 无 LICENSE 文件（README 无协议声明）——引用需自担责
8. `Ble_Hci_Gap_Gatt_Init` 里 IR/ER config_data **写了两次**（PUBLIC 分支一次+末尾再一次，无害冗余，复制粘贴痕迹）

## 10. validator 记录与生成检查单

**validator**（validate_generated.py，--density f4 近似）：9 用户文件（Service_UART/app_entry/app_ble/main×4 工程 + custom_app/custom_stm）全 PASS；0 VIOLATION；2 条 R12 WARNING（RTOS+HAL 时基提醒，WB55 工程时基经 CubeMX 配置，人工核对项）。WB 家族向量表（IPCC_RX/HSEM/RTC 等）与 F4 不同，--density f4 仅近似——**WB 向量表校验是 validator 边界外**，如实声明。

**生成检查单（WB BLE 专用）**：
1. 双核模型对不对：BLE 栈版本（M0+ 固件）与应用基线 CubeWB 版本匹配？SHCI_C2_BLE_Init 参数表来自哪个 app_conf？
2. MB_MEM 专段：命令/事件缓冲、栈上下文是否 PLACE_IN_SECTION 对应段（SRAM2 共享区）？
3. 事件泵三件套齐不齐：SHCI 泵/HCI 泵/（广播管理），notify 回调里只有 ThreadFlags/SetTask？
4. 调度映射自洽：FreeRTOS 版用信号量+线程，sequencer 版用 WaitEvt+SetTask——不要混用（FreeRTOS 里调 UTIL_SEQ 或裸机里调 osSemaphore）
5. 自定义服务三步：SVCCTL_RegisterSvcHandler → add_service(max_attr_record 算对) → add_char(属性组合与权限/GATT_NOTIFY 配对)
6. UUID 倒序：COPY_UUID_128 参数顺序与字节序
7. 扩展 ATT 前置：MTU 交换先于 EXT 调用；分段 byte_count 与协商 MTU 联动；接收方重组处理 continuation 标志
8. 广播管理：FAST/LP 两档+超时降档+断连重启，不进不可发现死态
9. BD 地址来源声明（UDN/OTP/静态三级）
10. 低功耗门控：初始化期间 OffMode DISABLE、栈就绪后 ENABLE；HAL_Delay 已被 WFI 版接管（不要 osDelay 混用）

## 附：与既有文档的关系

- `freertos-hal-integration.md`：RTOS 通则；本文是 WB 双核特化（三泵/TL/信号量）
- `easyesp`（另一技能）：ESP32 无线全家桶；STM32 侧无对应——本文补 STM32 BLE 空位
- 坑 105（空调试宏参数洗白）、坑 106（能力协商前置）在 known-pitfalls.md
