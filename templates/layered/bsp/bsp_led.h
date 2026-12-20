#ifndef BSP_LED_H
#define BSP_LED_H

#include "led_if.h"

void bsp_led_init(void);
void bsp_led_set(uint8_t on);
void bsp_led_toggle(void);

#endif
