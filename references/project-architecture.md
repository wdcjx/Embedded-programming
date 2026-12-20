# 分层工程结构与模块化模板（APP / MODULE / INTERFACE / BSP / PLATFORM）

> 何时读：用户要「多文件工程」「分层架构」「模块化骨架」「把这份代码拆开」，或在既有小工程上加模块
> 担心越写越乱时。本文给出五层依赖规则、与库内真实工程风格的对照、以及可直接复制的脚手架
> `templates/layered/`（**骨架，未编译验证**，见 §8 声明）。
> 思路借鉴 rovinax/embedded-skills（六技能强制分层）与 Soul454/mcu-firmware-skill（7 层架构），
> 规则结合本库 114 条实测坑收拢而成。

## 1. 为什么分层（以及分层的代价）

| 收益 | 说明 |
|---|---|
| 可移植 | 换芯片/换库（SPL↔HAL、F1→F4）只改 platform/bsp，module 与 app 不动 |
| 可测试 | module 不依赖硬件，可在 PC 上用合成激励单测（见 `host-driver-testing.md`） |
| 可审查 | 每一层允许依赖谁一目了然，跨层调用/引脚冲突一眼可见（validator R14/R15 也按文件聚合） |
| 可协作 | 模块接口稳定后，驱动与应用可以并行 |

代价：小工程（< 3 个外设、单文件）**不必强上五层**——直接 `templates/main.c` 即可（库内多数实测工程
是风格 A：`bsp_xxx.c + it.c` 集中）。分层在「模块 > 4 个 / 要上 RTOS / 多人协作 / 要换芯片」时回本。

## 2. 五层与依赖方向

```
        ┌─────────────────────────────┐
        │ APP      应用编排/业务逻辑    │  app.c / app.h
        └──────────────┬──────────────┘
                       │ 调用
        ┌──────────────▼──────────────┐
        │ MODULE   纯逻辑模块（无硬件） │  module.c / module.h
        └──────────────┬──────────────┘
                       │ 只依赖接口头
        ┌──────────────▼──────────────┐
        │ INTERFACE 抽象接口定义        │  led_if.h / uart_if.h
        └──────────────▲──────────────┘
                       │ 实现
        ┌──────────────┴──────────────┐
        │ BSP      板级实现（引脚/外设） │  bsp_led.c / bsp_uart.c
        └──────────────┬──────────────┘
                       │ 调用
        ┌──────────────▼──────────────┐
        │ PLATFORM 芯片/库/时基/时钟初始化│ platform.c / platform.h
        └─────────────────────────────┘
```

**依赖规则（单方向，禁止反向 include）：**

| 层 | 允许 include | 禁止 include | 职责 |
|---|---|---|---|
| PLATFORM | `stm32f10x.h` / CMSIS / 库头 | 任何上层头 | 启动后时钟/时基/看门狗/断言；`millis()`、`delay_ms()`、`platform_init()` |
| BSP | PLATFORM + 芯片外设头 + INTERFACE | APP / MODULE | 引脚初始化、寄存器/外设读写，实现 `xxx_if.h` |
| INTERFACE | 仅标准头（`stdint.h`/`stdbool.h`/`stddef.h`） | 芯片头、库头、上层 | 纯函数指针/声明，描述「做什么」，不含「怎么做」 |
| MODULE | INTERFACE + 标准头 | 芯片头、BSP、APP | 协议/算法/状态机，不碰寄存器 |
| APP | INTERFACE + MODULE | BSP 实现细节、寄存器 | 初始化顺序、主循环/任务、状态机调度 |

> 检查手段：grep 每个 `.c` 的 `#include`；如果 `app.c` 出现 `stm32f10x.h` 或直接写寄存器 → 违例。
> 例外的唯一合法口子：`platform` 提供的 `millis()` 等时基接口可在 APP 直接用。

## 3. 目录与文件（脚手架 `templates/layered/`）

```
templates/layered/
├── README.md              # 层约定与本模板的用法（本文件的精简版）
├── main.c                 # 入口：platform_init() → app_setup() → while(1) app_loop()
├── platform/
│   ├── platform.h         # 时钟/时基/延迟 API；不含芯片头
│   └── platform.c         # SysTick 1ms、millis/delay_ms（SPL 实现）
├── interface/
│   └── led_if.h           # LED 抽象接口（函数指针表），纯标准头
├── bsp/
│   ├── bsp_led.h
│   └── bsp_led.c          # PC13 低有效实现 + 导出 led_if 表
├── module/
│   ├── heartbeat.h        # 纯逻辑：心跳节拍/计数，不碰 GPIO
│   └── heartbeat.c
└── app/
    ├── app.h
    └── app.c              # 编排：心跳触发 → led_if->set()，非阻塞轮询
```

每个模块的固定接口形态（模板里即如此）：

```c
/* interface/led_if.h — 只有接口没有实现 */
#ifndef LED_IF_H
#define LED_IF_H
#include <stdint.h>
typedef struct {
    void (*init)(void);
    void (*set)(uint8_t on);
    void (*toggle)(void);
} led_if_t;
extern const led_if_t *const led_if;   /* BSP 侧提供实例 */
#endif
```

```c
/* bsp/bsp_led.c — 实现接口，只依赖 platform + 芯片头 */
#include "stm32f10x.h"
#include "bsp_led.h"
#include "platform.h"

#define LED_PORT GPIOC
#define LED_PIN  GPIO_Pin_13

static void bsp_led_init(void) { /* 开时钟 + GPIO_Mode_Out_PP */ }
static void bsp_led_set(uint8_t on)
{
    if (on) GPIO_ResetBits(LED_PORT, LED_PIN);   /* 低有效 */
    else    GPIO_SetBits(LED_PORT, LED_PIN);
}
static void bsp_led_toggle(void) { LED_PORT->ODR ^= LED_PIN; }

static const led_if_t k_led = { bsp_led_init, bsp_led_set, bsp_led_toggle };
const led_if_t *const led_if = &k_led;
```

```c
/* module/heartbeat.c — 纯逻辑：只吃 millis() 的差值，不碰 GPIO */
static uint32_t last_toggle;
static uint8_t  state;
void heartbeat_task(uint32_t now_ms) { /* 每 500ms 翻转一次 state */ }
uint8_t heartbeat_state(void) { return state; }
```

```c
/* app/app.c — 编排：心跳逻辑 → 接口动作 */
void app_loop(void)
{
    heartbeat_task(millis());
    if (heartbeat_consumed_flag()) {
        led_if->toggle();
    }
}
```

## 4. 与库内真实工程风格的对照

| 风格 | 形态 | 何时用 | 库内样板 |
|---|---|---|---|
| **单文件模板** | `templates/main.c` 一个文件 | 点灯/串口最小 bring-up | 多篇文档的生成起点 |
| **风格 A（本技能默认）** | 每外设一个 `bsp_xxx.c/.h`；`stm32f10x_it.c` 集中所有 IRQHandler；main 只 init + 调度 | 常规裸机/小 RTOS 工程 | assets/spl-project-template.md §7 |
| **风格 B（智慧农业实测）** | 模块自带 IRQHandler（如 `USART1_IRQHandler` 在自己的 .c）；`sys.c` 集中 `NVIC_Config()` | 模块自包含、通信类多 | smart-agri-aliyun-mqtt-hal.md |
| **五层分层（本文）** | APP/MODULE/INTERFACE/BSP/PLATFORM | 模块多、要单测、要换芯片、多人协作 | `templates/layered/` 脚手架 |
| **CubeMX 用户层** | `Core/Src`（生成层，USER CODE 区内写代码）+ 用户模块目录 | HAL 工程 | hal-basics.md、hal-freertos-integration.md |
| **RTOS 任务层** | 任务函数放 `app/xxx_task.c`，通过接口调用 BSP；共享数据走队列/互斥量 | FreeRTOS 工程 | freertos-spl-integration.md、freertos-hal-integration.md |

> 不要在同一工程混用多种风格而不写说明——生成代码时先问/定风格，并在交付契约里声明所选风格。

## 5. 规则（与库内坑和 validator 对接）

1. **全工程每个 IRQHandler 向量名只能出现一次**（validator R2/R15；坑 25 的 MspInit 强符号重复同族）：
   风格 A 全部集中 `stm32f10x_it.c`/`it.c`；风格 B 每个模块只放自己的 IRQHandler。
2. **`NVIC_PriorityGroupConfig` 全工程一次**，在 `platform_init()` 或 `sys.c` 最先调用（validator R9）。
3. **ISR 只置标志，volatile + 临界区/队列传递到主循环**（坑 20/68/71/84/91/110）：
   ISR（或 HAL 回调）里禁止 `HAL_Delay`/`printf`/忙等/刷屏；跨文件共享变量 `volatile` 定义 + `extern` 声明两侧都带 volatile。
4. **头文件不定义变量**（只 `extern` 声明）；.h 加 include guard；同一模块的 `.c` 与 `.h` 同名成对。
5. **BSP 开时钟**：每个外设模块的 `init()` 自己使能对应 RCC 时钟（坑 85：依赖「别人先开」的隐式顺序）。
6. **引脚分配表是唯一事实源**：新模块加引脚前先在引脚表登记，再生成代码；validator 一次传齐所有应用 `.c`（坑 110）查冲突（R14）。
7. **APP 不直接写寄存器**；平台特有代码只能出现在 platform/bsp。需要换库时只改这两层。
8. **生成代码给「加入 Keil 工程」步骤**：Project → Group → Add Existing Files；Options → C/C++ → Include Paths 加各模块目录（assets/spl-project-template.md §7 同款）。
9. **模块可测**：MODULE 层不 include 芯片头 → 可直接在 PC 上编译（`host-driver-testing.md` 弱符号/合成激励）。
10. **RTOS 下把 F103C8 的 20KB RAM 算清**：heap + 任务栈 + 模块静态缓冲先列预算表再写代码（freertos-spl-integration.md §8）。

## 6. 与中断/RTOS 的接法

- **裸机**：`main()` → `platform_init()` → `bsp_xxx_init()` 序列 → `app_setup()` → `while (1) { app_loop(); }`；
  ISR 置标志，`app_loop()` 轮询标志做非阻塞处理（`millis()` 时间片）。
- **FreeRTOS**：`app_create_tasks()` 在 `vTaskStartScheduler()` 之前创建任务（`freertos-spl-integration.md` 任务模板）；
  任务之间只用队列/信号量/事件组/任务通知通信，共享变量仍按 3 条纪律；`configASSERT` 与 `vApplicationStackOverflowHook` 按现场指南配。
- **HAL 工程**：CubeMX 生成层在 `Core/Src`；用户层遵循同一分层，但 BSP 调 `HAL_xxx`；**只写在 USER CODE 区**，
  生成层之外不手改（hal-basics.md §3；.ioc 与实际工程的漂移坑 72）。

## 7. 迁移旧工程到分层（5 步）

1. **画依赖**：列出当前每个 `.c` 的 include 与寄存器访问点，标出「谁碰了硬件」。
2. **提 platform**：抽时钟/时基/延迟/看门狗/断言到 `platform.c`，其它文件不再直接写 `SysTick`/`RCC`。
3. **提接口**：为每个外设写 `xxx_if.h`（init/set/get/…），把现有 `bsp_xxx.c` 改成实现该接口表的 `const` 实例。
4. **拆逻辑**：把协议/算法/状态机从 BSP 挪到 `module/`，去掉所有芯片头 → 编译一次确认无硬件依赖。
5. **收 app**：`main.c` 变薄（init 顺序 + 调度）；跑 validator 工程级一次传齐（VIOLATION 清零）并补引脚表。

## 8. 关于 `templates/layered/` 的诚实声明

- 该目录是**结构骨架 + 可读示例**，用来演示依赖方向与接口写法；**未纳入 CI arm-gcc 编译**
  （CI 只编 `templates/main.c` 等 6 个文件，见 `tests/compile/build.sh`），**未上板实测**。
- 首次使用：拷贝到你的工程 → 填入你的引脚/时钟初始化（`platform.c` 的 `SysTick_Config` 与 `bsp_led.c` 的 PC13）
  → 加进 Keil 工程 → 编译验证 → 跑 `validate_generated.py --dir <工程>`。
- 需要更贴近真实工程的可编译起点时，用 `templates/main.c`（SPL）或 `templates/main_hal.c`（HAL）——它们都在 CI 编译通过。

## 9. 检查单

- [ ] 风格已选定并在交付说明中标注（单文件 / 风格 A / 风格 B / 五层 / CubeMX 用户层 / RTOS 任务层）。
- [ ] 依赖方向无反向 include（APP/MODULE 未包含 `stm32f10x.h`/HAL 头，未直接写寄存器）。
- [ ] 每个 IRQHandler 全工程唯一；`NVIC_PriorityGroupConfig` 只调一次。
- [ ] 跨文件共享变量两侧 `volatile`；ISR 里只置标志；临界区包住读改写。
- [ ] 每个 BSP 模块自己开对应 RCC 时钟。
- [ ] 引脚表登记完整；validator 工程级一次传齐所有应用 `.c`，VIOLATION 清零。
- [ ] 新模块的 Keil 加入步骤（Group + include path）已写给用户。
- [ ] 若用了 `templates/layered/`：已按 §8 声明其未编译验证，并自行编译确认。
