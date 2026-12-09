/* 咬合组：char 字面量含双引号 */
#include "stm32f10x.h"

void USART1_IRQHandler(void)
{
    char c = '"';
    delay_ms(10);
    printf("x");
}
