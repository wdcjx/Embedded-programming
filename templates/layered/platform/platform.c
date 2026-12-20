#include "stm32f10x.h"
#include "platform.h"

/* SysTick 1ms 节拍；ISR 写、主循环读 → 必须 volatile */
static volatile uint32_t ms_ticks;

void SysTick_Handler(void)
{
    ms_ticks++;
}

void platform_init(void)
{
    /* 时钟树：启动文件已调用 SystemInit()，按标准库默认 72MHz（HSE 8MHz × 9）。
     * 若改时钟源/分频（如 HSI），先按 known-pitfalls 坑 55 重算所有依赖时基的外设。 */
    (void)SysTick_Config(SystemCoreClock / 1000U);
}

uint32_t millis(void)
{
    return ms_ticks;
}

void delay_ms(uint32_t ms)
{
    uint32_t start = millis();
    while ((millis() - start) < ms) {
        /* 无符号回绕安全 */
    }
}
