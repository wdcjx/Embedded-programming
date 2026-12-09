# GCC/CMake 工具链模板（toolchain.cmake + .ld + 启动文件）

> **实测声明**：编译级（`-c`）由本仓库 CI 每天验证——`tests/compile/build.sh`
> 用 arm-none-eabi-gcc 真编六个模板（SPL/FreeRTOS 依赖锁定版本）。**链接级**
> （.ld + 启动文件出 .elf）模板布局与业界标准一致，本机未链接实测，首次使用
> 按本文 §7 验证清单走一遍。上板样本参考 Linno 工程（CMake+CLion，
> bus-analyzer-lvgl-hal.md §1）。

## 1. 心智转换：Keil 隐式 → GCC 显式

| Keil 里藏在哪 | GCC/CMake 里你必须显式给出 |
|---|---|
| uvprojx 的 Device/IROM/IRAM 设置 | `toolchain.cmake`（-mcpu/-mthumb）+ `.ld` 的 MEMORY 块 |
| MDK 启动文件（自动选 startup_stm32f10x_md.s） | `startup_*.s` 手工选（§5 表） |
| ARMCC 编译选项对话框 | `CMakeLists.txt` 的 add_compile_options |
| scatter file（默认不用） | `.ld` 的 SECTIONS 布局 |
| Keil「Build」按钮 | `cmake --build`（产物 .elf/.bin/.hex） |

显式的红利：**链接布局可审查、可版本化、CI 可跑**——IROM 缩参数页（坑 67）、
IAP 双区改 APP 基址（坑 64）在 .ld 里是看得见的一行，不再是 Keil 对话框里
悄悄漏改的数字。代价：首次搭建要理解 5 个文件。

## 2. toolchain.cmake（全文可抄）

```cmake
# toolchain.cmake — 交叉编译工具链文件（cmake -DCMAKE_TOOLCHAIN_FILE=本文件）
set(CMAKE_SYSTEM_NAME      Generic)          # 嵌入式裸目标，无操作系统
set(CMAKE_SYSTEM_PROCESSOR cortex-m3)        # m0/m3/m4/m7 按芯片改

# 工具链前缀：PATH 里已有则直接用；否则给绝对路径
set(CROSS_PREFIX arm-none-eabi-)
set(CMAKE_C_COMPILER   ${CROSS_PREFIX}gcc)
set(CMAKE_CXX_COMPILER ${CROSS_PREFIX}g++)
set(CMAKE_ASM_COMPILER ${CROSS_PREFIX}gcc)
set(CMAKE_OBJCOPY      ${CROSS_PREFIX}objcopy CACHE INTERNAL "")
set(CMAKE_SIZE_UTIL    ${CROSS_PREFIX}size   CACHE INTERNAL "")
set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)  # 关键：无链接环境也能探测编译器

# 目标芯片标志（F103 = CM3；CM4F 加 -mfpu=fpv4-sp-d16 -mfloat-abi=hard，见坑 70）
set(CMAKE_C_FLAGS_INIT
    "-mcpu=cortex-m3 -mthumb -std=gnu99 -Wall -Wextra -ffunction-sections -fdata-sections")
set(CMAKE_EXE_LINKER_FLAGS_INIT
    "-mcpu=cortex-m3 -mthumb -T ${CMAKE_SOURCE_DIR}/stm32f103c8.ld \
     -Wl,--gc-sections -Wl,-Map=output.map --specs=nano.specs --specs=nosys.specs")
```

三个关键点：`CMAKE_TRY_COMPILE_TARGET_TYPE=STATIC_LIBRARY`（否则 cmake 编译器
探测会试图链接主机程序而失败）；`-ffunction-sections + --gc-sections`（裁掉
未引用库函数，SPL 全库链接时的体积救星）；`--specs=nano.specs`（newlib-nano，
printf 默认不带浮点——要 `%f` 需 `-u _printf_float`，RAM 占用换来的，警惕）。

## 3. CMakeLists.txt 骨架（SPL 裸机工程）

```cmake
cmake_minimum_required(VERSION 3.16)
project(stm32_spl_bare C ASM)                 # ASM：启动文件是 .s

set(MCU_DEF STM32F10X_MD)                     # 密度宏，见 §5 表
add_compile_definitions(${MCU_DEF} USE_STDPERIPH_DRIVER HSE_VALUE=8000000)

# SPL 库（官方包 V3.5，锁定 ff7527a 镜像——与 CI build.sh 同源同版本）
set(SPL STM32F10x_StdPeriph_Lib_V3.6.0)
file(GLOB_RECURSE SPL_SRC ${SPL}/Libraries/STM32F10x_StdPeriph_Driver/src/*.c)
list(FILTER SPL_SRC EXCLUDE REGEX ".*_tempc?.c")     # 可选：剔除不用的外设
file(GLOB SPL_STARTUP ${SPL}/Libraries/CMSIS/CM3/DeviceSupport/ST/STM32F10x/Source/Templates/gcc_*.s)

add_executable(firmware.elf
    ${SPL_SRC}
    ${SPL_STARTUP}
    ${SPL}/Libraries/CMSIS/CM3/DeviceSupport/ST/STM32F10x/source/system_stm32f10x.c
    src/main.c)

target_include_directories(firmware.elf PRIVATE
    src
    ${SPL}/Libraries/STM32F10x_StdPeriph_Driver/inc
    ${SPL}/Libraries/CMSIS/CM3/CoreSupport
    ${SPL}/Libraries/CMSIS/CM3/DeviceSupport/ST/STM32F10x)

target_link_options(firmware.elf PRIVATE
    -T${CMAKE_SOURCE_DIR}/stm32f103c8.ld -Wl,--gc-sections -Wl,-Map=firmware.map)

# 产物三件套：.elf（调试）/.bin（烧录）/.hex（分发）
add_custom_command(TARGET firmware.elf POST_BUILD
    COMMAND ${CMAKE_OBJCOPY} -O binary $<TARGET_FILE:firmware.elf> firmware.bin
    COMMAND ${CMAKE_OBJCOPY} -O ihex   $<TARGET_FILE:firmware.elf> firmware.hex
    COMMAND ${CMAKE_SIZE_UTIL} $<TARGET_FILE:firmware.elf>)

set(CMAKE_EXPORT_COMPILE_COMMANDS ON)          # compile_commands.json 给 clangd
```

## 4. stm32f103c8.ld（链接脚本骨架）

```ld
/* stm32f103c8.ld — F103C8T6: 64K Flash / 20K SRAM；改芯片只改 MEMORY 与长度 */
ENTRY(Reset_Handler)

MEMORY
{
    FLASH (rx)  : ORIGIN = 0x08000000, LENGTH = 64K    /* IAP 场景：改 ORIGIN=0x0800C000（坑 64：VTOR 同步改） */
    RAM   (rwx) : ORIGIN = 0x20000000, LENGTH = 20K    /* 参数页场景：LENGTH 缩到参数页起点（坑 67） */
}

_estack = ORIGIN(RAM) + LENGTH(RAM);      /* 栈顶=RAM 末尾，向下生长 */

_Min_Heap_Size  = 0x200;                  /* 与启动文件 _sbrk 对齐的堆下限 */
_Min_Stack_Size = 0x400;

SECTIONS
{
    .isr_vector :                          /* 向量表必须在 Flash 最前 */
    {
        . = ALIGN(4);
        KEEP(*(.isr_vector))               /* KEEP：防 --gc-sections 删向量表 */
        . = ALIGN(4);
    } > FLASH

    .text :
    {
        *(.text*)                          /* 全部代码 */
        *(.rodata*)                        /* 常量（查表/字模） */
        KEEP(*(.init))
        KEEP(*(.fini))
        . = ALIGN(4);
        _etext = .;                        /* data 初值在 Flash 里的结束 */
    } > FLASH

    .data : AT(_etext)                     /* 运行在 RAM，初值存 Flash */
    {
        . = ALIGN(4);
        _sdata = .;                        /* 启动文件从 _etext 拷到 _sdata.._edata */
        *(.data*)
        . = ALIGN(4);
        _edata = .;
    } > RAM
    _sidata = LOADADDR(.data);             /* = _etext，显式取装载地址 */

    .bss :                                 /* 零初始化（不算 Flash 体积） */
    {
        . = ALIGN(4);
        _sbss = .;
        *(.bss*) *(COMMON)
        . = ALIGN(4);
        _ebss = .;
    } > RAM

    ._user_heap_stack :                    /* 检查 RAM 是否被堆+栈撑爆 */
    {
        . = ALIGN(8);
        . = . + _Min_Heap_Size + _Min_Stack_Size;
        . = ALIGN(8);
    } > RAM

    /DISCARD/ : { libc.a ( * ) }           /* 防止空段告警 */
}
```

启动文件里拷贝循环依赖 `_sidata/_sdata/_edata/_sbss/_ebss/_estack` 六个符号
——名字对不上就 HardFault 进不去 main，这是 GCC 轨最常见的一环（Keil 轨这
些全是 MDK 隐藏的）。链接后看 `firmware.map`：text+data=Flash 实占，
data+bss=RAM 实占，交付时的 Flash/RAM 估算表（纪律模式第 6 条）直接抄。

## 5. 启动文件选择表（F1 密度）

| 芯片 | 密度宏 | 启动文件（gcc 版） | Flash | RAM |
|---|---|---|---|---|
| F103C4/C6（低密度） | `STM32F10X_LD` | `startup_stm32f10x_ld.s` | 16/32K | 6/10K |
| F103C8/CB（中密度） | `STM32F10X_MD` | `startup_stm32f10x_md.s` | 64/128K | 20K |
| F103R/D/E（高密度） | `STM32F10X_HD` | `startup_stm32f10x_hd.s` | 256~512K | 48~64K |
| F103xD/E（超高密度） | `STM32F10X_XL` | `startup_stm32f10x_xl.s` | 768~1024K | 96K |
| 互联型 F105/107 | `STM32F10X_CL` | `startup_stm32f10x_cl.s` | 64~256K | 20~64K |

**gcc 版从哪来**：SPL 官方包 V3.5 的
`CMSIS/CM3/DeviceSupport/ST/STM32F10x/Source/Templates/gcc_*/startup_stm32f10x_*.s`
（GNU as 语法，`.syntax unified`）；STM32CubeF1 仓库的
`gcc/startup_stm32f103xb.s` 是 HAL 轨等价物。**不要拿 Keil armcc 版 .s 直接
喂 gcc**——汇编指示字（AREA/EXPORT vs .section/.global）互不兼容。
密度宏语义详见 stm32-stdperiph-api.md 密度宏表（同一张表的宏列）。

## 6. printf 重定向（GCC 轨写 `_write`，不是 `fputc`）

```c
/* GCC + newlib：重写 _write；Keil/MicroLIB 才重写 fputc（两轨只写一份） */
int _write(int fd, char *ptr, int len)
{
    for (int i = 0; i < len; i++)
    {
        while (!(USART1->SR & USART_FLAG_TXE)) ;   /* 实际工程加超时（硬约束） */
        USART1->DR = (uint8_t)ptr[i];
    }
    return len;
}
```

`--specs=nano.specs` 下 printf 默认无浮点（%f 打不出）——加 `-u _printf_float`
链接参数开启，代价 ~8K Flash；小 Flash 芯片改用整数定点打印（×100 拆两位）。

## 7. 首次使用验证清单（链接级未实测声明配套）

```bash
cmake -B build -DCMAKE_TOOLCHAIN_FILE=toolchain.cmake -DCMAKE_BUILD_TYPE=MinSizeRel
cmake --build build
arm-none-eabi-size build/firmware.elf        # text+data ≤ 64K？data+bss ≤ 20K？
ls build/firmware.bin firmware.hex output.map
```

- [ ] cmake 探测通过（`TRY_COMPILE_TARGET_TYPE` 生效）
- [ ] 链接零 error：六符号（_estack/_sidata/_sdata/_edata/_sbss/_ebss）全解析
- [ ] size 报告 Flash/RAM 都在预算内（含 _Min_Stack_Size 0x400）
- [ ] .map 里 `.isr_vector` 在 0x08000000、`KEEP` 生效（没被 gc-sections 删）
- [ ] 烧录：`openocd -f interface/stlink.cfg -f target/stm32f1x.cfg -c "program build/firmware.bin verify reset exit 0x08000000"`
- [ ] 串口能看到 printf（_write 生效）
- [ ] 这一步过了，才算「链接级实测」——把结果（size 数字）记进 project.yaml

## 8. 何时不用自建（诚实边界）

- 目标就是 Keil 交付（教学/比赛/团队规范）——别引 CMake，四轨生成代码同源，
  工具链选择不影响 validator 检查项。
- HAL+CubeMX 用户：CubeMX 能直接生成 CMake 工程（勾 Toolchain: CMake），
  该 .ld/启动文件由 CubeMX 出——本文只在**手写/脱离 CubeMX** 时需要。
- CLion+CubeMX 路线实测样本：Linno 工程（bus-analyzer-lvgl-hal.md §1 的
  CMake 四件事：openocd 调试/时钟 HSE 12M/编译选项 FPU 检查/链接产物）。
