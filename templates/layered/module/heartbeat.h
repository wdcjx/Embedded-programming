#ifndef HEARTBEAT_H
#define HEARTBEAT_H

#include <stdint.h>

/* MODULE 层：纯逻辑，只吃 millis() 的毫秒数，不碰硬件、不 include 芯片头 */
void heartbeat_task(uint32_t now_ms);
uint8_t heartbeat_consume_event(void);

#endif
