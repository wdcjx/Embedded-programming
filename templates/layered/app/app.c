#include "app.h"
#include "platform.h"
#include "led_if.h"
#include "heartbeat.h"

/* APP 层：只做编排——心跳逻辑产生事件，通过接口驱动 LED；不碰寄存器 */
void app_setup(void)
{
    led_if->init();
}

void app_loop(void)
{
    heartbeat_task(millis());
    if (heartbeat_consume_event()) {
        led_if->toggle();
    }
}
