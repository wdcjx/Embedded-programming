# templates/layered — 五层分层骨架（APP / MODULE / INTERFACE / BSP / PLATFORM）

> 结构示意 + 可读示例；**未纳入 CI arm-gcc 编译、未上板验证**（首次使用请自行编译确认）。
> 配套文档：`references/project-architecture.md`。

## 层与依赖（只允许自上而下/实线方向）

```
APP ──► INTERFACE ◄── BSP ──► PLATFORM ──► 芯片头（stm32f10x.h）
 │
 └──► MODULE ──► INTERFACE（纯标准头）
```

| 层 | 文件 | 职责 |
|---|---|---|
| PLATFORM | `platform/platform.c/.h` | 时基（SysTick 1ms）、`millis()`、`delay_ms()` |
| INTERFACE | `interface/led_if.h` | 纯接口声明（函数指针表），不依赖芯片头 |
| BSP | `bsp/bsp_led.c/.h` | PC13 LED 低有效实现 + 导出 `led_if` 实例 |
| MODULE | `module/heartbeat.c/.h` | 纯逻辑：500ms 产生一次事件，不碰硬件 |
| APP | `app/app.c/.h` | 编排：心跳事件 → `led_if->toggle()` |
| 入口 | `main.c` | `platform_init()` → `app_setup()` → `while(1) app_loop()` |

## 放到你的工程里

1. 拷贝整个目录内容（或作为新工程 `Core/` 用户层）到你的工程；
2. 把 `bsp_led.c` 的 LED 引脚/有效电平改成你的板子（先改 `references/board-profiles.md` 与引脚表）；
3. Keil：Project → Group 加 `PLATFORM / BSP / MODULE / APP` 四个 Group → Add Existing Files；
   Options → C/C++ → Include Paths 加 `platform`、`interface`、`bsp`、`module`、`app` 五个目录；
4. 开 AFIO 时钟（`RCC->APB2ENR |= RCC_APB2ENR_AFIOEN` 或 `__HAL_RCC_AFIO_CLK_ENABLE`）由 `platform.c` 负责——本骨架未用 AFIO 外设，可省；
5. 编译 → `validate_generated.py --dir <工程>`（一次传齐所有应用 `.c`）确认 VIOLATION = 0；
6. 换芯片：只改 `platform.c` 与 `bsp_led.c`，`module/`、`app/` 不动。

## 约定（与 `project-architecture.md` §5 对应）

- 每个 IRQHandler 全工程唯一：本骨架 `SysTick_Handler` 定义在 `platform.c`；真实工程里往往还有 `stm32f10x_it.c`——二选一，别重复。
- 共享变量只在 ISR 写/主循环读时加 `volatile`（本骨架 `ms_ticks` 即为此）。
- 新外设加模块时：先登记引脚 → `interface/xxx_if.h` → `bsp_xxx.c` 实现 → 在 `app/app.c` 里编排。
