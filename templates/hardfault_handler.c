/**
 ******************************************************************************
 * @file    hardfault_handler.c
 * @brief   Cortex-M3/M4 HardFault 取证模板（SPL/HAL/裸机通用，零依赖）
 *
 * 单文件自包含：不 include 任何设备头/CMSIS/RTOS 头，寄存器按 ARMv7-M
 * Architecture Reference Manual (DDI 0403E) 地址直写，任何工具链可用。
 *
 * 用法（三步）：
 *   1. 本文件直接加入工程编译（同名强符号覆盖 startup 文件里的弱符号
 *      HardFault_Handler —— 那个默认是 `B .` 死循环，崩了零信息）。
 *   2. 在别处实现输出通道（覆盖弱符号）：
 *        void hardfault_report(const char *line) { ... }
 *      函数体自己写：fputc 轮询版串口 / SEGGER RTT / 分级点灯 / 存 RAM。
 *      注意通道必须是「不依赖中断」的（见 hardfault-forensics.md §7）。
 *   3. （可选）main 初始化末尾把 SCB SHCSR 的分 fault 使能位打开，
 *      Mem/Bus/Usage fault 不再升格进 HardFault（文档 §2）。
 *
 * 取证内容：压栈帧 R0-R3/R12/LR/PC/xPSR、SCB 三个 fault 状态寄存器
 * （CFSR/HFSR 逐位解码）、错误访问地址（BFAR/MMFAR，带 VALID 校验）、
 * 进出栈指针与 EXC_RETURN、出错 PC 前后各 8 word 的栈现场。
 *
 * 验证：tests/compile/build.sh arm-gcc 真编（-Wall 零警告）。
 * 诚实声明：编译级验证 ≠ 真机崩溃现场验证；寄存器语义出自 DDI0403E。
 ******************************************************************************
 */

#include <stdint.h>
#include <stdarg.h>  /* va_list */
#include <stdio.h>   /* vsnprintf */

/* ---- ARMv7-M 系统控制寄存器（DDI0403E 表 B3-4/B3-15）------------------- */
#define HF_SCB_VTOR     (*(volatile uint32_t *)0xE000ED08u) /* 向量表基址 */
#define HF_SCB_ICSR     (*(volatile uint32_t *)0xE000ED04u) /* 当前激活向量号 */
#define HF_SCB_SHCSR    (*(volatile uint32_t *)0xE000ED24u) /* fault 使能/active */
#define HF_SCB_CFSR     (*(volatile uint32_t *)0xE000ED28u) /* 组合 fault 状态 */
#define HF_SCB_HFSR     (*(volatile uint32_t *)0xE000ED2Cu) /* 硬 fault 状态 */
#define HF_SCB_MMFAR    (*(volatile uint32_t *)0xE000ED34u) /* MemManage 地址 */
#define HF_SCB_BFAR     (*(volatile uint32_t *)0xE000ED38u) /* BusFault 地址 */
#define HF_CFSR_UFSR    (HF_SCB_CFSR >> 16)  /* UsageFault 状态（高 16 位） */
#define HF_CFSR_BFSR    ((HF_SCB_CFSR >> 8) & 0xFFu)  /* BusFault 状态 */
#define HF_CFSR_MMFSR   (HF_SCB_CFSR & 0xFFu)         /* MemManage 状态 */

/* 输出通道：默认丢到黑洞。必须由用户覆盖为「不依赖中断」的实现。 */
__attribute__((weak)) void hardfault_report(const char *line)
{
    (void)line;   /* 例如：fputc 轮询版 printf / SEGGER RTT / 存入 RAM 断电前 dump */
}

/* CFSR 解码输出行缓冲（每行一条，避免一次性格式化超长行） */
static void hf_line(char *buf, int cap, const char *fmt, ...)
{
    int n;
    va_list ap;

    va_start(ap, fmt);
    n = vsnprintf(buf, (size_t)cap, fmt, ap);
    va_end(ap);
    if (n > 0) { hardfault_report(buf); }
}

/* ---- 入口：确定异常帧在哪张栈上（EXC_RETURN bit2，DDI0403E B1.5.6） ---- */
void HardFault_Handler(void)
{
    /* EXC_RETURN(LR) bit2：1 = 帧在 PSP（任务/进程栈），0 = 在 MSP（主栈） */
    __asm volatile
    (
        "tst   lr, #4               \n"
        "ite   eq                   \n"
        "mrseq r0, msp              \n"
        "mrsne r0, psp              \n"
        "mov   r1, lr               \n"
        "b     hardfault_capture_c  \n"
    );
}

void hardfault_capture_c(const uint32_t *frame, uint32_t exc_return)
{
    char line[96];                       /* C90：声明置块首 */
    const volatile uint32_t *sp;         /* 被打断处的栈指针（帧顶） */
    int i;

    /* 异常压栈帧（DDI0403E B1.5.5）：R0,R1,R2,R3,R12,LR,PC,xPSR 顺序 */
    hf_line(line, sizeof line, "[HF] PC=%08lX LR=%08lX PSR=%08lX",
            (unsigned long)frame[6], (unsigned long)frame[5],
            (unsigned long)frame[7]);
    hf_line(line, sizeof line, "[HF] R0=%08lX R1=%08lX R2=%08lX R3=%08lX R12=%08lX",
            (unsigned long)frame[0], (unsigned long)frame[1],
            (unsigned long)frame[2], (unsigned long)frame[3],
            (unsigned long)frame[4]);
    hf_line(line, sizeof line, "[HF] EXC_RET=%08lX frame=%s ICSR.VECTACTIVE=%lX",
            (unsigned long)exc_return,
            (exc_return & 0x4u) ? "PSP" : "MSP",
            (unsigned long)(HF_SCB_ICSR & 0x1FFu));

    /* HFSR：1=向量表读错 2=升格(NMI/ faults 未使能) 30=调试事件 */
    hf_line(line, sizeof line, "[HF] HFSR=%08lX FORCED=%d VECTTBL=%d",
            (unsigned long)HF_SCB_HFSR,
            (HF_SCB_HFSR & (1u << 30)) ? 1 : 0,
            (HF_SCB_HFSR & (1u << 1)) ? 1 : 0);

    /* UsageFault（CFSR 高 16 位）逐位 */
    if (HF_CFSR_UFSR & (1u << 0)) hardfault_report("[HF] UFSR: UNDEFINSTR 未定义指令");
    if (HF_CFSR_UFSR & (1u << 1)) hardfault_report("[HF] UFSR: INVSTATE 非法 EPSR 状态（跳到非 Thumb 地址/函数指针没|1）");
    if (HF_CFSR_UFSR & (1u << 2)) hardfault_report("[HF] UFSR: INVPC 非法异常返回 PC");
    if (HF_CFSR_UFSR & (1u << 3)) hardfault_report("[HF] UFSR: NOCP 协处理器禁用（F1 无 FPU 却用了 VMOV 等）");
    if (HF_CFSR_UFSR & (1u << 4)) hardfault_report("[HF] UFSR: STKOF 入栈溢出（栈满：减小局部数组/任务栈加大）");
    if (HF_CFSR_UFSR & (1u << 5)) hardfault_report("[HF] UFSR: UNALIGNED 非对齐访问（struct 手算偏移/uint32_t* 指到奇地址）");
    if (HF_CFSR_UFSR & (1u << 8)) hardfault_report("[HF] UFSR: DIVBYZERO 除零（默认不触发，除非 DIV_0_TRP 置位）");

    /* BusFault（CFSR 中 8 位）+ BFAR */
    if (HF_CFSR_BFSR & (1u << 0)) hardfault_report("[HF] BFSR: IBUSERR 取指总线错（Flash 被擦/RAM 区执行 NX）");
    if (HF_CFSR_BFSR & (1u << 1)) hardfault_report("[HF] BFSR: PRECISERR 精确数据总线错");
    if (HF_CFSR_BFSR & (1u << 2)) hardfault_report("[HF] BFSR: IMPRECISERR 非精确总线错（写缓冲延迟报错，现场已漂移）");
    if (HF_CFSR_BFSR & (1u << 3)) hardfault_report("[HF] BFSR: UNSTKERR 异常返回出栈错（栈被写坏）");
    if (HF_CFSR_BFSR & (1u << 4)) hardfault_report("[HF] BFSR: STKERR 异常进入压栈错（栈指针非法/溢出到无权限区）");
    if (HF_CFSR_BFSR & (1u << 7))
    {
        hf_line(line, sizeof line, "[HF] BFARVALID BAD_ADDR=%08lX",
                (unsigned long)HF_SCB_BFAR);
    }

    /* MemManage（CFSR 低 8 位）+ MMFAR */
    if (HF_CFSR_MMFSR & (1u << 0)) hardfault_report("[HF] MMFSR: IACCVIOL 取指权限（MPU 才会报）");
    if (HF_CFSR_MMFSR & (1u << 1)) hardfault_report("[HF] MMFSR: DACCVIOL 数据读写权限");
    if (HF_CFSR_MMFSR & (1u << 3)) hardfault_report("[HF] MMFSR: MUNSTKERR 返回出栈违规");
    if (HF_CFSR_MMFSR & (1u << 4)) hardfault_report("[HF] MMFSR: MSTKERR 进入压栈违规");
    if (HF_CFSR_MMFSR & (1u << 7))
    {
        hf_line(line, sizeof line, "[HF] MMARVALID BAD_ADDR=%08lX",
                (unsigned long)HF_SCB_MMFAR);
    }

    /* 栈现场：出错 PC 前后各 8 word，供对照 map/反汇编手工回溯 */
    sp = frame - 8;
    for (i = 0; i < 16; i++)
    {
        hf_line(line, sizeof line, "[HF] stack[%+3d] %p: %08lX",
                i - 8, (const void *)&sp[i], (unsigned long)sp[i]);
    }

    /* 死法二选一（默认保留现场停机）：
     *  a) 停机等调试器——现场完整，看门狗开着会被复位（复位后 RAM 若
     *     不清零，把 dump 缓冲放 NoInit 区可实现「崩了重启带证据」）；
     *  b) 复位重启——产品可用性优先。二选一策略详见 hardfault-forensics.md §8 */
    __asm volatile("bkpt 0");   /* 无调试器时本指令被忽略（DDI0403E C1.8） */
    for (;;)
    {
    }
    /* 不会到达 */
}
