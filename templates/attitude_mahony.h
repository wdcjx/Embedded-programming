/*
 * attitude_mahony.h — 六轴 Mahony 姿态滤波器（白盒参考实现）
 *
 * 约定（复用前必须读懂，这是白盒的全部意义）：
 *   - 体轴系：x 前、y 右、z 上（传感器水平放置、芯片正面朝上时
 *     加速度计读 [0, 0, +1g]——MPU6050 系平放即此读数）。
 *   - 世界系：初始时刻的体轴系（z 向上），yaw 为相对初始航向的积分值，
 *     六轴下不可观——见 references/attitude-estimation-whitebox.md §7。
 *   - 四元数 q = [w, x, y, z]（Hamilton 积），体→世界旋转。
 *   - 欧拉角：ZYX 顺序（先 yaw ψ 绕 z、再 pitch θ、最后 roll φ），
 *     即 R = Rz(ψ)·Ry(θ)·Rx(φ)，与飞控/无人机的 aerospace 惯例一致。
 *   - 陀螺输入：体轴角速度，单位 rad/s（deg/s 先乘 DEG_TO_RAD）。
 *   - 加速度输入：任意单位（内部归一化），静止时含 +1g 比力。
 *
 * 参数直觉（详见文档 §5）：
 *   kp  0.5~2.0  收敛速度：越大跟得越快、噪声越大
 *   ki  0（六轴无磁力计建议 0.1~0.3）陀螺零偏在线估计增益；
 *      0 = 不估零偏（yaw 会按零偏速率漂移、roll/pitch 停在 bias/kp）
 *
 * 单元测试：tests/attitude/test_attitude.c（合成激励 20+ 断言）
 * 本文件零依赖：不 include 任何设备头，SPL/HAL/任何工具链通吃。
 */
#ifndef ATTITUDE_MAHONY_H
#define ATTITUDE_MAHONY_H

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    float q[4];        /* 姿态四元数 [w,x,y,z]，体→世界，单位化 */
    float integral[3]; /* PI 控制器积分项 = 陀螺零偏估计（rad/s，负值） */
    float kp;          /* 比例增益 */
    float ki;          /* 积分增益（0 = 关闭零偏估计） */
    float dt;          /* 采样周期（秒），如 0.01f = 100Hz */
    float gate;        /* 加速度模长门限：|‖a‖-1|>gate 时本拍不信加速度 */
} attitude_t;

/* 初始化：q=单位四元数（水平、航向 0），积分清零，填参数。 */
void attitude_init(attitude_t *a, float kp, float ki, float dt);

/* 恢复出厂：q=单位、积分清零（参数保留）。重置对准用。 */
void attitude_reset(attitude_t *a);

/*
 * 喂一拍数据（100~1000Hz 调用，两次调用间隔必须等于 dt）。
 * gyro  [in] 体轴角速度 rad/s（零偏没关系，ki>0 会吸收）
 * accel [in] 加速度计原始值（内部归一化+门限检查）
 *
 * 中断里调也安全（无 malloc 无静态变量），但常规用法：
 * 采样任务里读传感器 → 本函数 → 主循环读欧拉角。
 */
void attitude_update(attitude_t *a, const float gyro[3], const float accel[3]);

/*
 * 取欧拉角（rad，ZYX 顺序）。roll ±90° 附近 pitch 进入万向节锁，
 * 输出仍连续但不可用于控制律（文档 §2）。
 */
void attitude_get_euler(const attitude_t *a, float *roll, float *pitch, float *yaw);

/* 取四元数只读指针（给控制律/串口输出用）。 */
const float *attitude_get_quat(const attitude_t *a);

#ifdef __cplusplus
}
#endif

#endif /* ATTITUDE_MAHONY_H */
