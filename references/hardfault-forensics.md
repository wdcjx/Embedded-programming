# HardFault 取证：崩溃了，先别猜

> 来源：知识缺口盘点（用户 m06787 第一梯队第 3 项「HardFault 取证」）。寄存器语义出自
> ARMv7-M Architecture Reference Manual (DDI0403E) B1.5/B3；模板
> [templates/hardfault_handler.c](../templates/hardfault_handler.c) 经 arm-gcc 真编验证
> （tests/compile/build.sh）。**编译级验证 ≠ 真机崩溃现场验证**，样本工程中尚无
> 真实崩溃记录回溯（如实声明）。

## 1. 为什么需要：20+ 实测工程的崩溃现状（反面考古）

| 工程家族 | 崩溃时行为 | 信息量 |
|---|---|---|
| CubeMX 全家（BMS/arm32_open/课设门禁/led 时钟/OV-Watch…） | `Error_Handler(){ __disable_irq(); while(1); }` | **零**——灯灭了/屏死了，不知道为什么 |
| SPL 江协系（遥控/飞控/平衡车/加热台/桌宠/进阶版…） | startup 里 `HardFault_Handler PROC B . ENDP` 弱符号死循环 | **零**——挂调试器才知道停在 HardFault，量产无解 |
| 少数工程（bus-analyzer） | `Error_Handler=__disable_irq+while(1)` + assert 检查 | 半个——只有 HAL 返回错，无 fault 现场 |

结论：技能库 20+ 实测工程**没有一个在崩溃后能说出「哪条指令、什么原因」**。量产设备
「跑着跑着死了/复位了」无法定位，这是产品化最贵的一类故障。模板的使命：崩溃瞬间
把架构定义的全部现场吐出来，再死。

## 2. fault 家族与「升格」机制（读 FORCED 位的前提）

Cortex-M 异常分层：**HardFault 永远使能**；MemManage/BusFault/UsageFault 三个可配置
fault 默认**未使能**（SHCSR.0xE000ED24 的 MEMFAULTENA/BUSFAULTENA/USGFAULTENA=0）——
所以现实中除 NMI 外的几乎所有崩溃都汇入 HardFault。

```
任何可配置 fault（未使能）──升格──> HardFault（HFSR.FORCED=1）
```

**读报告第一件事看 HFSR.FORGED/FORCED**：=1 说明原始是 Mem/Bus/Usage fault——往下看
CFSR 分段位才知道真因；=0 是向量表读错（VTOR 配飞）或调试事件。

> 工程建议：main 初始化末尾使能三个分 fault（SHCSR |= 0x7<<16，并给它们各留空
> handler），HardFault 升格路径仍兜底——分 fault handler 里 fault 未消失前会反复
> 进，语义更细，但调试期多一层跳转。初阶直接只用本模板即可。

## 3. 异常压栈帧解剖（模板输出前两行的来历）

进 HardFault 时硬件自动压 8 字到「当前栈」（DDI0403E B1.5.5，顺序固定）：

```
frame[7] xPSR     frame[3] R3
frame[6] PC   <-— 出错指令地址（精确类 fault）     frame[2] R2
frame[5] LR                                        frame[1] R1
frame[4] R12                                       frame[0] R0
```

**哪张栈**：入口 LR（=EXC_RETURN）bit2 为 1 → 帧在 PSP（线程/任务栈，RTOS 下最常见）；
0 → 在 MSP（主栈/中断里崩）。模板的 asm 入口就做这一件事：

```c
__asm volatile("tst lr,#4; ite eq; mrseq r0,msp; mrsne r0,psp; mov r1,lr; b hardfault_capture_c");
```

`frame[6]` 的 PC 是**回溯的锚点**：栈溢出类它本身就是证据；野跳转类它是跳转
目标（配合 LR=跳转来源）。

## 4. CFSR 速查表：报告里每个 UFSR/BFSR/MMFSR 位 → 常见代码根因

### UsageFault（CFSR 高 16 位）——指令执行层面
| 位 | 名称 | 八成是这种代码 |
|---|---|---|
| 0 | UNDEFINSTR | 跳进数据区/Flash 被中途擦了/函数指针表越界取到数据当指令 |
| 1 | INVSTATE | **函数指针没 `\|1`**（Thumb 地址必须奇数）/`((void(*)())buf)()` 跳 RAM 数据 |
| 2 | INVPC | 异常返回时手工伪造 EXC_RETURN |
| 3 | NOCP | F1（无 FPU）上出现 VMOV 等浮点指令：**库被链接成硬浮点版**（对照坑 70 软浮点镜像问题） |
| 4 | STKOF | 入栈溢出：**任务栈太小/ISR 嵌套过深/大局部数组**（坑 78 家族；对照 W25QXX 4KB 栈缓冲） |
| 5 | UNALIGNED | `uint32_t*` 强转指向奇地址/手算 struct 偏移错/`__packed` 缺失 |
| 8 | DIVBYZERO | 整数除零（默认**不触发**，只报 UNDEFINSTR 路径；除非 DIV_0_TRP=1） |

### BusFault（CFSR 中 8 位）——访存层面（+BFAR）
| 位 | 名称 | 八成是这种代码 |
|---|---|---|
| 0 | IBUSERR | 取指总线错：XN 区执行/Flash 擦写期间取指 |
| 1 | PRECISERR | 精确数据错：**野指针解引用**（BFAR=那个错地址，PC=出错指令——两条都有） |
| 2 | IMPRECISERR | 非精确：写缓冲延迟报告，现场已漂移（外设区写时钟未开：对照坑 85 GPIO 先时钟后用） |
| 3 | UNSTKERR | 出栈错：**栈被写坏**（数组越界反向踩到栈/DMA 写穿） |
| 4 | STKERR | 压栈错：SP 本身非法（SP 被踩/栈指针算术错） |
| 7 | BFARVALID | =1 时 **BFAR=非法访问目标地址**（最值钱的一行） |

### MemManage（CFSR 低 8 位）——MPU 权限层面
F1/F4 裸奔工程无 MPU 配置时几乎不出现；出现即 MPU 配错（对照 OV-Watch FPU/CubeMX
缺省）。MMARVALID=1 时 MMFAR=非法地址。

## 5. 模板接入（三步）

1. `templates/hardfault_handler.c` 直接进工程（强符号覆盖 startup 弱符号）。
2. 实现 `hardfault_report()`（覆盖弱符号，逐行收报告）：
   - `fputc` 轮询版 printf（江协/正点原子系）——**安全**（每字节查 TXE）
   - SEGGER RTT——安全（无中断、RAM 环形缓冲）
   - DMA 发送/RTOS 队列 printf——**危险**：fault 时中断可能已死/队列已满，
     报告通道本身会再 fault（详见 §7）
3. 崩溃后照 §6 工作流解读。

## 6. 报告解读工作流（5 分钟定位一条崩溃）

```
1. PC=0x0800XXXX（frame[6]）        <- 出错指令
2. 放到 addr2line / Keil 反汇编窗口  -> 源码行号
   $ arm-none-eabi-addr2line -e app.elf -f -i 0x08001234
3. PRECISERR + BFAR=0x00000000      -> 解引用了空指针（在 PC 那行找 *ptr）
   PRECISERR + BFAR=0x20000XXX      -> 栈/数组越界地址，查属于哪个缓冲
   STKOF / STKERR                   -> 栈问题：看 EXC_RET 判哪张栈，任务栈就查该任务
   INVSTATE                         -> 找函数指针赋值处，补 |1 或查跳转表越界
4. stack[-8..+8] 的 16 个 word      -> 对照 map：值落在 .text 的是返回地址链
   （PC 起手动回溯：MSYS 栈无 fp 时这是唯一线索）
```

## 7. fault 上下文的打印纪律（通道选择）

- fault 里全局中断**不一定关**（HardFault 优先级 -1，多数 IRQ 被压制但同/更高优先级
  NMI/其他 HardFault 可重入）；printf 若依赖「发送完成中断」（DMA/TX 空 IE），
  可能永远等不到 → **报告必须走轮询通道**。
- 模板把每行报告塞 96B 行缓冲逐行 `hardfault_report()`，弱符号默认黑洞——就是逼
  接入者显式选通道。
- `bkpt 0` 在无调试器时被硬件忽略（不是停机），有调试器时先断在这——现场在寄存器
  和栈里完好。

## 8. 死法二选一（产品策略）

| 策略 | 做法 | 适用 |
|---|---|---|
| 停机保现场 | 模板默认：`bkpt`+死循环 | 开发期/调试器在线；看门狗开着会被 IWDG 复位——现场丢 |
| 复位带证据 | dump 缓冲放 **NoInit RAM**（不被启动代码清零）+ 先报告再 `NVIC_SystemReset()` | 量产：崩→重启→首屏打「上次崩溃 PC=…」；RAM 不清零需启动文件配合（Keil: scatter file 把 dump 段设 NOLOAD） |

## 9. 生成检查单（Agent 产出含本模板时逐条自检）

1. `hardfault_report()` 是否已由用户通道实现？报告通道是否轮询型？
2. 是否误用 DMA/中断 printf 作报告通道（§7 红线）？
3. RTOS 工程：PSP 帧已由模板自动判——但任务栈溢出（STKOF）要提示任务栈尺寸；
   需要指出「最小可行栈=模板无大局部」。
4. 量产策略是否二选一并向用户说明（§8）？
5. 使能分 fault（SHCSR |= 0x7<<16）是可选项，默认不开（初阶少一层跳转）。
6. 编译验证依赖 CI（tests/compile/build.sh 第 4 个目标）；交付时说明「编译级
   验证，寄存器语义出自 DDI0403E，无真机崩溃现场回溯样本」。

## validator 记录

`validate_generated.py --density md templates/hardfault_handler.c` → PASS 0V0W。
模板手写寄存器地址（volatile 直指 0xE000ED28 等）而非 SCB 宏——**零依赖**是设计
目标（不 include 任何设备头，SPL/HAL/任何工具链通吃），也是它能进 build.sh 无 -I
编译的原因。R3（ISR 共享 volatile）不触发：HardFault_Handler 无 IRQHandler 尾缀
且文件内无跨上下文共享变量（fault 后是单线程上下文）。
