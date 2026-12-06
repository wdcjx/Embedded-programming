/**
 ******************************************************************************
 * @file    shell.c
 * @brief   最小串口命令终端（Shell）实现 —— 零依赖，仅用 libc（string/stdio）
 *
 * 分层（出问题时按层定位）：
 *   层 1  shell_feed_isr  中断搬字节            —— 只碰 rx_head，不解析
 *   层 2  shell_poll      排空缓冲 + 行编辑      —— 只碰 rx_tail / line
 *   层 3  shell_exec      分词 + 命令表查找       —— 只读 line，写 argv
 *   层 4  handler         用户命令逻辑            —— 允许阻塞（主循环上下文）
 *
 * 内存：静态（无 malloc）。F103 上默认配置约 96+128+128 ≈ 350 字节 RAM。
 * 并发：一个实例只允许「一个中断写 + 一个上下文读」；多任务共享需外部锁。
 ******************************************************************************
 */
#include "shell.h"

#include <string.h>
#include <stdio.h>
#include <stdarg.h>

/* ---- 弱符号输出通道：默认丢弃，用户覆盖 ---- */
__attribute__((weak)) void shell_write(const char *data, unsigned int len)
{
    (void)data;
    (void)len;   /* 默认黑洞：没覆盖线上不会有任何输出，见 shell.h 示例 */
}

void shell_puts(const char *s)
{
    if (s != NULL)
    {
        shell_write(s, (unsigned int)strlen(s));
    }
}

void shell_printf(const char *fmt, ...)
{
    char buf[SHELL_PRINTF_MAX];
    va_list ap;
    int n;

    va_start(ap, fmt);
    n = vsnprintf(buf, sizeof buf, fmt, ap);
    va_end(ap);

    if (n < 0)
    {
        return;
    }
    if (n >= (int)sizeof buf)
    {
        n = (int)sizeof buf - 1;   /* 截断也照发，避免整行丢失 */
    }
    shell_write(buf, (unsigned int)n);
}

void shell_init(shell_t *sh, const shell_cmd_t *cmds, int cmd_count)
{
    if (sh == NULL)
    {
        return;
    }
    memset(sh, 0, sizeof *sh);
    sh->cmds = cmds;
    sh->cmd_count = cmd_count;
}

/* ---- 层 1：中断上下文，只搬字节（单生产者） ---- */
void shell_feed_isr(shell_t *sh, const char *data, unsigned int len)
{
    unsigned int i;

    if ((sh == NULL) || (data == NULL))
    {
        return;
    }
    for (i = 0; i < len; i++)
    {
        unsigned int head = sh->rx_head;
        unsigned int tail = sh->rx_tail;

        if ((head - tail) >= (unsigned int)SHELL_RX_RING)
        {
            sh->rx_dropped++;   /* 主循环没跟上：丢新字节，保旧数据 */
            continue;
        }
        sh->rx[head & (unsigned int)(SHELL_RX_RING - 1)] = (uint8_t)data[i];
        sh->rx_head = head + 1; /* 先写数据再推进 head——读者看 head 才取 */
    }
}

/* ---- 层 3：分词 + 分发（line 会被原地打 NUL 分隔） ---- */
static int shell_dispatch(shell_t *sh, char *line)
{
    char *argv[SHELL_MAX_ARGS];
    int argc = 0;
    int i;
    char *p = line;

    /* 前导空白 */
    while ((*p == ' ') || (*p == '\t'))
    {
        p++;
    }
    if (*p == '\0')
    {
        return 0;   /* 空行：什么都不做 */
    }

    /* 空白分词（就地打 NUL）；超过上限直接报错，不截断执行 */
    while (*p != '\0')
    {
        if (argc >= SHELL_MAX_ARGS)
        {
            shell_printf("too many args (max %d)\r\n", SHELL_MAX_ARGS);
            return -1;
        }
        argv[argc++] = p;
        while ((*p != '\0') && (*p != ' ') && (*p != '\t'))
        {
            p++;
        }
        if (*p != '\0')
        {
            *p = '\0';
            p++;
            while ((*p == ' ') || (*p == '\t'))
            {
                p++;
            }
        }
    }

    /* 内置 help */
    if (strcmp(argv[0], "help") == 0)
    {
        shell_help(sh);
        return 0;
    }

    /* 命令表线性查找（名字精确匹配，区分大小写） */
    for (i = 0; i < sh->cmd_count; i++)
    {
        if (strcmp(argv[0], sh->cmds[i].name) == 0)
        {
            int rc = sh->cmds[i].fn(argc, argv);
            if (rc != 0)
            {
                shell_printf("[rc=%d]\r\n", rc);
            }
            return rc;
        }
    }

    shell_printf("unknown command: %s (try 'help')\r\n", argv[0]);
    return -1;
}

int shell_exec(shell_t *sh, const char *line)
{
    size_t n;

    if ((sh == NULL) || (line == NULL))
    {
        return -1;
    }
    n = strlen(line);
    if (n >= (size_t)SHELL_LINE_MAX)
    {
        shell_puts("line too long, discarded\r\n");
        return -1;
    }
    memcpy(sh->line, line, n + 1);
    sh->len = (int)n;
    sh->discard = 0;
    return shell_dispatch(sh, sh->line);
}

/* ---- 层 2：行编辑状态机（主循环上下文） ---- */
static void shell_char(shell_t *sh, char c)
{
    /* ESC 序列（方向键/Delete 等）：整段吞掉，不做历史与光标
     * CSI: ESC '[' 参数(0x30-0x3F) 终止(0x40-0x7E)
     * SS3: ESC 'O' 终止(0x40-0x7E)          —— 两种终端都覆盖 */
    if (sh->esc == 1)
    {
        sh->esc = ((c == '[') || (c == 'O')) ? 2 : 0;
        return;
    }
    if (sh->esc == 2)
    {
        if ((c >= 0x40) && (c <= 0x7E))   /* 序列终止字节 */
        {
            sh->esc = 0;
        }
        return;
    }
    if (c == 0x1B)
    {
        sh->esc = 1;
        return;
    }

    /* 回车：执行；LF 紧跟 CR 时吞掉，避免空行重复执行 */
    if ((c == '\r') || (c == '\n'))
    {
        if ((c == '\n') && (sh->last_cr != 0))
        {
            sh->last_cr = 0;
            return;
        }
        sh->last_cr = (c == '\r') ? 1 : 0;
        sh->line[sh->len] = '\0';
        shell_puts("\r\n");                       /* 终端换行（先回显再执行） */
        if (sh->discard != 0)
        {
            sh->discard = 0;
            sh->len = 0;
            shell_puts("line too long, discarded\r\n");
            return;
        }
        if (sh->len > 0)
        {
            (void)shell_dispatch(sh, sh->line);
        }
        sh->len = 0;
        return;
    }
    sh->last_cr = 0;

    /* 退格：删一个字符并擦掉屏上字符 */
    if ((c == 0x08) || (c == 0x7F))
    {
        if (sh->len > 0)
        {
            sh->len--;
            shell_puts("\b \b");
        }
        return;
    }

    /* 可打印 ASCII：追加；满了丢弃整行（不改缓冲，等回车复位） */
    if ((c >= 0x20) && (c <= 0x7E))
    {
        if (sh->discard != 0)
        {
            return;
        }
        if (sh->len >= (SHELL_LINE_MAX - 1))
        {
            sh->discard = 1;
            return;
        }
        sh->line[sh->len++] = c;
        shell_write(&sh->line[sh->len - 1], 1);   /* 本地回显 */
        return;
    }

    /* 其它控制字符：忽略（含 Ctrl-C；最小版不做行取消） */
}

void shell_poll(shell_t *sh)
{
    if (sh == NULL)
    {
        return;
    }
    while (sh->rx_tail != sh->rx_head)
    {
        unsigned int tail = sh->rx_tail;
        char c = (char)sh->rx[tail & (unsigned int)(SHELL_RX_RING - 1)];

        sh->rx_tail = tail + 1;   /* 先推进 tail 再处理：处理中可继续收新字节 */
        shell_char(sh, c);
    }
}

void shell_help(shell_t *sh)
{
    int i;

    if (sh == NULL)
    {
        return;
    }
    shell_printf("commands (%d):\r\n", sh->cmd_count + 1);
    shell_printf("  %-12s %s\r\n", "help", "print this list");
    for (i = 0; i < sh->cmd_count; i++)
    {
        shell_printf("  %-12s %s\r\n",
                     sh->cmds[i].name,
                     (sh->cmds[i].help != NULL) ? sh->cmds[i].help : "");
    }
}

/* ---- 参数解析 ---- */
int shell_atoi(const char *s, int *out)
{
    int sign = 1;
    int v = 0;

    if ((s == NULL) || (out == NULL))
    {
        return 0;
    }
    while (*s == ' ')
    {
        s++;
    }
    if ((*s == '-') || (*s == '+'))
    {
        sign = (*s == '-') ? -1 : 1;
        s++;
    }
    if ((*s < '0') || (*s > '9'))
    {
        return 0;
    }
    while ((*s >= '0') && (*s <= '9'))
    {
        v = (v * 10) + (*s - '0');
        s++;
    }
    *out = sign * v;
    return 1;
}

int shell_atou32(const char *s, uint32_t *out)
{
    uint32_t v = 0;
    int digits = 0;

    if ((s == NULL) || (out == NULL))
    {
        return 0;
    }
    while (*s == ' ')
    {
        s++;
    }
    if ((s[0] == '0') && ((s[1] == 'x') || (s[1] == 'X')))
    {
        s += 2;
        while (1)
        {
            uint32_t d;
            char c = *s;

            if ((c >= '0') && (c <= '9'))      { d = (uint32_t)(c - '0'); }
            else if ((c >= 'a') && (c <= 'f')) { d = (uint32_t)(c - 'a' + 10); }
            else if ((c >= 'A') && (c <= 'F')) { d = (uint32_t)(c - 'A' + 10); }
            else { break; }
            v = (v << 4) | d;
            digits++;
            s++;
        }
    }
    else
    {
        while ((*s >= '0') && (*s <= '9'))
        {
            v = (v * 10u) + (uint32_t)(*s - '0');
            digits++;
            s++;
        }
    }
    if (digits == 0)
    {
        return 0;
    }
    *out = v;
    return 1;
}
