/* r1_l0_bad.c — R1 规则在 --density l0 下的反例
 *
 * TIM3_IRQHandler 是 F1/F4 真向量但 L0 无 TIM3（L0 定时器只有
 * TIM2/TIM6_DAC/TIM21/TIM22/LPTIM1）——在 L0 密度下必须报 R1。
 * 防 L0_VECTORS 建表后把 R1 整体搞失效（全放行=静默漏报）。
 */
#include "stm32l0xx_hal.h"

volatile uint8_t x;

void TIM3_IRQHandler(void)
{
    x = 1;
}
