/**
 ******************************************************************************
 * @file    test_shell.c
 * @brief   templates/shell.c 主机单测（gcc 编译并运行，非 arm 交叉编译）
 *
 * 目的：模板不是「看着对」——行编辑/分词/边界必须有可执行断言。
 * 运行：gcc -std=c99 -Wall -Wextra -I templates tests/shell/test_shell.c templates/shell.c -o test_shell
 *       ./test_shell
 * CI：.github/workflows/build.yml 的 host-test 步骤跑同一命令。
 ******************************************************************************
 */
#include <stdio.h>
#include <string.h>

#include "shell.h"

/* ---- 输出捕获：用强符号覆盖 shell.c 里的弱符号 ---- */
static char  g_cap[16384];
static unsigned int g_cap_len;

void shell_write(const char *data, unsigned int len)
{
    unsigned int i;

    for (i = 0; i < len; i++)
    {
        if (g_cap_len < (sizeof g_cap) - 1)
        {
            g_cap[g_cap_len++] = data[i];
            g_cap[g_cap_len] = '\0';
        }
    }
}

static void cap_reset(void)
{
    g_cap_len = 0;
    g_cap[0] = '\0';
}

static int cap_has(const char *needle)
{
    return strstr(g_cap, needle) != NULL;
}

/* ---- 极简断言框架（零依赖，像 MultiButton 的 tests 一样自建） ---- */
static int g_fail;
static int g_pass;
static const char *g_cur = "";

#define CHECK(cond)                                                          \
    do {                                                                     \
        if (cond) { g_pass++; }                                              \
        else { g_fail++; printf("  FAIL [%s] %s:%d: %s\n", g_cur,            \
                                __FILE__, __LINE__, #cond); }                \
    } while (0)

#define CHECK_STR(needle)                                                    \
    do {                                                                     \
        if (cap_has(needle)) { g_pass++; }                                   \
        else { g_fail++; printf("  FAIL [%s] %s:%d: missing \"%s\" in: %s\n", \
                                g_cur, __FILE__, __LINE__, needle, g_cap); }  \
    } while (0)

/* ---- 被测命令 ---- */
static int g_inc_count;

static int c_echo(int argc, char **argv)
{
    int i;
    for (i = 1; i < argc; i++)
    {
        shell_printf("%s%s", (i > 1) ? " " : "", argv[i]);
    }
    return 0;
}

static int c_inc(int argc, char **argv)
{
    (void)argc;
    (void)argv;
    g_inc_count++;
    return 0;
}

static int c_fail(int argc, char **argv)
{
    (void)argc;
    (void)argv;
    return 7;
}

static int c_num(int argc, char **argv)
{
    int v;

    if (argc < 2)
    {
        shell_puts("usage: num <int>");
        return -1;
    }
    if (shell_atoi(argv[1], &v) == 0)
    {
        shell_puts("bad int");
        return -1;
    }
    shell_printf("%d", v);
    return 0;
}

static int c_hex(int argc, char **argv)
{
    uint32_t v;

    if ((argc < 2) || (shell_atou32(argv[1], &v) == 0))
    {
        shell_puts("bad u32");
        return -1;
    }
    shell_printf("%lu", (unsigned long)v);   /* ARM/主机 32 位一致 */
    return 0;
}

static const shell_cmd_t k_cmds[] =
{
    { "echo", "echo args back",  c_echo },
    { "inc",  "count executions", c_inc },
    { "fail", "always return 7",  c_fail },
    { "num",  "parse decimal",    c_num },
    { "hex",  "parse 0x hex",     c_hex },
};

static shell_t g_sh;

static void reset_all(void)
{
    shell_init(&g_sh, k_cmds, (int)(sizeof k_cmds / sizeof k_cmds[0]));
    cap_reset();
    g_inc_count = 0;
}

/* 模拟串口：喂一串字节 + 排空（最常见的一体化用法） */
static void feed(const char *bytes)
{
    shell_feed_isr(&g_sh, bytes, (unsigned int)strlen(bytes));
    shell_poll(&g_sh);
}

/* ---- 用例 ---- */
static void t_exec_and_args(void)
{
    g_cur = "exec_and_args";
    reset_all();
    feed("echo hello world\r");
    CHECK_STR("hello world");
    CHECK(g_inc_count == 0);
}

static void t_backspace(void)
{
    g_cur = "backspace";
    reset_all();
    /* "echx" + 退格 + "o hi" -> echo hi */
    feed("echx\x08o hi\r");
    CHECK_STR("hi");
    CHECK(!cap_has("unknown"));
}

static void t_unknown(void)
{
    g_cur = "unknown";
    reset_all();
    feed("nosuch 1\r");
    CHECK_STR("unknown command");
}

static void t_too_many_args(void)
{
    g_cur = "too_many_args";
    reset_all();
    /* 1 个命令名 + 8 个参数 = 9 > SHELL_MAX_ARGS(8) */
    feed("echo a b c d e f g h\r");
    CHECK_STR("too many args");
}

static void t_line_overflow(void)
{
    g_cur = "line_overflow";
    reset_all();
    {
        char big[SHELL_LINE_MAX + 40];
        int i;

        for (i = 0; i < (int)sizeof big - 1; i++)
        {
            big[i] = 'a';
        }
        big[sizeof big - 1] = '\0';
        feed(big);
        feed("\r");
        CHECK_STR("line too long");
        /* 丢弃后必须能正常继续（状态机已复位） */
        feed("inc\r");
        CHECK(g_inc_count == 1);
    }
}

static void t_crlf_once(void)
{
    g_cur = "crlf_once";
    reset_all();
    feed("inc\r\n");
    CHECK(g_inc_count == 1);
    feed("inc\r");
    CHECK(g_inc_count == 2);
}

static void t_escape_ignored(void)
{
    g_cur = "escape_ignored";
    reset_all();
    /* 方向键序列 + 正常命令：ESC 段整体吞掉，不能污染行缓冲 */
    feed("\x1b[A\x1b[B\x1bOAinc\r");
    CHECK(g_inc_count == 1);
}

static void t_shell_exec_api(void)
{
    g_cur = "shell_exec_api";
    reset_all();
    CHECK(shell_exec(&g_sh, "echo direct") == 0);
    CHECK_STR("direct");
    CHECK(shell_exec(&g_sh, "") == 0);          /* 空行：不报错不输出命令 */
    CHECK(shell_exec(&g_sh, "nosuch") == -1);
}

static void t_rc_echo(void)
{
    g_cur = "rc_echo";
    reset_all();
    feed("fail\r");
    CHECK_STR("[rc=7]");
}

static void t_number_parse(void)
{
    g_cur = "number_parse";
    reset_all();
    feed("num -42\r");
    CHECK_STR("-42");
    feed("hex 0x1F\r");
    CHECK_STR("31");
    feed("hex 4096\r");
    CHECK_STR("4096");
    feed("hex 0xzz\r");
    CHECK_STR("bad u32");
}

static void t_help_lists(void)
{
    g_cur = "help_lists";
    reset_all();
    feed("help\r");
    CHECK_STR("commands (6)");
    CHECK_STR("echo");
    CHECK_STR("count executions");
}

static void t_split_feeds(void)
{
    g_cur = "split_feeds";
    reset_all();
    /* 字节逐段到达（模拟慢速串口/分片 DMA） */
    feed("ec");
    feed("ho spl");
    feed("it\r");
    CHECK_STR("split");
}

static void t_ring_overflow(void)
{
    g_cur = "ring_overflow";
    reset_all();
    {
        /* 不让 poll 消费，直接灌满环形缓冲 */
        char big[SHELL_RX_RING * 3];
        int i;

        for (i = 0; i < (int)sizeof big; i++)
        {
            big[i] = 'x';
        }
        shell_feed_isr(&g_sh, big, (unsigned int)sizeof big);
        CHECK(g_sh.rx_dropped > 0);
        CHECK(g_sh.rx_head - g_sh.rx_tail <= (unsigned int)SHELL_RX_RING);

        /* 消费完并把状态机复位，后续命令仍能工作 */
        shell_poll(&g_sh);
        feed("\r");
        reset_all();
        feed("inc\r");
        CHECK(g_inc_count == 1);
    }
}

static void t_empty_and_spaces(void)
{
    g_cur = "empty_and_spaces";
    reset_all();
    feed("\r");
    feed("   \r");
    feed("  echo   spaced   args  \r");
    CHECK_STR("spaced args");
    CHECK(!cap_has("unknown"));
}

int main(void)
{
    printf("== shell template host tests\n");

    t_exec_and_args();
    t_backspace();
    t_unknown();
    t_too_many_args();
    t_line_overflow();
    t_crlf_once();
    t_escape_ignored();
    t_shell_exec_api();
    t_rc_echo();
    t_number_parse();
    t_help_lists();
    t_split_feeds();
    t_ring_overflow();
    t_empty_and_spaces();

    printf("== pass=%d fail=%d\n", g_pass, g_fail);
    if (g_fail != 0)
    {
        printf("RESULT: FAIL\n");
        return 1;
    }
    printf("RESULT: PASS\n");
    return 0;
}
