#ifndef LED_IF_H
#define LED_IF_H

#include <stdint.h>

/* INTERFACE 层：纯函数指针表，只依赖标准头，BSP 实现、APP 使用 */
typedef struct {
    void (*init)(void);
    void (*set)(uint8_t on);
    void (*toggle)(void);
} led_if_t;

/* BSP 侧提供实例；使用方只 include 本头文件 */
extern const led_if_t *const led_if;

#endif
