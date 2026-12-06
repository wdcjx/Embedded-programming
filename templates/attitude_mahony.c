/*
 * attitude_mahony.c — 六轴 Mahony 姿态滤波器（白盒参考实现）
 *
 * 每一步做什么、为什么，逐段注明。推导全文见
 * references/attitude-estimation-whitebox.md §3~§5。
 * 零依赖：仅 math.h 的 sqrtf/atan2f/asinf/fabsf。
 */
#include "attitude_mahony.h"
#include <math.h>

#define ATAN2F atan2f
#define ASINF  asinf
#define SQRTF  sqrtf
#define FABS   fabsf

void attitude_init(attitude_t *a, float kp, float ki, float dt)
{
    a->q[0] = 1.0f; a->q[1] = 0.0f; a->q[2] = 0.0f; a->q[3] = 0.0f;
    a->integral[0] = 0.0f; a->integral[1] = 0.0f; a->integral[2] = 0.0f;
    a->kp = kp;
    a->ki = ki;
    a->dt = dt;
    a->gate = 0.3f;   /* |‖a‖-1g|>0.3g 视为运动/振动，本拍不信加速度 */
}

void attitude_reset(attitude_t *a)
{
    a->q[0] = 1.0f; a->q[1] = 0.0f; a->q[2] = 0.0f; a->q[3] = 0.0f;
    a->integral[0] = 0.0f; a->integral[1] = 0.0f; a->integral[2] = 0.0f;
}

void attitude_update(attitude_t *a, const float gyro[3], const float accel[3])
{
    float q0, q1, q2, q3;
    float gx, gy, gz;
    float ax, ay, az, norm;
    float halfvx, halfvy, halfvz;   /* 预测比力方向的一半（见 §3 推导） */
    float halfex, halfey, halfez;   /* 误差 = a_norm × v_pred（叉积） */
    float qa, qb;                   /* q 导数的临时量 */

    q0 = a->q[0]; q1 = a->q[1]; q2 = a->q[2]; q3 = a->q[3];
    gx = gyro[0]; gy = gyro[1]; gz = gyro[2];
    ax = accel[0]; ay = accel[1]; az = accel[2];

    /* --- 第 1 步：加速度归一化 + 门限检查 --- */
    /* 静止时比力模长=1（内部以 g 为单位约定；输入任意单位归一后等价）。
     * 运动/自由落体/强振动时模长偏离 1，此时加速度不反映姿态，
     * 本拍跳过修正（陀螺照常积分）——不做门限会把线加速度当倾斜。 */
    norm = SQRTF(ax * ax + ay * ay + az * az);
    if (norm > 1e-6f && FABS(norm - 1.0f) <= a->gate) {
        float inv = 1.0f / norm;
        ax *= inv; ay *= inv; az *= inv;

        /* --- 第 2 步：用当前四元数预测"比力方向"（体轴系） --- */
        /* 世界重力 = [0,0,-1]（z 上），预测体轴比力 = -R^T·g_w，
         * 展开后的一半（省去 2x 与后面 2x 相消，Madgwick 原版写法）：
         *   v = [ q1·q3 - q0·q2,  q0·q1 + q2·q3,  0.5 - q1² - q2² ] */
        halfvx = q1 * q3 - q0 * q2;
        halfvy = q0 * q1 + q2 * q3;
        halfvz = 0.5f - q1 * q1 - q2 * q2;

        /* --- 第 3 步：误差 = 实测方向 × 预测方向（叉积） --- */
        /* 叉积方向 = 把预测转到实测所需的体轴旋转方向，
         * 即"估计姿态落后真值多少"（小角度下 e≈2×失配角）。 */
        halfex = ay * halfvz - az * halfvy;
        halfey = az * halfvx - ax * halfvz;
        halfez = ax * halfvy - ay * halfvx;

        /* --- 第 4 步：PI 控制器修正陀螺 --- */
        /* 比例项：Kp 拉回当前失配；积分项：持续的单方向误差说明
         * 陀螺有零偏，Ki 把它积成常值补偿（在线零偏估计）。
         * 注意 ×2 补回第 2 步省掉的 0.5。 */
        if (a->ki > 0.0f) {
            a->integral[0] += a->ki * 2.0f * halfex * a->dt;
            a->integral[1] += a->ki * 2.0f * halfey * a->dt;
            a->integral[2] += a->ki * 2.0f * halfez * a->dt;
            gx += a->integral[0];
            gy += a->integral[1];
            gz += a->integral[2];
        }
        gx += 2.0f * a->kp * halfex;
        gy += 2.0f * a->kp * halfey;
        gz += 2.0f * a->kp * halfez;
    }
    /* else：模长越门限或为零 → 只积分陀螺（姿态靠短期记忆撑）。 */

    /* --- 第 5 步：四元数一阶积分 --- */
    /* q̇ = ½·q ⊗ [0, ω]（体轴角速度在右 = 体→世界约定），
     * 展开即下面四行；一阶欧拉法在 dt≤10ms、ω≤500°/s 时误差可忽略。 */
    qa = q0; qb = q1;               /* 保存旧值（更新要同时用） */
    a->q[0] = q0 + 0.5f * a->dt * (-qb * gx - q2 * gy - q3 * gz);
    a->q[1] = q1 + 0.5f * a->dt * ( qa * gx + q2 * gz - q3 * gy);
    a->q[2] = q2 + 0.5f * a->dt * ( qa * gy - q1 * gz + q3 * gx);
    a->q[3] = q3 + 0.5f * a->dt * ( qa * gz + q1 * gy - q2 * gx);

    /* --- 第 6 步：归一化（积分会漂出单位球） --- */
    norm = SQRTF(a->q[0] * a->q[0] + a->q[1] * a->q[1]
               + a->q[2] * a->q[2] + a->q[3] * a->q[3]);
    if (norm > 1e-6f) {
        float inv = 1.0f / norm;
        a->q[0] *= inv; a->q[1] *= inv; a->q[2] *= inv; a->q[3] *= inv;
    }
}

void attitude_get_euler(const attitude_t *a, float *roll, float *pitch, float *yaw)
{
    float q0 = a->q[0], q1 = a->q[1], q2 = a->q[2], q3 = a->q[3];
    float sinp;

    /* ZYX 顺序（yaw ψ 绕 z → pitch θ → roll φ）。公式的推导与
     * 「为什么不能换序」见文档 §2；换了序不报错、只在 45° 以后
     * 输出全错（坑 101 的核心症状）。 */
    *roll  = ATAN2F(2.0f * (q0 * q1 + q2 * q3),
                    1.0f - 2.0f * (q1 * q1 + q2 * q2));
    sinp   = 2.0f * (q0 * q2 - q3 * q1);
    if (sinp >  1.0f) sinp =  1.0f;   /* asin 定义域钳位：浮点噪声 */
    if (sinp < -1.0f) sinp = -1.0f;  /* 可能把 2(q0q2-q3q1) 顶出 ±1 */
    *pitch = ASINF(sinp);
    *yaw   = ATAN2F(2.0f * (q0 * q3 + q1 * q2),
                    1.0f - 2.0f * (q2 * q2 + q3 * q3));
}

const float *attitude_get_quat(const attitude_t *a)
{
    return a->q;
}
