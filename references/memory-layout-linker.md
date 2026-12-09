# 内存布局与链接指南（Flash 分区 / VTOR / 掉电安全 / RAM）

> **实测声明**：本文聚合本技能库已沉淀的实测结论（各节标注工程来源）。
> 唯一例外：**F4 CCM RAM 不可 DMA** 为 ST 参考手册结论，本机无实测样本，
> 使用前自行验证（§8）。GCC/.ld 视角的布局语法见 gcc-cmake-toolchain.md。

## 1. 地址空间全景（F1/F4 通用骨架）

```
0x0800_0000  Flash（代码+常量+data 初值；分区主场 §3~§6）
0x2000_0000  SRAM（data/bss/heap/stack；NoInit 段 §7）
0x1000_0000  F4 专属 CCM RAM（64~128K，§8）
0x1FFF_F7E8  F1 系统存储区（UID/容量，只读；stm32-stdperiph-api.md §13）
0x0000_0000  boot 映射（F1=Flash 直映；有 BootLoader 时这里是向量表的"视角"）
```

## 2. 三层视图：谁负责哪段布局

| 层 | Keil | GCC/CMake | 改布局的正确位置 |
|---|---|---|---|
| 芯片容量边界 | IROM1/IRAM1 对话框 | .ld MEMORY 块 | 两处同义，**改必须同步**（坑 64/67 的全部悲剧） |
| 段布局 | scatter（默认自动） | .ld SECTIONS | GCC 显式；Keil 默认不需要碰 |
| 运行时重定位 | SystemInit 里 VTOR | 同左 | 代码层：`SCB->VTOR = 0x0800C000`（§4） |

## 3. Flash 分区四范式（全部库内实测）

| 范式 | 布局 | 实测工程 | 适用 |
|---|---|---|---|
| **单区** | 全 Flash 归链接器 | 库内绝大多数工程 | 无掉电参数、无 OTA |
| **参数页** | 末页划出给参数；IROM1 缩到参数页起点 | 江协 15-1（0x0800FC00） | 少量掉电参数 |
| **IAP 双区** | Boot 前 48K + APP 0x0800C000 + FLAG sector2 | OV-Watch（smartwatch §2） | 现场串口/无线升级 |
| **OTA 双 slot + 两阶段激活** | slotA/slotB + magic 标记，新镜像先写备区再翻转 | HUB75D 时钟（两阶段 magic/jump 八步）、XRobot（ota-secure-patch 设计参考） | 产品级远程升级 |

**选型**：参数量 <1 页 → 参数页；要现场升级 → IAP；要无人值守远程升级+防回滚 →
双 slot（ota-secure-patch-boot.md 的 ECDSA 签名与防回滚计数）。

## 4. 向量表重定位与 APP 跳转（OV-Watch 实测样本）

有 BootLoader 时 APP 侧两件事缺一变砖（坑 64 全文）：

```c
/* ① APP SystemInit：VTOR 指向 APP 基址（注释「与 Keil IROM1 必须同步」） */
SCB->VTOR = FLASH_BASE | 0xC000;

/* ② Boot 跳 APP 五件套（OV-Watch IAP_main.c 实测顺序） */
SysTick->CTRL = 0;  SysTick->LOAD = 0;  SysTick->VAL = 0;   /* 停节拍 */
__disable_irq();                                            /* 关全局中断 */
uint32_t sp = *(volatile uint32_t*)(APP_ADDR);              /* APP 栈顶 */
uint32_t pc = *(volatile uint32_t*)(APP_ADDR + 4);          /* Reset 入口 */
__set_MSP(sp);
((void(*)(void))pc)();                                      /* 跳 */
```

反面教材（坑 64）：改了 VTOR 没改 IROM1 → APP 长大覆盖 Boot → 变砖；
改了 IROM1 没改 VTOR → 中断进错向量表 → HardFault。**两个数字永远成对出现**。

## 5. 掉电安全写入三要素（heater + OV-Watch 双实测）

写入中途掉电是必然事件，安全设计三要素：

1. **魔数三态**：首半字 0xA5A5 区分「从未写过 / 写过有效 / 擦过待写」
   （江协 15-1 Store_Init 实测）。
2. **先擦后写的掉电窗口**：ErasePage→Program 之间掉电=数据全丢——**升级镜像
   先写完、验完、最后才写 FLAG**（OV-Watch：Ymodem 收完写「APP FLAG」两字，
   中途掉电无 FLAG 不跳转、可重升）。
3. **校验覆盖度**：半条记录+旧校验和仍通过 → 假数据上线（坑 57 实录）。
   对策：校验覆盖**本条记录完整字段**（含长度+序号），不只覆盖数据段。

## 6. 磨损均衡：追加式（heater 实测，300W 加热台 24/7 设备）

Flash 页寿命 ~10K 擦写。参数每次保存都擦同页=一个月写穿。追加式：

```
参数页（heater 三页环写）：
[头][记录1][记录2]...[记录N][空...]   ← 保存=只追加一条（页内无擦除）
                        ↑ 最新有效记录 = 最后一条 CRC 通过的
写满 → 擦页 → 写头+最新一条 → 继续
掉电窗口：任意时刻掉电，前面记录仍在（最坏丢最后一条，读上一条）
```

写入频率 >1 次/小时的长寿命设备必须上；每天几次的用参数页直写即可
（10K 次≈27 年）。简单版（单页+计数头换向）见 heater-temp-control-spl.md。

## 7. RAM 布局与 NoInit 段（hardfault-forensics 配套）

- **栈预算**：中断嵌套 ×（每层栈帧 + 局部缓冲）；FreeRTOS 下任务栈独立
  （hal-freertos-field-guide.md 的栈精算法则）。
- **NoInit 段**：复位后不清零的 RAM 区——崩溃取证把现场（PC/CFSR/关键状态）
  存这里，复位带证据重启读出（hardfault-forensics.md 实测模板）：
  ```c
  __attribute__((section(".noinit"))) crash_report_t g_crash;   /* GCC */
  /* Keil: #pragma location / scatter 加一块 ZI NOINIT 段 */
  ```
- 占用估算（纪律模式交付物）：Code+RO+RW≈Flash，RW+ZI≈RAM——
  assets/spl-project-template.md 的算法，GCC 轨直接看 .map/size 输出。

## 8. F4 CCM RAM：能放什么不能放什么

> ⚠️ **ST 参考手册结论，本库无实测样本**——F4 的 CCM（0x10000000，64~128K）
> **挂在 D-Bus 上，无 DMA 访问路径**。适合：纯 CPU 使用的算法缓冲（FFT 中间
> 数组/滤波器状态）。不适合：任何 DMA 目标（ADC DMA/串口 DMA/SPI DMA/
> DCMI/LTDC 帧缓冲）。Linno（F407）未用 CCM，无正面/反面数据；首次使用
> 先用一小块做 DMA 失败复现验证。

## 9. 决策树（一次问完）

```
需要掉电保存参数？──否──→ 单区
    │是
写频率 > 1次/小时？──否──→ 参数页（IROM 缩！坑 67）
    │是                        │
    └──→ 追加式磨损均衡        └── 校验三要素齐全？（§5）
需要现场升级？──是──→ IAP 双区（VTOR+IROM1 成对改！坑 64）
需要远程升级/防回滚？──是──→ 双 slot+两阶段激活（ota-secure-patch-boot.md）
崩溃要带证据复位？──是──→ 加 NoInit 段（hardfault-forensics.md）
```

## 10. 检查单

- [ ] 分区方案按 §9 决策树选了？每个分区边界数字在**两处**（链接器+代码）成对出现？
- [ ] 参数页存在时 IROM1/LENGTH 是否缩到参数页起点（坑 67：链接器静默覆盖）
- [ ] APP 基址：VTOR、IROM1、跳转五件套 APP_ADDR 三个数字一致（坑 64）
- [ ] 掉电窗口：升级先写完+验完+最后写 FLAG？校验覆盖整条记录？
- [ ] 长寿命设备：追加式磨损均衡？页头魔数三态？
- [ ] NoInit 用了：复位后验证过内容确实存活（软复位+上电复位两种）
- [ ] CCM（F4）：确认没有 DMA 目标落进去（含 HAL 句柄内部缓冲）
- [ ] RAM 预算表：栈（含最深嵌套）+堆+静态+NoInit 全列了？
