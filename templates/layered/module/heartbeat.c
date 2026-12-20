#include "heartbeat.h"

#define HEARTBEAT_PERIOD_MS 500U

static uint32_t last_ms;
static uint8_t  event_pending;

void heartbeat_task(uint32_t now_ms)
{
    if ((uint32_t)(now_ms - last_ms) >= HEARTBEAT_PERIOD_MS) {
        last_ms = now_ms;
        event_pending = 1U;
    }
}

uint8_t heartbeat_consume_event(void)
{
    if (event_pending) {
        event_pending = 0U;
        return 1U;
    }
    return 0U;
}
