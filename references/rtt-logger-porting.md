# RTT 实时日志移植与内存序（SEGGER 官方源 + dbger 集成样本）

> 来源：[segger.com 官方 RTT 源码包 8.10d](https://www.segger.com/products/debug-probes/j-link/technology/about-real-time-transfer)（镜像 [HosseinSagha/segger-rtt](https://github.com/HosseinSagha/segger-rtt)，BSD-style SEGGER 许可）；[shadowthreed/dbger](https://github.com/shadowthreed/dbger)（UART/RTT 双通道日志模块，2026-03 仍活跃）。
> 实测状态：**📖 读码样本（v0.14.4）**——本机无 J-Link 探针，未上板会话；目标侧源码全文读码+validator 工程级 0V0W。真会话验证后升「实测」。EventRecorder 节为官方文档摘编（组件黑盒无源码）。

## 1. 工程档案（两样本 + 一组件）

| 样本 | 形态 | 价值点 |
|---|---|---|
| SEGGER 官方源 8.10d | RTT/（SEGGER_RTT.c 1800 行 + printf + ARMv7M 汇编优化版）+ Config/ + Syscalls/（GCC/IAR/Keil/SES 四工具链 printf 重定向）+ Examples/ | 库本体：无锁环形缓冲、DMB 内存序、LOCK 四档裁剪——**坑 96（volatile/内存序）的工业级正面教材** |
| dbger | 单对 dbger.c/h（106+153 行）+ 6 级日志宏 + J-Scope 通道复用样本 + RTT CMD | 工程集成视角：CubeMX 工程怎么嵌、MDK RTE 怎么勾 |
| ARM EventRecorder | MDK 组件（二进制 + SCVD XML 描述） | 文档摘编级（§8）：NoInit RAM 崩溃证据跨复位存活 |

定位：RTT（Real-Time Transfer）是目标侧极小代码（一个控制块+两环形缓冲）+ 调试探针侧直接读 RAM 的日志通道。**不占用 UART、不占 SWD 带宽（J-Link 在 CPU 运行时经调试口读内存）、printf 重定向后应用零改动**。

## 2. 控制块与双向缓冲（SEGGER_RTT.h）

```c
typedef struct {
  const     char*    sName;       // 可选名，J-Link 端显示用
           char*    pBuffer;     // 指向缓冲区
  unsigned           SizeOfBuffer;
  volatile unsigned  WrOff;       // BUFFER_DOWN: 本端只读（host 写），必须 volatile
           unsigned  RdOff;       //           本端写，故意非 volatile（寄存器缓存优化）
  volatile unsigned  Flags;       // host 可能改模式
} SEGGER_RTT_BUFFER_DOWN;
typedef struct { /* 镜像：WrOff 非 volatile、RdOff volatile */ } SEGGER_RTT_BUFFER_UP;
```

`_SEGGER_RTT` 控制块 = `acID[16]`（"SEGGER RTT" 魔数）+ MaxNumUp/DownBuffers + `aUp[SEGGER_RRT_MAX_NUM_UP_BUFFERS]` + `aDown[...]` + CACHE_LINE 对齐 padding。

**关键纪律（volatile 精确制导）**：每个方向里，「对端（调试器经 J-Link）可能随时改」的指针才 volatile；本端独写的指针**故意不加**——编译器可寄存器缓存 WrOff 在写循环里递增，循环结束一次落内存。这不是省事，是**单写者协议的精确表达**；全加 volatile 会丢掉这个优化，漏加会读到 stale 值。对照坑 15（volatile 缺失）与坑 96（内存序）。

满/空区分牺牲 1 字节：`WrOff == RdOff - 1`（mod Size）即满——不做差值符号判断，省指令。

## 3. J-Link 怎么找到控制块：地址无关魔数扫描

RTT 控制块**不需要固定地址、不需要链接器改动**：J-Link 侧在 RAM 里搜索 "SEGGER RTT" 16 字节魔数。对比三种调试通道的侵入成本：

| 通道 | 定位方式 | 链接器 | 占用 |
|---|---|---|---|
| UART printf | 固定外设 | 无 | UART 外设+波特率 |
| 半主机（semihosting） | BKPT 指令 | 无 | **停机**（每条输出冻结 CPU，量产必删） |
| ITM/SWO | 固定组件地址 | 特殊 | SWO 引脚+St-Link 兼容性 |
| **RTT** | 内存魔数扫描 | **零改动** | ~1.5KB RAM+零引脚 |

发布语义（_DoInit 的精妙处）：初始化串故意写成倒序 `"\0\0\0\0\0\0TTR REGGES"` 然后**逐字节倒着拷**进 acID——初始化中途 RAM 里永远不出现完整的 "SEGGER RTT"，防止 J-Link 在字段还没填好时就发现控制块读到垃圾。前后各一道 `RTT__DMB()`。这是「先写数据、后发布标志」的工业级示范（同 hardfault-forensics 的报告通道纪律）。控制块可链接到 NoInit 区，复位后懒初始化（INIT 宏查 `acID[0] != 'S'`）。

## 4. 无锁协议与内存序（_WriteBlocking 全文要点）

```c
do {
  RdOff = pRing->RdOff;      // 每轮重读：host 随时在消费（注释原文）
  /* 两种方向算出剩余空间，MIN(到 wrap 的距离, NumBytes) */
  memcpy(pDst + SEGGER_RTT_UNCACHED_OFF, pBuffer, NumBytesToWrite);
  RTT__DMB();                // 数据先落内存
  pRing->WrOff = WrOff;      // 指针后落——消费者只见完整数据
} while (NumBytes);          // BLOCK 模式：写满自旋等 host 消费
```

- **`RTT__DMB()` 在 WrOff 赋值前**：Cortex-M7 有写缓冲，无屏障时字节还没落内存、指针已更新——host 读到指针去读缓冲区，读到旧数据。M0/M1 无 DMB（顺序执行无乱序）；M4「保守开启」（与 M7 无法用宏区分）；M23/M33/M85/A/R 全开。
- **UNCACHED_OFF**：带 Cache 的芯片，控制块与缓冲可被标记 Non-Cacheable，或用偏移访问 uncached 别名地址——保证 host 直读内存看到的是真实数据（DMA 一致性同族问题，坑 110 家族视角）。
- **单写者单读者**：target 写 WrOff 读 RdOff；host 写 RdOff 读 WrOff——每个指针单写，天然免锁；LOCK 只为多任务/多 ISR 同写一通道。

## 5. LOCK 四档：并发裁剪（SEGGER_RTT_Conf.h L135~240）

| 芯片 | LOCK 实现 | 含义 |
|---|---|---|
| ARMv6-M / ARMv8-M Baseline（M0/M0+/M23） | PRIMASK 禁全中断 | 无 BASEPRI 可用 |
| ARMv7-M / 7EM / 8-M Mainline（M3/M4/M7/M33） | `BASEPRI = SEGGER_RTT_MAX_INTERRUPT_PRIORITY`（默认 0x20），完写 BASEPRI=0 | **只屏蔽优先级数值 ≥0x20 的中断**——注释明示须与 FreeRTOS `configMAX_SYSCALL_INTERRUPT_PRIORITY << (8-configPRIO_BITS)` 对齐（embOS 为 128u） |
| A/R 核 | CPSR | — |
| RISC-V | mstatus | — |
| 其他/裁剪 | 空展开 | 单线程调用时零开销 |

**约束（移植时必须核对）**：所有会写 RTT 的 ISR，其 NVIC 优先级数值必须 ≥ BASEPRI 值（逻辑优先级更低或相同）。0x20 默认=FreeRTOS 常见默认 5<<(8-4)。若你的高速 ISR 优先级数值 <0x20（逻辑更高），它写 RTT 时 LOCK 挡不住别的写者 → WrOff 竞态 → 缓冲损坏。见坑 113。

## 6. 三种写模式与选型

| MODE | 行为 | 选型 |
|---|---|---|
| `SEGGER_RTT_MODE_BLOCK_IF_FULL` | 写满自旋等 host 消费 | 交互/命令响应（不能丢）；**ISR 里禁用**（自旋=坑 91 家族） |
| `SEGGER_RTT_MODE_NO_BLOCK_SKIP` | 环形覆盖**最旧**数据，返回 0 | 日志流、J-Scope 波形（新数据比旧的重要） |
| `SEGGER_RTT_MODE_NO_BLOCK_TRIM` | 截断本次写入，返回实写数 | 严格定长帧 |

配置/分配通道：`SEGGER_RTT_ConfigUpBuffer(idx, name, buf, size, flags)` 运行期重配；`SEGGER_RTT_AllocUpBuffer(...)` 用预设槽位。默认 3 上 3 下，通道 0 = "Terminal"（RTT Viewer 的标准终端）。

## 7. printf 重定向（按工具链选 Syscalls 文件）

| 工具链 | 文件 | 钩子 |
|---|---|---|
| GCC / newlib | `SEGGER_RTT_Syscalls_GCC.c` | **`_write` 与 `_write_r`（newlib 可重入版，include <reent.h>）双实现**，都转 `SEGGER_RTT_Write(0, ptr, len)` |
| Keil MDK | `SEGGER_RTT_Syscalls_KEIL.c` | `fputc`（405 行多套条件）；或 **MDK RTE 勾 Compiler→I/O→STDOUT(user)**（dbger.h 注释实证：必须勾，否则 printf 不出 RTT） |
| IAR / SES / CrossWorks | 对应 Syscalls 文件 | 同族钩子 |

条件编译守卫：`(defined __GNUC__) && !(defined __SES_ARM) && !(defined __CROSSWORKS_ARM) && !(defined __ARMCC_VERSION) && !(defined __CC_ARM)`——armclang 也是 __GNUC__，靠 __ARMCC_VERSION 排除。见坑 114（钩子选错工具链文件=printf 死活不出的头号原因）。

`SEGGER_RTT_printf.c` 自带轻量 printf（`SEGGER_RTT_printf(0, "%d", x)`）：不支持 %f（库注释明示——省 5KB+）；要浮点用完整 printf 重定向。

## 8. dbger 集成层与 J-Scope 通道复用（工程视角样本）

dbger 六级日志宏（AST/ERR/WAR/INF/DBG/VBS）+ `LOG_BY_RTT`/`LOG_BY_UART` 编译期双选同 API。**J-Scope 通道复用**（dbger.h 注释全文实证）：

```c
#pragma pack(push, 1)                // 字节对齐，否则 J-Scope 解析错位
typedef struct { uint16_t u2; uint8_t i1; } JSCOPE_TYPE_t;
#pragma pack(pop)
uint8_t JSCOPE_BUF[512] __attribute__((aligned(4)));
// init 后：
SEGGER_RTT_ConfigUpBuffer(1, "JScope_u2i1", JSCOPE_BUF, 512, SEGGER_RTT_MODE_NO_BLOCK_SKIP);
while (1) { jscopeData.u2 = ...; SEGGER_RTT_Write(1, &jscopeData, sizeof(jscopeData)); }
```

通道 1 命名 `JScope_u2i1`（格式符 u1/2/4、i1/2/4、t4=µs 时间戳；作者实测注记 t4 一直失败）。J-Link 端 J-Scope 按通道名格式实时画波形——**同一 RTT 体系跑文本日志+图形化示波器**，零额外引脚。2025-11 加 RTT CMD（host→target 下行命令，Down 通道复用）。

## 9. EventRecorder 摘编（ARM 官方文档，组件黑盒）

- 形态：MDK 组件（EventRecorder.c 组件二进制 + .SCVD XML 事件描述）——`EventRecorderInitialize()`/`EventStart()` 事件点标注，µVision Component Viewer 可视化。
- **事件缓冲放 NoInit RAM**（官方文档推荐选项）：复位不覆盖，崩溃现场事件跨重启存活——与 hardfault-forensics 的「复位带证据」同族思路，两体系可互证。
- CMSIS-View 文档：[arm-software.github.io/CMSIS-View/main/er_use.html](https://arm-software.github.io/CMSIS-View/main/er_use.html)；配置：[support.arm.com 101407](https://support.arm.com/documentation/101407/0540/Debugging/Debug-Windows-and-Dialogs/Event-Recorder/Setup-Event-Recorder)。
- 依赖 Keil 生态（MDK-Middleware/CMSIS 组件已预标注 SCVD）；GCC 轨无官方组件（RTT 无此限制——库是纯 C 源码）。

## 10. validator 记录（活标杆）

工程级传入 5 文件（SEGGER_RTT.c + printf.c + Syscalls_GCC.c + dbger.c + SpeedTestApp.c）：**PASS 0V0W**——volatile 精确制导（该加的加、单写者不乱加）、无 ISR 名函数、无阻塞调用进 ISR 假象。与 MultiButton 同级：**「生成的代码该长什么样」的活标杆**（validator 纪律的满分答案可直接对照）。

## 11. 生成检查单（RTT 轨交付自检）

1. LOCK 档位与芯片核匹配（M0 系=PRIMASK 档，别用 BASEPRI 宏）；RTOS 工程核对 BASEPRI 值 = `configMAX_SYSCALL_INTERRUPT_PRIORITY << (8-configPRIO_BITS)`。
2. 枚举所有会写 RTT 的 ISR 的 NVIC 优先级数值，全部 ≥ BASEPRI 值（坑 113 核对动作）。
3. printf 重定向文件与工具链匹配（GCC=_write_r / MDK=fputc+勾 RTE STDOUT(user)）（坑 114）。
4. 日志通道 MODE 用 NO_BLOCK_SKIP；ISR 内严禁 BLOCK 模式（自旋死等）。
5. 缓冲对齐 `__attribute__((aligned(4)))`；J-Scope 结构体 `#pragma pack(1)`。
6. 独立通道分离：文本日志通道 0 / 二进制波形通道 1+（命名 JScope_ 前缀），不混写。
7. 需要崩溃证据存活 → 控制块+缓冲链接 NoInit 段（配 hardfault-forensics 复位带证据方案）。
8. RAM 预算声明：控制块 ~100B + 每通道 SizeOfBuffer（默认上 1024/下 16，可调）。
9. CMake 轨：FetchContent 或 add_subdirectory 引 jlink_rtt-cmake（[github.com/jmacheta/jlink_rtt-cmake](https://github.com/jmacheta/jlink_rtt-cmake)）。
10. 声明实测状态：无 J-Link 探针时标注「读码样本/编译未会话」，不冒充实测（本篇自身即此口径）。
