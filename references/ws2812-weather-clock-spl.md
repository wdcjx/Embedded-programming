# WS2812 网络天气时钟灯（F103C8 SPL + ESP-01S Arduino 双芯片）— 工程沉淀

> 来源：用户本地工程「进阶版」（STM32 正点原子模板家族 + ESP_01S.ino）。功能：256 灯 WS2812 环/阵列显示时钟/天气/动画，AHT20 温湿度上报，光敏 ADC + 卡尔曼平滑自动亮度，ESP-01S 经 WiFiManager 配网 + Blinker App 控制 + NTP 校时 + 心知天气 API，RX8025T 外部 RTC 掉电走时。实测上板。
> 与既有样本的关系：WS2812 驱动对照 arm32_open 合集的 PWM+DMA 双缓冲版（industrial-comms 文档 §7），本工程是 **nop 自旋位拆版**；ESP8266 协作对照 hub75d 时钟的 AT 指令方案（ESP 承担协议栈），本工程是 **Arduino 双芯片 ASCII 私有协议**；Blinker 生态首见。

## 1. 架构总览

```
┌────────────────────────── STM32F103C8T6 @72MHz SPL 裸机 ──────────────────────────┐
│ 主循环（无 RTOS，事件源=轮询）                                                      │
│  ESP_reception()  ←—— USART1 @9600 轮询 RXNE（无中断向量使用）                     │
│  color_grade()    ADC 光敏 → light_dat（自动亮度档 1~10）                          │
│  Time_Mode()/RGB_Water()  WS2812 帧渲染 → ws2812_start()（256 灯阻塞刷 ~7.7ms）    │
│  key_time_mode()  3 键切显示模式                                                   │
│ TIM3 500ms ISR：LED 心跳 + ESP_send('T'/'H'/'L') 上报温湿度/亮度（ISR 内含延时）    │
└─────────────^ USART1 PA9/PA10 9600 8N1 ─────────────────────────────────────────────┘
              │ ASCII 私有协议（'T'/'3'/'S'+…+'P' / 'F'+数字串）
┌─────────────v ESP-01S (ESP8266, Arduino) ────────────────────────────────────────┐
│ WiFiManager 配网（AP 门户，凭据存 ESP 闪存）                                        │
│ NTPClient(ntp.aliyun.com) 校时；心知天气 API 三日天气（api.seniverse.com HTTP）     │
│ Blinker（点灯科技 IoT）：按钮×7 + 滑块（亮度）+ RGB 拾色器 → 下发控制帧             │
│ loop()：转发串口指令 ↔ 服务器数据（纯 ASCII 协议对偶状态机）                         │
└──────────────────────────────────────────────────────────────────────────────────┘
掉电走时：RX8025T 外部 RTC（软 I2C，I2C 总线挂 AHT20 + RX8025T 两器件）
```

启动握手：上电 STM32 等串口出现 `'^'`（ESP 在线信号）最多轮询到按键任一按下跳过；`wifi_Flag` 决定走 WiFi 校时（写 RX8025T）还是纯 RTC。开机动画 80ms 步进。

## 2. 硬件资源表

| 功能 | 引脚 | 外设 | 备注 |
|---|---|---|---|
| WS2812 DIN | PB0 | GPIO 推挽 | nop 自旋位拆（见 §3），256 灯 |
| 软 I2C（AHT20+RX8025T） | PB6 SCL / PB7 SDA | GPIO | IOI2C.c 正点原子风格 |
| KEY1~3 | PA1/PA2/PA3 | GPIO 输入 | 启动跳过+模式切换 |
| 光敏 ADC | PA0 | ADC1_CH0 | 239.5 周期采样单次转换 |
| LED 心跳 | PC13 | GPIO | TIM3 ISR 翻转 |
| BEEP | PA8 | GPIO | |
| USART1（ESP） | PA9 TX / PA10 RX | 9600 8N1 | RXNE 轮询用法 |
| TIM3 | — | 500ms 中断 | arr=29999, psc=7199 |
| RX8025T RTC | I2C 0x64 | 外部芯片 | BCD 时间，掉电走时 |
| AHT20 | I2C 0x38（写 0x70/读 0x71） | 外部芯片 | 0xBE 初始化 / 0xAC 触发测量 |

## 3. WS2812 驱动层（nop 自旋位拆版）

- 时序用 **`__nop()` 宏计数**：`DELAY_20_8nS`（1 nop=20.8ns @72MHz 需 3 cycles 实际）、`Delay_320nS()`=9 nop；`RGB_sj0()`/`RGB_sj1()` 分别拼出 0/1 码型，`Delay_850nS()` 作位间隙兜底——**纯 GPIO 位拆，零外设占用，但刷屏期间 CPU 100% 自旋**。
- 帧缓存 `ws2812_tab[256][3]`：所有显示 API 只写缓存；`ws2812_start()` 一次性扫 256 灯 ×24bit 逐位发送（阻塞 ~7.7ms @每位 1.25µs 容差内）+RESET 期。
- **与 PWM+DMA 双缓冲版（arm32_open ws281x.c）对照**：本版无 DMA、无乒乓、刷屏阻塞主循环，但实现只需 GPIO 一根线、可移植性最强（换任意 GPIO 即可）。两版取舍：刷帧率要求低（本工程每帧由 80ms 步进动画驱动）时自旋版完全够用；需要 60fps 流光时必须上 DMA。
- 显示坐标系：`write_ws2812_digit(nx, ny, jx)` 把数字字模 8×16 写进环形坐标（`nx` 允许负值，模 256 回绕——环面拓扑，灯环首尾相接）。

## 4. 显示应用层（55KB 的本体）

- **HSV→RGB 查表转换**（`HSVtoRGB(h,s,v)`）：色相环 0~360° 分段线性 → 全彩渐变；App 端拾色器给的 H/S 直接透传（`Esp_data[4]/[5]`）。
- 五种时间模式（`Time_Mode_One`~`Five`）：大数字时钟 / 信息滚动（`Animation_Effect_One` 逐帧平移 80ms）/ 时间下滚（`time_down_scroll` 逐行滚动）/ 三日天气页 / 日历页；`Animation_Effect_Two/Four` 流光特效。
- 天气图标：`write_ws2812_weather` 8 种（晴/多云/阴/雨/雪/雾/夜晴/夜多云）字模位图 + `weather_rgb[6][3]` 颜色表。
- 动画（`write_ws2812_animation(nx, ny, jx, qing)`）：`qing` 参数 0=画 1=擦（补扫尾迹），`start_animation` 开机欢迎两段扫掠。

## 5. 双端 ASCII 私有协议（本工程核心经验 + 主要坑源）

MCU→ESP：
- `'T'` 请求时间；`'3'` 请求三日天气
- `'S' + 类型('T'/'H'/'L') + 两位十进制 ASCII + 'P'`：TIM3 500ms 周期上报温湿度/亮度

ESP→MCU：
- `'F' + 8 字节`时间（日/时/分/秒各两位）；`'F' + 12 字节`天气（六字段×两位）
- `'S' + 'L'/'A'/'M'/'C' + 数据 + 'P'`：Blinker 控制下发（亮度/自动开关/模式/颜色）

**两端对偶状态机各自手写**（ESP01S.C `ESP_reception` vs ESP_01S.ino loop 的 'S' 分支）——同协议两份代码，实测出现**复制漂移**：
1. MCU 版 `u16 j;` 超时计数**未初始化**（垃圾值起步，超时判定不可靠）；ESP 版同款代码 `j = 0;` 有初始化。
2. 时间字段序错位：MCU `read_time()` 等待收满 8 字节并按 [0-1]=日 [2-3]=时 [4-5]=分 [6-7]=秒 解析；ESP `du_time()` 只发 7 字节（'F'+时2+分2+秒2），且顺序为时分秒无日期——字节缺口+字段序错位，校时成功率存疑（3 次重试 + 失败保留 RX8025T 旧值兜底，所以功能表面正常）。
3. 时区换算 `hours-16` / `hours+8` 两分支（等价于 +8 mod 24），**跨日不进位**（北京 0~7 点期间返回的日期字段从未更新）。

教训（坑 95）：对偶协议两端各自手写状态机=漂移温床；至少一端（或文档）应为**权威协议表**（字段/顺序/长度/编码 ASCII-BCD 与否逐项钉死），另一端对照实现并留字节级回环测试。MCU 侧超时兜底（3 次重试+外部 RTC 旧值）是这类协议不可靠性的**正确容错姿态**——用户功能无感，但根因常在协议层。

## 6. ESP-01S 侧（Arduino 生态拼装，技能库首见）

- **WiFiManager**：AP 门户配网，凭据存 ESP；MCU 零配网代码（对照 hub75d 时钟的「ESP 烧 Web 配网固件」同思路）。
- **Blinker（点灯科技）**：免费 IoT App 桥；`BlinkerButton/Button×7`+`BlinkerSlider`+`BlinkerRGB`（拾色器）/`BlinkerNumber`（数据回传）+`attachHeartbeat` 心跳组件同步。控制流：App→Blinker 云→ESP→串口→MCU。**接入成本极低**（auth key+组件键名即可），代价是依赖第三方云存活。
- **NTPClient**（ntp.aliyun.com）+**心知天气**（v3/weather/daily.json，3 天，`String` 拼 URL+`WiFiClient` 手写 HTTP GET+`readStringUntil` 逐行解析）——Arduino 风格内存大户（String 拼接），ESP8266 80KB 缓冲下可用但不优雅。

## 7. 传感器链与「卡尔曼」

- AHT20：0x38 地址，`0xBE 0x08 0x00` 初始化、`0xAC 0x33 0x00` 触发测量、6 字节读（状态+湿度20bit+温度20bit，`×100/2^20` 湿度 / `×200/2^20-50` 温度，×100 整数化）。
- ADC 光敏：单次阻塞采样 + **`Kalman_Compute` 平滑**得亮度档 1~10。
- **「卡尔曼」真身是固定增益一阶滤波**：`Kalman_Compute` 中协方差更新两行 `ECN=ECX; MCN=MCX;` **被注释掉**——增益 KG 恒定（由初始 ECN=0.0001/MCN=0.002 决定），不收敛。教学价值：注释掉的正是标准标量卡尔曼的收敛机制；固定增益版等价于指数平滑，仍有效但名不副实。结构体全字段保留（含注释掉的更新行）是「知道该怎么写但选择了简化」的痕迹。
- 参数注释「ECN 越大越相信测量值 / MCN 越大反应速度越慢」——从效果反推调参的经验口诀，可直接沿用。

## 8. 中断与纪律实况

- TIM3 ISR：清标志 + LED 翻转 + 三次 `ESP_send`（每次发完 `delay_ms(5)`）——ISR 内延时+串口阻塞发送（R5 双杀；500ms 周期 15ms 阻塞，勉强无害但纪律差）。`light_dat/temp` 非 volatile 但被 ISR 读（R3）。
- USART1 `USART_ITConfig(RXNE, ENABLE)` 开了中断源、NVIC 全注释——**哑中断**（坑 50 家族）；实际收数全靠主循环 `USART_GetITStatus` 轮询（合法用法，但 ITConfig 多余且易误导）。
- TIM3_Init 末尾才 `NVIC_PriorityGroupConfig(Group_2)`（分组在 NVIC_Init 之后——坑 49 家族复现；本工程仅一个真中断源，无实际影响）。
- 主循环 `ws2812_start()` 7.7ms 阻塞窗口会吃掉同期的串口字节（9600 波特 1ms/字节，ESP 数据在刷屏窗口到达即丢）——**轮询收数+长阻塞渲染的组合性丢帧**，靠协议重试容忍。

## 9. bug 清单（8 条）

1. MCU 侧 `ESP_reception` 超时计数 `j` 未初始化（垃圾值起步）。
2. 时间协议字节缺口+字段序错位（§5.2）：MCU 等 8 字节，ESP 发 7 字节。
3. 时区换算跨日不进位（北京 0~7 点日期不刷）。
4. TIM3 ISR 内 delay_ms×2 + 串口发送（R5）。
5. `light_dat/temp` ISR 共享非 volatile（R3）。
6. 「卡尔曼」协方差更新被注释=固定增益（简化非 bug，但命名误导）。
7. USART1 哑中断（ITConfig 开源、NVIC 不开，实际轮询）。
8. NVIC 分组配置在 NVIC_Init 之后（坑 49 家族，单源无影响）。

## 10. validator 记录与生成检查单

validator（--density md，15 用户文件）：main.c 4 VIOLATION 全真实（R3×2 + R5×2，§8）；其余 14 文件 PASS（WS2812.C 55K 应用层 0V0W——显示算法层天然无 ISR/共享变量问题）。

生成此类工程时的检查单：
1. WS2812 选型：刷帧率 <12fps 且单 GPIO 可用 → nop 自旋版；≥30fps 或要求 CPU 让出 → PWM+DMA 双缓冲（ws281x 配方）。
2. 双芯片私有协议必须先写权威协议表（方向/字段/序/长/编码/超时），两端对照实现，留回环测试。
3. 超时循环计数变量**声明即初始化为 0**。
4. 外部 RTC 时间由 WiFi 写入时，日期字段与时区进位一起处理（跨日校验）。
5. ISR 只置标志；上报数据挪主循环（TIM3 ISR 的 ESP_send 应为队列+主循环 flush）。
6. 轮询收数与阻塞渲染并存时，统计阻塞窗口丢字节率，必要时环形缓冲+RXNE 中断化。
