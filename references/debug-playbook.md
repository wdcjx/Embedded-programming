# 调试手册：证据优先的排错流程与专项（FreeRTOS / DMA / Cache / 总线）

> **何时读**：遇到跑飞、卡死、无输出、间歇故障、HardFault、数据乱，或「不知道从哪查」时读本文。
> 已有明确现场症状（死机 / 挂死 / 数据乱 / 偶发异常）先查 [symptom-quickref.md](symptom-quickref.md)；
> 崩溃现场（CFSR/栈帧/取证模板）看 [hardfault-forensics.md](hardfault-forensics.md)；本文给**排查流程**与**专项**。
> **来源声明**：七步状态机、证据采集表与分层定位框架借鉴社区调试技能 `notnameuse/embedded-debug-skill`（24 章方法论）并改写适配本库；
> 专项结论以本库 114 条实测坑为据（标坑号）；未在本库实测的手段统一标「方法参考」。
> **原则**：先取证再下结论、一次只改一个变量、修完用同一实验复核。

## 1. 三条铁律

1. **先取证，再假设**：没有寄存器/日志/示波器证据之前，不写「应该是……」；每提出一个假设，配一条能证伪它的检查。
2. **一次只改一个变量**：同时改两处就算好了也不知道是哪处修的，下次还会再犯。
3. **修完必须复核**：同一个复现实验重跑一遍；「看起来好了」不算验证（交付契约「跑过什么」如实填）。

## 2. 调试状态机（七步）

| 步骤 | 做什么 | 产出物 | 常见错误 |
|---|---|---|---|
| 1. INIT | 确认环境：芯片/库版本/时钟树/链接区/探针/供电/BOOT 引脚/`project.yaml` | 一行「已确认事实」清单 | 一上来就改代码；不看 `.ioc`/schematic |
| 2. REPRODUCE | 稳定复现：次数/条件/上电时长/温度/接了什么外设（去掉外设能否复现？） | 复现步骤（可交给别人照做） | 偶发故障只复现一次就当结论 |
| 3. COLLECT | 采证据：§3 的表逐项读出来，记下数值而不是印象 | 证据表（读到的寄存器值、日志、波形） | 用「打印不出来」当「没执行」；忘记打印会阻塞（坑 12/68） |
| 4. HYPOTHESIS | 列 2~3 个候选根因，按 §4 分层排序并各配一条证伪检查 | 排序后的假设列表 | 只有一个假设就动手（锚定偏差） |
| 5. LOCALIZE | 二分定位：分层（§4）→ 模块（谁调谁）→ 代码（注释半边 / 断点 / GPIO 翻转）→ 时间（哪一刻开始错） | 缩到具体文件:行/外设/时刻 | 没定位就大范围重写 |
| 6. PATCH | 最小修复；考虑同源问题（同款复制代码/其他文件有没有同样写法，坑 69/47） | 改动清单 + 理由 | 顺手重构（引入第二个变量） |
| 7. VERIFY | 同一实验复核 + 相关回归（边界/重启/断电/非法输入/看门狗） | 复核结果；必要时新增 host 单测 | 只测「正常路径」；不回归就关单 |

**降级路径**：时间紧时至少完成 3（取证）→4（假设）→6（修）→7（复核），不许跳过 3 和 7。

## 3. 证据采集表（先读这些）

读寄存器前确认外设时钟已使能（没开时钟读回 0/垃圾）；读出的值用脚本算期望值对照（自检清单：不凭心算）。

| 现场 | 读什么 | 怎么读 | 看着不对意味着 |
|---|---|---|---|
| 复位原因 | `RCC->CSR` 的 PINRST / PORRST / SFTRST / IWDGRST / WWDGRST 标志；F4 看 `RCC->CSR` 同族位 | 调试器读或启动后第一时间打印（先读再清） | 上电复位=正常；看门狗复位=跑飞/饿死；软复位=代码主动复位 |
| 时钟 | `RCC->CFGR`（PLL/分频/SW）、`RCC->CR`（HSE/HSI/PLL/PLLRDY）、`SystemCoreClock` | 调试器读 / 打印 | HSE 没起→回退 HSI 跑（时序全偏，坑 1/55）；分频与计算不符→时基全错 |
| 向量表 | `SCB->VTOR` | 读 | 与链接区起点不一致=IAP/双区固件错位（坑 64） |
| 中断 | `SCB->AIRCR` 的 PRIGROUP 位、NVIC 使能/挂起/优先级寄存器 | 调试器读 | 分组不对（坑 14/28/49）；通道使能错（坑 38） |
| 节拍 | `SysTick->CTRL/LOAD/VAL`（裸机）或 FreeRTOS tick 计数 | 读 | SysTick 没配/被 ISR 里 HAL_Delay 压住→uwTick 不涨（hal-freertos-field-guide §1） |
| HardFault | `SCB->CFSR`、`HFSR`、`BFAR`、`MMFAR` + 异常栈帧 | 按 hardfault-forensics.md 模板读 | 转 hardfault-forensics.md 逐位查 |
| 串口 | `USART->SR`（TXE/TC/RXNE/ORE/FE/NE/IDLE）、`USART->BRR` | 调试器读 | ORE=没清标志/没读 DR（坑 7）；BRR 不符=波特率/时钟（坑 1） |
| I2C | `I2C->SR1/SR2`、BUSY/ACK 失败标志 | 调试器读 | BUSY 卡死=硬件 I2C 老毛病（坑 8），考虑软件 I2C 或复位步骤 |
| SPI | `SPI->SR`（TXE/RXNE/BSY/MODF）、`CR1`（CPOL/CPHA/分频） | 读 | 模式不对→从机不响应；BSY 未等完就拉 CS |
| DMA | `DMA->ISR/IFCR`（TCIF/HTIF/TEIF）、通道/流配置 | 读 | TEIF 传输错误=地址/宽度/对齐；TCIF 没清=重复触发 |
| 看门狗 | `IWDG` 寄存器 + 喂狗路径 | 读/查代码 | 复位原因带 IWDG 标记→跑飞或主循环饿死（坑 10） |
| 低功耗 | `PWR->CSR`、唤醒标志、`RCC->CSR` | 读 | STOP 醒后时钟回 HSI 没重配（坑 65/低功耗文档） |
| 选项字节 | 读保护级别、写保护位 | 用工具读（须确认目标，hardware-safety） | 读保护导致烧录失败/调试连接失败 |

## 4. 分层定位（从下往上，哪层不成立先修哪层）

| 层 | 查什么 | 常见根因 | 延伸 |
|---|---|---|---|
| ① 供电/复位 | 电压、复位脚电平、BOOT 引脚 | 欠压、复位电容过大、BOOT 浮空 | hardware-safety.md |
| ② 时钟树 | 实际时钟源与频率（§3） | 换时钟源不改时基（坑 55）；HSE_VALUE 不符（坑 1） | f4-family-notes.md、hal-basics.md |
| ③ 启动/向量/链接 | 启动文件、VTOR、链接区、`.ioc` 与工程是否一致 | VTOR 与 IROM 不同步（坑 64）；参数页被代码覆盖（坑 67）；.ioc 漂移（坑 72） | memory-layout-linker.md |
| ④ 引脚/复用 | 引脚模式、AFIO 时钟、重映射、JTAG 占用 | PA15/PB3/PB4（坑 3）；SPI1/TIM3 冲突（坑 9）；死码抢脚（坑 76） | spl-peripheral-checklist.md |
| ⑤ 外设时钟/配置 | 时钟使能、模式/速度、初始化顺序 | 时钟未开或依赖别人开（坑 85）；初始化寄生在别的模块（坑 40）；缺复位/延时 | validate_generated.py（R10/R13） |
| ⑥ 中断/标志 | 向量名、分组、优先级、标志清除顺序 | 通道错（坑 38）；哑中断对（坑 50）；标志没清/清错顺序（坑 7/22） | isr-and-concurrency-rules.md |
| ⑦ 数据路径/DMA | 缓冲、对齐、长度、Cache | 拼接长度错（坑 96）；DMA 缓冲在栈上；Cache 一致性（F7/H7，F4 无 D-Cache） | hal-freertos-field-guide.md §10 |
| ⑧ 协议/时序 | 帧格式、时序、超时、NACK | 状态机匹配指针不清（坑 77）；传感器时序连续采样失败（坑 24）；PEC 字段不一致（坑 73） | peripheral-recipes.md |
| ⑨ 应用逻辑 | 状态机、单位、过滤、边界 | 单位混用（坑 62）；滤波除数（坑 56）；整数除法映射（坑 78）；PID 初值（坑 79） | known-pitfalls.md |

## 5. Top-10 高频根因（带坑号直查）

| 症状 | 最可能根因 | 坑号 | 细读 |
|---|---|---|---|
| 串口收几个字节就断 | 未重挂接收 / ORE 没清 / 回调里 __HAL_LOCK 重入返 BUSY | 坑 7、31、94 | hal-basics.md、hal-freertos-field-guide.md §1 |
| 中断一触发整机停住 | ISR 或回调里调用了 HAL_Delay/printf/忙等 | 坑 12、68、71 | hal-freertos-field-guide.md |
| 偶发数据错乱、不良率几个点 | 共享变量没 volatile / 读改写被撕开 / 队列跨上下文无保护 | 坑 16、20、84、91、110 | isr-and-concurrency-rules.md |
| 上电偶发 HardFault，跑起来又正常 | 初始化竞态（资源未就绪中断已开）/ 句柄在栈上 | 坑 15、92 | isr-and-concurrency-rules.md |
| 换板/换批偶发、时间不准 | 晶振/HSE_VALUE 不符、换时钟源没改时基、PLL 算错 | 坑 1、55、52 | f4-family-notes.md |
| 烧录后完全没反应 | 时钟没起、BOOT、向量表错位、没有 CPACR 使能 FPU（M4F） | 坑 64、88 | toolchain-verify.md §6 |
| 看门狗莫名复位 / 形同虚设 | 喂狗点被长任务饿死 / 初始化顺序 / 调试暂停继续计数 | 坑 10 | hardware-safety.md、toolchain-verify.md §4 |
| 传感器读数持续偏差 | 校准/滤波公式/单位/采样率注释自欺 | 坑 2、52、56、62、73 | peripheral-recipes.md |
| CAN 只发不收、邮箱锁死 | NART+无 ACK 自动重传锁死 / 位时序 / 过滤器 / 没上拉 | 坑 80、81 | industrial-comms-modbus-can-hal.md |
| 低功耗睡不着/醒后串口乱 | STOP 序列漏项 / TICKINT 没关 / 醒后时钟没重配 | 坑 65、107、109 | low-power-stop-l0-hal.md、smartwatch-lvgl-lp-hal.md |

## 6. FreeRTOS 专项

### 6.1 取证 API（先开这些配置再排查）

| 想知道的 | API / 配置 | 备注 |
|---|---|---|
| 各任务栈还剩多少 | `uxTaskGetStackHighWaterMark(handle)` | 返回值单位**字（word）不是字节**；越小越接近溢出；只在创建后调用 |
| 堆还剩多少 / 历史最低 | `xPortGetFreeHeapSize()`、`xPortGetMinimumEverFreeHeapSize()` | 需要 `configUSE_TRACE_FACILITY`/相应宏，以所用 port 版本为准 |
| 任务列表/状态 | `vTaskList()`、`eTaskGetState()`、`vTaskGetInfo()` | 前者要开 `configUSE_TRACE_FACILITY` 并给缓冲；产物是文本表 |
| CPU 占用 | `vTaskGetRunTimeStats()` | 需 `configGENERATE_RUN_TIME_STATS` + 计时器钩子 |
| 队列/信号量状态 | `uxQueueMessagesWaiting()`、`uxQueueSpacesAvailable()`、`xSemaphoreGetMutexHolder()` | 互斥量计数与持有者；信号量同 API 家族 |
| 栈溢出/堆失败钩子 | `vApplicationStackOverflowHook`、`vApplicationMallocFailedHook`、`configASSERT()` | 落地第一件事就是把它们实现出来（别留空） |
| tick 计数 | `xTaskGetTickCount()` | 卡住不动=调度器没跑或被挂起 |

### 6.2 现场故障表

| 故障 | 查点 | 对应文档/坑 |
|---|---|---|
| 高优先级任务忙等，低优先级饿死 | 高优先级任务里是否有 while 轮询/不带 vTaskDelay 的死循环（坑 43 同族）；用 `vTaskList` 看哪个任务一直在 Running | hal-freertos-field-guide.md §9 |
| 栈溢出（偶发 HardFault/变量被改） | `uxTaskGetStackHighWaterMark` 接近 0；任务函数里的大局部数组（改静态/减小）；栈单位是字；栈深度 | hal-freertos-field-guide.md §7 |
| 堆耗尽，创建任务/队列返回 NULL | 创建返回值检查没做；`xPortGetMinimumEverFreeHeapSize`；栈与 TCB 都从 heap 拿（heap_4） | hal-freertos-field-guide.md §8 |
| 偶发卡死、优先级反转 | 二值信号量当互斥量用（坑 32）→ 改互斥量 + 优先级继承；持锁期间做长事 | hal-freertos-field-guide.md §6 |
| ISR 里调用非 FromISR API / 优先级越界 | 抢占优先级数字必须 ≥ `configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY`（坑参考 freertos-spl-integration.md）；回调里只置标志 | freertos-spl-integration.md、hal-freertos-field-guide.md §9 |
| 调度器启动后卡在第一个任务 | 优先级分组/三 Handler 重复/SysTick 被屏蔽 | freertos-spl-integration.md §7 |
| 进 STOP 睡不着 / 醒后乱 | RTOS STOP 三件套（SuspendAll + 关 TICKINT + 停狗；醒来恢复 + 重配时钟，坑 65） | smartwatch-lvgl-lp-hal.md |
| 任务句柄复制、任务被自己删后还发信号 | 模板复制粘贴复用同一句柄（坑 60）、删除自身后访问资源 | known-pitfalls.md |

### 6.3 排查动作（按顺序）
1. 打开 `configCHECK_FOR_STACK_OVERFLOW`（2 档）、`configUSE_MALLOC_FAILED_HOOK`、`configASSERT()`，落实三个钩子函数并记录现场（`pxCurrentTCB` 名字/栈地址）。
2. 读 `xPortGetMinimumEverFreeHeapSize`、各任务栈高水位，列成表贴交付契约的「剩余风险」。
3. 用 `vTaskList`/`vTaskGetRunTimeStats` 看哪个任务占满 CPU。
4. 对照 §6.2 逐条排除；不要靠加 `vTaskDelay` 掩盖饿死。
5. 方法参考：调试器的 FreeRTOS 感知视图（RTOS-aware plugins）可直接列出任务/队列/栈水位——以所用工具版本为准。

## 7. 内存损坏与异常

**症状**：随机变量被改写但找不到谁写、HardFault 地址距某数组几百字节、打印字符串变乱码、任务切换后跑飞、偶尔「复位后正常」。

| 检查 | 做法 |
|---|---|
| 栈溢出 | 任务栈/主栈高水位、局部大数组（>512B 谨慎）、递归禁止（硬约束）；主栈 `Stack_Size` 在启动文件里改；可填金丝雀看被冲到哪里 |
| 数组越界 | 长度来自报文/外部输入时先校验（坑 96）；`sprintf` 用 `snprintf` 并查返回；`memcpy` 长度≤目的容量 |
| 指针 | 未初始化（堆上/栈上）、返回局部地址、DMA 缓冲放栈（函数返回后仍被 DMA 写）、释放后使用（运行期 malloc 禁止，坑 66） |
| DMA 写穿 | 长度/目的地址错误；Cache（F7/H7）未 clean/invalidate；缓冲区地址需满足对齐（hal-freertos-field-guide §10） |
| 变量相邻 | 看 map 文件里相邻符号，越界写会落到下一个全局；用未初始化变量时开高警告级别（`-Wall -Wextra`） |
| 区域守卫 | 二分：注释一半代码；给关键缓冲前后加哨兵数组并周期校验（方法参考） |
| 未对齐访问 | 结构体强转读未对齐地址（Cortex-M0/M3 部分指令不支持）；用 `memcpy` 做类型转换 |
| 看现场 | HardFault→hardfault-forensics.md；复位原因→§3；断点/数据观察点（watchpoint）找谁写 |

## 8. DMA 专项

配置核对六项（缺一个都不行）：
1. **通道/流映射**：外设与通道对应表逐型号核对（F1 与 F4 的不同）；F4 还有 Stream 选择。
2. **时钟**：DMA 控制器时钟使能（F1/F4 在 RCC_AHBPeriph_DMAx）。
3. **方向与地址**：外设→内存还是内存→外设；外设地址固定（`DMA_PFCTRL` 不加，即 PINC=0），内存地址递增；外设地址写的是**DR 寄存器地址**。
4. **数据宽度**：外设/内存宽度一致或明确转换（半字/字节）；宽度不匹配会静默错位。
5. **长度**：传输数量、循环/单次模式、传输完成后要不要重新装载。
6. **标志与中断**：TC/TE 标志清、NVIC 使能、`HAL_DMA_Start_IT` 回调里重新启动；不要等 `while(!flag)` 没超时（R7）。

| 症状 | 查点 |
|---|---|
| 数据全 0 或垃圾 | DMA 时钟/通道错、外设地址错、长度 0、缓冲未初始化 |
| 数据错位半字 | 宽度不一致、地址未对齐（DMA 要求外设/内存宽度匹配地址对齐） |
| 偶尔丢后半段 | 缓冲复用前没等传输完成；TE/TC 标志没清；中断里没重新加载 |
| 程序崩溃在 DMA 回调 | 缓冲区在栈上；回调里做了阻塞；优先级与 RTOS |
| F7/H7 数据时对时错 | D-Cache 未做 clean/invalidate（F4 无 D-Cache，不涉及） |
| 串口/DMA 只发一次 | 按长度启动的 DMA 结束后没有重挂（IT 模式要回调里再启动） |

## 9. 总线物理层速查（症状 → 查点）

| 症状 | UART | I2C | SPI | CAN |
|---|---|---|---|---|
| 完全没有波形/全 0 | TX/RX 引脚接反、没使能外设时钟、波特率寄存器没写、GPIO 模式错（AF 没配） | 没上拉（开漏必须外部上拉）、SDA/SCL 接反、线被拉死（BUSY 常亮，坑 8） | 片选没拉低/没接、SCK/ MOSI/MISO 接反、模式（CPOL/CPHA）不对、分频太高速率超限 | 终端电阻（120Ω×2）没接、CANH/CANL 接反、没开外设时钟、没上拉 PA11（F1 注释：CubeMX 配 CAN 需上拉） |
| 收到乱码 | 波特率/时钟 HSE_VALUE 不符（坑 1）；F1 时钟分频 | 地址左移（7 位地址要 <<1 传 HAL/SPL，按库而定） | 位序/模式/字长 | 位时序不对（用 CAN 分析仪/回环自测） |
| 偶尔错一字节 | 过采样/时钟偏移、干扰、长线没共地 | 时序太快、上拉太大、负载电容大 | CS 建立/保持时间不足、速度太快 | 采样点偏移、ACK 没回、仲裁丢失 |
| 通信恢复不了 | 收发端有一方在等旧状态 | 从机被挂死需要重新上电（复位序列） | 从机需要重新初始化 | 进入 bus-off 需要恢复流程；NART 自动重传锁死（坑 80） |

## 10. 观测通道选型（哪种方式看你需要什么）

| 通道 | 适用 | 成本/注意 | 实测状态 |
|---|---|---|---|
| UART + printf | 最快接上、日常调试 | 占用串口、可能阻塞（坑 12 Keil 无 MicroLIB 卡死；重定向钩子按工具链，坑 114）；ISR 里不能用 | 已实测 |
| RTT（J-Link） | 不占引脚、高速、量产可关 | ~1.5 KB RAM/通道、需 J-Link 或兼容探针、ISR 并发有写竞态（坑 113） | 见 rtt-logger-porting.md（读码样本） |
| SWO / ITM | 只需 SWO 引脚、标准调试器 | 需 SWO 引脚与调试器支持、时钟配置 | 方法参考（未实测） |
| GPIO 翻转 + 逻辑分析仪 | 测真实时序/延迟/中断响应 | 要独占一个引脚、不能看值 | 方法参考 |
| 内存日志环 | 事后取证（崩溃前） | 占用 RAM、需要断电保留/NoInit 段 | 方法参考（memory-layout-linker.md） |

## 11. 修完验证与记录

| 场景 | 怎么验 | 通过判据 |
|---|---|---|
| 原故障 | 同 §2 REPRODUCE 的步骤重跑（多次、冷启动） | 不再出现；次数/条件与原来一致 |
| 边界 | 满缓冲、0 长度、非法输入、最大/最小值 | 不崩溃，返回错误码 |
| 异常 | 断电重启、拔线、看门狗、外设未接 | 有超时/恢复路径，不挂死 |
| 回归 | 相关模块的全部 case；有 host 单测的补用例 | 全过；validator 仍 0 VIOLATION |
| 沉淀 | 新根因按 known-pitfalls 格式记条目（症状→原因→修法→引用） | 编号顺延，CI 编号连续 |

## 12. 排查检查单

- [ ] 已把芯片/库/时钟/链接区/探针/供电/BOOT 写成一行「已确认事实」
- [ ] 已有可重复的复现步骤（含偶发条件）
- [ ] 已按 §3 读证据（复位原因、时钟、VTOR、节拍、外设 SR、DMA 标志）并记录数值
- [ ] 假设 ≥2 个且各配一条证伪检查，按 §4 分层排序
- [ ] 已用二分法把范围缩到具体文件/外设/时刻，再动手改
- [ ] 修复是最小改动，且检查了同款复制代码
- [ ] 已用同一实验复核 + 边界/异常/回归
- [ ] 已记录根因并沉淀（坑号/文档/单测）；未完成项如实写「未做」

## 13. 延伸阅读

- 症状反查：[symptom-quickref.md](symptom-quickref.md) · 崩溃取证：[hardfault-forensics.md](hardfault-forensics.md)
- 并发纪律：[isr-and-concurrency-rules.md](isr-and-concurrency-rules.md) · RTOS 现场：[hal-freertos-field-guide.md](hal-freertos-field-guide.md)
- 上板验证：[toolchain-verify.md](toolchain-verify.md) · 烧录安全：[hardware-safety.md](hardware-safety.md)
- 审查清单：[review-checklist.md](review-checklist.md)
