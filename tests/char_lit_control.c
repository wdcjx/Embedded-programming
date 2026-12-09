/* 对照组：无字符字面量 */
#include "stm32f10x.h"

void USART1_IRQHandler(void)
{
    delay_ms(10);
    printf("x");
}
