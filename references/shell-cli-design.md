# 最小串口命令终端（Shell）设计 —— 零依赖单文件模板

> 配套模板：[templates/shell.c](../templates/shell.c) / [templates/shell.h](../templates/shell.h)
> 主机单测：[tests/shell/test_shell.c](../tests/shell/test_shell.c)（29 条断言，gcc 真跑）
> 交叉编译：`tests/compile/build.sh` 用 arm-none-eabi-gcc `-Wall -Wextra` 零警告
>
> **什么时候读**：要给工程加串口命令调试入口（点灯测试、参数读写、状态打印、WS2812 画点），
> 但不想引入第三方库、不想复制粘不动的巨型 shell 时。

---

## 1. 选型：五种"调试入口"的取舍

| 方案 | 代码量 | 上手成本 | 能做什么 | 不适合 |
|---|---|---|---|---|
| 纯 printf 打点 | 0 | 最低 | 单向状态输出 | 交互查询、参数修改（要重烧） |
| **本模板（最小 shell）** | ~420 行 C + 100 行头 | 三行集成 | 行编辑、参数查询/修改、跑测试命令 | 历史/补全/光标移动/子命令树 |
| LetterShell v3 | ~3000 行 + cfg | 移植三件套 | 段导出命令、Log 伴生、彩色输出、历史 | 只想加 5 条命令的小工程（重） |
| FreeRTOS+CLI | ~800 行 + 任务 | 中 | 命令表 + IO 重定向回调 | 裸机工程（依赖 RTOS） |
| 自研大杂烩（工程里现写的） | 几百~几千 | 不可控 | 看作者心情 | 几乎没有测试，行编辑边界全是 bug |

**结论**：命令 ≤ 20 条、只需要"敲一行执行一条"的场景，本模板够用；
需要历史/补全/子命令/彩色日志时直接上 LetterShell（移植见 [usb-msc-shell-hal.md](usb-msc-shell-hal.md) §4），不要在最小模板上无限加功能。

## 2. 分层与并发模型（最重要的一节）

```
UART RX 中断 / HAL_UART_RxCpltCallback / DMA空闲回调     主循环 或 RTOS 任务
──────────────────────────────────────────────      ──────────────────────
shell_feed_isr(&sh, buf, n)                            shell_poll(&sh)
   ↓ 只写 rx[head & mask]，head++                        ↓ 只读 rx[tail & mask]，tail++
   ↓ 不做任何解析（无 strcmp/无 malloc/无 printf）        ↓ 行编辑状态机
   ↓ 缓冲满：丢新字节，rx_dropped++                       ↓ 收到 \r → shell_exec
                                                    ↓ 分词（原地打 NUL）
                                                    ↓ 命令表线性查找 → handler
```

三条铁律（违反任意一条都会在真实工程里炸）：

1. **中断只搬字节**。ISR 里不做分词、不行字符串查找、不调用户 handler——中断里跑不可控代码就是把系统时序交给用户命令。
   对照坑 68（串口 ISR 里刷屏导致丢字节）与坑 94（重挂遗漏导致串口静默）。
2. **解析与执行在主循环上下文**。handler 允许阻塞（延时、Flash 擦写、慢速外设操作），因为它不在中断里。
3. **单生产者单消费者**。一个实例只允许「一个中断写 + 一个上下文读」（见坑 84 的 SPSC 写法）；多任务共享同一个 shell 必须外部加锁，或干脆一个串口一个 shell 实例。

缓冲区：`SHELL_RX_RING` 默认 128 B、必须是 2 的幂（`& (n-1)` 掩码）；默认配置整体 RAM 约 350 B（F103C8T6 可忽略）。

## 3. API 与集成

```c
/* 命令表：静态存储期，不拷贝 */
static int cmd_led(int argc, char **argv);
static const shell_cmd_t k_cmds[] = {
    { "led",  "led <0|1>  set LED", cmd_led },
    { "info", "print build info",   cmd_info },
};

shell_t sh;                                   /* 全局或静态，勿放栈上 */

shell_init(&sh, k_cmds, sizeof k_cmds / sizeof k_cmds[0]);   /* ① 初始化 */

/* ② 串口接收回调（ISR 上下文） */
void USART1_IRQHandler(void) { ... shell_feed_isr(&sh, &rx_byte, 1); }

/* ③ 主循环 */
while (1) { shell_poll(&sh); }
```

FreeRTOS 轨：①同样初始化；②串口回调里 `shell_feed_isr`；③建任务循环 `shell_poll(&sh); vTaskDelay(pdMS_TO_TICKS(5));`
（任务栈 256 字足够——模板无递归、无大局部数组）。

USB CDC 轨：把 `CDC_Receive_FS` 的 `Buf/*Len` 直接喂 `shell_feed_isr`（**不要**照抄拼接缓冲写法，见坑 96）；发送侧 `shell_write` 覆盖为 `CDC_Transmit_FS`，注意 `TxState != 0` 时返回 BUSY 要处理。

一次性初始化顺序：先把 `shell_init` 放在串口初始化之后、开中断之前——否则早期到达的字节没有实例可写（对照坑 92 初始化竞态）。

## 4. 行编辑规则（模板已实现，逐条可测）

| 输入 | 行为 |
|---|---|
| 可打印 ASCII `0x20–0x7E` | 追加到行缓冲并**本地回显**（远端终端才能看见自己敲的字） |
| 退格 `0x08` / `0x7F` | 删一个字符并输出 `"\b \b"`（屏上擦除） |
| `\r` | 回显 `\r\n` → 执行命令 |
| `\n` | 若紧跟 `\r` 则吞掉（处理 `\r\n` 终端，避免空行重复执行）；单独出现按回车处理 |
| `ESC [ A/B/C/D`、`ESC O A` 等 | 整段吞掉（方向键/Delete）。**不做历史与光标移动**——这是和 LetterShell 的分界线 |
| 超长行（≥ `SHELL_LINE_MAX-1`） | 本行后续字符全部丢弃，回车时提示 `line too long, discarded` 并复位——**不截断执行**（截断会把半条命令当真命令跑） |
| 其它控制字符（含 Ctrl-C） | 忽略。最小版无"取消当前行" |

设计取舍：不做行内光标插入（要维护光标位置 + 屏幕重绘）；不做历史（要额外 4×96 B 和方向键状态机）。
需要这些时换 LetterShell，不要在这里加——最小模板的价值就是"一眼看完、零依赖、可测"。

## 5. 分词与参数

- 分隔符：空格与 Tab；**原地把分隔符改成 `\0`**，`argv[i]` 指向行缓冲内部（零拷贝）。
- 参数上限 `SHELL_MAX_ARGS`（含 `argv[0]`=命令名，默认 8）。超限时**整条拒绝**并提示，不截断执行。
- 引号/转义**不支持**（`echo "a b"` 会得到两个参数）。参数带空格是 shell 的优先级功能，需要时用 `%20` 之类编码或换 LetterShell。
- 空行、纯空白行：什么都不做，不报错。
- 命令名精确匹配、区分大小写；找不到时提示 `unknown command: X (try 'help')`。

## 6. 输出通道

`shell_write(const char *data, unsigned int len)` 是**弱符号**，默认黑洞（不覆盖就永远没有输出——这比默认 printf 到某个神秘串口好排查）：

```c
/* SPL 轮询版 */
void shell_write(const char *d, unsigned int n)
{
    unsigned int i;
    for (i = 0; i < n; i++) {
        while ((USART1->SR & USART_FLAG_TXE) == 0) { }
        USART1->DR = (uint8_t)d[i];
    }
}
```

- 必须**不依赖中断/DMA 完成事件**：shell 可能在故障现场被调用（与 [hardfault-forensics.md](hardfault-forensics.md) §7 同一条纪律），也可能被用户在中断里间接触发。
- `shell_printf` 用固定 128 B 静态缓冲 + `vsnprintf`，**非可重入**：单任务上下文使用没问题；多任务并发打印需外部锁或用 `osMutex` 包一层。
- handler 里直接 `shell_printf` 即可；返回值非 0 会自动回显 `[rc=N]`（调试状态码很方便）。

## 7. 写一条命令的最小套路

```c
static int cmd_led(int argc, char **argv)
{
    int on;
    if (argc != 2) { shell_puts("usage: led <0|1>\r\n"); return -1; }
    if (!shell_atoi(argv[1], &on)) { shell_puts("bad number\r\n"); return -1; }
    GPIO_WriteBit(GPIOC, GPIO_Pin_13, on ? Bit_RESET : Bit_SET);  /* 低电平点亮 */
    shell_printf("led=%d\r\n", on ? 1 : 0);
    return 0;
}
```

数值解析小工具：

- `shell_atoi("‑42")` → `-42`（十进制，带正负号）
- `shell_atou32("0x1F")` → `31`（自动识别 `0x` 十六进制，适合寄存器地址/位掩码）

**handler 纪律**：
- 不要 `while(1)`（除非是明确的测试命令且注释说明）；
- 长耗时命令（Flash 擦写/AT 指令）先打印"开始"再执行，避免用户以为卡死；
- 不要在 handler 里调用依赖中断的服务（DMA 发送/`HAL_Delay` 在 RTOS 里等价于让出），需要就打印状态后立即返回；
- handler 返回值 = 0 成功 / 非 0 失败码（自动回显）。

## 8. 边界与扩展点

| 需求 | 本模板 | 升级路径 |
|---|---|---|
| 方向键历史 | ✗（吞掉方向键） | LetterShell（`SHELL_USING_HISTORY`） |
| Tab 补全 | ✗ | LetterShell |
| 引号/转义参数 | ✗ | LetterShell 或自己做分词 |
| 子命令树（`motor speed 100`） | ✗ | 在 handler 里再分派一级（模板给的是单层表） |
| 段导出命令（写函数即命令） | ✗ | LetterShell `SHELL_EXPORT_CMD`（链接器段收集） |
| 彩色日志 | ✗ | 直接输出 ANSI 序列即可（模板不管颜色，`shell_puts("\x1b[31m...")` 就能上色） |
| 多串口 | ✓ 多实例（每串口一个 `shell_t`） | 输出通道是全局弱符号——多串口要改造成 per-instance 回调（`shell_t` 加 `write` 函数指针，10 行改动） |

## 9. 验证与生成检查单

### 验证状态（诚实声明）

- 主机单测：`gcc -std=c99 -Wall -Wextra` 零警告，**29 条断言全过**（行编辑/退格/CRLF/ESC/超长/分词上限/未知命令/返回值回显/数值解析/分片喂入/环形缓冲溢出恢复/help 列表/空行）。
- 交叉编译：`tests/compile/build.sh` 用 arm-none-eabi-gcc `-mcpu=cortex-m3 -mthumb -std=gnu99 -Wall` 编译 `shell.c` 通过（CI 每次 push 跑）。
- **未做的验证**：真机串口在线调试（需要板子）；多任务并发打印（需要锁，见 §6）；USB CDC 路径（取决于上层协议栈）。

### 生成检查单（交付含 shell 的工程时逐条过）

1. `shell_feed_isr` 只在中断/回调里调用，**没有**任何解析代码在中断里（对照坑 68/94）。
2. `shell_poll` 在主循环/任务里，且任务栈 ≥ 256 字、优先级不高于控制任务。
3. `shell_write` 已覆盖为轮询实现（不是 `printf` 直连、不依赖 DMA 完成事件）。
4. 命令表是 `static const`（不是栈上临时数组——shell 保存指针，函数退出后表就没了）。
5. 每条命令都有 `usage:` 提示，参数个数先判再解析。
6. 有副作用的命令（写 Flash/改配置）成功后打印确认，失败返回非 0。
7. `SHELL_LINE_MAX` ≥ 最长命令行长度的 1.5 倍；`SHELL_RX_RING` 是 2 的幂且 ≥ 64。
8. 若工程同时用 HardFault 模板：`shell_write` 与 `hardfault_report` 是同一个轮询发送函数最好（崩溃现场也能打印）。

### validator 记录

- `templates/shell.c`：`validate_generated.py` PASS 0V0W（模板本身无 ISR、无阻塞等待）。
- 常见误报提醒：工程里的 `USART1_IRQHandler` 调 `shell_feed_isr` 会被 R1/R3 检查——如果 `rx` 缓冲是 `static` 在文件内则无告警；若使用全局结构体，`rx_head/rx_tail` 必须是 `volatile`（模板已如此）。
