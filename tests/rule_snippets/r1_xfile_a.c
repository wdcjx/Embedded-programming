#include "stm32f10x.h"
/* tests/rule_snippets/r1_xfile_a.c — 审计 V1 回归样本 A：非 volatile 全局定义处。
 * 与 r1_xfile_b.c 一起传入（聚合两遍扫描）。B 文件 ISR 写此变量 -> R3 报
 * "定义于 r1_xfile_a.c"（旧实现单文件分析完全漏检）。
 */
uint32_t g_flag;          /* 定义：非 volatile */
uint32_t g_data;          /* 定义：非 volatile */

int main(void) {
    g_data = g_flag;      /* 主循环消费 = 共享关系成立 */
    return 0;
}
