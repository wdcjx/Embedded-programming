/* tests/l0_it_sample.c — L0 家族向量域回归样本（v0.13.7 实际误报复现）
 *
 * 源自低功耗读码工程 note-stm32l0 / grasshopper 的 it.c 精简重建：
 * EXTI 分组向量、I2C 单向量、LPTIM1 等 L0 真向量曾在 --density md 下被
 * 规则 1（未知中断处理函数名）误报；本样本在 --density l0 下必须全 PASS。
 * 预期基线：PASS，V=0（W 以实际输出为准钉入 ci_check.py）。
 */
#include "stm32l0xx_hal.h"

volatile uint8_t wkup_flag;
volatile uint16_t tick_ms;

void EXTI2_3_IRQHandler(void)
{
    HAL_GPIO_EXTI_IRQHandler(GPIO_PIN_2);
    wkup_flag = 1;
}

void EXTI4_15_IRQHandler(void)
{
    HAL_GPIO_EXTI_IRQHandler(GPIO_PIN_8);
    wkup_flag = 2;
}

void I2C1_IRQHandler(void)
{
    HAL_I2C_IRQHandler(&hi2c1);
}

void LPTIM1_IRQHandler(void)
{
    tick_ms += 2000;
}

void USART2_IRQHandler(void)
{
    wkup_flag = 3;
}

void DMA1_Channel4_5_6_7_IRQHandler(void)
{
    wkup_flag = 4;
}

void TIM21_IRQHandler(void)
{
    tick_ms += 100;
}

void RTC_IRQHandler(void)
{
    wkup_flag = 5;
}
