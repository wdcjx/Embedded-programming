/*
 * test_attitude.c — Mahony 姿态滤波器主机单测（gcc 真跑）
 *
 * 方法论（references/attitude-estimation-whitebox.md §9）：
 * 姿态算法唯一可信的测法是「合成激励」——
 *   已知真值姿态 → 用独立公式生成理想传感器数据 → 喂滤波器
 *   → 断言输出收敛回真值。实物上没有真值基准，全靠这套。
 *
 * 加速度真值用解析闭式（独立于滤波器内部公式推导）：
 *   R = Rz(ψ)Ry(θ)Rx(φ) 的第三行 = [-sinθ, cosθ·sinφ, cosθ·cosφ]
 *   静止比力 = R^T·[0,0,1] = 该行 → accel = [-sinθ, cosθ·sinφ, cosθ·cosφ]
 * 两条推导路径互不共享代码——闭式对了、滤波器收敛了，双方才都可信。
 */
#include <stdio.h>
#include <math.h>
#include "attitude_mahony.h"

#define PI 3.14159265358979
#define DEG (PI / 180.0)
#define RAD (180.0 / PI)

static int g_pass = 0, g_fail = 0;

#define CHECK(cond, name) do { \
    if (cond) { g_pass++; } \
    else { g_fail++; printf("  FAIL: %s\n", name); } \
} while (0)

/* 用独立闭式生成静止比力（单位 g） */
static void gen_accel(float roll_deg, float pitch_deg, float out[3])
{
    float r = roll_deg * DEG, p = pitch_deg * DEG;
    out[0] = -sinf(p);
    out[1] =  cosf(p) * sinf(r);
    out[2] =  cosf(p) * cosf(r);
}

/* 确定性小噪声（LCG），检查鲁棒性可复现 */
static float noise(void)
{
    static unsigned int seed = 12345u;
    seed = seed * 1664525u + 1013904223u;
    return ((int)(seed >> 16) % 2001 - 1000) / 100000.0f;  /* ±0.01 */
}

int main(void)
{
    attitude_t at;
    float a[3], g[3];
    float roll, pitch, yaw;
    int i;

    /* ---------- 1. 静止水平：三轴全零 ---------- */
    attitude_init(&at, 2.0f, 0.0f, 0.01f);
    a[0] = 0; a[1] = 0; a[2] = 1;
    g[0] = 0; g[1] = 0; g[2] = 0;
    for (i = 0; i < 500; i++) attitude_update(&at, g, a);
    attitude_get_euler(&at, &roll, &pitch, &yaw);
    CHECK(fabs(roll * RAD) < 0.2, "level roll");
    CHECK(fabs(pitch * RAD) < 0.2, "level pitch");
    CHECK(fabs(yaw * RAD) < 0.2, "level yaw");
    printf("1. level: roll=%.3f pitch=%.3f yaw=%.3f deg\n",
           roll * RAD, pitch * RAD, yaw * RAD);

    /* ---------- 2. 恒定 roll 30°：收敛且不串轴 ---------- */
    attitude_init(&at, 2.0f, 0.0f, 0.01f);
    gen_accel(30.0f, 0.0f, a);
    for (i = 0; i < 1000; i++) attitude_update(&at, g, a);  /* g 仍全零 */
    attitude_get_euler(&at, &roll, &pitch, &yaw);
    CHECK(fabs(roll * RAD - 30.0) < 0.5, "roll30 -> roll");
    CHECK(fabs(pitch * RAD) < 0.5, "roll30 pitch decoupled");
    CHECK(fabs(yaw * RAD) < 1.0, "roll30 yaw decoupled");
    printf("2. roll 30: roll=%.3f pitch=%.3f yaw=%.3f deg\n",
           roll * RAD, pitch * RAD, yaw * RAD);

    /* ---------- 3. 恒定 pitch 20°：符号正确（x 轴读负） ---------- */
    attitude_init(&at, 2.0f, 0.0f, 0.01f);
    gen_accel(0.0f, 20.0f, a);
    for (i = 0; i < 1000; i++) attitude_update(&at, g, a);
    attitude_get_euler(&at, &roll, &pitch, &yaw);
    CHECK(fabs(pitch * RAD - 20.0) < 0.5, "pitch20 -> pitch");
    CHECK(fabs(roll * RAD) < 0.5, "pitch20 roll decoupled");
    printf("3. pitch 20: roll=%.3f pitch=%.3f deg\n", roll * RAD, pitch * RAD);

    /* ---------- 4. 组合倾斜 roll 10 / pitch -5 ---------- */
    attitude_init(&at, 2.0f, 0.0f, 0.01f);
    gen_accel(10.0f, -5.0f, a);
    for (i = 0; i < 1000; i++) attitude_update(&at, g, a);
    attitude_get_euler(&at, &roll, &pitch, &yaw);
    CHECK(fabs(roll * RAD - 10.0) < 0.5, "combo roll");
    CHECK(fabs(pitch * RAD + 5.0) < 0.5, "combo pitch");
    printf("4. combo: roll=%.3f pitch=%.3f deg\n", roll * RAD, pitch * RAD);

    /* ---------- 5. yaw 纯积分：30°/s × 3s = 90° ---------- */
    attitude_init(&at, 2.0f, 0.0f, 0.01f);
    a[0] = 0; a[1] = 0; a[2] = 1;          /* 全程水平（yaw 不可观） */
    g[0] = 0; g[1] = 0; g[2] = 30.0f * DEG;
    for (i = 0; i < 300; i++) attitude_update(&at, g, a);
    attitude_get_euler(&at, &roll, &pitch, &yaw);
    CHECK(fabs(yaw * RAD - 90.0) < 1.0, "yaw integration 90 deg");
    CHECK(fabs(roll * RAD) < 0.5, "yaw run roll stays level");
    printf("5. yaw: %.3f deg (expect ~90)\n", yaw * RAD);

    /* ---------- 6. ki=0 零偏稳态：roll 停在 bias/kp ---------- */
    /* 白盒机制演示：陀螺 x 零偏 0.05 rad/s、无积分项时，
     * 比例项与零偏平衡 → 稳态倾角 = asin(bias/kp) ≈ 2.866° */
    attitude_init(&at, 1.0f, 0.0f, 0.01f);
    g[0] = 0.05f; g[1] = 0; g[2] = 0;
    for (i = 0; i < 6000; i++) attitude_update(&at, g, a);  /* a=level */
    attitude_get_euler(&at, &roll, &pitch, &yaw);
    CHECK(fabs(roll * RAD - 2.866) < 0.3, "ki=0 steady state = bias/kp");
    printf("6. ki=0 bias: roll=%.3f deg (expect ~2.866)\n", roll * RAD);

    /* ---------- 7. ki>0 零偏吸收：roll 归零 + 积分项=负零偏 ---------- */
    attitude_init(&at, 1.0f, 0.3f, 0.01f);
    for (i = 0; i < 6000; i++) attitude_update(&at, g, a);
    attitude_get_euler(&at, &roll, &pitch, &yaw);
    CHECK(fabs(roll * RAD) < 0.3, "ki>0 roll pulled to zero");
    CHECK(fabs(at.integral[0] + 0.05f) < 0.005, "integral = -gyro bias");
    printf("7. ki>0: roll=%.3f deg, integral_x=%.4f (expect -0.05)\n",
           roll * RAD, at.integral[0]);

    /* ---------- 8. 加速度门限：|a|=0.6g 不污染姿态 ---------- */
    attitude_init(&at, 2.0f, 0.0f, 0.01f);
    a[0] = 0; a[1] = 0; a[2] = 0.6f;       /* 模长 0.6 → 越门限 */
    g[0] = 0; g[1] = 0; g[2] = 0;
    for (i = 0; i < 500; i++) attitude_update(&at, g, a);
    attitude_get_euler(&at, &roll, &pitch, &yaw);
    CHECK(fabs(roll * RAD) < 0.1, "gated accel no corruption");
    printf("8. gate: roll=%.4f deg\n", roll * RAD);

    /* ---------- 9. 带噪收敛（确定性 LCG 噪声 ±0.01g/±0.001rad/s） ---------- */
    attitude_init(&at, 2.0f, 0.3f, 0.01f);
    for (i = 0; i < 3000; i++) {
        gen_accel(15.0f, 8.0f, a);
        a[0] += noise(); a[1] += noise(); a[2] += noise();
        g[0] = noise() * 0.1f; g[1] = noise() * 0.1f; g[2] = noise() * 0.1f;
        attitude_update(&at, g, a);
    }
    attitude_get_euler(&at, &roll, &pitch, &yaw);
    CHECK(fabs(roll * RAD - 15.0) < 1.0, "noisy roll");
    CHECK(fabs(pitch * RAD - 8.0) < 1.0, "noisy pitch");
    printf("9. noisy: roll=%.3f pitch=%.3f deg\n", roll * RAD, pitch * RAD);

    /* ---------- 10. 四元数保范 ---------- */
    {
        float n = sqrtf(at.q[0]*at.q[0] + at.q[1]*at.q[1]
                      + at.q[2]*at.q[2] + at.q[3]*at.q[3]);
        CHECK(fabs(n - 1.0f) < 1e-4, "quaternion norm");
        printf("10. norm: %.6f\n", n);
    }

    printf("\npass=%d fail=%d RESULT: %s\n", g_pass, g_fail,
           g_fail == 0 ? "PASS" : "FAIL");
    return g_fail == 0 ? 0 : 1;
}
