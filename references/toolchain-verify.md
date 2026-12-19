# 工具链与上板验证：从静态纪律到实机（构建 / 烧录 / 调试 / 寄存器核对）

> **何时读**：代码要编译、烧录、上板运行、读寄存器核对、接入调试器，或要把「验证步骤」写进交付契约时。
> **先读** [hardware-safety.md](hardware-safety.md)：首次上电、烧录/擦除/改选项字节（RDP）、使能电机/加热等执行器之前，必须先列出「要执行的命令 + 影响 + 回退路径」并等用户确认。
> **实测状态（重要，先看清楚）**：
> - 本技能**已验证**的层：validator 静态检查、host 单测、CI 的 arm-gcc 真实编译（模板/示例）。
> - 本机（2026-12 核查）**未安装** arm-none-eabi-gcc / OpenOCD / pyOCD / probe-rs / STM32CubeProgrammer / J-Link / Keil UV4。
> - 因此本文的构建/烧录/调试命令是**方法参考（未在本机实测）**；与各工具文档若有出入，以工具 `--help` 与实际工程输出为准。没接过硬件前，交付契约的「是否接过硬件」必须写「否」。
> **来源声明**：构建/烧录/调试命令框架借鉴社区技能 `zhinkgit/embeddedskills`、`XZhaoSudo/stm32debug-skill`、`TaoCosmo-Dev/STM32_AutoDebug_Universal_Kit`、`Open-CMSIS-Pack/cmsis-skills`（方法参考）；GCC/CMake 细节见 [gcc-cmake-toolchain.md](gcc-cmake-toolchain.md)，链接区/IAP 见 [memory-layout-linker.md](memory-layout-linker.md)。

## 1. 验证金字塔（六层，逐层过关）

| 层 | 做什么 | 通过判据 | 常见错误 |
|---|---|---|---|
| L0 静态纪律 | `validate_generated.py` 工程级一次传齐应用 `.c`（坑 110） | VIOLATION=0；WARNING 逐条解释 | 分目录各跑一次=假 PASS |
| L1 主机单测 | 纯逻辑（状态机/协议/滤波）在 PC 上跑（host-driver-testing.md） | 断言全过；覆盖边界 | 只测正常路径 |
| L2 交叉编译 | 工具链编译 → 0 error；警告逐条看完；查 FPU/优化/链接脚本 | 退出码 0 + 大小合理 | 用 `-w` 盖警告；模板从没编译过（坑 100） |
| L3 烧录 + 寄存器核对 | 烧录并校验；复位后读回关键寄存器对照期望值 | 校验通过；寄存器=脚本算出的期望值 | 凭心算写期望值（0x07405408 vs 0x06405407 教训） |
| L4 外设实测 | 串口/屏/LED/电机/传感器现象与接线表逐项对照 | 与需求/波形/日志一致 | 只看「灯亮了」不看数据 |
| L5 异常场景 | 断电、热插拔、看门狗、满缓冲、非法输入、长时间运行 | 有恢复路径，不挂死，不丢数据 | 只做上电一次演示 |

**各层对应交付契约**：L0–L2 写进「跑过什么」；L3–L5 写进「是否接过硬件 / 物理检查」；没做的那层写「未做」，不得含糊。

## 2. 构建（方法参考）

### 2.1 Keil MDK 命令行

```bat
REM 在工程目录（.uvprojx 所在目录）执行；-j0 无 GUI，-o 输出构建日志
UV4.exe -b project.uvprojx -j0 -o build_log.txt
REM -r 全重建（改了优化选项/模板/链接脚本后做一次）
UV4.exe -r project.uvprojx -j0 -o build_log.txt
```

退出码：`0`=无错误无警告，`1`=仅有警告，`2`=有错误，`3`=致命错误；其余失败以 `-o` 日志为准（请以 Keil 文档/实际行为核对）。

- 产物在工程配置的 Output 目录（常见 `Objects\`：`.axf` / `.hex` / `.bin` / `.map`）。
- 路径尽量不含空格/中文（某些工具链和探针的脚本对此敏感）。
- 日志里搜 `Error(s)` / `Warning(s)`；**警告也要看**（未初始化局部、隐式声明、截断转换往往就是 bug 源头）。
- 芯片型号、IROM/IRAM、启动文件、密度宏是否与 `detect_mcu_project.py` 的输出一致——不一致先修工程，别硬生成。

### 2.2 GCC / CMake（命令参考，模板见 gcc-cmake-toolchain.md）

```bash
cmake -S . -B build -G Ninja -DCMAKE_TOOLCHAIN_FILE=cmake/toolchain.cmake -DCMAKE_BUILD_TYPE=Debug
cmake --build build --parallel
arm-none-eabi-size build/fw.elf
arm-none-eabi-objcopy -O ihex build/fw.elf build/fw.hex
arm-none-eabi-objdump -h build/fw.elf    # 看 .rodata/.data/.bss 段大小
```

判断清单：

- 链接输出无 `undefined reference`（缺 HAL/SPL 源文件、缺启动文件、缺 `--specs=nano.specs`）；
- `-mfloat-abi=hard -mfpu=fpv4-sp-d16`（F4 等 Cortex-M4F）是否真的生效（坑 70：CMake 模板里被注释掉，全跑软浮点也没人发现）；
- `-ffunction-sections -fdata-sections` + `-Wl,--gc-sections`；
- 内存：`text+data` ≈ Flash，`data+bss` ≈ RAM；对照链接脚本/启动文件里的 `Stack_Size`/`Heap_Size`；
- 源码文件大小 ≠ 链接后的体积，永远看 map 文件的 `.rodata`/段分布。

### 2.3 IAR / STM32CubeIDE（方法参考）

```bat
:: IAR Build Tools
IarBuild.exe project.ewp -build Debug
```

```bash
# STM32CubeIDE headless（参数以所用版本为准）
stm32cubeide --launcher.suppressErrors -nosplash -application org.eclipse.cdt.managedbuilder.core.headlessbuild -import "$PWD" -build myproj/Debug
```

### 2.4 编译失败第一反应

| 症状 | 先查 |
|---|---|
| `undefined reference to HAL_xxx / SystemInit / xxx_IRQHandler` | 源文件没加进工程/编译清单；启动文件缺失；库没链接；函数名拼写与向量表不一致 |
| `region 'RAM' overflowed` | 缓冲太大；改链接脚本/减静态缓冲；看 map 谁最占（`-fdata-sections` 后各符号独立） |
| `multiple definition of ...` | 头文件里定义了变量（应 `extern` 声明+一处定义）；MspInit 强符号重复（坑 25） |
| 编译通过，下载后立刻 HardFault | 不是构建问题：时钟、向量表/VTOR（坑 64）、栈太小（坑 11）、CPACR 没使能 FPU（坑 88） |
| 警告：`too large for ...` / 隐式声明 | 别忽略；隐式声明会按 `int` 处理指针返回值产生运行时错误 |

## 3. 烧录（方法参考；先获用户确认）

**前置三件事**：确认目标芯片型号与探针序列号（多探针时指定 UID）；擦除/选项字节/解除读保护是**不可逆或会整片擦除**的动作，先读 [hardware-safety.md](hardware-safety.md) 并等用户确认；执行器（电机/加热/继电器）保持断电/失能状态。

| 工具 | 命令（方法参考） | 说明 |
|---|---|---|
| STM32CubeProgrammer CLI | `STM32_Programmer_CLI.exe -c port=SWD -w build/fw.elf -v -rst` | `-v` 校验、`-rst` 复位运行；`-e all` 全片擦除前确认；选项字节/读保护用 `-ob`，**值以参考手册为准，先问用户** |
| OpenOCD | `openocd -f interface/stlink.cfg -f target/stm32f1x.cfg -c "program build/fw.elf verify reset exit"` | 启动 GDB 服务：`-c "gdb_port 3333; telnet_port 4444"`；F4 换 `target/stm32f4x.cfg` |
| pyOCD | `pyocd list` → `pyocd flash -t stm32f103c8 build/fw.elf`；`pyocd gdbserver -t stm32f103c8` | 多探针用 `--uid`；芯片名以 `pyocd list --targets` 为准 |
| probe-rs | `probe-rs list`；`probe-rs download --chip STM32F103C8 build/fw.elf`；`probe-rs run --chip STM32F103C8 build/fw.elf` | 需要自带/外部 Cargo 或二进制安装 |
| J-Link | `JLink.exe -device STM32F103C8 -if SWD -speed 4000 -autoconnect 1 -CommanderScript flash.jlink`，脚本内 `r; h; loadfile build/fw.hex; r; g; exit` | 也可用 `JLinkGDBServer -device STM32F103C8 -if SWD -speed 4000` |
| 串口 ISP | `stm32flash -w build/fw.hex -v -g 0x0 COM3`（BOOT0=1，复位后进入 ISP） | 需 USB-TTL 与 BOOT 引脚操作；注意串口占用 |

**烧录失败速查表**

| 现象 | 先查 |
|---|---|
| `No STM32 target found` / 找不到目标 | SWDIO/SWCLK/GND 接线、目标供电、BOOT0、复位线、探针驱动、速度降到 400-1000kHz 试 |
| `Could not connect to target`（程序在 STOP 低功耗里） | 连接时用 connect under reset / `monitor reset halt` 保持复位再连；调试配置里加 DBGMCU 低功耗调试位 |
| 读不出芯片/`Flash download failed` | 读保护/写保护生效（脱机或解除读保护会整片擦除，先问用户）；选项字节；看门狗在跑；供电不稳 |
| 探针被 IDE 认不出（如 Keil 旧版认不出新 DAPLink、Linux 内核驱动占用） | 换 OpenOCD 命令行烧录（达妙电机工程案例：Keil 5.20 认不出新 DAPLink→OpenOCD 烧录）；路径保持纯 ASCII |
| 烧录校验失败 | 时钟/写入地址/链接区（IAP 从机地址）、Flash 未擦干净、读保护、芯片型号选错 |
| 烧完没反应 | 见 §6 上板失败速查；第一步先读复位原因与时钟 |

**烧完首步**：校验通过 → 复位运行 → 观察启动标志（LED/串口 banner/心跳）→ 按 §4 读关键寄存器与期望值对照。

## 4. 调试与寄存器核对（方法参考）

### 4.1 接入（OpenOCD + GDB 示例）

```bash
# 终端 A：启动 GDB 服务（或按 §3 的 pyOCD gdbserver / JLinkGDBServer）
openocd -f interface/stlink.cfg -f target/stm32f1x.cfg -c "gdb_port 3333; telnet_port 4444"

# 终端 B：加载符号、复位到 main
arm-none-eabi-gdb build/fw.elf \
  -ex "target extended-remote :3333" \
  -ex "monitor reset halt" -ex "load" -ex "monitor reset init" \
  -ex "break main" -ex "continue"
```

- **优化级别**：调试期用 `-O0`/`-Og`；变量被优化掉时对关键变量加 `volatile`（仅调试用，验证后评估是否保留）；断点放在有源码信息的函数上。
- **看门狗**：调试暂停时 IWDG 仍在计数→一停就复位。办法：调试构建里不启动看门狗，或在 DBGMCU 调试冻结位里冻住 IWDG（F1 在 `DBGMCU->CR`/APB1_FZ 的 `DBG_IWDG_STOP`，地址以参考手册为准）；**不要改生产代码来迁就调试**。
- **低功耗**：STOP 期间调试器连不上（坑 109：调试器连着测睡眠，睡眠和电流读数都废掉）→ 连接前先复位/connect under reset；测睡眠要脱离调试器。
- 读写 SRAM：`x/4wx 0x20000000`；打印对象：`p/x *(uint32_t*)0x40021018`（示例：读某外设寄存器）。

### 4.2 常用 GDB 命令

| 目的 | 命令 |
|---|---|
| 复位并停下 / 继续 / 单步 | `monitor reset halt` / `c` / `si`、`ni` |
| 调用栈 / 寄存器 | `bt`、`info registers`、`p/x $pc`、`p/x $lr`、`p/x $sp` |
| 读内存/外设寄存器 | `x/1wx 0x40021018`（按字）、`x/4bx <addr>` |
| 写寄存器（谨慎） | `set {uint32_t}0x40021018 = 0x...`（验证用，别随手改外设） |
| 断点/观察点 | `b file.c:42`、`b function`、`watch var`（写时停）、`rwatch var`（读时停） |
| 反汇编 | `disassemble /m function` |
| 查看变量 | `p var`、`p/x var`、`info locals` |

RTOS 感知：部分调试器自带 FreeRTOS 插件可列出任务与栈水位（方法参考，以工具版本为准）；没有插件时用 §4.3 的读内存/打印法。

### 4.3 寄存器核对：把期望值算出来，不靠心算

交付契约里的「读寄存器反算」按下面做：

```python
# 例：F4 PLLCFGR 期望值由字段拼出（位域以参考手册为准）——不要在脑子/嘴里算十六进制
def pllcfgr(pllm, plln, pllp_div, pllsrc, pllq):
    v = (pllm & 0x3F)
    v |= (plln & 0x1FF) << 6
    v |= (((pllp_div // 2) - 1) & 0x3) << 16   # PLLP=2/4/6/8 -> 0/1/2/3
    v |= (pllsrc & 1) << 22
    v |= (pllq & 0xF) << 24
    return v
print(hex(pllcfgr(8, 336, 2, 1, 7)))  # 0x... 贴进交付
```

| 检查项 | 读什么 | 期望值来源 | 不匹配说明 |
|---|---|---|---|
| 时钟树 | `RCC->CFGR`、`RCC->CR`、`SystemCoreClock` | 由 PLL 公式/脚本算出 | 时钟源/分频没生效或 HSE 没起 |
| 外设时钟 | `RCC->APB2ENR`/`APB1ENR`/`AHBENR` 对应位 | 引脚/外设配置表 | 时钟没开→外设寄存器写不进 |
| 向量表 | `SCB->VTOR` | 链接区起点（IAP 从机≠0 偏移） | 坑 64：VTOR 与 IROM 未同步 |
| 串口波特率 | `USART->BRR` | 由 `PCLK/波特率` 反算 | 时钟或配置错，串口乱码 |
| GPIO | `GPIOx->CRL/CRH/CR/OSPEEDR/OTYPER` | 引脚分配表（模式/AF） | 模式/复用写错 |
| 看门狗 | `IWDG` 键寄存器与重装值 | 需求里的超时时间 | 超时与预期不符 |
| 启动状态 | `RCC->CSR` 复位标志 | — | 看门狗/软复位/掉电复位 |
| F4 FPU 已使能 | `SCB->CPACR` 的 CP10/CP11 位（0xF<<20） | 启动代码里应设置 | 坑 88：没使能首次浮点上下文切换就 HardFault |

外设寄存器视图：调试器/IDE 加载对应型号的 SVD 文件后可按外设名查看寄存器（CubeProgrammer 的寄存器视图、各调试插件的 SVD 配置——方法参考）；没有 SVD 时照参考手册地址直接用 `x` 读。

## 5. 分层验证检查单（对应交付契约）

| 层 | 命令/方法 | 通过判据 | 写进交付契约 |
|---|---|---|---|
| L0 | `python scripts/validate_generated.py <全部应用 .c> --density ...` | V=0，W 已解释 | 跑过什么 |
| L1 | 主机单测脚本/`gcc` 编译运行 | 断言全过 | 跑过什么 |
| L2 | Keil/GCC/CMake/IAR 编译命令 | 0 error；警告已读 | 跑过什么 |
| L3 | 烧录命令 + §4.3 寄存器核对 | 校验通过；寄存器=期望值 | 是否接过硬件 / 物理检查 |
| L4 | 串口日志/波形/LED/传感器读数对照接线表 | 与需求一致 | 物理检查 |
| L5 | 断电重启/拔线/看门狗/满缓冲/非法输入 | 有恢复路径 | 剩余风险（未做的写明） |

## 6. 常见上板失败速查

| 症状 | 最可能根因 | 处理/文档 |
|---|---|---|
| 烧录后完全无响应 | 时钟没起（HSE 不起却按 HSE 算）、BOOT 引脚、向量表/VTOR 错位、主栈太小（坑 11）、CPACR 没使能（坑 88） | §4.3 读时钟/复位原因；hardfault-forensics.md |
| 串口乱码/波特率不对 | HSE_VALUE 与实际晶振不符（坑 1）；换时钟源没改时基（坑 55）；APB 分频算错 | f4-family-notes.md、hal-basics.md |
| 串口只收不打印 / 收几个字节后断 | printf 钩子工具链选错（坑 12/114）；重挂遗漏（坑 94）；ORE 未清（坑 7） | rtt-logger-porting.md、isr-and-concurrency-rules.md |
| 一暂停调试就复位 | IWDG 没冻住（§4.1） | toolchain-verify 本节 |
| 调试器连着就睡不着/电流偏大 | DBGMCU 低功耗调试位；调试器本身耗电（坑 109） | low-power-stop-l0-hal.md |
| 上电偶发 HardFault，跑起来又正常 | 初始化竞态（中断已开但资源未就绪，坑 92）；栈溢出（坑 11） | isr-and-concurrency-rules.md |
| 运行一段时间后跑飞 | 堆耗尽/栈溢出/数组越界/看门狗饿死/信号量优先级反转（坑 32/43） | debug-playbook.md §6/§7 |
| 烧录成功但外设不工作 | 时钟/引脚模式/复用（R10/R13/R14），外设实例没初始化或被死码抢脚（坑 76） | spl-project-template.md、hardware-safety.md |
| 擦写/参数保存后跑飞 | IROM 没缩、参数页被代码覆盖（坑 67）；IAP 地址（坑 64） | memory-layout-linker.md |
| 换批板/换芯片偶发 | 晶振起振时间/负载电容、电源噪声、时钟漂移、IWDG 精度、复位电容（方法参考） | hardware-safety.md |

## 7. 自动化与 CI 边界（方法参考）

- **能自动的**：L0 静态（validator）、L1 单测、L2 交叉编译（本库 CI 的 arm-gcc 编译）、打包/链接检查；按层给退出码（0 通过 / 非 0 失败）。
- **不能自动的**：L3–L5 需要真实板子与探针；烧录必须等用户确认，不要自作主张连探针。
- 上板自动化（HIL）思路（方法参考）：命令白名单（只允许限定的烧录/查询命令，deny-by-default）、每步记录输出、失败即停；**断电/擦除/改选项字节永不自动允许**。
- CI 里只做 L0–L2：本仓库 `.github/workflows/ci.yml` = ci_check（42 项静态回归）+ arm-gcc 真实编译模板。

## 8. 检查单

- [ ] 已确认目标芯片型号、探针、供电与接线；烧录/擦除/选项字节/执行器动作已获用户确认
- [ ] L0 validator 工程级一次传齐应用 `.c`，VIOLATION=0
- [ ] L1/L2 结果（命令、退出码、警告清单、map/体积）记入交付契约
- [ ] 调试期优化级别/看门狗冻结/低功耗调试位已按 §4 处理
- [ ] 交付里所有寄存器期望值/位域常量由脚本算出，验证步骤写「读寄存器反算」
- [ ] 烧录后已读回关键寄存器（时钟、VTOR、外设时钟、FPU 使能）对照期望值
- [ ] L3–L5 未做时在交付契约写「未接过硬件/物理检查未执行/剩余风险」
- [ ] 任何「已验证」表述都能对应到实际跑过的命令与输出

## 9. 延伸阅读

- 烧录安全：[hardware-safety.md](hardware-safety.md) · 链接区/IAP：[memory-layout-linker.md](memory-layout-linker.md)
- GCC/CMake 模板：[gcc-cmake-toolchain.md](gcc-cmake-toolchain.md) · 崩溃取证：[hardfault-forensics.md](hardfault-forensics.md)
- 观测通道：[rtt-logger-porting.md](rtt-logger-porting.md) · 调试流程：[debug-playbook.md](debug-playbook.md)
- 审查清单：[review-checklist.md](review-checklist.md)
