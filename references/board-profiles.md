# 板级档案（常见 STM32 板卡 pinout / 时钟 / 灯键 / 样本工程速查）

> 何时读：用户只说「用我的板子」「F103C8 那款板」没给原理图，或改既有工程前要确认晶振/灯键/串口/下载口时。
> **使用前提**：引脚与晶振以**你手上的原理图和实测工程配置为准**；本档案是从库内实测工程汇总的
> 「常见值 + 已知差异」，不是对所有克隆板的质量保证。改板子/换批次前请核对三项：晶振频率、
> 板载 LED 极性、USB 上拉电阻。
> 配合 `scripts/detect_mcu_project.py` 使用：它从 `.ioc`/uvprojx 读出芯片、HSE、链接区与密度宏；
> 本表补「芯片之外」的板级事实（灯、键、串口、下载口、样本文档）。

## 1. 板卡总览

| 板卡（常见叫法） | 芯片 | Flash/RAM | 时钟源与主频（库内样本） | 库内样本文档 |
|---|---|---|---|---|
| F103C8T6 最小系统板（BluePill 类） | STM32F103C8T6，M3，LQFP48，中密度 MD | 64K / 20K | HSE 8MHz×9=72MHz（SPL 与 HAL 均实测） | quad-drone-spl、balance-car-spl、desktop-pet-spl、queue-gate-rtos-hal、bms-bq769x0-hal、hub75d-wifi-clock-hal、gsm-at-sms、smart-agri-aliyun-mqtt-hal、freertos-spl-integration、freertos-hal-integration、hal-basics |
| F103C6T6 最小系统板 / 专用板 | STM32F103C6T6，小容量 LD | 32K / 10K | 加热台板：HSI 64MHz 无晶振（IAR SPL）；门禁板：HSE 8M→72MHz（HAL） | heater-temp-control-spl、gate-access-mlx90614-hal |
| F103RCT6 开发板 | STM32F103RCT6，大容量 HD | 256K / 48K | HSE 8M→72MHz（HAL） | industrial-comms-modbus-can-hal（arm32_open 合集：FreeModbus/CAN/RS485/RC522/WS2812B） |
| F103VCT6 开发板 | STM32F103VCT6，LQFP100 | 256K / 48K | HSE 8M→72MHz | audio-dds-fft-hal、ws2812-weather-clock-spl |
| F103ZET6 开发板 | STM32F103ZET6，LQFP144 | 512K / 64K | HSE 8M→72MHz | 嵌入式实验九2（Keil 工程，启动文件 startup_stm32f10x_hd.s） |
| F407VET6 核心板 / 开发板 | STM32F407VET6，M4F，LQFP100 | 512K / 128K+64K CCM | HSE 8MHz：PLLM=8→N=336→P=2=168MHz；**个别板 HSE 12MHz**（Linno）→ PLLM=6/N=168/P=2 | f4-family-notes（text3）、grbl-port-f407（HSE 8M）、bus-analyzer-lvgl-hal（Linno，HSE 12M） |
| F407ZET6 开发板 | STM32F407ZET6，LQFP144 | 512K / 192K | HSE 8M→168MHz | damiao-motor-can-f4-spl、multi-node-robot-rtos-hal（底盘/云台主控）、industrial-comms-modbus-can-hal（CoreMark 子工程） |
| F407ZGT6 开发板 | STM32F407ZGT6，LQFP144 | 1024K / 192K | HSE 8M→168MHz（SPL 工程 Define HSE_VALUE=8000000） | yuyu-library-f4-spl-rtos（唯一零 VIOLATION 正面教材）、stm32-opensource-library-STM32F407ZGT6 |
| F411CEU6 核心板（WeAct 等）/ 手表板 | STM32F411CEU6，M4F，UFQFPN48 | 512K / 128K | **HSI 100MHz 无 HSE**（HSI/8×100/2），LSE 32.768K 给 RTC | smartwatch-lvgl-lp-hal（OV-Watch） |
| Nucleo-F401RE / RocketPi 教学板 | STM32F401RE，LQFP64 | 512K / 96K | HSE 8MHz（STLink MCO 供源）×84/2 = 84MHz | rocketpi-rtos-ports（四 RTOS 同板对比） |
| Nucleo-L053R8 | STM32L053R8，M0+ | 192K / 20K | HSI（ST 示例默认）；LSE 可带 RTC | low-power-stop-l0-hal |
| Grasshopper L082 LoRaWAN 板 | STM32L082 | 192K / 20K | 低功耗 STOP 样本（Arduino 核心库） | low-power-stop-l0-hal |
| STM32WB55 / WB15 无线板 | STM32WB55RG / WB15CC | WB55：1M/256K；WB15：512K/96K | WB15：HSE 32MHz 直做 SYSCLK（无 PLL）；WB55 样本走 HSE/PLL | ble-wb55-gatt-hal（读码样本，见 §6） |

> 说明：表中 Flash/RAM 为 ST 标准型号规格，时钟与样本列来自库内实测工程文档；未在库内出现的值已注明「以原理图为准」。

## 2. F1 三兄弟（F103C8 / F103C6 / F103RC）

### 2.1 F103C8T6 最小系统板（库内最常见）

| 项目 | 常见配置 | 核对来源 |
|---|---|---|
| 晶振 | HSE 8MHz（X1/X2 脚接 8M 晶振）+ LSE 32.768kHz（PC14/PC15，用 RTC 时） | 库内样本一律 HSE_VALUE=8000000；hub75d/quad-drone 用 LSE RTC |
| 主频 | HSE 8M×9=72MHz（SPL: system_stm32f10x SYSCLK_FREQ_72MHz；HAL: PLLMUL_9） | hal-basics.md、peripheral-recipes.md |
| 板载 LED | **PC13，低电平点亮**（复位后先置高灭灯） | peripheral-recipes.md L29、audio-dds-fft-hal、gate-access |
| 板载按键 | 常见接在 PA0 或 PB（视板子）；`key.c` 类工程按原理图 | 以你板子原理图为准 |
| 下载/调试 | SWD：PA13=SWDIO、PA14=SWCLK；ST-Link/CubeProgrammer/Keil | peripheral-recipes.md L261 |
| 串口 ISP | BOOT0=1 后复位，PA9/PA10 USART1 用 FlyMcu/STM32CubeProgrammer 烧 | peripheral-recipes.md L262、hardware-safety.md |
| 常用外设引脚 | USART1 PA9/PA10；USART2 PA2/PA3；USART3 PB10/PB11；SPI1 PA5/PA6/PA7；SPI2 PB13/PB14/PB15；I2C1 PB6/PB7（可重映射 PB8/PB9）；USB PA11/PA12；TIM3 四通道 PA6/PA7/PB0/PB1 | peripheral-recipes.md、quad-drone-spl、desktop-pet-spl |
| 要留意的坑 | JTAG 释放 PA15/PB3/PB4（坑 3）；F103C8 大数组/大栈（坑 11）；Keil printf 卡死（坑 12）；C8 只有 20K RAM，堆+栈紧张（freertos 文档 §8） | known-pitfalls.md |
| 库内样板 | quad-drone-spl（遥控/飞控 SPL）、balance-car-spl、desktop-pet-spl、queue-gate-rtos-hal（FreeRTOS 原语全家桶）、bms-bq769x0-hal（HAL）、smart-agri-aliyun-mqtt-hal（HAL+MQTT） | 见 index.md |

### 2.2 F103C6T6（32K Flash / 10K RAM，小容量 LD）

| 项目 | 常见配置 |
|---|---|
| 芯片 | F103C6T6，LD，启动文件 startup_stm32f10x_ld.s（**F1 LD 无独立向量表差异，validator 可用 `--density md` 近似**） |
| 加热台专用板（heater-temp-control-spl） | HSI 64MHz 无外部晶振（IAR）；ST7735S 160×80 屏（SPI1 PA5=SCK/PA7=MOSI）；MAX6675 位拆 PA8/PA9/PA10；四键 EXTI PB12~15；SPI 32MHz |
| 门禁板（gate-access-mlx90614-hal） | F103C6Tx + CubeMX HAL + Keil；LED PC13；MLX90614 SMBus |
| 要留意的坑 | 32K 下 HAL 是下界（ll-driver-decision.md）；HSI 跑 64M 时基连锁失准（坑 55）；Flash 参数页掉电窗口（坑 57） |

### 2.3 F103RCT6 / F103VCT6 / F103ZET6（大容量 HD/XL）

| 项目 | 说明 |
|---|---|
| F103RCT6（256K/48K） | arm32_open 合集：FreeModbus RTU 从机（USART3+TIM4 的 port 层）、CAN（PA11/PA12 上拉，PSC=4/BS1=9/BS2=8→500kbps，过滤器全通）、RS485、RC522（SPI）、WS2812B（TIM1 PSC=0 ARR=105→679kHz，DMA 双缓冲）。详见 industrial-comms-modbus-can-hal.md |
| F103VCT6（256K/48K） | audio-dds-fft-hal：DAC 波表 DMA + CFFT 频谱 + AD8402；ws2812-weather-clock-spl：双芯片 ASCII 协议 |
| F103ZET6（512K/64K） | 嵌入式实验九2：Keil 工程、`STM32F10X_HD` 宏 + `startup_stm32f10x_hd.s`；大容量时确认密度宏（XL 时用 `STM32F10X_XL` 与 `startup_stm32f10x_hd.s` 之外的启动文件） |
| 密度宏提醒 | 密度宏决定启动文件与中断向量：MD=startup_stm32f10x_md.s，HD=startup_stm32f10x_hd.s，XL=startup_stm32f10x_xl.s（坑 1/12 家族）；不确定时先跑 `references/stm32-stdperiph-api.md` 密度表 |

## 3. F4 板卡（F407VET6 / F407ZET6 / F407ZGT6 / F411CEU6 / F401RE）

### 3.1 F407VET6（库内三样本，注意 HSE 频率有两派）

| 样本 | HSE | PLL 配置 | 主频 | 备注 |
|---|---|---|---|---|
| f4-family-notes（text3） | 8MHz | PLLM=8→1MHz；PLLN=336→336MHz；PLLP=2 | 168MHz | FLASH_LATENCY_5；APB1 42M/APB2 84M；timers×2 |
| grbl-port-f407 | 8MHz | PLLM=4→2MHz；PLLN=168；PLLP=2 | 168MHz | GRBL+FreeRTOS V10.4.3+LVGL V8.3，CubeIDE/GCC |
| bus-analyzer-lvgl-hal（Linno） | **12MHz** | PLLM=6→2MHz；PLLN=168；PLLP=2；PLLQ=7→48M USB | 168MHz | CMake/CLion；LSE 未用 |
| 通用提醒 | — | CubeMX 里 HSE 值必须改成板载晶振频率（12M 板写 8M 会 PLL 锁不上或频率错 → 坑 1/55 家族）；F407VET6 引脚：USB OTG_FS PA11/PA12；USART1 PA9/PA10；CAN1 PD0/PD1（重映射 PB8/PB9，以手册为准） | — | — |

### 3.2 F407ZET6 / F407ZGT6（144 脚，资源多）

| 项目 | 说明 |
|---|---|
| F407ZET6 | damiao-motor-can-f4-spl（SPL+FreeRTOS，达妙 MIT 协议 CAN 电机，OpenOCD 烧录）；multi-node-robot-rtos-hal（HAL+FreeRTOS 底盘/云台主控，BMI055+Mahony）；CoreMark 子工程（industrial-comms 文档） |
| F407ZGT6 | yuyu-library-f4-spl-rtos：**F4 用 SPL** 的实证（SPL 是 ST 最后一代），`USE_STDPERIPH_DRIVER,STM32F40_41xxx,HSE_VALUE=8000000`，该工程 validator 0 VIOLATION；stm32-opensource-library-STM32F407ZGT6 同族 |
| 要留意的坑 | F4 软浮点（坑 70：CMake 硬浮点未开会全软浮点）；CPACR 使能 FPU（坑 88）；F407 无 D-Cache（F7/H7 才有 Cache 一致性问题） |

### 3.3 F411CEU6（OV-Watch 手表，HSI 方案）

| 项目 | 实测配置（smartwatch-lvgl-lp-hal.md） |
|---|---|
| 时钟 | **无外部 HSE**：HSI/8（PLLM=8）×100（PLLN）/2 = 100MHz；LSE 32.768kHz 给 RTC；FLASH_LATENCY_3；APB1=HCLK/2=50MHz |
| 屏幕 | ST7789 240×280（SPI1，TX-Only 单工 50MHz，模式 3：CPOL=1/CPHA=2EDGE，PB3=SCK/PB5=MOSI，DMA2 Stream2），背光 TIM3_CH3 PB0 |
| 通信/外设 | USART1 PA9/PA10 9600（KT6328 蓝牙透传）；ADC1_IN1 PA1 电池；充电检测 PA2（EXTI 双沿）；CST816 触摸（软 I2C PB4/PB6）；MPU6050 INT PB12（EXTI15_10）；外部看狗 WDOG_EN=PB1/WDI=PB2；电源自锁 PA3；KT6328 供电 PA8 |
| 双区固件 | APP 在 0x0800C000，BootLoader 占前 48KB，VTOR=0x0000C000（坑 64） |
| 要留意的坑 | HSI 方案换时钟源/定时器时基（坑 55）；FreeRTOS 进 STOP 三件套（坑 65）；调试器连着测 STOP（坑 109）；STOP 唤醒时钟家族差（坑 107） |

### 3.4 F401RE（Nucleo / RocketPi）

- Nucleo-F401RE：板载 ST-Link（可给 HSE 8MHz 供 MCO），LED LD2=PA5（Nucleo 标准；库内 rocketpi 板 LED 是 PA1/PB10/PB14 低有效，别混）。RocketPi 板载 ST7789 240×240、W25Q64、ESP8266 座、SD 卡、I2S 功放、WS2812B、按键 PA0。样本：`rocketpi-rtos-ports.md`（四 RTOS 同板）。
- 注意：不同 Nucleo 板的 LED/按键引脚不同，按 ST 板卡用户手册（UM1724 等）核对；库内库文档未逐一记录 Nucleo 引脚。

## 4. L0 低功耗板（Nucleo-L053R8 / L082）

| 板 | 芯片 | 样本要点 |
|---|---|---|
| Nucleo-L053R8 | STM32L053R8（M0+，192K/20K） | ST 官方 SDK 原生示例（HAL，CubeIDE/GCC）：事件位图驱动 STOP、进出七步、LPTIM 双时钟、电源门控、µA 测量（low-power-stop-l0-hal.md） |
| Grasshopper L082（LoRaWAN） | STM32L082（192K/20K） | Arduino 核心库 `STM32L0.stop(30min)` 库级 RTC 唤醒；低功耗行为对照 |

> L0 家族唤醒时钟恢复与 F1/F4 不同（PWR 预声明位，坑 107）；测功耗前先看「调试器连着测 STOP 无效」（坑 109）。

## 5. WB55 / WB15（双核 BLE）

| 项目 | 说明 |
|---|---|
| WB15 样本（裸机） | HSE 32MHz 直做 SYSCLK（无 PLL）；sequencer 单线程；SMPS 时钟=HSE、RF 唤醒=LSE；FLASH_LATENCY_1；sensor/standby 例程 |
| WB55 样本（FreeRTOS） | CMSIS_V2 + heap_4 + ARM_CM4F port；三泵（SHCI 系统事件、HCI BLE 事件、广播管理）；MB_MEM2 专段缓冲；GATT 三步范式与扩展 ATT 509B 分段 |
| 芯片规格（参考） | WB55：1MB Flash / 256KB SRAM（部分型号有 192KB SRAM2? 以数据手册为准）；WB15：512KB Flash / 96KB SRAM。无线协议栈与 CubeWB 版本须匹配（坑 106 的协商链、应用固件与 FUS 版本以官方 CubeWB 说明为准） |
| 要留意 | 库内为读码样本（非本机实测上板）；WB 向量表不在 validator 的 F1/F4/L0 表内（如实声明） |

## 6. 共性提醒（板卡无关）

1. **晶振频率决定一切**：HSE 值错 → PLL 锁不上/主频错/外设时序全错（坑 1/55）。拿到新板先确认 X1 丝印或量晶振频率，再改 `HSE_VALUE`/CubeMX .ioc。
2. **板载 LED 极性**：BluePill 类 PC13 低电平点亮；有的板是高有效——初始化后直接给一个已知状态并确认。
3. **BOOT0/BOOT1**：BOOT0=1 进串口 ISP（PA9/PA10），烧完要拨回 0；硬件看门狗/低功耗会阻止 SWD 连接，按住复位接（hardware-safety.md）。
4. **USB 引脚**：PA11=DM、PA12=DP（F1/F4 均如此，F1 需 USB 上拉/GPIO 配置，F4 OTG_FS 同脚）；克隆板 USB 1.5k 上拉电阻位置不对会导致无法枚举——这是**常见克隆板硬件问题**（未在库内实测，怀疑时换板验证）。
5. **JTAG 释放**：PA15/PB3/PB4 上电默认是 JTAG/SWD 复用，要当普通 GPIO 先 `GPIO_PinRemapConfig(GPIO_Remap_SWJ_JTAGDisable, ENABLE)` 保留 SWD（坑 3）。
6. **引脚冲突检查**：多模块拼接时用 validator 工程级一次传齐所有 .c（坑 110），并用 `detect_mcu_project.py` 核对工程文件。
7. **同名外设在不同板上的引脚可能不同**（例如 USART1 另有重映射 PB6/PB7）——生成代码前必须给出引脚分配表并核对原理图。

## 7. 新板登记模板（加板时复制填写）

| 字段 | 填法 |
|---|---|
| 板名 / 芯片 / 封装 | — |
| Flash / RAM / 密度（LD/MD/HD/XL） | — |
| HSE 晶振频率 / HSE_VALUE / 时钟树 | — |
| 主频与 APB1/APB2 | — |
| SWD / 串口 ISP | PA13/PA14；BOOT0 + PA9/PA10 |
| 灯 / 键 / 蜂鸣器 | 引脚 + 极性 |
| 已用外设引脚表 | USART/SPI/I2C/TIM/ADC/USB/看门狗 |
| 库内样板工程文档 | 链接 `references/xxx.md` |
| 已知坑 / 差异 | 坑号或现场备注 |

## 8. 检查单

- [ ] 已拿到板子型号与晶振频率（不是凭型号猜）；HSE_VALUE / PLL 输入与之一致。
- [ ] 密度宏与启动文件匹配（F1：MD/HD/XL；F4：f4 向量表）。
- [ ] 灯/键/串口/下载口引脚在分配表中列出，并标出占用的复用脚（SWD、JTAG、USB）。
- [ ] 板载 LED 极性确认（低有效/高有效），初值设为灭。
- [ ] 板上有无外部看门狗/低功耗芯片（如 OV-Watch 的 WDOG/KT6328）——有则初始化时显式使能/关闭。
- [ ] 没有把「库内常见值」当作该板实测值：文档里没核对过的写「以原理图为准」。
- [ ] 新板事实已按 §7 模板登记，并链接到对应样本工程文档。

## 9. 来源与边界

- 库内样本列：`references/index.md` 对应文档（每个样本都是实测/读码沉淀，文档开头有来源路径与实测状态）。
- 公共型号规格（Flash/RAM/引脚复用）如需逐条核实，请查对应芯片数据手册（DS）/参考手册（RM）；本档案不替代手册。
- 本地未在库内出现的新板：先跑 `scripts/detect_mcu_project.py`，再按 §7 填表（不要凭空编造引脚）。
