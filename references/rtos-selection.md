# RTOS 选型对照（FreeRTOS / RTX5 / Zephyr / RT-Thread / ThreadX）

> 何时读：用户问「要不要上 RTOS」「选哪个 RTOS」「把工程从 FreeRTOS 换到 XX」，或需要在裸机与 RTOS 之间决策时。
> 定位：**选型与迁移对照**。库内真正读过/用过的轨道标了样本；其余以官方文档为准，**标注「本库未实测」**。
> 各内核的版本、许可证与中间件政策随年份变化，落地前请以官方仓库/文档为准。

## 1. 先决定「要不要上 RTOS」

| 判据 | 建议 |
|---|---|
| 单任务轮询 + 时间片能跑（状态机清楚、无多处阻塞） | **裸机**（`templates/main.c` 骨架，时间片 `millis()`；见 `quad-drone-spl.md` 时间片调度） |
| 有 2 个以上「各自要等」、「互斥/优先级」需求，或要加网络/USB/显示等中间件 | 上 RTOS（FreeRTOS 优先，生态最稳） |
| 选型受制于工具链 | Keil MDK 且想要 CMSIS 原生 → RTX5；想要最大板卡/子系统生态 → Zephyr；中文社区/组件丰富 → RT-Thread；预算/历史 → ThreadX |
| 资源很紧（F103C6 32K / 16K 级） | 先算 RAM/Flash 预算（见 §6），FreeRTOS 精简配置或裸机；RAM < 8K 通常别硬上大内核 |

> 库内经验：F103C8 只有 20KB RAM，FreeRTOS + heap_4 + 两个任务就吃掉一半（`freertos-spl-integration.md` §8 有实测预算）；
> 多节点机器人的 7 个节点里，灯条/云台电机用裸机（`multi-node-robot-rtos-hal.md`），其余用 FreeRTOS，按需选。

## 2. 五大候选对照

| 维度 | FreeRTOS | Keil RTX5 (CMSIS-OS2) | Zephyr | RT-Thread | Eclipse ThreadX |
|---|---|---|---|---|---|
| 许可证（以官方为准） | MIT | Apache-2.0 | Apache-2.0 | Apache-2.0 | MIT（原 Azure RTOS，现属 Eclipse） |
| 定位 | 极简可裁剪内核 | CMSIS-RTOS2 原生实现，与 MDK 强绑定体验好 | 完整 OS 生态（设备树/Kconfig/west/网络/蓝牙/文件系统） | 组件化 IoT OS（FinSH 命令行、软件包仓库） | 高可靠实时内核（抢占阈值、安全认证背景） |
| API 风格 | 原生 `xTaskCreate` 等 + CMSIS-RTOS2 包装层 | 原生就是 CMSIS-RTOS2（`osThreadNew`…） | `k_thread_create`、`k_sem`、`k_work` 等 + 设备树/Kconfig | `rt_thread_create`、`rt_sem_take`、`rt_device_*` | `tx_thread_create`、`tx_semaphore_*`、`tx_queue_*` |
| 构建/集成 | CubeMX 自动挂、手拷内核、CMake 三形态；Keil/GCC/IAR 全支持 | Keil MDK 一键；也可手挂 | west/CMake + 板级定义（HWMv2） | RT-Thread Studio、scons、手工工程 | CubeMX+MDK/GCC 手接（库内有 SOP 见 §5.2） |
| 内核体积/资源 | 最小（KB 级起，可裁剪） | 小 | 通常更大（基础内核+驱动模型；按配置，需实测） | 中等（内核可裁，但组件多） | 小~中（有抢占阈值等特性开销） |
| 生态/中间件 | FreeRTOS-Plus（TCP/FAT/USB/OTA 等）+ 社区 | Keil 中间件（网络/USB/文件系统） | 最强（蓝牙、网络、文件系统、传感器、板级树） | 丰富（软件包仓库、FinSH、DFS/网络/驱动框架） | NetX Duo/FileX/USBX 等（原 Azure RTOS 套件） |
| 学习曲线 | 低（文档/例程多） | 中（API 是 CMSIS 标准，资源在 MDK 侧） | 高（设备树、Kconfig、构建系统概念多） | 中（概念/API 自成体系，中文资料多） | 中（命名与 API 风格独特，抢占阈值概念） |
| 库内样本 | **多**：F103/F4/L0/WB 上的 FreeRTOS 工程（`freertos-spl-integration.md`、`freertos-hal-integration.md`、`quad-drone-spl.md`、`multi-node-robot-rtos-hal.md`、`smartwatch-lvgl-lp-hal.md`、`smart-agri-aliyun-mqtt-hal.md` 等） | **本库无实测样本** | 仅 `rocketpi-rtos-ports.md` 的板级移植 + 14 例（HWMv2，读码样本，无应用级实测） | `rocketpi-rtos-ports.md`（Studio 5.1.0 工程，读码样本；时钟默认 HSI 未改） | `rocketpi-rtos-ports.md`（6.4.3，Keil+GCC 两套，读码样本） |
| 适合场景 | 绝大多数 STM32 裸机升级；F1/F4 常规项目 | Keil 深度用户；CMSIS 标准 API | Linux 背景团队、板级支持/Zephyr 老手、多协议栈项目 | 需要 FinSH 调试/大量软件包、中文生态 | 关注抢占阈值/功能安全积累、已用 Azure RTOS 的团队 |

> 版权/版本说明：文中许可证与特性为公开常识范围内摘要，**不是法律意见**；ThreadX/Zephyr/RT-Thread/FreeRTOS 的版本与许可证条文以官方仓库 LICENSE 与发布说明为准。

## 3. 常用 API 对照（最小集）

| 操作 | FreeRTOS 原生 | CMSIS-RTOS2（FreeRTOS wrapper / RTX5） | Zephyr | RT-Thread | ThreadX |
|---|---|---|---|---|---|
| 创建任务 | `xTaskCreate()` | `osThreadNew()` | `k_thread_create()` | `rt_thread_create()` | `tx_thread_create()` |
| 相对延时 | `vTaskDelay(pdMS_TO_TICKS(n))` | `osDelay(n)` | `k_msleep()` | `rt_thread_mdelay()` | `tx_thread_sleep(ticks)` |
| 周期任务 | `vTaskDelayUntil()` | `osDelayUntil()` | `k_sleep(K_TIMEOUT)`（周期需手算） | `rt_thread_delay_until()` | 手算 + `tx_thread_sleep()` |
| 互斥量 | `xSemaphoreCreateMutex()` | `osMutexNew()` | `K_MUTEX_DEFINE()` / `k_mutex_lock()` | `rt_mutex_create()` / `rt_mutex_take()` | `tx_mutex_create()` / `tx_mutex_get()` |
| 二值/计数信号量 | `xSemaphoreCreateBinary()` / `xSemaphoreCreateCounting()` | `osSemaphoreNew()` | `k_sem_init()` / `k_sem_take()` / `k_sem_give()` | `rt_sem_create()` / `rt_sem_take()` / `rt_sem_release()` | `tx_semaphore_create()` / `tx_semaphore_get()` / `tx_semaphore_put()` |
| 队列/消息 | `xQueueCreate()` / `xQueueSend()` | `osMessageQueueNew()` / `osMessageQueuePut()` | `k_msgq_init()` / `k_msgq_put()`（流：`k_fifo`） | `rt_mq_create()` / `rt_mq_send()` | `tx_queue_create()` / `tx_queue_send()` |
| 事件标志 | `xEventGroupCreate()` | `osEventFlagsNew()` | `k_event`（`K_EVENT_DEFINE`） | `rt_event_create()` | `tx_event_flags_create()` |
| 软件定时器 | `xTimerCreate()` | `osTimerNew()` | `k_timer_init()` | `rt_timer_create()` | `tx_timer_create()` |
| ISR 安全接口 | `xSemaphoreGiveFromISR()` 等 `...FromISR` | 同服务的 `osXxx`（RTOS 层从 ISR 调用须遵守实现文档） | `k_sem_give()`、`k_msgq_put()` 等 ISR 可用（以文档为准） | `rt_sem_release()` 等 | `tx_semaphore_put()`、`tx_queue_send()` 等 ISR 可用（以文档为准） |
| 节拍频率宏 | `configTICK_RATE_HZ` | `osKernelGetTickFreq()` | `CONFIG_SYS_CLOCK_TICKS_PER_SEC` | `RT_TICK_PER_SECOND` | `TX_TIMER_TICKS_PER_SECOND` |
| 延时单位陷阱 | `pdMS_TO_TICKS`（宏）；`vTaskDelay(1)` 是 1 个 tick 不是 1ms | `osDelay(1)` 是 1 tick | `k_msleep` 是毫秒 | `rt_thread_mdelay` 是毫秒，`rt_tick_get` 是 tick | `tx_thread_sleep` 单位是 tick |

> 表里是「最小记忆锚点」；具体参数顺序、返回值类型、ISR 版本与上下文限制以对应官方头文件/文档为准。

## 4. 中断优先级的硬规则（跨 RTOS 差异）

| RTOS | 规则摘要（落地前对官方文档核对） |
|---|---|
| FreeRTOS（Cortex-M） | `configMAX_SYSCALL_INTERRUPT_PRIORITY` 与 `configPRIO_BITS`；调用 `...FromISR` 的 ISR 逻辑优先级数值必须 ≥ 该阈值（数值越大优先级越低）；高于阈值的 ISR 不得调用任何 FreeRTOS API（`freertos-spl-integration.md`、`hal-freertos-field-guide.md` §9） |
| RTX5 / CMSIS-RTOS2 | CMSIS-RTOS2 的 ISR 调用限制由实现定义；RTX5 有 `osPriorityISR` 等约定，中断中调用 `osXxx` 需符合文档 |
| Zephyr | ISR 中不得阻塞；多数内核对象 API 可 ISR-safe（如 `k_sem_give`），互斥量不能在 ISR 使用（以官方文档为准）；`CONFIG_` 配置中断优先级 |
| RT-Thread | 中断中只能用 `rt_sem_release` 等明确 ISR 安全的 API；`rt_thread_mdelay`/`rt_mutex_take` 等不得在 ISR 调 |
| ThreadX | 多数服务可在 ISR 调用（有 `TX_INTERRUPT_CONTROL` 等概念）；优先级与抢占阈值（preemption threshold）需配对设置 |

> 库内 114 条坑中与 RTOS 相关的：32（二值信号量当互斥量致优先级反转）、60（任务模板复制）、65（FreeRTOS 进 STOP 三件套）、
> 92（初始化竞态）、110（ISR↔线程裸标志）、113（RTT LOCK 竞态）、114（printf 钩子选错工具链）。

## 5. 迁移速查（库内样本视角）

### 5.1 FreeRTOS ↔ CMSIS-RTOS2（CubeMX 包装层）

- CubeMX 选的 FreeRTOS 可带 CMSIS_V1 或 CMSIS_V2 包装；`osThreadNew`/`osSemaphoreNew` 等映射到 FreeRTOS 原生。
- 包装层有额外静态内存开销与语义差（如栈大小单位：CMSIS 包装的 stack_size 以字节/字需看实现与文档）；
  库内样本混用两种 API 的工程要警惕「同一把锁两个名字」。
- 任务入口签名：原生 `void task(void *pv)` vs CMSIS `void task(void *argument)` 相同。

### 5.2 FreeRTOS → ThreadX（同板 rocketpi 对照，`rocketpi-rtos-ports.md`）

- 需要 `_tx_initialize_low_level()`：设未用内存起点（链接符号）、系统栈顶、SysTick 与 NVIC 优先级（样本：SVCall/PendSV 0xFF，SysTick 0x40）、`tx_kernel_enter()` 取代 `vTaskStartScheduler()`。
- 「三处改造」：`PendSV_Handler` 由汇编端口提供（注释 CubeMX 的默认 handler）；`SysTick_Handler` 加 `_tx_timer_interrupt()`；HAL 时基保留在定时中断（TIM1_UP_TIM10）。
- 任务创建：`tx_thread_create()` 第 7 参 priority、第 8 参 preempt_threshold（两者相同=同优先级线程不互相抢占）；栈用 `ULONG` 数组静态分配（`stack_size` 单位以头文件/文档为准）。
- 注意：ThreadX 的 `__tx_SVCallHandler` 在 CM 端口是 `while(1)` 占位（与 FreeRTOS SVC 启动首任务相反）——两套代码不能简单拼接。

### 5.3 FreeRTOS → Zephyr（范式不同）

- Zephyr 不是「换个内核库」：要写 `prj.conf`（Kconfig）、板级定义（HWMv2 的 `board.yml` / `.dts` / `board.cmake`）、用 `west build`；库内只有 rocketpi 板级五件套与 14 个示例（`rocketpi-rtos-ports.md` §4）。
- 需要习惯设备树 + 驱动模型，参考官方 Zephyr STM32 板卡模板；本库**无应用级实测样本**，样本出现后再升级此节。

### 5.4 FreeRTOS → RT-Thread

- RT-Thread Studio 工程带完整 BSP 驱动（`drv_*.c` 等）；**注意 Studio 模板默认时钟源 HSI**（样本 `drivers/board.h:45` `BSP_CLOCK_SOURCE "HSI"` 未改），换板/改 HSE 时先核对 `board.h`（与坑 55 同族）。

## 6. 资源预算与测量

| 项 | 方法 | 注意 |
|---|---|---|
| Flash/RAM 总占用 | `arm-none-eabi-size build.elf` 或 Keil map 文件 | 内核 Flash + 中间件 + 堆栈 + 静态缓冲分别列预算 |
| 堆使用（FreeRTOS） | `xPortGetFreeHeapSize()`、`xPortGetMinimumEverFreeHeapSize()` | 开启动态创建并检 heap 耗尽 |
| 任务栈高水位 | FreeRTOS `uxTaskGetStackHighWaterMark()`（单位随 port/版本：ARM_CM3/4 为字） | 留 ≥ 25% 余量；栈溢出 hook 必须实现 |
| 栈/堆单位 | FreeRTOS 原生栈深度参数是「字」；CMSIS-RTOS2 包装通常按字节 | 同一工程不要混算（`hal-freertos-field-guide.md` §7） |
| Zephyr/RT-Thread/ThreadX | 各自提供线程统计/栈检测配置（Zephyr thread analyzer、ThreadX `tx_thread_info_get` 等，以文档为准） | 本库无实测样本，需上板量 |

> F103C8 实测量级参考：`hal-freertos-field-guide.md` §7/§8（heap 3072 + 两任务 512B 栈已占 ~一半）；F4 上 RAM 宽裕但别忘 CCM 不可被 DMA 访问（`memory-layout-linker.md`）。

## 7. 选型检查单

- [ ] 是否真的需要 RTOS（轮询 + 时间片能解决吗）？需要哪些任务、各自优先级与周期已列出来。
- [ ] RAM/Flash 预算表已做（内核 + 堆 + 栈 + 静态缓冲 + 中间件）。
- [ ] 选型理由符合团队工具链（Keil/CubeIDE/GCC/CI）与许可约束（以官方 LICENSE 为准）。
- [ ] 若继续 FreeRTOS：三次配置（heap 方案、tick、configMAX_SYSCALL_INTERRUPT_PRIORITY、中断优先级分组）已核对。
- [ ] 若换 RTOS：中断向量接管/时基/FromISR 等价物/SysTick 与 HAL 时基冲突已按 §5 对照处理。
- [ ] 所有任务有错误处理/栈溢出 hook/看门狗喂狗安排。
- [ ] 未实测项（RTX5、Zephyr 应用级、RT-Thread 应用级）已在交付说明中如实标注，未写成「已验证」。
- [ ] 迁移后先跑 validator 工程级（VIOLATION 清零）+ 最小上电冒烟，再全量测试。

## 8. 诚实声明

- 本库**实测样本**：FreeRTOS（多工程，F1/F4/L0/WB）；**读码样本**：ThreadX、RT-Thread、Zephyr 板级（`rocketpi-rtos-ports.md`）；**无样本**：Keil RTX5、Zephyr 应用级、RT-Thread 应用级。
- 本文的许可证、体积、API 对照均为**选型参考**，非实测数据；写入产品的许可证合规请法务/官方 LICENSE 核对。
- 与 `references/rocketpi-rtos-ports.md`、`freertos-spl-integration.md`、`freertos-hal-integration.md`、`hal-freertos-field-guide.md` 互为索引。
