#include "stm32f10x.h"
/* tests/rule_snippets/r1_xfile_b.c — 审计 V1 回归样本 B：extern 声明 + ISR 写入。
 * g_flag 定义在 r1_xfile_a.c（非 volatile），本文件 EXTI0 ISR 写它。
 * 单文件旧实现：extern 跳过 -> 本文件无 globals_list -> 零报告（漏检）。
 * 两文件聚合新实现：R3 "跨文件共享的 ISR 变量必须 volatile（定义于 ...）"。
 */
extern uint32_t g_flag;
extern uint32_t g_data;

void EXTI0_IRQHandler(void) {
    g_flag = 1;           /* 跨文件非 volatile 写：期望 R3 VIOLATION */
}
