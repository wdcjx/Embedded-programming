#ifndef PLATFORM_H
#define PLATFORM_H

#include <stdint.h>

/* PLATFORM 层：芯片/库相关只出现在 platform.c 里，上层只看到这几个 API */

void platform_init(void);      /* 1ms SysTick 时基 */
uint32_t millis(void);         /* 启动后毫秒计数（回绕安全：差值用无符号减法） */
void delay_ms(uint32_t ms);    /* 忙等延时（主循环用；不要在 ISR/RTOS 任务里调） */

#endif
