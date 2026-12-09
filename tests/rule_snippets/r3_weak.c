#include "stm32f10x.h"
/* tests/rule_snippets/r3_weak.c — 审计 V4 回归：__weak 限定符的 ISR。
 * 旧实现 FUNC_RE 只认 static? 前缀 -> __weak void EXTI4_IRQHandler 整个函数
 * 不进 funcs 列表 -> ISR 规则全部漏检（R3/R5/R7 都不扫它）。
 * 新实现：限定符星号组（__weak|static|inline|register|extern）* 识别。
 */
uint16_t g_cnt;           /* 非 volatile，本文件定义 */

__weak void EXTI4_IRQHandler(void) {
    g_cnt = 1;            /* __weak ISR 访问非 volatile：期望 R3 VIOLATION */
}
