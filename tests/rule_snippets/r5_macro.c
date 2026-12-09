#include "stm32f10x.h"
/* tests/rule_snippets/r5_macro.c — 审计 V3 回归：宏封装阻塞调用。
 * #define LOG_IT(x) printf(x) 宏体含 printf；ISR 调 LOG_IT(...)。
 * 旧实现：BLOCK_CALL_RE 只扫函数体裸调用 -> printf 藏在宏里零报告（绕过 R5）。
 * 新实现：R5 "ISR 内经宏封装调用阻塞函数"。
 */
#define LOG_IT(x) printf(x)
void printf_wrap(const char *s) { printf(s); }

void EXTI2_IRQHandler(void) {
    LOG_IT("isr enter");  /* 宏封装 printf：期望 R5 VIOLATION */
}
