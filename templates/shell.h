/**
 ******************************************************************************
 * @file    shell.h
 * @brief   最小串口命令终端（Shell）模板 —— 零依赖单文件，裸机/RTOS 通用
 *
 * 设计目标：一晚上能看懂、两行代码能接上、编译后 < 3KB。
 * 不做：行内光标移动、命令历史、Tab 补全、引号转义、子命令树
 *       —— 需要这些时换 LetterShell（见 references/usb-msc-shell-hal.md §4）。
 *
 * 调用链（关键：解析与执行永远在主循环/任务上下文，ISR 只搬字节）：
 *
 *   UART RX 中断/DMA空闲回调         主循环 / RTOS 任务
 *   -------------------------        -------------------
 *   shell_feed_isr(&sh, buf, len) -> 环形缓冲(RAM) -> shell_poll(&sh)
 *                                                      |-> 行编辑(退格/CR/LF/ESC)
 *                                                      |-> 空白分词 -> argv[]
 *                                                      `-> 命令表查找 -> handler
 *
 * 集成三行（裸机）：
 *   shell_t sh;  shell_init(&sh, cmds, N);      // main 初始化
 *   // USART1_IRQ / HAL_UART_RxCpltCallback:  shell_feed_isr(&sh, rx, 1);
 *   while (1) { shell_poll(&sh); }              // 主循环
 *
 * 集成三行（FreeRTOS）：
 *   shell_init(&sh, cmds, N);
 *   // 串口回调：shell_feed_isr(&sh, rx, 1);
 *   xTaskCreate(shell_task, "sh", 256, &sh, 1, NULL);   // 循环 shell_poll + osDelay(5)
 *
 * 输出通道：覆盖弱符号 shell_write（默认黑洞）。例如轮询串口：
 *   void shell_write(const char *d, unsigned int n)
 *   { for (unsigned int i = 0; i < n; i++) { while (!(USART1->SR & USART_FLAG_TXE)); USART1->DR = (uint8_t)d[i]; } }
 *
 * 验证：tests/shell/test_shell.c 主机单测（gcc 真跑）+ tests/compile/build.sh
 *       arm-none-eabi-gcc 真编；不是「看着对」，是编过 + 跑过。
 ******************************************************************************
 */
#ifndef SHELL_H
#define SHELL_H

#include <stdint.h>

/* ---- 可配置项：在包含本头文件之前 #define 覆盖 ---- */
#ifndef SHELL_LINE_MAX
#define SHELL_LINE_MAX   96    /* 单行最大字符数（不含结尾 0）；超长整行丢弃 */
#endif
#ifndef SHELL_MAX_ARGS
#define SHELL_MAX_ARGS   8     /* 单条命令最多参数个数（含命令名 argv[0]） */
#endif
#ifndef SHELL_RX_RING
#define SHELL_RX_RING    128   /* 中断→主循环环形缓冲字节数（必须是 2 的幂） */
#endif
#ifndef SHELL_PRINTF_MAX
#define SHELL_PRINTF_MAX 128   /* shell_printf 单次格式化缓冲（非可重入） */
#endif

#if (SHELL_RX_RING & (SHELL_RX_RING - 1)) != 0
#error "SHELL_RX_RING 必须是 2 的幂（用 & (n-1) 做掩码）"
#endif
#if SHELL_MAX_ARGS < 2
#error "SHELL_MAX_ARGS 至少为 2（argv[0]=命令名 + 1 个参数）"
#endif

/* 命令表项：静态表，按名字线性查找（命令 ≤ 20 条时无需哈希/排序） */
typedef struct shell_cmd
{
    const char *name;                    /* 命令名（不含空格） */
    const char *help;                    /* 一行帮助（help 列表用） */
    int (*fn)(int argc, char **argv);    /* 返回 0 成功；非 0 会被回显 [rc=N] */
} shell_cmd_t;

/* Shell 实例：一个串口一个实例（多串口各自 shell_t，互不影响） */
typedef struct shell
{
    char     line[SHELL_LINE_MAX];       /* 行编辑缓冲 */
    int      len;                        /* 当前行长度 */
    uint8_t  discard;                    /* 1 = 本行超长已丢弃，等回车复位 */
    uint8_t  last_cr;                    /* 1 = 上一字符是 \r，用于吞 \r\n 的 \n */
    uint8_t  esc;                        /* 0 正常 / 1 收到 ESC / 2 在 CSI 序列中 */

    const shell_cmd_t *cmds;             /* 命令表（静态存储，不拷贝） */
    int      cmd_count;

    volatile unsigned int rx_head;       /* 中断/回调写：只增不减的自由计数 */
    volatile unsigned int rx_tail;       /* 主循环写 */
    volatile unsigned int rx_dropped;    /* 缓冲满被丢弃的字节数（调试用） */
    uint8_t  rx[SHELL_RX_RING];
} shell_t;

/* 初始化：命令表必须是静态存储期（函数内 static const 也行），不拷贝 */
void shell_init(shell_t *sh, const shell_cmd_t *cmds, int cmd_count);

/* 中断/DMA空闲回调里调用：只搬字节进环形缓冲，不做任何解析 */
void shell_feed_isr(shell_t *sh, const char *data, unsigned int len);

/* 主循环/任务里调用：排空环形缓冲 → 行编辑 → 回车时执行命令（非阻塞） */
void shell_poll(shell_t *sh);

/* 直接执行一行（脚本回放/单测用；内部走同一条分词+分发路径）。返回 handler 返回值 */
int shell_exec(shell_t *sh, const char *line);

/* 打印命令列表（含内置 help） */
void shell_help(shell_t *sh);

/* ---- 参数解析小工具（失败返回 0，成功返回 1） ---- */
int shell_atoi(const char *s, int *out);          /* 十进制，可带 +/- */
int shell_atou32(const char *s, uint32_t *out);   /* 十进制或 0x 十六进制 */

/* ---- 输出 ---- */
void shell_puts(const char *s);                   /* 追加输出（不自动换行） */
void shell_printf(const char *fmt, ...);          /* 单次格式化输出（非可重入） */

/* 弱符号：用户必须覆盖为「不依赖中断」的发送实现（轮询 UART / RTT / USB CDC） */
void shell_write(const char *data, unsigned int len);

#endif /* SHELL_H */
