# 主机侧驱动单测范式（host driver unit testing）

> **实测声明**：本文两套模式（合成激励 / 弱符号注入）在本仓库 CI 里每天真跑
> （`tests/attitude/`、`tests/shell/`，gcc 本机编译并执行断言，非「看着对」）。
> 模式三（寄存器映射注入）是框架建议，**未实测**，按此声明使用。

## 1. 为什么在主机上测单片机代码

| 目标机测法的死穴 | 主机侧单测的解法 |
|---|---|
| 实物上没有真值基准（姿态角真值你不知道） | **合成激励**：已知真值 → 生成理想传感器数据 → 喂算法 → 断言收敛回真值 |
| 一轮「编译→烧录→接线→观察」分钟级 | gcc 编译执行秒级，断言自动判定 |
| printf 调试本身改变时序（ISR 里尤其致命） | 输出捕获在内存缓冲里，被测代码零改动 |
| 边界条件（超长输入/溢出/空参）实物难构造 | 用例直接喂极端值，覆盖矩阵随心排 |

**适用判据**：被测对象是「纯计算」或「带可注入 I/O 边界」的模块——姿态滤波、
shell 分词、CRC、协议打包、按键状态机。**不适用**：外设时序本身（I2C 波形对不对，
主机测不了，只能上板）。

## 2. 三种注入模式选型

| 模式 | 适用 | 实测状态 | 仓库样本 |
|---|---|---|---|
| 一：合成激励 + 双路径互证 | 纯算法（滤波/解算/控制律） | **CI 每天跑** | tests/attitude/ |
| 二：链接期弱符号注入 | 有固定 I/O 边界的模块（输出函数/传输函数） | **CI 每天跑** | tests/shell/ |
| 三：寄存器映射注入 | 硬件寄存器访问型驱动 | **未实测，框架建议** | 无 |

portable-lib-design.md §「mock 单测」讲过事件回调注入（MultiButton 式：被测库
收回调指针，测试直接喂事件）——那是库设计阶段就该预留的第四条路，本文不重复。

## 3. 模式一：合成激励 + 双路径互证（姿态滤波样本）

### 3.1 核心思想

实物上没有真值——**真值只在主机上是已知的**。流程：

```
已知真值姿态 (φ,θ,ψ)
   │  用【独立闭式】生成理想传感器数据（加速度/陀螺）
   ▼
喂被测滤波器（500~6000 步）
   │
   ▼
断言欧拉角收敛回 (φ,θ,ψ)，且不串轴
```

「双路径互证」是可信度的关键：生成激励的公式与滤波器内部公式**零代码共享**
（闭式用旋转矩阵第三行推导，滤波器走四元数积分）。两条独立推导路径互相咬合，
闭式错了滤波器不收敛，滤波器错了闭式对不上——**双方各自正确才都通过**。
任何一条路径抄另一条，测试就退化成「自己证自己」。

### 3.2 独立闭式（生成静止比力）

```
R = Rz(ψ)Ry(θ)Rx(φ) 的第三行 = [-sinθ, cosθ·sinφ, cosθ·cosφ]
静止比力 = R^T·[0,0,1]（重力在体坐标系的投影）
accel = [-sinθ, cosθ·sinφ, cosθ·cosφ]     （单位 g）
```

```c
/* 与滤波器内部公式零共享——独立推导路径 */
static void gen_accel(float roll_deg, float pitch_deg, float out[3])
{
    float r = roll_deg * DEG, p = pitch_deg * DEG;
    out[0] = -sinf(p);
    out[1] =  cosf(p) * sinf(r);
    out[2] =  cosf(p) * cosf(r);
}
```

### 3.3 确定性噪声（LCG）

```c
static float noise(void)
{
    static unsigned int seed = 12345u;
    seed = seed * 1664525u + 1013904223u;
    return ((int)(seed >> 16) % 2001 - 1000) / 100000.0f;  /* ±0.01 */
}
```

固定种子的 LCG：**同一台机器任何一次跑，噪声序列逐位一致**——失败可复现，
不会出现「偶尔红偶尔绿」的薛定谔测试。不要用 `rand()`（种子随环境漂移）。

### 3.4 用例矩阵（7 组，两类）

**收敛类**（黑盒行为）：
1. 静止水平三轴全零 → 收敛 (0,0,0)
2. 恒定 roll 30° → roll 收敛 30 且 pitch/yaw 不串轴
3. 恒定 pitch 20° → 符号正确（x 轴读负）
4. 组合倾斜 roll 10 / pitch −5
5. yaw 纯积分：30°/s × 3s = 90°（yaw 不可观，纯陀螺积分验证）

**白盒机制类**（只有读过实现才想得出的用例，测的是机制不是现象）：

6. **ki=0 零偏稳态**：陀螺 x 零偏 0.05 rad/s 无积分项时，比例项与零偏平衡，
   稳态倾角 = asin(bias/kp) ≈ 2.866°——断言滤波器停在理论值上
7. **ki>0 零偏吸收**：roll 归零 + 内部积分项 = −0.05（等于负零偏）——直接窥探内部状态

白盒用例是单测真正的护城河：黑盒断言「收敛了」，白盒断言「按推导的机制收敛」。

### 3.5 断言框架（零依赖自建）

```c
static int g_pass = 0, g_fail = 0;
#define CHECK(cond, name) do { \
    if (cond) { g_pass++; } \
    else { g_fail++; printf("  FAIL: %s\n", name); } \
} while (0)
/* main 末尾：return g_fail ? 1 : 0;  ← 退出码给 CI 用 */
```

不引第三方框架（Unity/CMocka）——两文件几十行的事，依赖比价值重。

## 4. 模式二：链接期弱符号注入（shell 样本）

### 4.1 核心：弱符号被强符号覆盖

被测模块的输出边界声明为弱符号：

```c
/* shell.c 内 */
__attribute__((weak)) void shell_write(const char *data, unsigned int len)
{ /* 目标机版本：UART 发送 */ }
```

测试文件提供**同名强符号**，链接器自动选强符号——被测代码一行不改，
输出全部拐进测试的捕获缓冲：

```c
/* test_shell.c 内 —— 强符号覆盖 */
static char g_cap[16384];  static unsigned int g_cap_len;
void shell_write(const char *data, unsigned int len)   /* 无 weak：强符号 */
{
    for (unsigned int i = 0; i < len; i++)
        if (g_cap_len < (sizeof g_cap) - 1)
        { g_cap[g_cap_len++] = data[i]; g_cap[g_cap_len] = '\0'; }
}
```

```c
static int cap_has(const char *needle) { return strstr(g_cap, needle) != NULL; }
#define CHECK_STR(needle) CHECK(cap_has(needle))   /* 输出包含某子串 */
```

### 4.2 适用前提与局限

- 前提：I/O 边界收敛为**少数几个函数**（write/read/delay）——这正是好模块该有的样子
  （见 shell-cli-design.md 的零依赖 shell 设计）。
- 局限：弱符号注入发生在**链接期**，被测 .c 必须与测试 .c 一起重新编译——
  对闭源 .lib 无效；对 `static` 函数无法单独注入（只能从公共入口驱动）。
- 弱符号空实现留在产品固件里不碍事（零开销），不需要 `#ifdef TEST` 双版本。

## 5. 模式三：寄存器映射注入（**未实测，框架建议**）

给直接怼寄存器的驱动（`GPIOA->BSRR = ...`）做主机测试的思路——把寄存器访问
宏化，测试时指向普通内存：

```c
/* 驱动侧 */
#ifdef HOST_TEST
  #include "mock_regs.h"          /* REG(GPIOA_BASE+0x18) → 普通数组元素 */
  #define REG(x) mock_reg(x)
#else
  #define REG(x) (*(volatile unsigned int *)(x))
#endif

/* 测试侧：初始化 mock 内存 → 调驱动函数 → 断言 mock 内存里的寄存器终值
 * （状态机输出、配置序列、标志清除顺序都能测） */
```

**声明**：此模式本仓库无 CI 实跑样本，结构上与 mock 思路一致（BQ769x0 驱动
用的依赖注入三通道是它的函数指针变体，见 bms-bq769x0-hal.md），首次落地时
先在一个小驱动上验证框架本身，再推广。

## 6. 跑法与 CI 集成

```bash
# 本机（Windows/Linux 任意 gcc；MSYS 下 gcc 可用）
gcc -std=c99 -Wall -Wextra -I templates tests/attitude/test_attitude.c templates/attitude_mahony.c -lm -o test_attitude
./test_attitude        # 输出每组用例 PASS/FAIL，退出码 0/1

gcc -std=c99 -Wall -Wextra -I templates tests/shell/test_shell.c templates/shell.c -o test_shell
./test_shell
```

CI（.github/workflows/build.yml 的 host-test 步骤）跑同一命令——**测试在
哪里跑不重要，断言退出码进 CI 才重要**：以后任何改动弄坏滤波器或 shell，
CI 先红，烧板子之前就知道。

## 7. 给自写驱动加测试的检查单

- [ ] 被测对象拆到了「纯计算 / 可注入边界」？拆不动先重构，别硬测
- [ ] 有真值基准吗？没有 → 合成激励（真值只在主机上已知）
- [ ] 激励生成公式与被测算法**零代码共享**？（防自己证自己）
- [ ] 噪声/随机输入用固定种子 LCG？（可复现）
- [ ] 至少一个白盒用例（断言机制推导值，不是只断言现象收敛）？
- [ ] 断言自建零依赖，main 返回 g_fail ? 1 : 0？
- [ ] 测试命令进了 CI（或至少进了 README 可复制的命令行）？
- [ ] 边界用例齐全：空输入/超长输入/全零/溢出附近？
- [ ] 声明清楚哪些测了（主机可测）/哪些测不了（时序/电气）→ 上板验证？
