/**
 * templates/layered/main.c — 五层分层骨架入口（STM32F103C8T6 / SPL）
 *
 * 结构说明见同目录 README.md 与 references/project-architecture.md。
 * 未纳入 CI 编译，未上板实测；首次使用请自行编译并跑 validator。
 */

#include "platform.h"
#include "app.h"

int main(void)
{
    platform_init();   /* 时基 1ms（SysTick）；时钟树由启动文件的 SystemInit 完成 */
    app_setup();       /* 初始化各接口（LED 等） */
    for (;;) {
        app_loop();    /* 非阻塞：轮询心跳逻辑 → 翻转 LED */
    }
}
