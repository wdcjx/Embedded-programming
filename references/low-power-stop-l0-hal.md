# 低功耗 STOP 电池节点范式（L0 家族，读码样本）

> 来源：blues/note-stm32l0（STM32L053R8，HAL，Nucleo-L053R8，GNU/CubeIDE，ST 官方 SDK 原生示例）+ wklenk/grasshopper-ttn-ultrasonic-sensor（STM32L082，Arduino 框架，LoRaWAN 电池节点）。**均为读码样本，非本机上板**；µA 数为原作者声称值（来源标注），非实测。本篇与 [smartwatch-lvgl-lp-hal.md](smartwatch-lvgl-lp-hal.md)（F411 手表 STOP+FreeRTOS）互补：那一篇讲「RTOS 里怎么睡」，这一篇讲「裸机事件驱动怎么睡」+「怎么测」。

## 节速查

| 节 | 何时读 |
|---|---|
| 1 两工程总览 | 选型参考 |
| 2 L0 低功耗模式选型 | 决定睡多深 |
| 3 事件驱动框架 | 裸机等事件+超时 |
| 4 STOP 进出序列 | 写睡眠代码前必读 |
| 5 LPTIM 睡眠定时器 | 超时与唤醒节拍 |
| 6 外设睡眠管理 | 睡前 DeInit 醒后重建 |
| 7 负载电源门控 | 传感器断电 |
| 8 测量与调试 | 测功耗前必读 |
| 9 bug 清单与诚实声明 | 交付引用 |
| 10 validator 与生成检查单 | 生成低功耗代码前 |

## 1. 两工程总览

| | blues/note-stm32l0 | wklenk/grasshopper |
|---|---|---|
| 芯片 | STM32L053R8（192K Flash/20K RAM） | STM32L082（Grasshopper LoRaWAN 板） |
| 框架 | ST 原生 HAL（CubeIDE/GCC） | Arduino（STM32L0 核心库） |
| 框架级功能 | Notecard（蜂窝 IoT 模组）JSON 上行 | LoRaWAN 入网+超声波测距 |
| 睡眠方式 | 事件位图驱动 STOP（eventWait） | `STM32L0.stop(30min)` 库级 RTC 唤醒 |
| 时钟 | MSI 2.097MHz（RANGE_5，无 PLL）+LSI 37k | 库默认 |
| 电流 | README 声称「draws so little power…highly applicable for battery」（无数值） | **2.1µA STOP（板级，作者声称）** |
| 独有价值 | 事件驱动框架全链+LPTIM 双时钟 | 电源门控+板级改造三招+真实电池部署 |

两个工程合起来覆盖电池节点软件栈四件事：**事件驱动睡眠框架**（lp1）、**睡眠定时器**（lp1 LPTIM）、**外设管理**（lp1 DeInit + lp2 断电）、**测量方法**（lp2 部署经验）。

## 2. L0 低功耗模式选型

L0 家族（L05x/L07x/L08x）四档：

| 模式 | 进入口 | RAM/寄存器 | 典型电流（数据手册级） | 唤醒源 |
|---|---|---|---|---|
| Sleep（浅睡） | `__WFI()`，SLEEPDEEP=0 | 全保持 | 数百 µA | 任意中断 |
| **STOP（LP 稳压器）** | `HAL_PWR_EnterSTOPMode(PWR_LOWPOWERREGULATOR_ON, WFI)` | 全保持 | ~1µA 级 | EXTI/RTC/LPTIM/I2C/USART（LPUART） |
| STOP（主稳压器） | 同上 MAINREGULATOR | 全保持 | ~数 µA | 同上（唤醒更快） |
| Standby | `HAL_PWR_EnterSTANDBYMode()` | **丢失**（只留备份域） | ~300nA | WKUP 引脚/RTC 闹钟/IWDG 复位 |

- 工程取 STOP+低功耗稳压器：RAM 保持=醒来直接续跑（Standby 要走复位流程重建，裸机事件循环代价大）。
- **STOP 中仍在跑的东西**：LPTIM（LSI/LSE 时钟源）、RTC、EXTI、PWR。SysTick **停**（坑 108 的根源）。
- L0 没有 L4 的 STOP0/1/2 细分，也没有 Shutdown 模式——对照 F4（坑 65）与 L4 文档时注意家族措辞差异。

## 3. 事件驱动框架（eventWait，可直接移植的裸机范式）

lp1 的 event.c 把「等待若干事件或超时」抽象成位图事件系统，32 位=最多 31 个事件+1 个 TIMER 位：

```c
// 事件位（event.h）
#define EVENT_TIMER   0x00000001   // LPTIM 粗节拍到期
#define EVENT_BUTTON  0x00000002   // 按钮唤醒

// ISR 里只置位（中断安全：|= 单访问）
void event(uint32_t event) { eventsThatHappened |= event; }

// 主循环等待：返回 true=事件先到，false=超时先到
bool eventWait(uint32_t events, uint32_t timeoutMs) {
    eventClear(EVENT_TIMER);
    events |= EVENT_TIMER;
    eventTimerExpiresMs = MY_TimerMs() + timeoutMs;   // 注意：粗粒度时钟
    eventSleep(events);                                // 没到就进 STOP
    events &= eventOccurred() & ~EVENT_TIMER;
    return (events != 0);
}
```

设计要点：
- **ISR 只置位**，处理全在主循环——与坑 68/71 家族同一条铁律，这里用位图实现到极致。
- 超时粒度=LPTIM 周期（本例 2s）——事件唤醒是即时的，**超时只是兜底**，精度按 2s 量化。15s 周期的传感器采样用 eventWait(事件, 15000)，事件（按钮）随时插队提前返回。
- `MY_TimerMs()` 在 EVENT_TIMER 版里返回 `totalTimerMs`（LPTIM 累计），**不是** HAL_GetTick（SysTick 在 STOP 里死了）——见坑 108。

## 4. STOP 进出序列（eventSleep 逐行）

睡前（顺序不能乱）：

```c
MY_Sleep_DeInit();                                   // ① 外设全部 DeInit（见 §6）
LL_RCC_SetClkAfterWakeFromStop(LL_RCC_STOP_WAKEUPCLOCK_HSI);  // ② 声明醒来时钟（L0 特有，见下）
LL_PWR_SetPowerMode(LL_PWR_MODE_STOP);               // ③ 电源模式
LL_LPM_EnableEventOnPend();                          // ④ 挂起中断（含被禁用的）也能唤醒
LL_LPM_DisableSleepOnExit();                         // ⑤ 退出 ISR 别自动再睡
LL_LPM_EnableDeepSleep();                            // ⑥ SLEEPDEEP=1
HAL_PWR_EnterSTOPMode(PWR_LOWPOWERREGULATOR_ON, PWR_STOPENTRY_WFI);  // ⑦ 睡
```

醒后：

```c
LL_LPM_EnableSleep();          // SLEEPDEEP 清回 0（防止下一个 WFI 变深睡）
SystemCoreClockUpdate();       // 醒在 HSI 上，重算 SystemCoreClock（注释原文：BEFORE GetHCLKFreq）
// 循环回 eventSleep 顶部：事件没到继续睡（醒-查-再睡，与 OV-Watch 同款模式）
```

**②是 L0/L4/L5/G0/WB 家族独有的「唤醒时钟预声明」**：睡前把醒来要用 SYSCLK 写进 STOP 唤醒时钟选择，醒来硬件自动切，软件零成本。对照 F1/F4（OV-Watch 坑 65）：醒来强制落 HSI，必须整个重跑 `SystemClock_Config()`（PLL/HSE 重新锁）。**同一份睡眠代码跨家族移植时醒后时钟恢复不可照抄**——见坑 107。

## 5. LPTIM 睡眠定时器（双时钟方案）

```c
// 时钟树：LSI 37k → LPTIM1（PeriphClkInit RCC_LPTIM1CLKSOURCE_LSI）
// TimeOut 模式：Period=65535 / Timeout=32767 → 2s 一次 CompareMatch 中断
HAL_LPTIM_TimeOut_Start_IT(&hlptim1, 65535, 32767);

void HAL_LPTIM_CompareMatchCallback(LPTIM_HandleTypeDef *hlptim) {
    totalTimerMs += 2000;      // 睡眠中的时间账本
    eventPollTimer();          // 软件超时到期 → event(EVENT_TIMER)
}
```

- 注释原文（值得抄进任何低功耗代码评审）："**We want this timer to tick at the slowest possible rate, because any overhead spent in this ISR is simply energy that is burned**"——唤醒越少越省电，节拍选最粗可接受的。
- **双时钟账本**：运行态 SysTick 1ms（HAL_Delay/HAL_GetTick）；睡眠态 LPTIM 2s（totalTimerMs）。eventWait 的超时判断**只认 totalTimerMs**——醒着时也是 2s 粒度，代价换取的是账本在睡眠中不中断。
- LPTIM 换 LSE 32.768k 晶振可获得准秒级（本工程用 LSI 省一个晶振，精度换 BOM）。
- 唤醒源全家（L0 STOP 可用）：EXTI（任何 GPIO）、RTC 闹钟/唤醒定时器、LPTIM、I2C 地址匹配、USART 起始位（配 HSI16 唤醒时钟）。本例用 EXTI 按钮+LPTIM。

## 6. 外设睡眠管理（睡前 DeInit，醒后按需重建）

lp1 的幂等守卫模式：

```c
void MX_USART1_UART_DeInit(void) {
    if (!uart1Initialized) return;      // 幂等守卫
    uart1Initialized = false;
    HAL_UART_DeInit(&huart1);           // MspDeInit：关时钟+引脚复位+关中断
}
void noteSerialReset() {                // note-c 库的 I/O 前钩子
    MX_USART1_UART_DeInit();
    MX_USART1_UART_Init();              // 醒来第一次 I/O 前整体重建
}
```

- `MY_Sleep_DeInit()` 把 I2C/UART 全 DeInit 并 `NoteResetRequired()` 通知库层「下次 I/O 先走 Reset 重建」——**外设状态机与库状态机联动**，避免「睡了但库以为外设还活着」。
- MspDeInit 全套要点：外设时钟关+`HAL_GPIO_DeInit`（引脚回模拟输入态=漏电最小）+NVIC 关。
- 对照 OV-Watch 的做法（MspInit/DeInit 手写在业务层）——CubeMX 自动生成 MspInit，**MspDeInit 要自己补**，这是「DeInit 是一等公民」的工程证据。
- 醒后不主动重建：**按需**（第一次用到才 Init）——空闲睡眠窗口内外设零通电。

## 7. 负载电源门控（grasshopper 板级三招）

lp2 的电池节点实战（µA 声称值来自原 README）：

1. **传感器断电**：MB1242 超声波空闲 mA 级耗电 → LM3671 buck 的 EN 脚接 GPIO，读数时拉高、发完拉低。作者原话承认"cutting off the power supply is **not sufficient**…but in my case this trick was very effective"（断电≠零漏电，反偏漏电仍存在，但数量级已够用）。
2. **切电源 LED 走线**（板背焊盘间割线）——静态电流里 LED 常亮是最大头。
3. **STOP 睡 30 分钟**：`STM32L0.stop(30*60*1000)`（Arduino 核心库封装的 RTC 定时 STOP，醒来续跑 loop）。

读数时序也有讲究：上电→**delay(200) 等启动**→I2C 发命令→**delay(200) 等测距**→读 2 字节→发送→断电。电源门控的外设要有**上电稳定时间**，不能上电立即访问。

板级静态电流预算（作者声称：板 STOP 2.1µA）——测出来之前任何预算都只是预算；见 §8。

## 8. 测量与调试（µA 电流表，没有就是没有）

**测量工具选型**（综合 zhuguang-ZFG/STM32 低功耗文档方法论 + lp2 部署经验）：

| 方法 | 适用 | 陷阱 |
|---|---|---|
| 万用表 µA 档串入 | 静态/平均电流 | **µA 档内阻大（负担电压）**：动态电流一冲电压就被拉垮，读数偏低甚至欠压复位——只适合稳态 |
| PPK2/Joulescope 专用功耗仪 | 动态波形+平均一步到位 | 设备门槛 |
| 0.1Ω 采样电阻+差分探头示波器 | 唤醒瞬间尖峰 | 需要仪器 |
| 分段拔插法 | 定位「谁在漏电」 | 一个个外设断开对比 |

**调试器三律**（lp1 教科书注释）：
1. **调试器连着永远不会进 STOP**（SWD 时钟会被深睡挂住）——README 原话："it will never enter STOP mode while you are in the debugger, else the debugger would halt"。
2. M0 **无法运行时检测调试器**（CoreDebug->DHCSR 是 M3/M4 才有的）——只能编译期宏（`#define DEBUGGING false`）或 LED 指示。
3. **用 LED 看 STOP，别用断点看**：`EVENT_SLEEP_LED`——LED 灭=在 STOP，亮=在跑。低功耗调试的「可视化优先于断点」原则。

## 9. bug 清单与诚实声明

lp1（HAL 工程质量高，问题集中在共享变量纪律）：
1. `serialBuffer`/`serialInterruptBuffer`/`totalTimerMs` 非 volatile 但 ISR 写/主循环读（`serialFillIndex/DrainIndex` 倒是 volatile 了——同文件双标准）。M0 无缓存+单访问原子所以能跑；多字节结构/复合判断时是雷。
2. `MY_UART_IRQHandler` 以 `if (huart->RxXferCount == 0)` 判收完——依赖 HAL_UART_IRQHandler 内部「先置计数再调回调」的实现顺序，非契约行为。
3. `Error_Handler()`/`assert_failed()` 空函数（生产应留最低限度的痕迹，见 hardfault-forensics.md）。
4. （设计取舍非 bug）超时 2s 粒度+LSI 时钟（±% 数量级漂移）——15s 周期采样实际 15~17s 波动，电池节点通常可接受，通信类超时会误判。

lp2（Arduino 声明）：代码是 Arduino 语义（`STM32L0.stop`/`delay`），不能直接当 HAL 参考抄；**2.1µA 是作者板级声称值**，复刻前必须自己上 µA 表。

## 10. validator 与生成检查单

validator：lp1 五文件重跑 `--density l0`（v0.13.8 起 L0 密度表已建：EXTI 分组向量/I2C 单向量/LPTIM1/TIM21/TIM22/DMA 分组名等 L0 全系并集）——event/example/msp PASS；main.c R3 五条（serialBuffer/totalTimerMs 等非 volatile，**真实**，见 §9-1）；it.c 上一版在 --density md 下的 R1 误报（EXTI0_1/EXTI2_3/EXTI4_15 分组与 I2C1/LPTIM1 被 F1 表判未知向量）全部消除，回归样本 tests/l0_it_sample.c 钉入 CI 基线（l0 密度 PASS 0V0W；同一文件在 md 密度 FAIL 6V=反用例）。

**生成检查单（低功耗代码交付前）**：
1. 睡前序列 §4 七步齐：DeInit→唤醒时钟预声明（L0/L4 系）→电源模式→EventOnPend→DisableSleepOnExit→SLEEPDEEP→WFI。
2. 醒后：SLEEPDEEP 复位+SystemCoreClockUpdate（L0）或 SystemClock_Config 整跑（F1/F4）——**按家族选**，引用坑 107。
3. 超时账本换轨：睡眠态时钟（LPTIM/RTC）独立累计，eventWait/轮询只认它——引用坑 108。
4. 外设睡前 DeInit 齐全（含 MspDeInit+引脚 DeInit+NVIC），醒后按需 Init+幂等守卫。
5. 负载门控的外设带上电稳定延时。
6. 调试适配：编译期 DEBUG 宏（M0）或 DHCSR 动态检测（M3+）；STOP 状态 LED 可视化。
7. 电流预算表交付：分「数据手册值/作者声称值/本机实测值」三列，没有实测就写没有——µA 电流表，没有就是没有。
