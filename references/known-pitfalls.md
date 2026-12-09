# 已知坑清单（症状 / 原因 / 修法）

> 触及本清单任何条目的生成代码，必须在交付说明中显式申报（SKILL.md 工作流第 5 步）。

## 域速查（先按症状定位领域，再按编号跳条目）

| 领域 | 坑号 | 触发症状/场景 |
|---|---|---|
| 时钟/时基/编译目标 | 1, 6, 13, 19, 55, 70, 87, 88 | 波特率或延时全错；TIM 频率不对；换 HSI 后时基漂移；FPU 编了没开；ARMCC 宏失配 |
| 中断路由与 NVIC | 4, 14, 21, 28, 38, 49, 50, 92 | EXTI 进不了中断；中断静默失效；优先级怪异/靠复位默认 |
| ISR 纪律与共享数据 | 15, 16, 20, 22, 42, 53, 68, 71, 82, 84, 91, 110, 113 | ISR 卡死/丢数据；volatile 缺失；回调里跑 Init；跨文件盲区 |
| 引脚/复用/初始化越权 | 3, 9, 34, 40, 72, 76, 85, 89, 93 | GPIO 配了没反应；引脚冲突被死码掩盖；.ioc 与代码漂移 |
| 串口/协议帧/校验 | 7, 12, 41, 69, 73, 74, 77, 94, 96, 114 | 串口收几字节就停；printf 卡死；帧头假同步；多字节拆装错 |
| I2C/SPI/CAN/RS485 总线 | 8, 33, 75, 80, 81, 83 | I2C BUSY 卡死；CAN 邮箱锁死；RS485 方向钩子空着 |
| ADC/传感器/数值换算 | 2, 24, 39, 52, 54, 56, 78 | 数值漂移；换算极性反；滤波除数错；Prescaler 域误解 |
| 控制/PID/电机/看门狗 | 5, 10, 44, 45, 51, 58, 61, 62, 79, 86 | 高级定时器 PWM 无输出；调参无效；电机失控；死等发送；IWDG |
| RTOS 集成 | 31, 32, 43, 60, 65, 66 | 任务饿死；进 STOP 睡不醒；句柄复用；运行期 malloc |
| Flash/IAP/掉电 | 57, 64, 67, 97, 102 | 参数掉电丢；双区变砖；IROM 没缩；时间戳 1980；OTA 加密 IV 重用 |
| CubeMX/HAL 生成层 | 25, 26, 59, 90 | MspInit 重复/抢占；死初始化；勾选冲突 |
| 读码考古/编码/复制扩散 | 17, 27, 29, 30, 35, 36, 37, 46, 47, 48, 63, 95 | 接手工程先扫这组；GBK 乱码；switch 贯穿；注释漂移 |
| 内存与代码卫生 | 11, 18, 23, 98 | 大数组启动硬错；sprintf 越界；SPL shim；半吊子对象化 |
| 黑盒与未验证 | 99, 100, 101, 112 | 崩溃零取证；模板没真编；姿态输出错位 |
| BLE/无线与协商链 | 105, 106 | 调试分支引用不存在变量；扩展功能静默截断；协商前置断裂 |
| 协议栈移植/CAN/以太网 | 103, 104, 111 | 移植库的锁宏空展开=移植未完成；ISR 回调链上忙等发送=bus-off 整机冻结 |
| 低功耗/STOP/测量 | 64, 65, 107, 108, 109 | IAP 双区变砖；睡不醒/醒来时钟乱；STOP 唤醒时钟按家族分裂；睡眠中账本冻结；测功耗调试器没拔 |


1. **波特率/延时全错**
   症状：串口乱码、delay 时长不对。原因：`stm32f10x.h` 的 `HSE_VALUE` 与板载晶振不符（默认 8000000）。修法：按实际晶振改宏，重算确认 `SYSCLK_FREQ_72MHz`。

2. **F1 ADC 数值漂移/偏差大**
   原因：未校准。修法：`ADC_Cmd` 后执行 ResetCalibration→等待→StartCalibration→等待（顺序见 checklist §6）。

3. **PA15/PB3/PB4 配了 GPIO 没反应**
   原因：默认被 JTAG 占用。修法：开 AFIO 时钟 + `GPIO_PinRemapConfig(GPIO_Remap_SWJ_JTAGDisable, ENABLE)`。

4. **EXTI 进不了中断**
   原因：忘开 `RCC_APB2Periph_AFIO`；或没做 `GPIO_EXTILineConfig`；或 NVIC 使能前挂起位已置位（一使能就进一次假中断）。修法：补 AFIO、补映射、使能前 `EXTI_ClearITPendingBit`。

5. **TIM1/TIM8 PWM 无输出**
   原因：MOE 未置位。修法：`TIM_CtrlPWMOutputs(TIMx, ENABLE)`。

6. **TIM 时钟频率算错**
   原因：APB1 分频≠1 时定时器时钟 = APB×2（F103 定时器多为 72MHz，不是 36MHz）。修法：按"×2 规则"重算分频。

7. **串口收几个字节后不再收**
   原因：ORE（溢出）标志未清，接收停止。修法：中断里同时处理 ORE/IDLE——先读 SR 再读 DR；不要只用轮询 RXNE 还在主循环里干别的太久。

8. **F1 硬件 I2C BUSY 常亮、总线卡死**
   原因：F1 硬件 I2C 的老问题，从机拉死 SDA 后无法恢复。修法：优先软件模拟 I2C；或复位时把 SCL 手动打 9 个时钟释放从机；所有事件等待必须带超时并做总线恢复。

9. **SPI1 与 TIM3 引脚冲突**
   症状：两个外设都"时好时坏"。原因：PA6/PA7 同时分配给了 SPI1(MISO/MOSI) 和 TIM3 CH1/CH2。修法：引脚分配表阶段查重。

10. **IWDG 误重启 / 形同虚设**
    原因：超时算错（LSI 40kHz，注意分频）；或喂狗放在定时中断里——主程序卡死时照样喂。修法：按 checklist 计算 Reload；喂狗只放主循环稳定路径。

11. **C8T6 大数组/深调用导致启动即硬错误**
    原因：20KB RAM 耗尽（栈溢出、DMA 缓冲区过大）。修法：估算 RW+ZI；必要时改启动文件 `Stack_Size/Heap_Size`；大缓冲区静态全局。

12. **Keil printf 卡死**
    原因：未勾选 Use MicroLIB，fputc 落入半主机模式。修法：勾 MicroLIB 或实现完整 retarget。

13. **SysTick_Config 返回值没检查**
    原因：主频过高时 Reload 超过 24bit，配置失败但代码继续跑。修法：`if (SysTick_Config(...)) { 错误处理 }`。

14. **NVIC 分组未配置/配置多次**
    原因：依赖默认分组、或多个 init 文件各自配了一次。修法：main 最先配一次 `NVIC_PriorityGroupConfig(NVIC_PriorityGroup_2)`，其余地方禁止再配。

15. **外设句柄/配置结构体放栈上被中断引用**
    原因：局部变量出作用域即失效。修法：被 ISR、DMA、回调引用的一切必须是全局/静态。

16. **"复用寄存器读-改-写"被中断撕开**
    症状：偶发位丢失，难复现。原因：`GPIOx->ODR ^= pin` 这类 RMW 被中断中的同寄存器操作打断。修法：改用 BSRR（GPIO_SetBits/ResetBits）；其他外设用 PRIMASK 临界区。

以下 17~24 条来自真实工程（智慧农业 F103C8 SPL，2026-10 回归）实测发现：

17. **国内 Keil 工程源码多为 GBK 编码**
    症状：Agent/脚本工具按 UTF-8 读报错或中文注释乱码；新文件存 UTF-8 后旧版 Keil 里中文注释显示乱码。修法：改既有工程时先探测编码（读出 `invalid UTF-8` 即按 GBK 处理），读写保持同一编码；新建文件先问用户 Keil 的编码设置。

18. **vsprintf/sprintf 写缓冲无边界**
    原因：`vsprintf(buf, fmt, ap)` 不检查长度，格式串一长就栈/全局区溢出（真实案例：u2_printf 向 256 字节缓冲）。修法：一律 `vsnprintf(buf, sizeof(buf), fmt, ap)`，并检查截断。

19. **`__align(8)` 是 ARMCC 专属**
    症状：代码换编译器（GCC/IAR）编不过。修法：ARMCC 用 `__align(8)`，GCC 用 `__attribute__((aligned(8)))`；跨编译器代码用宏封装。同类专属还有 `__weak`（GCC 可用但语义细节不同）。

20. **ISR 写、主循环读的共享结构体没有 volatile/临界区**
    症状：偶发收到脏数据，难以复现。原因：结构体多个字段（cnt/buff/时间戳）被 ISR 写、主循环读，只加 volatile 仍可能读到撕裂状态（读到新 cnt 旧 buff）。修法：共享结构体声明 volatile + 多字段读取用 PRIMASK 临界区或"序号+副本"模式；只读单个标量才允许裸 volatile。（真实案例：ESP8266 接收结构体。）

21. **带参通用函数命名带 Handler/IRQ 后缀**
    危害：`USARTx_RCVHandler(USART_TypeDef*)` 这类普通函数会被人和检查工具误认为中断向量；真向量反而被薄封装遮住。修法：中断向量名严格保留给向量表函数；通用处理函数命名用 `_process/_poll/feed` 等后缀，且不放在 isr 命名空间。

22. **ISR 里调业务函数 + 先做事后清标志**
    风险：TIM 中断里调 KeyScan() 之类的业务函数，被调函数内部耗时/再调 delay 不可控；清标志放在业务之后，业务耗时长会导致标志重挂、重入。修法：ISR 只做"取数据+置标志"；确需在 ISR 内调函数时审计整条调用链耗时；外设标志先清再处理（防重入）。

23. **SPL 工程用 HAL 风格 shim 兼容驱动**
    技巧：delay.c 提供 `HAL_GetTick()/HAL_Delay()` 的 SPL 实现可让 HAL 风格驱动直接跑。风险：日后真正混入 HAL 库会符号冲突；SysTick_Handler 归 shim 所有，全工程不可再定义第二份。交付时必须申报存在 shim。

24. **时序协议传感器（DHT11 等）连续采样失败**
    症状：轮询读总是返回 0 或校验错。原因：DHT11 两次转换间隔必须 ≥1s（内部补偿需要时间），密集轮询必然失败。修法：驱动内做限流（距上次成功采样不足 1s 直接返回缓存值），调用方按慢周期调度。

25. **CubeMX 工程里重复定义 MspInit**
    症状：链接报 duplicate symbol（HAL_UART_MspInit 等）。原因：CubeMX 把 MspInit 集中生成在 stm32f1xx_hal_msp.c，往 main.c 或自建模块再写一份同名函数即冲突。修法：外设时钟/引脚改动写进 stm32f1xx_hal_msp.c 对应函数；新外设配置优先用 CubeMX 图形界面配好再生成，不手写生成区。

26. **拿 SPL 工程习惯套 CubeMX 工程**
    三个差异：①启动文件——CubeMX 给 C8/CB 用 startup_stm32f103xb.s（xb 命名=中密度），不是 SPL 的 startup_stm32f10x_md.s，自动放好不必自备；②JTAG 释放——CubeMX 默认 Serial Wire 且在 HAL_MspInit 自动写 __HAL_AFIO_REMAP_SWJ_NOJTAG()，无需 SPL 式 GPIO_PinRemapConfig；③硬件配置以 .ioc 为准（纯文本可直接读），改引脚/时钟先改 CubeMX 再生成，手改生成区文件会被重新生成覆盖。

27. **同一文件/工程混合编码（UTF-8 与 GBK 混存）**
    症状：某些编辑器中文正常、另一些工具乱码；`python -c "open(p,'rb').read().decode('utf-8')"` 逐段试探才能定位断点。
    案例：Health_watch 工程内 GBK 与 UTF-8 文件并存；本技能 known-pitfalls.md 自己也曾变成「UTF-8 主体 + GBK 尾部」——追加时 encoding 参数与文件实际编码不一致造成。
    规避：全工程统一编码（推荐 UTF-8：Keil → Edit → Configuration → Editor → Encoding）；向已有文件追加前先按 bytes 探测原编码，encoding 参数与之一致；发现混合即用 Python 分段按各自编码 decode 后合并回单一编码重写。

28. **全工程不配 NVIC_PriorityGroupConfig，靠复位默认运行**
    症状：早期功能正常，中断加多后优先级行为与预期不符——所写抢占/子优先级数字的含义与设想错位。
    原因：main 漏配分组，NVIC_Init 按复位默认 PRIGROUP 解释位段划分（与常见的 Group_2 心智不一致）。
    规避：main 最先 `NVIC_PriorityGroupConfig(NVIC_PriorityGroup_2)`（裸机）或 `Group_4`（RTOS）全工程一次；validator 对「main 所在文件用了 NVIC_Init 却无分组」报 VIOLATION，子文件降 WARNING 提示分组常集中在 main 文件。

29. **接手开源/历史工程的审查套路（Health_watch 实测）**
    复现率最高的三类真问题：①ISR 共享缓冲/计数非 volatile（如 usart1.c 的 RxCounter/Usart1RecBuf）；②fputc 与 I2C 事件轮询忙等无超时；③全工程无 NVIC 分组（见 28）。
    另注意：多套软件 I2C 并存时引脚/时钟逐一核对；printf 调试残留会链接进固件增大体积。
    规避：只读分析先跑 `validator --dir 应用代码目录`（厂商库目录自动跳过），真问题逐条申报；未获允许不改工程文件。

30. **第三方驱动照抄前必须对照手册审查（HAL_Driver_Lib 实测）**
    实例：Mculover666/HAL_Driver_Lib 的 OLED `OLED_Set_Pos` 低 4 位列地址命令写成 `(x&0x0f)|0x01`——SSD1306 手册为 `0x00|(x&0x0f)`，`|0x01` 强制 bit0=1，偶数列全部偏移为奇数，表现为显示整体错位半列。
    规避：引用第三方驱动先核对每条寻址/命令公式（别默认作者上过板验证）；同时注意国内驱动多为 GBK 编码，入库前转 UTF-8；字模数组核对 `const`（非 const 会把字模吃进 RAM）。

31. **__HAL_LOCK 重入：回调里续接收发函数必返 HAL_BUSY（手册实测）**
    HAL 的 IT/DMA 收发函数入口是「不可等待、失败即返回」的标志锁，完成回调在解锁**之前**执行——在 `HAL_UART_RxCpltCallback()` 里再调 `HAL_UART_Receive_IT()` 是最经典重入；收发同时、提前 return 未解锁同样中招。症状高度可辨识：「轮询发送正常，一加接收中断就挂」。
    规避：每处 HAL 调用检查返回值；通信层用 DMA+空闲中断+环形缓冲；同一句柄同一时刻只从一个上下文访问（Mutex 保护）。详见 hal-freertos-field-guide.md §1。

32. **二值信号量当互斥量用：优先级反转偶发卡死（手册实测）**
    低优先级持锁 → 中优先级抢占 → 高优先级等锁——等待时间由无关任务决定，「逻辑上查不出原因」。FreeRTOS Mutex 自带优先级继承；二值信号量没有。注意：**不存在 configUSE_PRIORITY_INHERITANCE 宏**（优先级继承随 Mutex 内建，configUSE_MUTEXES=1 即可）；Mutex 禁止进 ISR；持锁期间禁 HAL 阻塞函数与 vTaskDelay。

33. **同一外设实例 HAL 与 LL 混用（手册实测）**
    HAL 句柄缓存 State/ErrorCode/Lock，LL 直改寄存器 HAL 不知情——「明明初始化了却 BUSY」或「配置被莫名覆盖」。跨外设混用安全。
    规避：同外设要么全程 HAL，要么一次性 HAL 初始化后彻底交 LL（此后不调它的任何 HAL 函数、不依赖其回调）。
34. **游离重复文件干扰判断（实验九实测）**：工程根目录躺着与 Hardware\ 同名不同内容的 Buzzer.c/lcd.h——是否参与编译以 `.uvprojx` 的文件列表为准（不加组=不编译）；`.h` 的解析是"编译文件所在目录优先于 IncludePath"，故 lcd.c 实际用的是 Hardware\lcd.h，根目录那份是死拷贝。分析/清理工程先看 .uvprojx 列表，别被目录里的文件骗。
35. **#include 大小写不匹配（实验九实测）**：main.c 写 `#include "LCD.h"` 实际文件是 lcd.h——Windows/Keil 不区分大小写能编过，但 git 大小写敏感、Linux/CI 直接炸。多人协作/上库前统一大小写。
36. **源码注释二次编码乱码（实验九实测）**：UTF-8 中文被以 GBK 再保存出现「濠电姷鏁**告慨**鐑藉极」式乱码且不可逆。GBK 工程跨编辑器协作必乱：定死一种编码、保存前看一眼中文注释，乱码源头尽早杀。
37. **头注释引脚漂移（实验九实测）**：main.c 头注释写「PA0=S4」，实现早改成 PC4=S4/PC3=S5——改引脚不同步注释，照注释接线必错。交付前引脚表与代码交叉核对一遍。

38. **NVIC IRQ 通道与外设实例不匹配：中断静默失效（GSM 火灾报警实测）**：Serial.c 全程配 USART1（PA9/PA10 + RXNE 中断使能），NVIC 却写 USART2_IRQn（复制粘贴改一半）——USART1 的中断永远不进，Serial_RxFlag 恒 0。主流程恰好没读接收所以没暴露；一旦想回读 GSM 应答立即卡死。NVIC 通道、IRQHandler 函数名、使能的外设三者必须一致；「中断配置了却从不进」先查通道号。
39. **传感器阈值方向与换算极性不符（GSM 火灾报警实测）**：AD2 用 100-raw*100/4096 反向换算（值大=浓度低）却仍用 > 阈值判断，与 AD1 正向换算同向比较——火焰通道报警方向存疑。反向换算后比较方向必须跟着翻转；阈值用打火机/酒精棉人工标定后写死，温度存 int16_t（uint8_t 丢负温小数）。
40. **外设初始化寄生在别的模块（GSM 火灾报警实测）**：蜂鸣器 PA3 的 GPIO 初始化藏在 AD.c 的 AD_Init() 里——删 ADC 模块蜂鸣器静默失效。初始化与使用同模块收敛；发现"顺路初始化"即拆出独立 init。
41. **报警短信只发一次且 AT 盲等（GSM 火灾报警实测）**：锁存后无重发升级（长火灾只收到一条）、无 GSM 未注网补发；AT 序列靠 Delay_ms(500) 盲等不回读 OK/ERROR——模块掉线/波特率错全发现不了。协议交互必须回读+超时；节流三件套见 gsm-at-sms.md §5。
42. **HAL_UART_IRQHandler 与手写 RXNE 共存是有条件的（CoreScribe 实测）**：串口中断先调 HAL_UART_IRQHandler 再在 USER CODE 手写收发，能共存是因为 HAL 的 RXNE 分支只在 `RxState == BUSY_RX` 时消费 DR——从未调过 HAL_UART_Receive_IT 的工程 HAL 空转，DR 完整留给手写逻辑。哪天有人顺手调一次 Receive_IT，DR 被抢、手写流残缺。同一外设选定一种收发模型后不许再调它的 HAL 收发入口。
43. **裸机协作式死循环直接进 RTOS 任务 = 饿死低优先级（CoreScribe 实测）**：GRBL 主循环 busy-loop 搬进高优先级任务后，UI 任务全靠主循环里插的「运动态每 5ms osDelay(1)」让步点（protocol_background_slice）才活着；而 SLEEP 分支遗留的 `while(!(sys.abort)){...}` 没插让步——一旦进入即完全饿死 UI。移植裸机库先给每个原版忙等 while 过堂：插让步点或换事件/通知。移植全流程见 grbl-port-f407.md §6。
44. **控制环塞进 ISR + 全工程 0 volatile：能飞但不规范（四轴遥控/飞控实测）**：飞控把 Fly_task（6 组 float 串级 PID+混控+写 CCR）放 TIM1 ISR 每 4ms 跑，Pitch/Roll/Yaw 等共享变量由主循环写、ISR 读，全工程没有一个 volatile。F103（M3）对齐的 32 位单次读写硬件原子，单个 float 不会撕裂、全局变量跨编译单元每函数重读，加上 LTO 未开——所以"能跑"。但多变量组（姿态三元组、指令+系数）无快照一致性，ISR 里跑软浮点库也拉长关断时间（OLED 软 I2C 刷屏几十 ms 卡主循环正是被迫进 ISR 的根因）。规范做法：ISR 只置标志/拷快照（或双缓冲），PID 放主循环最高优先级时间片；至少给跨上下文变量加 volatile。同类系统完整分析见 quad-drone-spl.md §10。
45. **无线发送死等 IRQ 无超时：最坏阻塞贴着发送节拍（四轴遥控/飞控实测）**：NRF24L01 Send() 里 `while(NRF24L01_R_IRQ()==1)` 裸等，退出全靠 ARC=10 次自动重发耗尽（≈4ms），而发送时间片只有 5ms——链路质量差时发送任务吃满节拍，其余任务集体延后。任何无线/协议发送状态机都必须带超时（定时器计数或看门狗式递减），超时按发送失败处理走重连/降级路径；接收侧已有心跳双窗判定兜底才没出安全事故。
46. **注释集体漂移 + 死码考古：读开源工程以代码为准（四轴遥控/飞控实测）**：同工程成片失实——ISR 节拍注释全部差一（"每3ms飞控算法"实为 4ms，`>N` 清零周期=N+1）、RX_PW_P0=9 注释写"32字节"、SETUP_RETR=0x1A 注释写"580us"（实为 250µs×10 次）、失联保护注释写"自动赋予油门值为0"（实为 Motor_Control 停转）。另有三处死码：遥控 PowerDetection.c（系数还是旧 2S 遗留）、飞控 MyI2C.c 与活代码 MPU6050_I2C.c 同引脚并存、gyro_filter 定义无人调用。教训：接手/沉淀开源工程先跑一遍静态检查建立事实基线，注释只当线索不当依据；死码识别后记录不照抄。

47. **switch-case 缺 break 贯穿家族：同库三处复制扩散（HAL_Driver_Lib 实测）**：W25QXX_ReadSR 的 case 1/2/0 全贯穿到 default——所有调用实际都读 SR1，SR2 永远读不到（QE 位不可用，四线快读使能必错）；lcd_draw_char/lcd_show_char 的 case 12 落 16、case 24 落 32——12/24 号字体实际取 16/32 号字库，窗口按 12/24 算数据按 16/32 发。特征：编译不报错、"能跑"，只有走到特定分支才坏（字号错位、某寄存器读不到）。C 语言 switch 是跳转表不是离散匹配：每个 case 显式写 break/default，代码评审对"连续 case 相邻"的函数逐个核对；第三方驱动入库前对 switch 密集的取值分支做穿透检查。
48. **多组寄存器读入共用小缓冲未及时合成：先读的被后读覆盖（HAL_Driver_Lib HTS221 实测）**：HTS221.c 温度校准读 0x3C/0x3D（T0_out）与 0x3E/0x3F（T1_out）分两次 I2C 读进同一对 buffer[0]/[1]——第一次的结果被第二次覆盖；合成却用 buffer[3]<<8|buffer[2]（从未写入的栈垃圾）→ T0_out=T1 原始值、T1_out=垃圾、插值斜率必错，温度输出面目全非。同函数湿度路径"读完一组立即合成"所以幸免。规矩：每组寄存器读入独立变量并就地合成，不留"先攒后算"；打开编译器未初始化变量警告（KEIL:#174-D/GCC:-Wuninitialized），引用第三方传感器驱动先跑 validator 再上板对已知值（HTS221 手指加热应单调升）。
49. **NVIC 分组设置的位置敏感性：先 NVIC_Init 后换分组=优先级被重新解释（平衡小车实测）**：全工程唯一的 `NVIC_PriorityGroupConfig(NVIC_PriorityGroup_3)` 藏在 BT04_Init() 里，而 main 第一行 uart_init() 已先对 USART1 做了 NVIC_Init(3,3)——分组切换前编码的优先级，硬件按新分组（3 抢占+1 子）重新切位解释，USART1 的字面 (3,3) 从此名不副实。工程能跑纯属巧合（EXTI(0,0) 在任何分组下都最高、两串口间无嵌套需求）。规矩：分组设置放 main 第一条外设初始化之前、全工程只写一次；评审时 grep 所有 `NVIC_PriorityGroupConfig`，出现两处以上（含不同组）直接打回。validator 的 NVIC 规则查"多处不一致"，本例暴露其盲区——只设一次但位置太晚同样违规，顺序需人工核对。
50. **哑中断对：TIM_ITConfig 开了外设中断源、NVIC_Init 缺失，ISR 永不执行（平衡小车实测）**：Encoder.c 对 TIM3/TIM4 都开了溢出更新中断，但两个定时器的 NVIC 通道从未使能——中断标志置位也没人进 ISR，成了"哑火"。更妙的是 TIM4_IRQHandler 内部检查的是 `TIM_GetITStatus(TIM3,...)`（复制粘贴未改），即便 NVIC 开了，TIM4 也会因标志永不清而中断风暴。两个 bug 互相抵消成死代码，而 Read_Speed 每 10ms 清 CNT 让回绕极罕见——多重侥幸叠加才无害。规矩：TIM_ITConfig 与 NVIC_Init 成对出现，不需要中断就两处都不写；ISR 函数体内的外设名与函数名做一次人工比对（复制粘贴重灾区）。
51. **调参旋钮死参数三连：注释宣称可调、实际未被使用（平衡小车实测）**：① 机械中值 Med_Angle 传进 Vertical(Med,Angle,gyro) 但函数体只算 `Kp*Angle+Kd*gyro`，注释还写着"在这里修改你的机械中值即可"；② 转向约束 Turn_Kd 的 if/else 两分支都赋 0，"开/关约束"实际恒关；③ 注释里整组 20ms 参数从未生效。特征：车"能跑"（装配零点凑巧+速度环兜底），调参时旋钮拧了没反应，新手会怀疑自己。规矩：交付前 grep 每个导出调参变量的真实使用点；对"参数→表达式"逐个建立映射；评审任何 PID 模板先确认期望角、中值、死区三类参数真的进了误差项。

52. **采样率注释自欺：CubeMX Prescaler 域是寄存器值不是分频比（DDS 电子琴+FFT 实测）**：TIM3 配 Prescaler=72、Period=180-1，源码注释写「72000000/72/100=10khz」——两处失实：①PSC 寄存器 72 实为 73 分频；②Period 写 180 注释抄 100。实际采样率 72e6/73/180=5479Hz，而 FFT 频段标签全按 10kHz 标注，**整条频段标尺系统性偏移 1.87 倍**（注释 bin2=19.5Hz，实际 10.7Hz）——柱状图当 UI 无碍，当仪器读数全错。规矩：任何时基注释必须以 `f = 时钟/(PSC+1)/(ARR+1)` 用寄存器值现算；CubeMX 界面里 Prescaler/Period/Counter Period 三个域全部是"写入寄存器的值"，Period 界面值=ARR（无需±1），但频率公式里要 +1——域语义最容易混，验算一遍再落注释。

53. **EXTI 回调里重跑 MX_xxx_Init+Start_DMA 全家桶：ISR 里跑 Init 级 API（DDS 电子琴实测）**：每次按键变音高，EXTI 回调整走 `MX_TIM2_Init()`（完整 HAL_TIM_Base_Init+MspInit 判重+全寄存器配置）+`HAL_TIM_Base_Start`+`HAL_DAC_Start_DMA`。能响，但 ISR 上下文跑 Init 级 HAL（时长不可控；一旦有人加日志/延时/嵌套即炸），且 CIRCULAR DMA 每键重启纯属浪费。配套症状：tim.c 里 MX_TIM2_Init 生成体被 #if 0、复制体改读全局 psc 塞进 USER 区——"生成体-影子体"双份漂移。正解三行：`__HAL_TIM_DISABLE → htim.Instance->PSC = 新值-1 → __HAL_TIM_ENABLE`，DMA 通道常开不重启。规矩：ISR 只置标志/改数据寄存器，Init 级 API 一律出中断；变频变频率类需求永远走"停-改-跑"，不走"重初始化"。

54. **CubeMX 允许 ADC ContinuousConvMode 与 ExternalTrigConv 同时勾选：F1 上外部触发优先、Continuous 无效（DDS 电子琴+FFT 实测）**：.ioc 里 ADC1 同时配 ContinuousConvMode=ENABLE 和 ExternalTrigConv=T3_TRGO——CubeMX 不拦，F1 实际以 EXTTRG 为准（TIM3 TRGO 定节拍 5.5kHz），Continuous 位不起作用，读代码的人却会按"连续转换=自由跑满速"误判采样率来源。规矩：选了定时器外部触发就把 Continuous 关掉；读别人工程判断采样率，先看 ExternalTrigConv 再看 Continuous，两个都亮时以触发源为准；生成 ADC 配置时把"触发源→节拍公式"写进注释防误读。

55. **换时钟源不改时基：HSI 64MHz 跑着 72MHz 的定时器（300W 加热台温控器实测）**：为省晶振走 `HSI/2×16=64MHz`（F1 HSI 路径上限 64M，到不了 72M），但全工程分频与注释仍按 72MHz 留下——TIM1 测温节拍注释 1s 实际 1.125s、TIM2 加热 PWM 注释 1s 实际 1.1875s、SPI 注释 18MHz 实际 32MHz。加热台靠热惯性扛住了，复制到任何时序敏感应用（串口波特率/采样率/PID 周期）立即失准。规矩：改时钟源后 grep 所有 `Prescaler|Period|BaudRate|注释里的 MHz`，用新频率逐个重算并同步注释；HSI 方案还要答三问（要不要 72M/USB/±1% 容差够不够，异步串口高波特率慎用）。

56. **去极值均值滤波除数写 N 而非 N−2，读数×(N−2)/N（MAX6675 测温实测，安全级）**：读 5 次、`sum−max−min` 后剩 3 样本之和却 `/readTimes`（5）——温度读数系统性×0.6，显示偏低 40%、闭环设定点实际到不了或永远不可达（满功率加热靠散热兜底）。叠加第二个隐患：热电偶开路返回 0xff=255℃，无故障停机处理，tSet=350 时 error=95 仍继续加热。规矩：去极值滤波分母必须是 N−2，写完用恒温源校一点；传感器开路/超量程值必须映射到停机+报警，绝不能是"看起来正常的数"。

57. **Flash 参数区先擦后写+半条记录校验不全，掉电丢数据（加热台存储实测）**：追加式磨损均衡（顺序写 12B 记录、写满 ErasePage 重来）平时正确，但两个掉电窗口致命——写满时"先整页擦除再写"，窗口内掉电全丢；逐字写一条记录中途掉电留半条，而读取范围校验只查 duty/tSet 两字段，第三个字段 initDelay 读到 0xFFFFFFFF 垃圾。规矩：掉电安全用双扇区交替+序号/valid 标志字（新页写完标 valid 再擦旧页）；读取校验必须覆盖结构体**每一个**字段；页尾参数区要查 .map 确认程序没占。

58. **NRF24L01 多节点同地址同信道还开着 EN_AA：广播拓扑配单播应答（多节点机器人实测）**：五节点（遥控/底盘/云台/灯条/发射）收发地址 5 字节全配同一串、RF_CH 同 40、EN_AA=0x01——一包发出全体收到（广播效果），但 Enhanced ShockBurst 的 ACK 是单播语义：多个接收方同时回 ACK 在空中碰撞，发送方认为丢包触发重发，靠 SETUP_RETR 掩盖。表现为"偶尔丢帧、重发后又能收到"，规模一大（节点再多/干扰环境）重发风暴。规矩：真广播关 EN_AA/重发走纯 PTX/PRX；或每节点独立地址+各自 pipe（广播地址单独开 pipe0）；同地址"伪广播"只在 2~3 节点、容忍丢包的灯效类链路上可用。

59. **HAL MspInit 强符号一处定义只覆盖部分外设：其余时钟无声缺失（发射机构实测，真硬件 bug）**：工程里 motor.c 定义了 `HAL_TIM_PWM_MspInit` 且只处理 TIM8（`if(htim->Instance==TIM8)`）；Biu.c 又对 TIM2/TIM3 调 `HAL_TIM_PWM_Init`——HAL 弱符号被 motor.c 强符号抢占，TIM2/TIM3 的分支不存在，**时钟使能代码永远不会执行**，PWM 无输出（或靠别处巧合初始化）。HAL 的 MspInit 是"全工程每个外设类型一个强符号"，不是"每个 .c 文件各写各的"。规矩：一个工程一个 `HAL_xxx_MspInit`，内部 `if(Instance==TIMx)` 覆盖**所有**用到的实例；新增定时器先往 MspInit 加分支再写 Init；评审时把 MspInit 实例清单与 MX_xxx_Init 调用清单做差集，差集非空即打回。

60. **FreeRTOS 任务模板复制粘贴：三任务共用一个句柄+start_task 删除自己后再 taskEXIT_CRITICAL（多节点机器人实测）**：①my_task.c 里 light/motor/DATA_SEND 三个 xTaskCreate 的句柄参数全是 `&DATA_SEND_Handler`——句柄没人用时无害，一旦查任务状态/删除指定任务就张冠李戴；②正点原子模板 start_task 里 `vTaskDelete(startTaskHandle)` 之后还写着 `taskEXIT_CRITICAL()`——任务删除后代码永不执行，临界区计数随 TCB 销毁被丢弃（调度器恢复运行靠任务删除路径本身，不出事但语义骗人）。规矩：任务句柄一一对应命名；启动任务直接在 main 里 xTaskCreate 完毕 vTaskStartScheduler，不搞"创建者自杀"；模板里 `vTaskDelete(自己)` 后面的代码视为死码删除。

61. **FOC 互补 PWM 不配死区不配刹车：分立半桥直通风险（4310 直驱云台实测快照）**：TIM1 中心对齐三相互补 PWM（25kHz）全工程没有 `HAL_TIMEx_ConfigBreakDeadTime`——TIM_BDTR 的 DTG/MOE 全默认 0。分立 MOS 管+栅极驱动若无硬件死区，上下管同相切换瞬间直通，轻则发热重则炸管。工程当前处于开环低速调试态侥幸未炸，闭环高频换向必踩。规矩：只要输出互补 PWM（FOC/H 桥/无感），死区 0.5~1µs+MOE=1 必配；BDTR 刹车输入（过流信号接 BKIN）是免费保险；HAL 侧就是一行 `HAL_TIMEx_ConfigBreakDeadTime(&htim1,&sBreakDeadTimeConfig)`。

62. **角度单位三进制混用：count/度/弧度在一条数据链上打架（AS5600+FOC 实测）**：`as5600_read_angal()` 返回 raw count（0~4095）且换算角度的行被注释；`Get_Angel_L` 用 `/4096×2π` 出弧度；`Get_Velocity_H` 的回绕判断却按度写（`diff>180 → −360`），而输入是弧度——|diff|≤π<180 永不触发，靠圈数跟踪兜底才没炸；PID 误差又 `×180/PI` 转度、`Get_Angel_Notrack` 再 `0.08789°×π/180` 出弧度。每个函数局部都对，链起来单位乱成一团，速度/加速度类派生量必错。规矩：接口统一 SI（弧度/弧度每秒），count→物理量的转换只在传感器驱动边界做一次；每个函数注释标返回单位；回绕判断与被比较的量必须同单位（π vs 180 一眼假）。

63. **位运算 `|` 与算术 `+` 同行无括号：偏移量 0 掩盖 bug（OV-Watch CST816 实测）**：`CST816_Instance.Y_Pos=((DAT[2]&0x0F)<<8)|DAT[3] + TOUCH_OFFSET_Y;`——C 里 `+` 优先级高于 `|`，实际算成 `(...<<8) | (DAT[3]+OFFSET)`；因为 `TOUCH_OFFSET_Y` 恰好定义为 0，坐标永远正确，一旦有人改成非 0 偏移就悄悄错位。同类高危组合还有 `a<<b+c`、`x&mask==y`（`==` 高于 `&`）。规矩：位运算与算术/比较混用一律显式括号；`#define` 常量为 0 的"加法"本身就是死码味道，review 时单独过一遍。

64. **Boot→APP 双区固件：VTOR 改了 Keil IROM1 没改（或反之），烧录错位/跳转进HardFault（OV-Watch IAP 实测正反两面）**：IAP 双区工程的 APP 侧必须两处同步——main 第一行 `SCB->VTOR = 0x0000C000U;`（向量表重定位，源码注释原话「this must set same as keil setting」）**和** Keil Target→IROM1 起始地址改 0x0800C000、长度扣掉 Boot 区。只改一头：链接器把 APP 链到 0x08000000 覆盖 Boot（变砖），或代码里 VTOR 指向 0xC000 而固件链在 0x0000（跳转即 HardFault）。规矩：IAP 工程交付清单里 VTOR/IROM1/散列地址三处核对；跳转五件套（关 SysTick 三寄存器→__disable_irq→取 APPLICATION+4 入口→__set_MSP→跳转）逐条对照，APP 侧 main 开头配 __enable_irq。

65. **FreeRTOS 进 STOP 三件套缺一不可：漏关 TICKINT 睡不着、漏重配时钟醒来乱（OV-Watch 智能手表实测正解）**：RTOS 下进 STOP 的正确序列=①`vTaskSuspendAll()` 停调度 ②停看狗（外部看狗可 Disnable，IWDG 停不掉所以低功耗产品用外狗+GPIO 喂）③`CLEAR_BIT(SysTick->CTRL, SysTick_CTRL_TICKINT_Msk)` 关 tick 中断——否则内核 1ms 一次的 tick 中断持续把 WFI 打醒，STOP 形同虚设；醒来后配对三件=①恢复 TICKINT ②`HAL_SYSTICK_Config(SystemCoreClock/(1000/uwTickFreq))` ③**重跑 `SystemClock_Config()`**（STOP 醒来时钟源回 HSI、PLL 已断，不重配则全系统降频乱套）。醒后还要"查唤醒源再决定干活"（假醒 goto 回睡），否则每次 RTC 周期唤醒都白亮屏。

66. **嵌入式运行期 malloc/free 做订阅链表：碎片+非线程安全（OV-Watch pubsub 实测）**：pubsub.c 的 Publisher_subscribe/unsubscribe 用 `malloc(sizeof(SubscriberNode))`/`free` 维护链表——桌面范式直接搬进固件：heap_4 下碎片可控但订阅/退订频繁时内存形态不可预测，且 malloc 与 ISR/多任务并发无保护（本工程订阅集中在初始化期、板上实际只用静态一个 publisher，侥幸无害）。规矩：订阅表用静态数组+计数（嵌入式事件总线标准做法）；确需动态内存用 pvPortMalloc/vPortFree 且只在任务上下文；初始化完成后禁止再 malloc 的纪律由 validator 强制。

67. **自定义 Flash 参数页选在末页但 Keil IROM1 没缩：代码长进参数页无警告静默覆盖（江协 15-1 实测隐患）**：工程把参数存 0x0800FC00（C8T6 20KB Flash 末页），但 uvprojx 里 IROM(0x08000000, **0x10000**) 声明 64KB 全量——链接器不知道参数页存在，代码一旦超过 19KB 就会链进参数页地址段，烧录后覆盖参数、程序读回错误数据，全程无任何警告（教学工程代码 ~5KB 侥幸无害）。规矩：凡是自定义 Flash 存储区，交付清单必含「IROM1 长度缩到存储区起点」（C8T6 末页方案=0x4C00）；生成参数保存代码时同步给出 IROM 修改指令；更稳妥做法是加链接器检查（`--keep`/map 文件核对最高地址）。

68. **串口 ISR 里调刷屏函数：软 I2C OLED 全屏刷新几十 ms 级，跨文件调用链 validator 也看不见（桌面宠物 A 版实测，B 版官方整改对照）**：A 版 USART1/USART3 的 RXNE 中断里命令解析后直接调 `Face_Config()`→`OLED_Clear+ShowImage+Update`——软 I2C 全屏 1KB 实测几十 ms 起步，整个跑在中断里：期间另一串口数据（DR 单字节无 FIFO）必丢、TIM 低优先级任务全部堆积。validator 单文件分析只见 ISR→extern 函数调用，看不见 OLED_Update 在调用链尾端，静态检查盲区。**同作者 B 版已整改**：ISR 只存 `RxData_Blue`+调纯变量赋值的命令表函数，刷屏归主循环——这就是"ISR 只置标志"的标准整改路径。规矩：ISR 内允许调的函数=只写共享变量的；任何会走到 I2C/SPI 传输、Delay、长循环的函数一律主循环消费标志；跨文件调用链是静态检查天然盲区，评审时人工追 ISR 的完整调用栈。

69. **多来源同协议的命令表复制 N 份维护：贯穿 bug 也复制 N 份（桌面宠物 0x39 实测）**：A 版语音/蓝牙两个串口 ISR 各复制一份 190 行 if-else 命令表；B 版统一成 `PetAction_Judgmengt(Serial_type)` 但函数体内仍是 switch(语音)/switch(蓝牙) 两份复制——结果 case 0x39（摇摆提速）缺 break 贯穿到 0x40（摇尾巴开关）的 bug 在两份里一模一样：调提速会顺带翻转尾巴开关。复制粘贴 bug 会随复制体扩散（坑 47 家族第三例，且是"复制的复制"）。规矩：**同协议多来源只写一份命令表**（入口函数参数区分来源，来源差异点仅限个别标志位如本例 Sustainedmove）；复制出的第二份永远要 diff 校对每个 case 的 break；命令表用 switch 时收尾加 default:break 兜底。

70. **CMake 模板硬浮点默认注释未开**：F4 有 FPU 却跑软浮点（Linno 实测——-mfloat-abi=hard -mfpu=fpv4-sp-d16 被注释，椭圆菜单 PD 控制器每毫秒软浮点运算）。后果=浮点代码 Flash 变胖+性能白亏，UI 余量大时不卡所以没人发现。规矩：CMake/gcc 工程交付清单必查 FPU 编译选项；RTOS 加 FPU 上下文栈（configUSE_TASK_FPU_SUPPORT）。对照：Keil 工程勾 FPU 后编译器自动带，命令行工具链没人替你勾。

71. **HAL 弱回调=中断上下文的心智模型**：HAL_CAN_RxFifo1MsgPendingCallback/HAL_UARTEx_RxEventCallback/HAL_I2C_AddrCallback/HAL_SPI_TxRxCpltCallback 等全部在对应 IRQ 里执行，volatile/禁阻塞/禁刷屏纪律与手写 ISR 完全一致（Linno 30 处回调写非 volatile 监视缓冲是反面教材——M4 对齐访问原子所以能用，数据+长度多变量组无快照）。validator 已把 HAL_*Callback 当 ISR 扫描；手写代码时把每个用到的弱回调当一段隐形 ISR 审查。

72. **.ioc 与生成代码漂移：按 .ioc 推引脚会接错线（防疫门禁实测）**：该工程 .ioc 写 busy=PB2 且无 PB11，但 main.h 生成区 define 与 gpio.c 实际初始化是 busy=PB1、data1=PB11——用户在 CubeMX 里改过引脚后没重新生成（或只生成了部分文件），.ioc 记录的是"新意图"而代码跑的是"旧现实"，两者对不上且没有任何警告。凡是"改造既有 CubeMX 工程"，**引脚结论必须 .ioc ↔ main.h 的 define ↔ gpio.c 初始化三处交叉验证，以 gpio.c 为准**；只读 .ioc 就出接线表必翻车（hal-basics §2 规矩的必要补充）。生成代码交付时同理：改了 .ioc 就完整重新生成，不要手改生成区。

73. **协议校验字段与实际发送字段不一致：校验永远失败但照样返回数据（MLX90614 PEC 实测）**：`mlx90614_read_ram()` 的 PEC 计算缓冲 `buf[4]=EEPROM|cmd`（0x20|cmd）但交易实际发送的是 `RAM|cmd`（0x00|cmd）——命令前缀填错，PEC 恒不匹配 → 10 次重试全部耗尽（每次读温度 = 10 连发完整 SMBus 交易，时序暗损 10 倍）→ **重试耗尽后照样返回最后一次数据，错误不影响返回值**。双反模式：①校验参与的缓冲必须与实际发送/接收字节逐一 diff（从 read_eeprom 复制到 read_ram 忘改一个字段，坑 47 复制家族变体）；②重试耗尽必须向上报错（返回错误码/置故障标志），「宽容地返回旧数据」让校验彻底沦为性能税。规矩：写任何 CRC/PEC/校验和时，用真实收发的原始字节构造计算缓冲，禁止手抄第二份字段列表。

74. **多字节拆装只做掩码不做移位：高字节恒存 0（arm32_open HLW8110 配电单元实测）**：电能累计写 EEPROM：低字节行 `(uint16_t)(E*100) & 0xff` 正确，高字节行 `(uint16_t)(E*100) & 0xff00` ——与 0xff00 相与后**忘了 `>>8`**，传入 `Wirte_OneByte(uint8_t)` 形参时 0x??00 截断成 0x00，**高字节永远存零**，断电后电能读数只剩 256 Wh 以内。坑 63 位运算家族（同为位操作优先级/半截位操作），但独立成坑因为它是"拆装宏写一半"模式：掩码选对了、移位漏了，编译零警告、单测读低字节还全对。规矩：多字节拆装永远成对写 `((v>>8)&0xff)` 与 `(v&0xff)`，或封装 `WRITE_BE16(addr,v)/READ_BE16(addr)` 两个函数全工程复用；review 时把 `& 0xff00`/`& 0xff0000` 后面没跟 `>>` 的行全部标红。

75. **FreeModbus 移植忽略 RS485 方向控制：vMBPortSerialEnable 的方向钩子位空着（arm32_open FreeModbus 实测隐患）**：FreeModbus BARE 版 `vMBPortSerialEnable(xRxEnable, xTxEnable)` 的两个参数本意就是"半双工方向切换钩子"——Tx 使能时应把 485 收发器 DE/RE 拉高、发送完（**TC 完成**而非 TXE 空）再切回接收。实测移植版只开关了 RXNE/TXE 中断、注释写着"在此处将485芯片设置为发送模式"却没写代码：TTL/RS232 直连一切正常（所以 demo 能跑），**一上 RS485 总线发送期间 DE 仍为收——总线冲突+自收报文污染接收状态机**。这是 Modbus 移植最高频的"演示环境全对、现场必炸"坑。规矩：移植 FreeModbus 到 485：①TxEnable 分支置 DE；②`xMBPortSerialPutByte` 后挂 TC 中断（或在帧完成回调 `EV_FRAME_SENT`）清 DE；③验收标准=485 总线上主从问答无 CRC 错、静默期 DE 常低。

76. **死码掩盖引脚冲突：没人调用的模块照样占引脚（排队闸机 key vs LCD1602 实测）**：key.c 把 PA0/PA1 配成输入，lcd1602.c 又把 PA0~PA7 **整口**配成推挽输出（`GPIOA->ODR` 直写总线），初始化顺序 LCD 在后 → 按键脚被 LCD 抢占。但 `key_scan()` 全工程无人调用——冲突被死码完美掩盖：编译零警告、运行零异常，**一旦哪天启用按键，读到的永远是 LCD 数据线电平**（还可能反过来干扰 LCD 显示）。这类坑静态检查器看不见（validator 只查单文件 ISR 纪律，不建全工程引脚占用表）。规矩：①交付前把"初始化过的引脚"全部列入引脚表核对（含预留未启用模块）；②死模块要么删掉、要么注释+文档标注"预留未启用+占用引脚"；③整口 ODR 直写（LCD1602/并口外设）前，确认整口 8 位全部无他用——整口操作是引脚冲突的放大器（一次抢占 8 个脚）。

77. **帧头同步状态机不匹配时不清零匹配指针：错过第一个头字节后假同步（USV 无人艇 TD/GPS 双实例实测）**：逐字节找帧头 `if(dataIn==Header[counter1]) counter1++; else continue;` —— `else` 分支**没有把 counter1 清零**：字节流 ...0x63 0xXX 0x73... 会先在 0x63 处 counter1=1，中间 0xXX 不匹配走 continue（指针停在 1），下一个 0x73 续上 counter1=2 → 匹配"成功"，但帧其实从 0xXX 开始错位，后面整帧字段全部偏移解析（GPS 坐标/航向全错还带合法外观）。USV 工程 resolve_frame（Eastar 协议）与 pvtFromGPS（UBX 协议）**同款双实例**。规矩：①逐字节头匹配的不匹配分支必须 `counter1=0` 后再判当前字节是否恰好等于 Header[0]（否则丢 0x63 0x63 连续头场景）；②更稳做法是滑动窗口比较最近 N 字节与整个帧头（memcmp 或状态机带回溯）；③解析成功后校验和/长度不过也要清零状态机从头再找。

78. **整数除法当映射系数：商截断让整个映射区间塌缩（USV 无人艇电机限速实测）**：`reload = 400 - (400/255)*Speed` 想把 0~255 的速度线性映射到占空比，但 `400/255` 在整数域=1（期望 1.57），实际斜率变成 1 → 速度 0~255 只映射到 reload 400~145（占空比 63%~100%）：**满速档永远到不了、低速端不可达**，还"能跑"（速度上限被压低而已，地面/水面测试发现不了）。同工程 GPS pDOP 变体：`/100` 写进 2 字节循环里做了两次（先 lo/100 再拼上 hi 又 /100）——跨迭代做最终换算。规矩：①凡"系数"一律浮点（`(float)arr/255`）或**先乘后除**（`arr*Speed/255` 注意溢出用 32 位中间量）；②任何换算/缩放/取符号放在**循环拼装完成后**一次做完，禁止循环体内做最终换算；③review 时把整数除法的商被当乘数用的行全部标出。

79. **PID 控制器 static/全局输出量遗留非零初值：上电即有控制量输出（USV 无人艇 outputPWM=130 实测）**：增量式 PID 的 `static float outputPWM = 130;` ——作者调试时留下的初值进了源码：上电第一拍偏差为零也直接输出 130（满量程一半），电机上电即半速窜一下再被反馈拉回。同类：滤波器历史值、积分器、PID last_bias 带非零初始化，都会让"开机瞬间"产生一个幽灵输出；调试期改过的初值忘了还原是高发路径。规矩：①控制器状态量（输出/积分/历史偏差/滤波历史）一律显式清零初始化；②上电序列加"输出安全态"：初始化后第一拍前显式把执行器置停（CCR=停转值）；③review 时 grep 所有 static/全局 的数值初始化，凡控制器状态量非零初值必问一句"为什么不是 0"。

80. **CAN 自动重传 × 上电无 ACK = 发送邮箱永久锁死（达妙机器人 NART 实测：tx=3 fail=4564 rx=0）**：bxCAN 默认"自动重传"（SPL `CAN_NART=DISABLE`）意味着一帧无 ACK 硬件就**永远重传、该邮箱永不释放**。安全设计偏偏要求上电默认给电机断电（防上电动件）→ 开机头几帧必然无人 ACK → 3 个发送邮箱全部锁死 → 之后所有 `CAN_Transmit` 返回 NoMailBox，现象="命令收到了、电机永远零应答"，且 CANERR 看 TEC 还在涨，极易误诊为波特率错。单独看每个设计都对（重传保可靠+断电保安全），组合起来锁死总线——"安全设计×协议特性"的组合陷阱。规矩：①控制类 CAN 默认 `CAN_NART=ENABLE`（失败即丢帧释放邮箱）+`CAN_ABOM=ENABLE`（离线自动恢复）；100Hz 控制丢一帧无碍；②需要重传的应用层自己做（序号+超时重发）；③上电"对端必然不在"的阶段（电源未开/模块启动慢）绝不能让自动重传开着裸发。

81. **SPL 的 CAN_Prescaler 语义与 TIM_Prescaler 相反：写 N 就是 N 分频，没有 +1（达妙机器人 1.5Mbps 实测）**：TIM 的 PSC 写 72 实际 73 分频（寄存器值、硬件 +1）；SPL `CAN_Init` 写 BTR.BRP 的是 (CAN_Prescaler-1)，硬件分频=BRP+1，**真实分频系数恰好=CAN_Prescaler 本身**。同一份代码里两套库两种语义：作者按 TIM 直觉写 CAN_Prescaler=2 想给 3 分频，实际 42M/2/14=1.5Mbps，比电机的 1Mbps 快 50%，电机根本解不出帧、零反馈（但总线有显性位跳变，还不算"死线"，排查更绕）。规矩：①改 CAN 波特率先手算 `baud = PCLK1/(Prescaler×(1+BS1+BS2))` 并注释算式；②CAN 与 TIM 的分频参数永远分开核对，不共享直觉；③波特率存疑时用"发一帧看 TEC/ACK 统计"快验（TEC 涨+无人 ACK=波特率不匹配的典型指纹）。

82. **函数指针回调注册式设计把 ISR 上下文移出静态检查视野（达妙机器人 can1_set_rx_callback 实测盲区）**：can1.c 提供 `can1_set_rx_callback(dm_can_rx_handler)`，CAN1_RX0_IRQHandler 里经函数指针调用——dm_motor.c 里的 `dm_can_rx_handler` **明明跑在中断上下文**，但单文件静态分析只见到"普通函数"，看不见注册链，于是其中的共享状态 `g_status`（ISR 写/任务读）不加 volatile 也零告警。该工程纪律本身极好（validator 30+ 工程首个零 VIOLATION），仍逃不过这一盲区——不是作者不守规矩，是回调模式天然把"谁在 ISR 里"的事实藏进了另一个文件。规矩：①注册式回调的函数按 ISR 纪律写死：FromISR API、无阻塞、共享数据 volatile，并在函数头注释"本函数运行于 XX 中断上下文（经 XXX 注册）"；②生成此类代码时在注册点与回调定义双侧加注释声明中断语境；③静态检查器对回调注册点建"该函数视为 ISR"标注（当前 validator 的已知边界，如实告知用户）。

83. **I2C 外设 CRC 使能后"写附校验、读不校验"：链路保护只做了一半（PackLink-BMS BQ769x0 实测）**：BQ76940 的 SYS_CTRL1=0x18（bit4 CRC_EN=1）后，写寄存器必须末尾附 CRC-8(poly 0x07, init 0x00, addr_w|reg|data)，实测代码写路径做对了（自动附第五字节），**读路径却从不校验回程 CRC**——I2C 总线被干扰时写有防护、读裸奔：增益/偏移/电压电流原始值全链路读数无完整性保障，坏数据直接进保护判断。为什么没炸：软 I2C 短走线 + 实验室环境误码率极低，CRC 形同虚设直到现场。规矩：①CRC 使能是双向契约：写附码就必须读验码（读到就 `crc8(addr_r|reg|data...)=recv` 校验，失败重读 N 次报 AFE_COMM 故障）；②要么两侧都做、要么干脆 CRC_EN=0 别留"半开"状态；③同类思路适用于一切"发送侧防护齐、接收侧裸奔"的校验设计（CAN 不开 ACK 检查、UART 不用奇偶校验却开了 CRC 应用层码等）。

84. **SPSC 环形队列的 volatile 粒度：索引 volatile + 缓冲区非 volatile 是正解，别误判也别误用（PackLink-BMS g_can_ctx validator 误报实例）**：ISR 写/任务读的单生产者单消费者环形队列，正确写法是**结构体整体不加 volatile、只把共享索引（head/tail）声明 volatile 成员**，缓冲区按"生产者只写 head 槽、消费者只读 tail 槽、槽位数据一经写入不再修改"原则免锁——这是教科书模式。validator 报"ISR 访问非 volatile 全局 g_can_ctx"是**粒度不足的误报**（只看结构体变量名、不追成员修饰符）；反过来人写代码时常见两个真坑：①把整个结构体 volatile 化（性能损失+语义错误，非共享成员也被拖累）；②索引忘了 volatile（编译器缓存寄存器导致消费者永远看不到新 head）。规矩：①SPSC 队列模板=volatile head/tail + 非volatile buffer + 生产者只动 head + 消费者只动 tail；②静态检查器遇"ISR 访问结构体"先追成员级 volatile 再定违规（validator 已知边界）；③满丢最旧策略（丢缓冲而非丢中断）适合"新数据优先"的日志/遥测流。

85. **模块自含 GPIO 初始化却不自含时钟使能：依赖"别人先开过同组时钟"的隐式顺序（PackLink-BMS PA8 wake 实测轻微违规）**：board_bq76940_gpio.c 里 `HAL_GPIO_Init(PA8)` 但全文件无 `__HAL_RCC_GPIOA_CLK_ENABLE()`——能跑是因为 main 的 MX_GPIO_Init 早把 GPIOA 时钟开了；这是**顺序耦合**：一旦该模块被单独移植/调用顺序变化（先 wake 后 MX_GPIO_Init），写寄存器直接无声失效（时钟没开的 GPIO 写操作=静默丢弃，连 HardFault 都没有）。HAL 宏和 SPL 的 `RCC_APB2PeriphClockCmd` **重复调用幂等且近乎零开销**，自含才是免维护写法。规矩：①每个初始化 GPIO 的模块文件，同文件同函数内先开本组时钟（幂等可重复）；②code review 按文件查"GPIO_Init 有无配对时钟使能"，不依赖全工程调用顺序兜底；③生成驱动/板级文件时把时钟使能写进模块 init 第一行（validator 规则 6 已查单文件配对，跨文件依赖属已知边界）。

86. **状态机转移时忘重置计时器/计数器：残留值让下一态"瞬间达标"（MultiButton 1.0 真 bug 实例）**：MultiButton 1.0 的 REPEAT 态（连击后按住）降级回 PRESS 态时不清 ticks 和 repeat——残留的累计拍数在进入 PRESS 的第一拍就越过 LONG_TICKS 阈值，连击几次后按住会**立即误发 LONG_PRESS_START**（而不是等满 1 秒）。1.1.0 修复就是转移处两行 `ticks=0; repeat=0;`。这类 bug 的共性：单独测每个态都对（转移后慢慢等阈值），**只有"状态 A 累计→转 B→B 里也看同一计数器"的序列才炸**，上板手测极难覆盖，恰好是单元测试"电平序列+拍数快进"能廉价复现的（portable-lib-design.md §9/§10）。规矩：①状态机每条转移写"携带状态清单"——哪些变量带过去、哪些必须清零，两列对齐逐项确认（尤其计时器/计数器/去抖计数三类）；②凡两个态共用一个计数器，转移处默认清零、明确要保留才写"保留"注释；③节拍驱动状态机用 mock 注入+快进测试把跨态序列钉进回归（MultiButton 10 用例正是修完这个 bug 才补的）。

87. **上游库按"新版编译器"写死宏：ARMCC V5（__CC_ARM）被 __ARMCC_VERSION 判断漏掉（RT-Thread Nano components.c 实例）**：Nano 3.x 官方 components.c 用 `#ifdef __ARMCC_VERSION` 包裹自动入口（$Sub$$/$Super$$main）——那是 AC6 才定义的宏；Keil 默认 AC5 编译时这段全部被裁，入口挂接静默失效。MCUQuickStart 的修法是打两处补丁：`#if defined(__ARMCC_VERSION) || defined(__CC_ARM)`（入口段同款）。同文件另一坑：FinSH 组件源码用 C99（变长数组/声明混排），AC5 默认 C90 编不过——模板索性默认注释掉 FinSH 组。这是「库作者的编译器假设」家族：库在官方测试环境（新工具链）一切正常，落在主流旧工具链上无声降级。规矩：①引第三方库先 grep `__ARMCC_VERSION|__GNUC__|__clang__|__CC_ARM` 看编译器分支覆盖了谁，AC5 工程补 `__CC_ARM` 分支；②入口挂接/钩子类代码失效无编译错误，首次集成必须实测入口是否执行（断点/打印）；③组件裁剪默认保守（不用的组件不进工程），比"编译器不兼容炸一半"好排查。

88. **Cortex-M4F 开了 -mfpu 编译还不够：CPACR 运行时没人使能，首次浮点上下文切换直接 HardFault（RT-Thread board.c 防御实例）**：MCUQuickStart 的 Nano 板级模板 `rt_hw_board_init()` 第一行就是 `SCB->CPACR |= (3UL<<20)|(3UL<<22); __DSB();`，注释明说"M3 上 no-op、M4F 上 critical——prevents NOCP UsageFault→HardFault during first context switch"。机制：编译选项 `-mfpu=fpv4-sp-d16 -mfloat-abi=hard` 只让编译器**生成** FPU 指令；FPU 单元本身要运行时写 CPACR 使能才通电。CubeMX 路线 SystemInit() 默认开了（`SCB->CPACR |= ...` 在 system_stm32f4xx.c 里），所以 HAL 工程从来遇不到；**手写 SPL 轨/自研启动代码/RTOS 板级适配**漏了这行时，裸跑定点代码正常（根本没用 FPU 指令），一旦 RTOS 任务里出现浮点运算且触发上下文切换保存 FPU 寄存器（NOCP=未使能协处理器访问），UsageFault 升级 HardFault。症状特征：**"裸机浮点好好的，搬进 RTOS 任务就 HardFault，且总在切换后炸"**。规矩：①M4F 目标的手写 board init 显式置 CPACR 两行（幂等，CubeMX 已开也不冲突）；②排查此类 HardFault 先查 SCB->CFSR 的 NOCP 位（0x400 即 UsageFault 因协处理器禁用）；③与坑 61 成对记忆：61=编译开关没开（全软浮点性能损失），88=运行时使能没做（硬 fault）——两个开关都要对。

89. **废弃驱动文件仍在编译树：旧版引脚宏被"参考即错"（HUB75D 软件版 B2 写错实例）**：led32x64 点阵工程的 hub75d.c（软件位拆版，已被 DMA 版替代）里 B2 引脚宏写成 `PBout(4)`——与 OE 引脚**同一个脚**；现役 hub75d_dma_odr.c 头文件已修正 B2=PA4，但废弃文件未删、仍在编译树里参与构建。危害路径：后来者（或 Agent）grep "B2" 先命中的是旧文件，按旧宏接屏必错——**废弃代码不是无害的：它的宏/引脚/时序仍会被当作事实参考**。这与坑 46 家族（注释漂移）同源但更隐蔽：注释错了肉眼可查，"整个文件过期"没有任何标记。规矩：①被替代的实现要么移出编译树，要么文件头第一行加 `/* SUPERSEDED by xxx.c — 引脚/时序以新文件为准 */`；②沉淀/参考开源工程时先 grep 同名外设的多个实现文件，按 #include 关系确认现役者再抄；③两份驱动并存的工程，引脚表以 .ioc（CubeMX 工程）或原理图为权威，不以任何 .c 宏为权威。

90. **CubeMX"死初始化"：外设 init+NVIC 全配好但全工程无人启动（TIM4 实例）**：led32x64 时钟工程 main.c 调 `MX_TIM4_Init()`（PSC=700/Period=99/NVIC 5,0 都配好），但全工程没有任何 `HAL_TIM_Base_Start`、没有 ISR 消费者、没有 PWM 输出——纯粹是 CubeMX 里配了、代码生成后忘了用。危害：①审读者以为 TIM4 被占用，资源盘点出错；②NVIC 使能了一个永远不触发的中断，向量表审查多一条噪音；③配合坑 76 家族——死初始化的外设引脚若与他人冲突，同样零症状。与"死码"（编译了没人调用）互为镜像：死码是代码没人用，死初始化是**外设没人用但初始化在跑**。规矩：①CubeMX 生成后 diff 每个外设的 Init 调用与实际 Start/消费者，配而不用立即删（CubeMX 里去掉再生成，别手删 main.c 否则下次重生成又回来）；②沉淀工程时把"init 了但没 Start"的外设单独列出——它们要么是半成品功能要么是遗忘，都不是可参考的用法。

91. **跨文件 ISR 共享数据：extern 声明不带 volatile，单文件静态分析原理性失明（g_rgbScan 实例）**：led32x64 工程的显示位图 `g_rgbScan` 在 display_scan_task.c:29 定义（**非 volatile**），DISP_ScanTask 线程写、hub75d_dma_odr.c 的 TIM2 ISR 读（经 `extern struct RgbType g_rgbScan;` 引入）。validator 跑该工程 29 文件 0 VIOLATION——不是漏报失误，是**原理性盲区**：单文件分析只看得见 extern 声明（声明处无 volatile 标记），看不见定义文件里它其实是个普通全局；EMBED MANIFEST 聚合检查覆盖引脚/向量冲突，volatile 语义仍在射程外。这个 bug 能长期存活的原因也典型：768B 结构体撕裂帧的实际症状只是"偶发一行颜色错一帧"，人眼几乎不可察觉。规矩：①**ISR 消费的数据，volatile 必须写在声明处**（头文件），让每个 include 它的文件都看见——写在定义处的 volatile 只保护本文件访问；②大对象 ISR 共享即使 volatile 也只解决可见性不解决撕裂——正确姿势是双缓冲+原子指针交换，或队列；③工程级审查时 grep 所有 ISR 函数体里出现的标识符，凡是 extern 的就追到定义文件核对 volatile（这是目前唯一可靠的机器辅助手段）。
92. **初始化竞态：外设 init 先于资源就绪**：症状=复位后立即触发中断即断言死循环/HardFault，跑起来后又一切正常。原因=外设 init 里就使能了中断，但 ISR 依赖的句柄/缓冲/标志在更晚的位置才就绪（本技能 templates/main_rtos_spl.c 自身就被外部审查抓出：key_init() 使能 EXTI0 在 xTaskCreate 赋值句柄之前，窗口期 vTaskNotifyGiveFromISR(NULL) 在 FreeRTOS 10.4+ 触发 configASSERT 死循环）。修法=ISR 对句柄做 NULL 守卫（防御任何早到中断，教学首选），或把中断使能挪到资源就绪之后；规矩=凡 ISR 引用的对象，其就绪顺序必须先于中断使能，生成代码时自查「这个中断最早什么时候可能来」。

93. **驱动越权调 CubeMX 生成函数（MX_I2C2_Init 内嵌在传感器 init 里）**：智能农业工程 sgp30.c 的 `sgp30_iic_init()` 自己调 `MX_I2C2_Init()`（CubeMX 生成的外设初始化函数被业务驱动内部调用了）。危害：①main.c 的标准序列里 MX 层 init 与业务 init 的职责边界被打穿，读 main.c 看不出 I2C2 已被初始化过；②若 main 也调（或未来有人补调）就**重复初始化**——多数外设幂等无害，但带状态的（F1 I2C 必须每次重置 CR1/PE）可能出时序怪象；③RTOS 化时 init 顺序重排，隐藏的依赖导致"I2C 在任务里被第二次初始化"型难查故障。规矩：①MX_xxx_Init 只属于 main/生成层，驱动 init 只做「假设外设已就绪」的业务配置（写寄存器/校准）；②驱动确需独占某外设时，在头文件注释声明依赖"要求调用方先 MX_I2Cx_Init"；③审查时 grep 用户代码里的 `MX_` 调用——出现在 main.c 之外都是味道。
94. **HAL_UART_Receive_IT 重挂写进 switch 的每个 case（漏一个 case 串口就断流）**：智能农业工程手动模式 `HAL_UART_RxCpltCallback` 里 `switch(data){ case 'l': ... HAL_UART_Receive_IT(&huart1,&data,1); break; case 'e': ... }`——重挂语句在**每个分支里重复**，且 default 分支没有。后果：收到任何 switch 没覆盖的字符时回调返回而不再重挂接收，**串口从此静默**（症状：发一个未定义命令后，手动模式整个失灵，复位才恢复）。这是单字节命令+中断接收模式的经典陷阱。规矩：①重挂统一写在回调出口（switch 之后、return 之前）恰好一次，任何分支都不单独负责；②或封装 `uart_rearm()` 函数，回调末行调用；③症状口诀"发了个没定义的命令，之后所有命令都没反应"直接定位此坑；④同类：坑 47 家族（命令表复制多份）+ 坑 68（ISR 里刷屏）在同一工程叠加出现——模板复制的工程，坑也按模板复制。

95. **对偶协议状态机两端手写复制漂移（MCU/ESP 双芯片私有协议）**：进阶版 WS2812 天气时钟——STM32 与 ESP-01S 之间一条 ASCII 私有协议（'S'+类型+数据+'P' / 'F'+数字串），两端各写一份收发状态机（ESP01S.C 的 ESP_reception vs ESP_01S.ino loop 的 'S' 分支），同协议两份代码在两次维护中各自漂移：①MCU 版超时计数 `u16 j;` **未初始化**（垃圾值起步，超时判定不可靠），ESP 版同款代码有 `j=0;`；②时间字段序错位——MCU 等收 8 字节按[0-1]=日[2-3]=时解析，ESP 只发 7 字节且顺序时分秒无日期，字节缺口+字段错位叠加；③时区换算跨日不进位。**功能表面正常**的唯一原因是 3 次重试+外部 RX8025T 旧值兜底——容错把协议层缺陷完全遮蔽了。规矩：①双芯片私有协议必须先写**权威协议表**（方向/字段/序/长/编码/超时逐项钉死）再两端对照实现；②同构代码跨端复制时，diff 审两份的差异点（本例 j 初始化差异一秒就能 grep 出来）；③留字节级回环测试（MCU 收到的序列与 ESP 发出的序列逐字节比对）；④「重试后就好了」的协议交互一律追根因——重试掩盖的往往是字节级协议错误。

96. **USB CDC 接收拼接 memcpy 长度用累加总值：第二包起越界读+写穿缓冲（spark-plan 实例）**：CubeMX 生成的 `CDC_Receive_FS` 里自己加的拼接逻辑——`uint32_t temp_len = usb_rx_len; ... usb_rx_len += *Len; memcpy(usb_rx_data+temp_len, Buf, usb_rx_len);`——memcpy 的第三个参数用了**累加后的总长度**而不是本包 `*Len`。首包（temp_len=0 时 usb_rx_len==*Len）侥幸正确；主循环没来得及消费、第二包到达时：`memcpy(usb_rx_data+N, Buf, N+M)` 会从 Buf 越界读 N+M 字节（Buf 只有 M 字节），N+M 超过缓冲尺寸时**写穿数组尾部**（本工程 usb_rx_data[512]）。潜伏条件=交互式小包+消费快（shell 一行几十字节），所以从未触发。正确写法：`memcpy(usb_rx_data+temp_len, Buf, *Len);`。根治：USB/串口接收一律环形缓冲（volatile head/tail 两索引），整段拼接+清零模型在中断频率不定时天然不安全。生成检查：grep 所有 `memcpy` 的长度参数是否与本包长度一致。参照 references/usb-msc-shell-hal.md §3。

97. **CubeMX get_fattime 默认返回 0：全部新文件时间戳=1980（FAT 时间零点）**：CubeMX 生成的 fatfs.c 里 `get_fattime(void)` USER 区留空 `return 0;`——FAT 目录项的时间字段全 0，Windows 资源管理器显示 1980/1/1 0:00；按修改时间排序、增量备份、日志轮转（按日期切文件）全部失真。这是「能跑项」：文件创建读写全正常，只有时间戳全错，很难被注意到。正确接法（RTC）：`return ((RTC_Year-1980)<<25) | (RTC_Month<<21) | (RTC_Day<<16) | (RTC_Hour<<11) | (RTC_Min<<5) | (RTC_Sec/2);`（FAT 时间 5 位年（1980 基准）+秒粒度 2 秒）。无 RTC 的板子至少返回一个固定合法值（如 2020 年某日）而非 0。生成检查：交付含 FatFS 时必须实现 get_fattime 并声明时间来源（RTC/固定值/NTP 同步）。

98. **对象化 API 半吊子：参数收对象指针、实现用全局单例（temp_ws2812 实例）**：spark-plan 工程的 ws2812.c 所有 API 签名都收 `p_ws2812 ws2812` 对象指针（`WS2812_SetPixel(&ws2812,...)` 看起来支持多实例灯带），但 `ws2812_Send_Data` 和 DMA 完成回调 `WS2812_TIM_PWM_PulseFinishedCallback` 里实际用的是文件级全局 `temp_ws2812`（Init 时顺手存的指针）——**多实例是 API 签名制造的假象**：第二个实例 Init 会把 temp 指向新对象，旧实例 Send 发的是新实例的帧。附带伤害：该指针 ISR（DMA 回调）与主循环共享但非 volatile（validator R3 抓到）。这类「半吊子对象化」在嵌入式驱动里极常见（省一个参数的诱惑）。规矩：①对象化要么全链（回调里经 htim->Parent 反查回对象，像 HAL 自己那样），要么干脆模块单例+函数不收指针（显式只有一个）；②检查法=grep 驱动 .c 里「文件级 static/全局指针 + API 又收对象参数」的组合，两者并存即味道；③ISR 路径上的对象指针必须 volatile 或经句柄反查。参照 references/usb-msc-shell-hal.md §8。

99. **崩溃黑盒死法：Error_Handler 一律 __disable_irq+while(1)，fault 现场零取证**：技能库 20+ 实测工程无一例外——CubeMX 全家（BMS/arm32_open/门禁/led 时钟/OV-Watch）的 `Error_Handler` 全是同款 `__disable_irq(); while(1);`；SPL 江协系连 handler 都只有 startup 弱符号 `HardFault_Handler PROC B . ENDP`（纯死循环）。崩溃后设备「无声死/无声复位」，哪条指令、什么 fault、什么地址全不知道——量产设备「跑着跑着死了」无法定位，是产品化最贵的一类故障。模板 `templates/hardfault_handler.c` 一步补齐（栈帧 R0-R3/R12/LR/PC/xPSR+CFSR/HFSR 逐位解码+BFAR/MMFAR+栈现场 16 word，零依赖单文件），配套解读速查表在 references/hardfault-forensics.md。两个接坑细节：①报告通道必须轮询型（fputc 查 TXE/RTT）——DMA/中断驱动的 printf 在 fault 上下文可能永远等不到完成事件，报告通道本身再 fault；②量产「复位带证据」方案：dump 缓冲放 NoInit RAM（启动文件 NOLOAD 段）+报告完再 NVIC_SystemReset，崩溃证据跨重启存活。生成检查：交付任何「会被部署现场运行」的固件，HardFault handler 不允许保持弱符号死循环或黑盒 Error_Handler。

100. **模板类代码不真编译 = 未验证（本仓库自证）**：v0.12.4 的 HardFault 模板连栽两次 arm-gcc——①注释块内嵌 `/* printf/RTT/LED */`，内层 `*/` 提前终止外层注释，余下中文说明变成裸代码（错误 `stray '\343' in program` + `expected identifier before '}' token`）；②自写 printf 封装 `hf_line(char *buf, int cap, const char *fmt, uint32_t a, uint32_t b, uint32_t c)` 固定 3 个整型参数，调用点实际传 2~5 个（含 `%s` 传字符串字面量）→ `too many arguments to function` / `指针传整型`。两个缺陷都逃过了"肉眼审查 + 本地只编别的文件"：没人编它，就等于没验过。规矩：①`templates/` 下每个文件必须进真实交叉编译 CI（本仓库 `tests/compile/build.sh` + `build.yml`，`arm-none-eabi-gcc -c -Wall -Wextra` 零警告）；②注释块内禁止再出现 `/*`、`*/` 组合（需要强调时用 `//` 行注释或直接省略）；③自写 printf/日志封装一律 `stdarg.h + vsnprintf` 变参，不做固定元数——调用点少传/多传参数在 x86 上也可能静默通过；④新增模板的同时更新 build.sh 目标计数，并在主机侧跑最快的验证路径（如 shell 模板的 gcc 单测 29 断言）。检查法：build.sh 输出 `N files compiled` 与 CI compile workflow 双绿。

101. **姿态黑盒家族：DMP/抄来的四元数→欧拉角输出错位，反馈闭环掩盖标签错误**：姿态是技能库里黑盒化最严重的领域——四轴飞控与 OV-Watch 全用 inv_mpu DMP（87K+57K 闭源库，坐标系/融合权重/零偏全在固件里），USV 的 Madgwick 移植公式全对但输出映射三级错位（Convert 里 fhi 取 roll 公式位、Loop 拿它当航向、初始化又当 yaw 语义）——滤波器把姿态拉到物理正确，贴错标签的角度照样被人拿去控制，实物上「能跑」。三个高发症状：①欧拉角与物理旋转对不上（约定/顺序错，45° 后全错）；②yaw 漂移当 bug 查一周（六轴 yaw 本来不可观，零偏积分是数学性质）；③缓慢倾倒当 IMU 坏了（陀螺零偏无人估计，ki=0 时稳态=asin(bias/kp)）。规矩：①白盒优先——templates/attitude_mahony.c（19 断言合成激励单测，零依赖）+ references/attitude-estimation-whitebox.md；②四元数→欧拉角一个函数写死（顺序/轴向进注释），不拆中间变量传递（USV 错位正是拆成三个名字后各贴各的标签）；③换装方向在输入端做轴重排，绝不在输出端凑对；④交付六轴方案必须声明「yaw 会漂」；⑤滤波器放采样任务不放数据就绪中断（软浮点一拍 600μs+，坑 68 翻版）。参照 references/attitude-estimation-whitebox.md §8/§10。

102. **AES-CBC 固件加密 IV 固定重用：同一密钥+同一 IV 加密两个镜像 = 明文 XOR 直泄漏**：stm32-secure-patching-bootloader 的 postbuild 每次**先删 iv.bin 再加密**（postbuild.sh 密钥准备段：`if [ -e "$iv" ]; then rm $iv; fi`），加密工具随机生成新 IV 写回文件供 pack 塞进被签名的镜像头——这是把「IV 每镜像唯一」做成流程强制而不是靠自觉。反面是一批真实事故模式：①把 IV 写死在代码/脚本里（最方便也最致命）——固件 v1 与 v2 明文前缀相同（启动代码/向量表占大头），CBC 首块密文直接 XOR 出 keystream 差分，向量表区域等于白送；②IV 固定+内容小改（差分升级的常态），攻击者连密文差分→明文差分都能恢复；③IV 随机但没进签名头——中间人篡改首块 IV 即可控解密后明文的第一块（CBC 的经典 IV 篡改攻击）。规矩：①IV/nonce 与密钥同级管理，每次加密新生成（os.urandom/硬件 RNG）；②IV 明文放头里没问题，但头必须在签名覆盖范围内（该体系 ECDSA 签头含 IV）；③打包脚本默认删旧 IV，注释写明为什么；④镜像长度补齐到 16 倍数再加密（该体系 pad 0xFF，明文 SHA256 在 pad 前算）。参照 references/ota-secure-patch-boot.md §4/§6。

103. **协议栈移植的空锁宏当装饰：模板里的 `CO_LOCK_*`/`*_ENTER_CRITICAL` 空展开是待填契约不是可选项**：CANopenNode 官方 CO_driver.h 把三对临界区宏（`CO_LOCK_CAN_SEND`/`CO_LOCK_EMCY`/`CO_LOCK_OD`）列为 target 必填契约——它们守护的是「CAN RX 中断、1ms 定时器中断、主循环」三个上下文共享的栈对象（CANtxCount、EMCY 计数、OD 变量）。Easy-Port 移植层全部空展开直接上板（NUCLEO-F303RE 演示通过）：低流量/无错误时一切正常，高流量或错误风暴时三上下文无互斥踩同一批状态——症状是「偶发通信错乱、抓不到复现」。这是移植带线程模型的库的通病：模板作者留空 = 「由移植者按目标填」，不是「可以不填」。规矩：①引入任何协议栈/RTOS 库，先 grep 它的锁面（`_LOCK`、`ENTER_CRITICAL`、`portENTER`、`mutex`）逐个确认有实现，空展开=移植未完成；②裸机填法=关对应中断源（RX 锁关 CAN 中断、OD 锁关 1ms 中断），RTOS 填法=mutex 或挂最高优先级；③把「锁宏清单+各自实现」写进交付文档（对应 references/canopen-node-porting.md §6 偏差表）；④验收用高压流量+人为注错（拔线/错误帧）跑并发场景。

104. **ISR 调用链上的发送忙等：SDO 回包把「等 CAN 发完」搬进优先级 0 的中断**：Easy-Port 的 `xCANTransmitMessage` 用 `while(HAL_CAN_IsTxMessagePending(&hcan, mailbox));` 无超时忙等，而它被 `CO_CANsend` 调用、`CO_CANsend` 又在 CAN RX ISR（`HAL_CAN_RxFifo0MsgPendingCallback → CO_CANinterrupt`，NVIC 优先级 0/0）的回调链上——收到一条 SDO 请求→栈在 ISR 里组回包→ISR 里忙等硬件发完。平时几微秒就过去；**bus-off 时（CubeMX 默认 AutoRetransmission=DISABLE，掉线后 TXRQ 永不完成）这个 while 成了优先级 0 中断里的死循环，整机冻结**，连看门狗若在中断里喂（坑 44）都救不回。这是坑 45（NRF Send 死等 IRQ）在 CAN 上的翻版，且加了「中断优先级天花板」放大器。规矩：①发送一律异步——裸机挂 TX 空中断续发/轮询发送队列，RTOS 从任务发；②**顺着回调链画调用图**：任何「收包处理」路径上不允许出现忙等/阻塞调用（含日志 printf、Flash 擦写）；③bus-off 必须有中断检测+软件恢复序列（重启外设重配），不能指望 AutoRetransmission；④中断优先级与最长 ISR 路径预算一起评审——优先级 0 意味着没有能打断它救场的代码。参照 references/canopen-node-porting.md §6/§8。

105. **空调试宏参数洗白：`#define DBG_MSG(...)` 无函数体，参数里的烂代码从不过编译**：STM32WB BLE 样例（abluethingincloud）错误日志参数里出现 `resultado`、`SUARTContexto.fechaHoraHandle`——别的（西班牙语）项目粘贴来的变量名，全工程零定义，C 语言里本该编译报错，却「能跑能发布」。机制：`dbg_trace.h` 在 CFG_DEBUG_TRACE_FULL/LIGHT 均为 0 时定义 `#define PRINT_MESG_DBG(...)`（空参数宏）→调试宏参数**不进预处理器语义检查**（未定义标识符/类型错误/悬空字段全免疫）→调试分支成为代码审查盲区。三重巧合才存活：作者复用 DIS 服务的调试开关（蹭别人的宏）+顶层 TRACE 关闭+空参数定义。这是坑 47（switch 贯穿）与坑 69（复制扩散）的近亲但机制独立——不是逻辑分支漏走，是编译器根本没看见。规矩：①空调试宏写成 `#define DBG(...) do{ if(0) printf(__VA_ARGS__); }while(0)`——类型检查保留、零运行时开销（IIFE 假分支惯用法）；②读第三方工程不能假设「能编译=所有代码正确」，调试宏参数是盲区，grep 宏定义确认 sink 再信分支里的代码；③自己的项目把「调试宏必须语义可检」写进 code review 清单。参照 references/ble-wb55-gatt-hal.md §9-1。

106. **能力协商前置链断裂：扩展 ATT/长包功能在 MTU 交换成功前调用=静默失败或截断**：STM32WB 扩展通知（509B）样例的调用链是「aci_att_exchange_mtu 协商 → Server_RX_MTU 提升 → 三段 aci_gatt_update_char_value_ext(offset/byte_count 与协商值联动)」，每一段的 byte_count=243 由协商 MTU 推导（247-4）——协商没发生（默认 ATT_MTU 23）时：扩展写拒绝/截断、分段尺寸全错，且多数栈不报显式错误码，上层只看到「数据怎么少了」。BLE/DLE/DMP/加密协商全是同族：**协商是功能的前置条件，不是可选项**，顺序颠倒的症状恰好是「静默性能退化」最难查。规矩：①生成任何「协商依赖」功能，把协商步骤放进初始化序列并校验返回的协商值；②协商值参与计算的地方（分段尺寸/缓冲尺寸）从变量推导，不写死常数（该样例写死 243 恰好配 247，MTU 换 517 就全错）；③功能失败先查「前置协商是否成功」再看功能本身；④把协商成功态做成模块内 bool 门，未协商直接走常规路径降级（<250B 常规通知）。参照 references/ble-wb55-gatt-hal.md §6。

107. **STOP 唤醒时钟恢复按家族分裂（L0/L4 有预声明位，F1/F4 醒来必落 HSI）**：L0/L4/L5/G0/WB 家族在 PWR 里有「STOP 唤醒时钟选择」位，睡前 `LL_RCC_SetClkAfterWakeFromStop(LL_RCC_STOP_WAKEUPCLOCK_HSI)` 一次写好，醒来硬件自动切目标时钟，软件零成本续跑。F1/F4 没有这个机制：STOP 醒来强制落 HSI，必须整个重跑 `SystemClock_Config()`（OV-Watch F411 实测如此，坑 65 的代价来源）。同一份睡眠代码跨家族移植时，醒后时钟恢复段不可照抄——移植 L0 工程到 F4 漏了重配时钟 = 醒来 PLL 没起、外设波特率全乱但"能跑"（HSI≈HSI 场景侥幸）。规矩：写 STOP 醒后代码前先查目标家族有没有 `SetClkAfterWakeFromStop`（有→写一行预声明；没有→把 SystemClock_Config 纳入唤醒序列）。

108. **睡眠态把超时账本挂在 SysTick 上=账本死了**：SysTick 时钟在 STOP 中停止：`HAL_GetTick()`/`HAL_Delay()` 的时间在睡眠中冻结，醒来后所有基于毫秒账本的超时判断跳变或永远不触发。电池节点的正解是双时钟：运行态 SysTick 1ms，睡眠态 LPTIM（LSI/LSE 源，STOP 中持续走）粗粒度累计（blues/note-stm32l0 实例：LPTIM1 TimeOut 模式 2s 一次 CompareMatch，`totalTimerMs += 2000`），等待/超时判断**只认睡眠账本**。附带代价要声明：超时粒度=LPTIM 周期（2s 量化）+LSI ±% 级漂移；换 LSE 得准秒级。规矩：进 STOP 的代码里禁止用 HAL_GetTick 计算跨睡眠的 deadline；睡眠节拍选「最粗可接受」——每多一次唤醒中断都是纯烧的能量。

109. **调试器连着测 STOP：永不入睡 + 电流表读数全废**：SWD/JTAG 时钟在深睡中挂起：调试器连接着 STOP 永远进不去（代码单步看着"正常"其实根本没睡），电流表测出的也是"调试态"数字而非电池态。M0 附加限制：CoreDebug->DHCSR 不存在，运行时无法检测调试器是否在线，只能编译期宏切换（blues/note-stm32l0 用 `#define DEBUGGING false`；M3/M4 可动态读 DHCSR C_DEBUGEN 位）。规矩：测功耗必拔调试器；看 STOP 用 LED 指示（灭=STOP、亮=运行），别用断点断在 EnterSTOP 前自我感动；交付低功耗代码时附编译期 DEBUG 开关并在说明里写明两种构建的电流差异。

110. **ISR↔线程交接用裸标志而非 RTOS 原语；跨文件共享时纪律检查必须工程级调用**：LwIP 三代样本对照实证——官方新式用 `osSemaphoreRelease/Wait`（FreeRTOS 信号量 API 本身线程安全，中断↔线程交接零负担）；野火裸机形用 `flag`（RxCpltCallback 写 int 非 volatile、main 循环读），且 flag 定义在 main.c、写入在 bsp_eth.c（extern）。**validator 实证**：单文件模式（只传 bsp_eth.c）对跨文件标志零报告——直觉会以为「工具看不见」，工程级模式（两文件一起传入）立刻命中并给出「定义于 ping_main.c」级报告（V1 双扫描按设计工作）。真坑是**调用方式**：逐文件单跑 validator=弱保证，跨文件共享的 ISR 标志、跨文件的时钟使能全部漏检；工程级一次传全才是强保证。工程规矩：①ISR 共享标志定义与 ISR 访问同文件（或集中共享头+全 volatile）；②纪律检查永远工程级调用（--dir 或全文件列表）；③RTOS 形态一律信号量/队列，裸标志出现即是味道。参照 references/lwip-ethernet-hal.md §4/§7/§8。

111. **HAL ETH 驱动新旧 API 世代差：网上海量教程是旧式，混代必炸**：同一颗 MAC 两代驱动接口——旧式（HAL F4 1.x/CubeMX 老版，野火教程全系）：`HAL_ETH_TransmitFrame`+`HAL_ETH_GetReceivedFrame`+`heth.RxFrameInfos`+`HAL_ETH_DMATxDescListInit`+复制式收发（静态 `Rx_Buff[N][SZ]` 二维池+memcpy）；新式（现役 HAL，官方 CubeF4 例程）：`ETH_TxPacketConfig`+`HAL_ETH_Transmit_IT`+`HAL_ETH_ReadData`+`HAL_ETH_ReleaseTxPacket`+零拷贝（LWIP_MEMPOOL_DECLARE 私有池+pbuf_custom）。两代结构体字段、回调集（新式多了 RxAllocateCallback/错误码 HAL_ETH_ERROR_BUSY）、MspInit 里时钟宏全部不同——**按新教程抄 ethernetif、按老工程配 CubeMX（或反之）混代，轻则编译类型错，重则链接缺符号/收包无声丢**。生成前先认世代：看工程 HAL 版本里 `stm32f4xx_hal_eth.h` 有无 `ETH_TxPacketConfig`（有=新式）。老工程升级 HAL 不如整体换 ethernetif.c（新式是官方推荐+可零拷贝提速）。参照 references/lwip-ethernet-hal.md §1/§2/§3。

112. **静态检查的「句柄类」误报判读：句柄指针被 ISR 访问≠共享数据竞争**：validator R3（ISR 访非 volatile 须 volatile）对 `osSemaphoreId`/`ETH_HandleTypeDef*`/`htim` 这类**句柄指针**天然保守误报——句柄只在初始化（单线程阶段）写入、之后只读，指向的内核/外设对象由 API 自身保证并发安全（`osSemaphoreRelease`、`HAL_TIM_IRQHandler` 的实现本身就是线程/中断安全设计）。真正需要 volatile 的是**数据本体跨上下文读写**（坑 110 的 flag、官方 LwIP 例程的 `RxAllocStatus` 池耗尽标志——同为 R3 命中，一条误报一条真坑）。判读法：R3 命中后先看变量类型——句柄指针（osXxxId/XX_HandleTypeDef*/xQueueHandle）→按 API 语义放行并在报告注明；数据值（uint8_t/int/结构体实例）→真隐患必修。这不能自动化（需要 API 语义知识），所以 R3 误报是有意保守：宁可人工判一次句柄，不可放过一个真标志。参照 references/lwip-ethernet-hal.md §8。


113. **RTT「零侵入」的隐含前提：LOCK 档位盖不住的 ISR 写 RTT = WrOff 竞态坏缓冲**：SEGGER RTT 官方 LOCK 对 M3/M4/M7 用 BASEPRI=0x20（对齐 FreeRTOS configMAX_SYSCALL_INTERRUPT_PRIORITY），只屏蔽优先级数值 ≥0x20 的中断。若你把高速 ISR 配成更高逻辑优先级（数值 <0x20）且它也打日志，LOCK 挡不住多写者——两个上下文同时推进 WrOff，环形缓冲数据互相踩踏，J-Link 端看到乱码/丢帧，且**现象是偶发的**（大多数时候两个写者不同时进临界区）。「printf 不卡了」不等于「并发安全了」。核对动作：枚举所有写 RTT 的 ISR 的 NVIC 数值全部 ≥ BASEPRI；或该 ISR 里只置标志、任务态统一输出（ISR 纪律正解，参照 references/isr-and-concurrency-rules.md）。读码实证见 references/rtt-logger-porting.md §5。
114. **printf 重定向钩子选错工具链文件 = printf 死活不出 RTT**：Syscalls 文件按工具链四选一（GCC=_write+newlib 可重入 _write_r、Keil=fputc 或 MDK RTE 勾 Compiler→I/O→STDOUT(user)、IAR/SES 各有对应）。armclang 也定义 __GNUC__，官方靠 __ARMCC_VERSION 排除——把 GCC 版文件塞进 MDK 工程（或反之）编译可能过、输出永远不出现，因为你的 libc 实际走的是另一个钩子。症状定位法：在钩子函数里打断点/翻转 GPIO 确认是否被调；没被调=钩子错了（工具链层），被调但不显示=RTT Viewer 通道/连接层。dbger.h 注释同证（MDK 必须勾 RTE STDOUT）。参照 references/rtt-logger-porting.md §7。