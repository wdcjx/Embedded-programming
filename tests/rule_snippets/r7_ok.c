#include "stm32f10x.h"
/* tests/rule_snippets/r7_ok.c — 审计 V8 回归：`timeout = timeout - 1` 减法写法
 * 的超时循环不触发 R7（旧实现只认 --/-=，减法写法被漏报为缺超时）。
 * 触发条件：--format json + 文件；断言 NO-R7-DECR（ABSENT 模式）。
 */
int main(void) {
    uint32_t timeout = 10000;
    while (USART_GetFlagStatus(USART1, USART_FLAG_TXE) == RESET) {
        timeout = timeout - 1;
        if (timeout == 0) {
            break;
        }
    }
    return 0;
}
