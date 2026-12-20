#include "stm32f10x.h"
#include "bsp_led.h"

/* BSP 层：板级引脚与有效电平都在这里。默认 F103C8T6 蓝盘 PC13 低有效。 */
#define LED_RCC       RCC_APB2Periph_GPIOC
#define LED_GPIO_PORT GPIOC
#define LED_PIN       GPIO_Pin_13

void bsp_led_init(void)
{
    GPIO_InitTypeDef gpio;

    RCC_APB2PeriphClockCmd(LED_RCC, ENABLE);   /* 外设自己的时钟自己开（坑 85） */
    gpio.GPIO_Pin   = LED_PIN;
    gpio.GPIO_Mode  = GPIO_Mode_Out_PP;
    gpio.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(LED_GPIO_PORT, &gpio);
    GPIO_SetBits(LED_GPIO_PORT, LED_PIN);      /* 默认灭（低有效） */
}

void bsp_led_set(uint8_t on)
{
    if (on) {
        GPIO_ResetBits(LED_GPIO_PORT, LED_PIN);
    } else {
        GPIO_SetBits(LED_GPIO_PORT, LED_PIN);
    }
}

void bsp_led_toggle(void)
{
    GPIO_WriteBit(LED_GPIO_PORT, LED_PIN,
                  (BitAction)(GPIO_ReadOutputDataBit(LED_GPIO_PORT, LED_PIN) == 0 ?
                              Bit_SET : Bit_RESET));
    /* 注：SPL 无 HAL_GPIO_TogglePin；上面是 ODR 读改写等价写法，也可直接 LED_GPIO_PORT->ODR ^= LED_PIN。 */
}

/* 实现 led_if 接口表：APP 通过 led_if->xxx() 调用，不直接碰 GPIO */
static const led_if_t k_led_if = {
    bsp_led_init,
    bsp_led_set,
    bsp_led_toggle,
};

const led_if_t *const led_if = &k_led_if;
