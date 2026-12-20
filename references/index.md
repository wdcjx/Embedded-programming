# embed 资源全量索引

> 由 SKILL.md 资源表迁出（v0.15.0 渐进披露，与 easyesp 同构）：SKILL.md 做粗路由，本表做细索引。
> 行内仍是「何时读」信号；细节在各文档内，按需打开。

先按任务挑行，再打开对应文档；不确定领域时先读 `symptom-quickref.md` / `known-pitfalls.md` 域速查。

| 文件 | 何时读 |
|---|---|
| `references/stm32-stdperiph-api.md` | 查 SPL API 签名/密度宏/启动文件/FLASH 读写与 UID（§13）；文档头部有节速查表 |
| `references/peripheral-recipes.md` | 典型外设配方（点灯/串口/PWM/ADC/I2C/SPI/看门狗）+传感器小抄+参数掉电保存（§15）+测量标定与自动量程（§16）；头部节速查 |
| `references/freertos-spl-integration.md` | SPL+FreeRTOS 集成（文件清单/向量接管/FromISR/Keil SOP） |
| `references/oled-ssd1306.md` | 驱动 SSD1306 0.96" OLED（I2C/SPI 双版） |
| `references/fsmc-lcd-ili9341.md` | FSMC 并口 TFT-LCD（ILI9341/9328） |
| `references/f4-family-notes.md` | **生成 F4 先读**：时钟树模板/F1→F4 差异/换轨清单 |
| `references/board-profiles.md` | **生成新板 / 换板 / 登记新板时读**：F1/F4/L0/WB 板级档案表（引脚·时钟·样本）+ 新板登记模板 |
| `references/gsm-at-sms.md` | GSM AT 短信报警（注网/CMGS/超时范式/节流） |
| `references/hal-basics.md` | HAL 轨入门：CubeMX 工作流/句柄/回调=F1 坑/RTOS 铁律；头部节速查 |
| `references/hal-driver-patterns.md` | HAL 第三方驱动范式（I2C/SPI 时序/DWT 延时/传感器/通信移植层） |
| `references/display-storage-hal.md` | LCD 四总线（SPI/FSMC/FMC/LTDC+DMA2D）+SDRAM+QSPI 器件级 |
| `references/freertos-hal-integration.md` | HAL+FreeRTOS 集成（时基 TIM/三宏联动/双堆模型） |
| `references/rtos-selection.md` | **选 RTOS / 换 RTOS 时读**：五内核对照（FreeRTOS/RTX5/Zephyr/RT-Thread/ThreadX）/API 对照/迁移速查/预算（诚实声明） |
| `references/grbl-port-f407.md` | 移植裸机强实时库（GRBL 等）：职责表/让步点/ISR 安全化 |
| `references/quad-drone-spl.md` | 四轴遥控/飞控：串级 PID/时间片调度/NRF 链路/X 混控/安全链 |
| `references/balance-car-spl.md` | 平衡车三环：事件驱动节拍/并联合成/实测参数 |
| `references/desktop-pet-spl.md` | 四足舵机机器人：对角步态/可打断动作/ISR 瘦身整改对照 |
| `references/audio-dds-fft-hal.md` | DDS 波形+FFT 频谱（DAC/ADC DMA/CMSIS-DSP/AD8402） |
| `references/hal-freertos-field-guide.md` | RTOS 现场可靠性（锁/优先级反转/栈堆精算/Cache+DMA） |
| `references/heater-temp-control-spl.md` | 温控器：HSI 无晶振/PID/Flash 磨损均衡/WFI/首个 IAR |
| `references/multi-node-robot-rtos-hal.md` | 多节点机器人：NRF 拓扑/全系统帧协议/全向轮运动学 |
| `references/foc-motor-hal.md` | FOC 无刷直驱（SVPWM/上电校零/三环/死区警示） |
| `references/smartwatch-lvgl-lp-hal.md` | 低功耗可穿戴：STOP 三件套/IAP 双固件/LVGL/电池曲线 |
| `references/bus-analyzer-lvgl-hal.md` | **首个 CMake 样本**：总线工具/回调数据流/双时基/FPU 必查 |
| `references/gate-access-mlx90614-hal.md` | MLX90614 测温 SMBus/门禁判定链（**最小芯片 F103C6**） |
| `references/rocketpi-rtos-ports.md` | 同板四 RTOS 移植（**ThreadX/Zephyr 首见**） |
| `references/industrial-comms-modbus-can-hal.md` | FreeModbus RTU/CAN/RS485/WS2812B/RC522（**Modbus+CAN 首见**） |
| `references/queue-gate-rtos-hal.md` | FreeRTOS 原语全家桶教学样本+LCD1602 首见 |
| `references/yuyu-library-f4-spl-rtos.md` | **F4+SPL 首见**+自建分层库+零 VIOLATION 正面基准 |
| `references/usv-autonomous-boat-spl.md` | **水面艇/GPS UBX/Madgwick/遥控捕获首见**：五频时间片+Eastar 链路 |
| `references/damiao-motor-can-f4-spl.md` | **达妙电机/ESP-NOW 桥/网口模块/OpenOCD 首见**：MIT 协议+CAN 诊断十连+零违规工程 |
| `references/bms-bq769x0-hal.md` | **BMS/AFE 首见**：BQ769x0 驱动+依赖注入三通道+36 用例测试+双模式入口 |
| `references/portable-lib-design.md` | **写可复用单文件库时读**：事件回调/位域压缩/锁外回调/mock 单测（MultiButton 全解） |
| `references/host-driver-testing.md` | **给自写驱动加单测时读**：合成激励+双路径互证/弱符号注入/寄存器 mock（含未实测声明） |
| `references/project-architecture.md` | **多文件工程 / 分层 / 模块化骨架时读**：五层依赖规则 + 脚手架 templates/layered/（未编译声明）+ 风格对照 |
| `references/gcc-cmake-toolchain.md` | **要 GCC/CMake 交叉编译工程时读**：toolchain.cmake/.ld 六符号/启动文件密度表/printf _write |
| `references/memory-layout-linker.md` | **做 Flash 分区/IAP 布局/参数页/磨损均衡/NoInit 时读**：四范式选型+成对数字规矩 |
| `references/ll-driver-decision.md` | **用户点名 LL 或 Flash≤16K 时读**：压力档位/混用规则/纪律迁移/validator 边界 |
| `references/hub75d-wifi-clock-hal.md` | **HUB75D 点阵/ESP8266 校时/双分区 OTA 时读**：DMA-ODR 显示/AT 表驱动/两阶段 magic/jump 八步 |
| `references/ws2812-weather-clock-spl.md` | **WS2812 灯环时钟/双芯片私有协议/Arduino ESP 侧时读**：nop 位拆驱动/HSV 显示/协议表教训 |
| `references/smart-agri-aliyun-mqtt-hal.md` | **阿里云 IoT/ESP-AT MQTT/coreJSON/继电器执行器时读**：MQTTPUB 转义/零拷贝解析/时间片 |
| `references/usb-msc-shell-hal.md` | **USB CDC/MSC U 盘/HID/FatFS/LetterShell 时读**：三类共存/双 LUN/W25 磁盘层/环形缓冲红线 |
| `references/hardfault-forensics.md` | **崩溃/死机/HardFault 时读**：CFSR 速查表/栈帧解读/取证模板接入/复位带证据 |
| `references/ota-secure-patch-boot.md` | **OTA/差分升级/固件签名/防回滚时读**：双 slot 布局/.sfb 字节级格式/ECDSA+AES-CBC/密钥转 opcode/IV 纪律（设计参考） |
| `references/canopen-node-porting.md` | **CANopen 从机/协议栈移植时读**：v4 线程契约/通信复位环/帧 ID 表/空锁宏与 ISR 忙等两坑（读码样本） |
| `references/can-fdcan-uds-quickref.md` | **写/改 CAN、CAN-FD、UDS 诊断、J1939 时读**：位时序公式/FDCAN 要点/ISO-TP 与 UDS 服务表/J1939 PGN（FD/UDS/J1939 未实测声明） |
| `references/lwip-ethernet-hal.md` | **以太网/LwIP/TCP/UDP/MQTT 联网时读**：三代移植形态（RTOS 零拷贝/旧式复制/裸机）/lwipopts 起步值/新旧 HAL API 世代差（读码样本） |
| `references/rtt-logger-porting.md` | **RTT/J-Link 实时日志/printf 重定向/J-Scope 时读**：无锁环形缓冲与 DMB/LOCK 四档/三 MODE/Syscalls 四工具链钩子（读码样本） |
| `references/shell-cli-design.md` | **加串口命令调试入口时读**：零依赖最小 shell/ISR 只搬字节/行编辑边界 |
| `references/attitude-estimation-whitebox.md` | **IMU 姿态角/四元数/欧拉角/DMP/Madgwick/Mahony 时读**：传感器模型/约定陷阱/合成激励单测 |
| `references/ble-wb55-gatt-hal.md` | **生成 STM32WB 双核 BLE 时读**：TL 三泵/IPCC/MB_MEM 专段/GATT 三步范式/扩展 ATT 分段 |
| `references/low-power-stop-l0-hal.md` | 生成电池节点/STOP 睡眠代码时读：事件位图/进出七步/LPTIM 双时钟/门控/测功耗 |
| `references/hardware-safety.md` | **首次上电 / 烧录·擦除·选项字节（RDP）/ 使能电机·加热前读**：上电检查表、执行器安全门、不可逆动作授权、砖机恢复、交付安全声明 |
| `references/debug-playbook.md` | **排错流程与专项时读**：七步状态机/证据采集表/分层定位/FreeRTOS 取证 API/DMA·内存损坏·总线速查/观测通道（方法参考已标注） |
| `references/toolchain-verify.md` | **编译/烧录/调试/寄存器核对时读**：六层验证金字塔/Keil·GCC·IAR·CubeProgrammer·OpenOCD·pyOCD·probe-rs·J-Link 命令+失败速查（本机未实测声明） |
| `references/review-checklist.md` | **交付前自审/审查 diff 时读**：P0–P3 六维清单+validator 规则对照+报告模板+MISRA-C 速查（规范参考） |
| `references/misra-c-quickref.md` | **审查代码 / 合规口径（MISRA-C/CERT-C）时读**：高频规则表/坑号对照/工具命令/偏差模板 |
| `references/symptom-quickref.md` | 症状速查：死机/挂死/数据乱 → 根因反查表（纪律） |
| `references/spl-peripheral-checklist.md` | 各外设初始化顺序清单（纪律） |
| `references/isr-and-concurrency-rules.md` | ISR 模板、volatile/原子性/临界区规则（纪律） |
| `references/known-pitfalls.md` | 已知坑清单（计数见文件头部，CI 断言保持同步）：先查头部「域速查」按症状定位领域再跳条目（纪律） |
