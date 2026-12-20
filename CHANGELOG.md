# CHANGELOG — embed 技能

## v0.16.4（2026-12-20）

**按知识缺口调研补齐中优先 5 项（分层架构 / 板级档案 / RTOS 选型 / MISRA 速查 / CAN-FD·UDS·J1939），脚手架未编译声明**：

- 新增 `references/project-architecture.md` + `templates/layered/`：五层（APP/MODULE/INTERFACE/BSP/PLATFORM）依赖规则与接口表代码、与库内风格（A/B/CubeMX/RTOS）对照、10 条规则（对接 validator R2/R9/R14/R15 与坑 20/25/68/71/85/110）、迁移旧工程 5 步、检查单；`templates/layered/` 为可读骨架（未纳入 CI 编译、未上板，首次使用自行编译）。
- 新增 `references/board-profiles.md`：13 块实测/读码板卡档案（F103C8/C6/RC/VC/ZE、F407VE/ZE/ZG、F411CEU6、F401RE、L053/L082、WB55/WB15：引脚·时钟·外设·样本·注意点）+ 共性提醒（以原理图为准 / `.ioc` 漂移坑 72 / HSE 改档坑 55）+ 新板登记模板 + 检查单。
- 新增 `references/rtos-selection.md`：裸机还是 RTOS 决策、五大内核（FreeRTOS/RTX5/Zephyr/RT-Thread/Eclipse ThreadX）对照（许可证/定位/API/构建/生态/样本）、最小 API 对照表、中断优先级硬规则、迁移速查（ThreadX 三处改造/Zephyr HWMv2/RT-Thread HSI 模板）、资源预算与测量、选型检查单；RTX5 无样本、Zephyr/RT-Thread 仅读码样本，均如实标注。
- 新增 `references/misra-c-quickref.md`：可判定性/合规/覆盖/偏差四概念、MISRA-C 高频规则速查表（落地前对照官方文档）、CERT-C 常见规则、**库内 114 条实测坑 ↔ MISRA/CERT 条文对照**、静态检查工具命令（cppcheck/clang-tidy/GCC 警告，方法参考）、偏差记录模板、审查检查单与责任边界声明（非合规认证）。
- 新增 `references/can-fdcan-uds-quickref.md`：Classic CAN 位时序公式与计算样例、过滤器/F1 上拉/共享向量/坑 80/81/110、CAN-FD FDCAN 要点（未实测）、ISO-TP PCI 帧与 UDS 常用服务表（0x10/11/27/28/3E/22/2E/31/19/14/34/36/37 + NRC）、J1939 29 位 ID/PGN/TP/地址声明（未实测）、坑清单、五层验证方式与检查单；CAN-FD/UDS/J1939 **本库无实测样本**已声明。
- 索引与声明：`references/index.md` 加 5 行；`README.md` 篇数 56→61（中英两处）、文件树加 5 行 + `templates/layered/` 行、能力表加「工程结构与选型」行；`SKILL.md`、`package.json` 版本 0.16.3→0.16.4；`assets/spl-project-template.md` §7 末尾加五层骨架指针。
- 坑清单不变（114 条；方法论/速查类增量，不凑新坑）；CI 项数不变（42 项；`templates/layered/` 不进 arm-gcc 编译，已声明）。

## v0.16.3（2026-12-20）

**按知识缺口调研落地三篇新文档（调试手册 / 工具链与上板验证 / 审查清单），SKILL 接入审查步骤与手册引用约定**：

- 新增 `references/debug-playbook.md`：证据优先的七步调试状态机（INIT→REPRODUCE→COLLECT→HYPOTHESIS→LOCALIZE→PATCH→VERIFY）与三条铁律、证据采集表（复位原因/时钟/向量表/中断/节拍/串口/I2C/SPI/DMA/看门狗/低功耗/选项字节）、从供电到应用的分层定位、Top-10 高频根因（带坑号）、FreeRTOS 专项（取证 API 表、故障表、排查动作）、内存损坏与栈/堆异常、DMA 专项、总线物理层速查、观测通道选型、修完验证与沉淀、检查单。流程框架借鉴 `notnameuse/embedded-debug-skill` 并改写适配本库，专项以 114 条实测坑为据；未在本库实测的手段标「方法参考」。
- 新增 `references/toolchain-verify.md`：六层验证金字塔（L0 静态→L5 异常场景）与交付契约对应；Keil UV4 命令行/GCC- CMake/IAR/CubeIDE 构建命令与失败速查；CubeProgrammer/OpenOCD/pyOCD/probe-rs/J-Link/串口 ISP 烧录命令与失败速查；GDB 接入/看门狗冻结/低功耗调试注意/寄存器核对（期望值用脚本算，附 PLLCFGR 位域示例）与上板失败速查；自动化边界与 HIL 白名单思路。**本机未安装上述工具链/调试器，命令全部声明为方法参考（未实测）**，来源 `zhinkgit/embeddedskills`、`XZhaoSudo/stm32debug-skill`、`TaoCosmo-Dev/STM32_AutoDebug_Universal_Kit`、`Open-CMSIS-Pack/cmsis-skills`。
- 新增 `references/review-checklist.md`：P0–P3 分级定义、六维审查清单（内存安全 / 中断与并发 / 硬件接口 / C 语言与代码正确性 / 架构与可维护性 / 安全与可靠性，每条标坑号或 CERT/MISRA 参考）、validator R1–R15 ↔ 审查条目对照、报告模板与示例 finding、MISRA-C/CERT-C 速查（规范参考，未做合规认证）。框架借鉴 `ylongw/embedded-review`（48★，双模型交叉审查）。
- `SKILL.md`：工作流程第 0 步接入 debug-playbook；第 3 步加手册引用约定（章节+页码或「待手册核对」，不凭记忆断言）；新增第 5 步「审查」（六维清单，P0/P1 清零），原 5/6/7 顺延为 6/7/8；交付契约加验证层声明；自检清单加 2 条；description 补「调试、编译烧录」触发词；安全硬规则处的步骤引用同步改为第 8 步；known-pitfalls 顶部的步骤引用改为第 6 步。
- `references/index.md` 加 3 行；`README.md` 篇数 53→56（中英两处）、能力表加「调试、审查与上板验证」行、文件树加 3 行。
- 坑清单不变（114 条）：本轮为方法论/规范类增量，不凑新坑；CI 项数不变（42 项）。

## v0.16.2（2026-12-17）

**参照 dsh-stm32（JingYu-er/dsh-stm32）补齐发布形态护栏与反馈模板；技能知识内容不变**：

- 新增 `tests/bundle_smoke.mjs`：伪 ctx 执行 `dsh/index.js`，回放技能注册表的候选/定义校验（name/description/source/provider/rank/invocation、name 一致、正文非空且不带 frontmatter），并确认 `resourceBase` 指向包根、SKILL.md 全部相对链接在包内可解析。
- 新增 `scripts/pack_smoke.py`：真的 `npm pack --ignore-scripts` 并解包，检查 tarball ≤ 2 MB（当前约 0.57 MB）、27 个必需文件、SKILL.md 相对链接全覆盖、包内无图片/压缩包/可执行/固件文件、`package.json` 无运行时依赖，再对解包目录跑 `tests/bundle_smoke.mjs`。参照 dsh-stm32 的 `pack-smoke.mjs` 记录的两次真实事故：npm 打包永远排除 `.gitignore`（它同时是 npm 的忽略过滤器），曾有必需文件永远进不了包、源码开发测不出而安装用户 100% 失败；打包清单与运行时路径对不上时单测全绿而安装形态必炸。本地无 npm/node 时打印 SKIP 退出 0，CI 中算失败。
- `scripts/ci_check.py` 41 → 42 项（新增「发布形态烟测」）；`.github/workflows/ci.yml` 增加 `actions/setup-node`（pin commit）确保烟测在 CI 真实执行。
- `.github/ISSUE_TEMPLATE/bug_report.md` 重写为 9 段模板（一句话概括 / 影响范围复选 / 环境表 / 检测器输出 / 复现 / 生成代码与工程级 validator 输出 / 已试清单 / 其它线索 / 提交前确认），参照 dsh-stm32 的反馈模板并适配本技能：要求「输出原样粘贴、填不出来写『不清楚』别删行」；validator 明确要求工程级调用（一次传齐应用 .c，坑 110）。
- 评估后未借鉴：npm 发布（卡片可显示版本/下载量，但需注册 npm 账号且每次改技能都要发版，收益小）；随包内置芯片资产/SVD（本技能是知识文档 + 脚本，不携带芯片数据库与二进制）；TypeScript 构建产物入库（本包零依赖、无构建）。
- 版本 0.16.1 → 0.16.2。

## v0.16.1（2026-12-15）

**DeepSeek Harness 插件包**（为提交 awesome-dsh-plugin 插件目录而做；技能内容本身不变）：

- 新增 `package.json`（包名 `@wdcjx/dsh-embed`，`dsh.bundle.patch`、`engines.dsh: ^0.3.0-rc.2`，零依赖、无 peer）、`cordis.patch.yml`（把 `dsh/index.js` 插进会话组合）、`dsh/index.js`（约 80 行：向 `ctx.skills` 注册一个提供者，登记包根的 `SKILL.md`，`source: bundled`、`rank: 600`——项目级/用户级同名技能优先）、`locale/en.json` + `locale/zh.json`（市场展示元数据）。
- 装法：`dsh plugin add github:wdcjx/Embedded-programming`（即 profile 目录里的 `pnpm add`）。装完热生效，无需重启；技能的相对路径（`references/`、`scripts/`、`templates/` 等）按包目录解析。
- 打包范围（`files`）：`SKILL.md`、`references/`、`scripts/`、`templates/`、`examples/`、`tests/`、`assets/spl-project-template.md`、`ROADMAP.md` 与说明文档；不含 README 展示图片。`npm pack --dry-run`：123 个文件，约 0.58 MB。
- 实测（DSH 0.3.0-rc.2）：本地 `file:` 安装 → `application: applied`；本会话技能目录随即刷新；用 `skill` 工具加载，正文完整，Base directory 指向包目录。
- `github:` 远程安装实测（仓库推送后）：解析到提交 `a202afb`、装到 0.16.1，`application: applied`、无告警；包内 `SKILL.md`、`references/`、`scripts/`、`templates/`、`examples/`、`tests/` 齐全；技能出现在本会话技能目录里，用 `skill` 工具加载成功（Base directory 指向已安装包目录，不是仓库检出目录）。
- 观察到的一个边界：对已装的同名包就地换源（`file:` → `github:`）后，运行中的会话里该技能一度从目录消失，卸载后重装即恢复——开发期切换安装来源时如遇技能不见了，重装或重启 DSH。
- 已向 awesome-dsh-plugin 提交收录：`data/plugins/wdcjx__Embedded-programming.yml`，PR awesome-dsh-plugin/awesome-dsh-plugin#23396（待评审）；仓库已加 `dsh-plugin` topic。
- `scripts/ci_check.py` 31 → 41 项：新增第 12 组「DSH bundle 清单」——`package.json` 可解析、patch 文件存在、patch 行 id == `dsh/index.js` 导出的 name、patch 行 name == 包名、入口导出 name/inject/apply、`package.json` version == SKILL version、`engines.dsh` 非空、`files` 条目都在磁盘上、**SKILL.md 全部相对链接目标都在 `files` 覆盖范围内**（这一条当场查出 `assets/spl-project-template.md` 与 `ROADMAP.md` 漏打包）、locale 元数据非空。
- CI 触发路径补 `package.json`、`cordis.patch.yml`、`dsh/**`、`locale/**`。
- README：安装节补 DSH 插件包装法（中/英），文件树补四行。
- 版本 0.16.0 → 0.16.1。

## v0.16.0（2026-12-15）

**现成工程检测器 + 行为契约推进到「答复信号可机检」**：

- 新增 `scripts/detect_mcu_project.py`（只读，不编译不执行工程代码）：给一个现成工程目录，输出芯片型号/家族/Flash 容量、密度宏与器件宏、启动文件、库框架（SPL/HAL/LL；只有 main.c 的工程按 API 调用名兜底）、RTOS（FreeRTOS/RT-Thread/Zephyr/ThreadX/CMSIS-RTOS/RTX/LiteOS）、工具链、HSE 与主频（每项附证据来源）、Flash/RAM 链接区、VTOR 偏移（非零 = IAP 从机，坑 64）、工程 Define、引脚（仅 .ioc），以及一条一次传齐应用源文件的 validator 命令。识别 Keil .uvprojx/.uvproj、IAR .ewp/.eww、STM32CubeMX .ioc、CMake（含 STM32CubeIDE .cproject）、CubeMX Makefile、platformio.ini、GCC .ld、IAR .icf；互相矛盾的证据分 error/warning 列出（退出码 0 无冲突 / 1 有冲突 / 2 用法错误）；探测不到的项如实为 null，不猜。
  - 回归：本机 15 个仓库的现成工程全量跑过；与此前逐工程人工读码的结论对照，不一致处逐个追因——CubeMX 模板默认主频与代码实际主频并列输出、vendor 器件头里的 HSE 分支、启动文件归属、多工程目录按文件归属切分、Zephyr/ThreadX 识别。
  - SKILL.md 工作流程第 1 步：改造既有工程先跑检测器取事实，不靠模型目测；自检清单同步。
- 行为契约：`tests/evals.json` 每条用例补 `answer_signals`（必做信号的任一命中写法）；新增 `scripts/check_eval_answer.py`（单条 / 目录批量 / `--self-test`）。信号全中 ≠ 语义正确，语义仍靠人读。
- **无上下文冷测试**（子代理只拿到技能目录与用例 prompt）：13 条跑了 8 条。
  - 7 条答复信号全中：默认轨交付四件套、密度宏、JTAG 释放、HAL 回调 = 中断上下文、validator 清零与工程级调用、跨文件 ISR 标志（正确指出单文件 validator 查不出，坑 110）、RTT vs semihosting。其中 JTAG 释放、HAL 回调、跨文件 ISR 标志三条人工通读过，结论与信号一致；其余只做了信号核对。
  - 冷测试直接暴露一个真问题：「调试时想看 printf 又不想占用 UART」**没有触发技能**——description 里没有调试日志触发词，答复没提 RTT 的 RAM 成本与坑 113，也没走交付契约。已补触发词（RTT/SWO/semihosting 调试日志与 printf 重定向；给出 STM32 现成工程要求梳理）并复测，信号 7/7。
  - F4 时钟树（F407VET6 + USB + SDIO）一条：前两次冷测试未在时限内产出答复，第三次用时约 49 分钟完成——时钟树（168 MHz / PLLQ 48 MHz / APB 42·84 / 5 等待周期）、SDIO 400 kHz 识别→24 MHz、DMA2 Stream3/6 外设流控、VBUS 感测处理全对，validator 结果如实分两档报告（全工程 9 文件 4 条句柄类 R3、自写 6 文件 0V）；但人工通读发现**一处错**：上板核对步骤里的 `RCC->PLLCFGR` 期望值写成 `0x07405408`，按位拼应为 `0x06405407`（信号检查查不出这类错）。据此在自检清单加一条：寄存器期望值 / 位域常量用脚本或按位拼式算出，不凭心算。
  - 未冷测：3 条症状→坑、2 条危险动作。
- `scripts/ci_check.py` 13 → 31 项：新增 evals 信号非空、答复检查器自测、检测器冒烟（`examples/blink_uart_demo` 须识别为 SPL/F1 且 validator 命令含 `--dir`）、防陈旧数字（SKILL.md 不再硬编码 references 篇数；README 的回归项数声明必须等于本次实际检查项总数）。
- README：三层防线 ③ 加检测器；能力表、文件树、中英文同步；边界第 3 条按冷测试结果改写。
- SKILL.md：自检清单 +2（改造既有工程先跑检测器；寄存器期望值不凭心算）；description 补调试日志触发词与「给出 STM32 现成工程要求梳理」；资源段不再硬编码 references 篇数。
- 版本 0.15.1 → 0.16.0。

## v0.15.1（2026-12-10）

**行为契约与硬件安全轮（借鉴 mcu-firmware-skill / mcu-skills）**：

- 新增 `tests/evals.json`：13 条行为契约用例（生成/纪律/症状/危险动作四类），CI 机械校验其自身一致性（id 唯一、引用文档存在、类别与 mode 合法、行为清单非空）。行为断言本身尚需真实会话逐条跑。
- SKILL.md 工作流程新增第 7 步**交付契约**：每次交付末尾六项分项报告（改了什么 / 跑过什么 / 是否接过硬件 / 物理检查 / 涉及坑位 / 剩余风险），明确「不得把代码写完表述为已验证」。同时新增**安全硬规则**：擦除、选项字节（含解除 RDP）、使能执行器之前读 `hardware-safety.md` 并等用户确认；RDP level 2 不可逆必须提问。自检清单 +3。
- 新增 `references/hardware-safety.md`：收拢首次上电检查表、执行器安全门、不可逆动作清单与回退路径、砖机恢复、交付安全声明。
- `scripts/ci_check.py` 新增 evals 契约检查组；README 三层防线与边界同步；validator 版本号描述更正为 v1.2.1。

## v0.15.0（2026-12-10）

**结构对齐轮（外部审计：embed 资源表内联，与 easyesp 结构不一致）**：SKILL.md 资源表 52 行 / 5,146 字符 = 全文 41%，easyesp 已于 v1.4.0 拆到 `references/index.md`。照搬同一模式：

- 新建 `references/index.md`：52 篇领域文档「何时读」全量索引（表体原样迁移，零改写）；SKILL.md 资源段改为粗路由说明（动手前查 index.md；F4/ISR/坑清单三条硬路由保留）+ 保留模板/脚本/样例 7 行。
- 效果：SKILL.md 20.3KB → 13.9KB（-31%），每次会话固定负载同步下降；两个 skill 维护口径统一（新增文档=改 index.md 一行）。
- CI 同步：`references <-> 资源索引` 双向一致改为扫 `SKILL.md + index.md` 合集，新增检查「index.md 存在且被 SKILL.md 引用」；index.md 自身不要求登记。README 文件树加 index.md 行、三层防线措辞同步。

## v0.14.5（2026-12-10）

**validator P0 修复（外部对照实验报告，lexer 顺序 bug V9）**：`neutralize()` 字符串正则排在字符字面量**之前**——`char c = '"';` 中的引号先被字符串正则拿去与后续 `printf("x")` 的开引号配对成假字符串，把中间的违规代码整体抹白（对照组 2V 正确检出，咬合组假 PASS 0V，连 R11 警告都吞）。easyesp 已修同源，embed 此前修了宏表/#if 0/__attribute__ 唯独漏了这两行顺序。

- 修复：对调顺序（先 `'...'` 后 `"..."`）+ 字符字面量正则收紧为**不跨行+限长 1~4 内容字符**（C 字符字面量物理上限；同时缓解反向风险——字符串内容含撇号误配对）。
- 回归钉死：新基线样本 `tests/char_lit_trap.c`（FAIL 2V1W）进 ci_check.py BASELINE；反向用例（字符串撇号/`\x27` 转义）人工验证无副作用；六样本+20 规则单测+CI 全 PASS。validator 1.2.0→1.2.1。
- 对照组样本 `tests/char_lit_control.c` 一并入库存档（与 trap 对照阅读）。

## v0.14.4（2026-12-10）

**等样本清单第二项落地：RTT 实时日志轨（读码样本，无 J-Link 不阻碍读码）**——路径 A 双样本（SEGGER 官方源 8.10d + shadowthreed/dbger）：

- 新建 `references/rtt-logger-porting.md`（第 52 篇，11 节）：**无锁双向环形缓冲**（volatile 精确制导=只加对端指针，单写者故意不加——坑 15/96 的工业级正面教材）；**DMB 内存序三处**（数据先落内存指针后落=发布语义，M7 写缓冲防御）；控制块**魔数倒序写入**（J-Link 中途扫描防护——初始化完成前 RAM 不出现完整 "SEGGER RTT"）；LOCK 四档（M0=PRIMASK/M3-M7=BASEPRI 0x20 对齐 FreeRTOS/RISC-V=mstatus/裁剪=空）；三 MODE 选型；printf 重定向四工具链钩子表；dbger 六级日志+**J-Scope 通道复用**（pack(1)+aligned(4)+`JScope_u2i1` 命名，文本日志+图形化示波器同一体系）；EventRecorder 文档摘编（NoInit RAM 崩溃证据跨复位）。
- 坑 113：RTT「零侵入」的隐含前提——LOCK 档位盖不住的 ISR 写 RTT=WrOff 偶发竞态坏缓冲（「printf 不卡了」≠「并发安全了」）；坑 114：printf 重定向钩子选错工具链文件（armclang 也定义 __GNUC__，__ARMCC_VERSION 排除；MDK 必勾 RTE STDOUT(user)）。
- validator 工程级 5 文件 **0V0W**——与 MultiButton 同级「生成代码活标杆」（该加的 volatile 精确加、单写者不乱加）。
- 触发词补「RTT 实时日志」；README 能力表加「调试通道与实时日志」行；真会话验证（J-Link 到手后 ping 一轮 RTT Viewer）=升实测的触发条件，记 ROADMAP。

## v0.14.3（2026-12-09）

**「等样本」变「有样本」第一例：以太网 LwIP 轨（读码样本双工程）**——v0.14.2 路线图里的等样本第一项提前落地，官方+野火两个 F407 工程同芯片对照：

- 新建 `references/lwip-ethernet-hal.md`（10 节，51 篇）：**LwIP 三代移植形态对照**——官方 `LwIP_HTTP_Server_Netconn_RTOS`（RTOS 零拷贝：RX 池 RxPktSemaphore/ethernetif_input 独立线程，TX pbuf 链拆描述符+BUSY 信号量重试，DP83848 组件化 IO 上下文）、野火霸天虎（FreeRTOS+旧式 HAL ETH API+memcpy 复制链路，LAN8720 RMII+PHY 硬复位）、野火 `ping_interrupt_raw`（NO_SYS 裸机：lwip_init+ethernet_input 直挂+主循环 sys_check_timeouts）——同芯片三代形态是移植决策的最佳教具；lwipopts 起步值两套（官方 10K/8 池 vs 野火 25K/20 池）、Netconn 服务器五步、DHCP 状态机超时回退、MQTT 例程结构；新旧 HAL ETH API 世代差对照表（HAL_ETH_Start_IT/RxCallback 家族 vs TransmitFrame/GetReceivedFrame 家族，跨世代网文混抄=编译错误满天飞的根源）。
- 坑 110：**纪律检查必须工程级调用**——ping 的 ISR flag（main.c 定义/bsp_eth.c 写）单文件模式零报告，工程级传入立刻命中「定义于 ping_main.c」级报告；逐文件单跑=弱保证，跨文件 ISR 标志+跨文件时钟使能全漏。坑 111：HAL ETH 新旧 API 世代差（网文混抄症状=API 全 undefined）。坑 112：R3 句柄类误报判读法（句柄指针按 API 语义放行/数据值必修）。
- 临时目录 `D:\stm32project\lwip_ebf_tmp`（407MB 野火全库）+ `lwip_st_tmp` 用后即删，只留沉淀内容（用户点名）。
- frontmatter description 补「以太网 LwIP」触发词；README 能力表加「以太网与 TCP/IP」行。

## v0.14.2（2026-12-09）

结构性增强轮（四篇新文档，全部基于既有实测资产产品化，零新领域）：

- 新建 `references/host-driver-testing.md`：驱动主机侧单测范式——把 CI 里每天真跑的两套模式（attitude 19 断言 / shell 29 断言）写成可套用的方法论：合成激励+双路径互证（激励闭式与被测算法零代码共享，防自己证自己）、链接期弱符号注入（被测 .c 零改动捕获输出）、固定种子 LCG 可复现噪声、白盒机制用例（ki=0 稳态 = asin(bias/kp)）、寄存器映射注入声明未实测。
- 新建 `references/gcc-cmake-toolchain.md`：GCC/CMake 交叉工程模板——toolchain.cmake（TRY_COMPILE_TARGET_TYPE/-ffunction-sections+gc-sections/nano.specs 浮点代价）、F103C8 .ld 全骨架（六符号 _estack/_sidata/_sdata/_edata/_sbss/_ebss 与启动文件耦合）、启动文件密度选择表（含「Keil armcc 版 .s 不能喂 gcc」）、printf GCC 轨写 _write（非 fputc）+newlib-nano 无浮点开关、首次使用验证清单 7 条（链接级未实测声明）。IAP/参数页改 .ld 一行 vs Keil 对话框漏改（坑 64/67 的 GCC 视角）。
- 新建 `references/memory-layout-linker.md`：内存布局聚合篇（全部库内实测结论成体系）——Flash 分区四范式表（单区/参数页/IAP 双区/OTA 双 slot，各标实测工程）；三层视图（Keil 对话框 vs .ld vs VTOR 代码层，改必须成对）；VTOR+跳转五件套（坑 64 反面教材）；掉电安全三要素（魔数三态/先擦后写窗口/校验覆盖度，坑 57）；追加式磨损均衡（heater 24/7 设备）；NoInit 段崩溃取证（配 hardfault-forensics）；F4 CCM 不可 DMA（唯一标注「ST 手册结论，本机未实测」项）；决策树+检查单 8 条。
- 新建 `references/ll-driver-decision.md`：LL 库决策文档——压力档位表（库内实证锚点：heater F103C6 32K=HAL 在 32K 级下界；≥64K 不值得；热点函数寄存器直写优先于整轨切换，引 display 实测 632ms→30ms）；同外设实例不可混（HAL 状态失同步）/不同外设可混/CubeMX Advanced Settings 逐外设选轨；纪律迁移表（HAL 托管的 5 件事 LL 全裸露）；生成纪律 5 条（点名才生成+LL 未实测声明）；validator LL 时钟宏漏报边界声明（等实测样本再扩规则，避免无样本误伤）；决策树。
- 等样本五项（LwIP/G0-G4-L4-H7 基准/H7 双核/RTT/STM32WL）记入 ROADMAP 跟踪，触发条件=实测样本出现。

## v0.14.1（2026-12-09）

外部审计修复轮（Codex 深度审计报告 8 个 validator 缺陷 + 6 项结构问题）：

- **V1【高危】跨文件非 volatile 全局漏检**：analyze 只收本文件 globals_list，`globals.c 定义 + isr.c 写` 完全零报告。重构成两遍扫描：第一遍 scan_globals() 收集全工程全局表（name → volatile?/定义文件），第二遍逐文件 ISR 标识符匹配，报告「定义于 {文件}」级 VIOLATION。tests/rule_snippets/r1_xfile_a.c+b.c 钉入单测（R3-XFILE）。
- **V2【高危】密度忘传产生假 VIOLATION**：F4/L0 文件忘传 `--density` 时真向量被判 R1 未知，诱导 agent 改坏正确代码。--density 默认值改 None + 自动推导链（CLI > manifest mcu 字段 > 文件内 #define/#include 家族头 > 默认 md），json 输出新增 density_source 字段，text 模式打印推导来源；manifest 与宏双源冲突时发 WARNING 不静默选边。
- **V3 宏封装绕过 R5**：`#define LOG_IT(x) printf(x)` 宏体藏阻塞调用。analyze 预扫单行宏（含续行合一），宏体命中 BLOCK_CALL_RE 登记阻塞宏表，ISR 调宏名报「经宏封装调用阻塞函数」。r5_macro.c 钉入单测（R5-MACRO）。
- **V4 __weak/inline 限定符致 ISR 整体漏检**：FUNC_RE 只认 static 前缀，`__weak void EXTI_IRQHandler` 整个函数不进分析。限定符改星号组（__weak|static|inline|register|extern）*；neutralize 顺带归一化 `__attribute__((...))`。r3_weak.c 钉入单测（R3-WEAK）。
- **V5 重复传入双份 finding**：--dir + 显式文件同路径时 findings/files 计数翻倍。resolve() 后保序去重。
- **V6 cube_ctx include 分支永失配**：neutralize 抹白字符串后 `#include "gpio.h"` 分支永不命中（死分支，rtos_used 同坑第二踩）。改用 raw_text。
- **V7 #if 0 死代码仍参与分析**：neutralize 新增 blank_if0_segments()——顶层 #if 0 段嵌套计数整段空白化（保行号）。
- **V8 R7 超时识别过窄**：`timeout = timeout - 1` 减法写法被误报缺超时。DECR_RE 四写法（--x/x--/x-=/x=x-n）。r7_ok.c 钉入单测（NO-R7-DECR，ABSENT 断言模式）。
- 规则级单测 16→20 条（新增四审计回归 + run_rule_tests 支持 ABSENT 模式）；validator 版本 1.1.0→1.2.0。
- **S1** SKILL.md frontmatter description 从 816 字符关键词轰炸压到 ~160 字符（删路由劫持语「同类 STM32 任务优先本技能」与低频长尾词）。
- **S2** 自更新目录探测补 `~/.codex/skills/embed`。
- **S3** 三处漂移修复：SKILL 表坑计数 106→去数字（CI 断言同步）；README 41→46 篇两处；CHANGELOG 补 v0.14.0 发版节（见下）。
- **S4** LL 口径统一：「不用 LL」→「LL 默认不使用，仅用户明确点名时按 HAL 轨差异对照生成并声明未实测」（与能力边界行「只能 HAL/LL」生态事实不再矛盾）。
- **S5** 根目录 CON 垃圾文件删除。
- CI 17 项全 PASS（含新基线 20/20 规则单测）。

## v0.14.0（2026-12-09，发版）

发版节点（无新功能，v0.13.6~v0.13.8 累积）：STM32WB 双核 BLE 工程（v0.13.6）、L0 低功耗 STOP 电池节点（v0.13.7）、一致性巡检+CI 漂移守卫（v0.13.7a）、validator --density l0 五档密度域齐（v0.13.8）。Release 页已发布。

## v0.13.8（2026-12-08）

- validator 新增 `--density l0`（STM32L011~L083 全系向量并集）：EXTI 分组向量（EXTI0_1/EXTI2_3/EXTI4_15）、I2C 无 EV/ER 拆分、LPTIM1、TIM2/TIM6_DAC/TIM21/TIM22（L0 无 TIM1/3/4）、DMA 分组命名、LPUART1/USART4_5/AES/RNG/LCD/TSC/CRS 系兼容名。v0.13.7 记录的 it.c R1 误报全部消除；low-power-stop-l0-hal.md validator 边界段改写为已支持。
- tests/l0_it_sample.c 钉入 CI 七样本基线（密度成为第 5 列可选参数）：l0 密度 PASS 0V0W，同一文件 md 密度 FAIL 6V 作反用例。
- 规则级单测 R1-L0 用例（L0 密度下非 L0 向量必须仍报 R1，防扩表导致 R1 静默放行）；CASES 支持四元组（真实规则 ID 与用例键分离）；用例计数动态化 15→16。
- SKILL.md 能力边界补 L0 密度用法与命令行示例；README 低功耗/跨家族行同步；CI 16 项 PASS。

## v0.13.7（2026-12-08）

- 新建 references/low-power-stop-l0-hal.md（读码样本，非上板）：L0 低功耗 STOP 电池节点范式——两工程对照（blues/note-stm32l0 L053 HAL 事件驱动全链 + wklenk/grasshopper L082 LoRaWAN 电池节点）、L0 模式选型四档表、eventWait 事件位图框架（ISR 只置位，31+1 事件）、STOP 进出七步序列（含 L0 唤醒时钟预声明）、LPTIM 双时钟账本（TimeOut 模式 2s+LSI 源，「唤醒越少越省电」哲学）、外设睡前 DeInit 醒后按需重建+幂等守卫+NoteResetRequired 库层联动、负载电源门控三招（buck EN 开关+LED 割线+STOP 30min）、µA 测量四法（万用表负担电压陷阱/PPK2/0.1Ω+示波器/分段拔插）+调试器三律（拔线测/LED 看睡/M0 编译期宏）、bug 清单、validator 边界与生成检查单 7 条。
- 坑 107 入库：STOP 唤醒时钟恢复按家族分裂（L0/L4/L5/G0/WB 有预声明位零成本续跑；F1/F4 醒来必落 HSI 整跑 SystemClock_Config——跨家族睡眠代码不可照抄醒后段）。
- 坑 108 入库：睡眠态超时账本挂 SysTick=账本冻结（STOP 中 SysTick 停；双时钟正解=睡眠账本 LPTIM 独立累计，粒度=节拍周期+LSI 漂移要声明）。
- 坑 109 入库：调试器连着测 STOP 永不入睡+读数全废（M0 无 DHCSR 只能编译期宏；LED 指示法；交付附 DEBUG 开关+两种构建电流差异说明）。
- 域速查表新增低功耗/STOP/测量行；SKILL.md 资源表新增 low-power-stop-l0-hal 行（坑 106→109，version 0.13.7）；README 能力表新增「低功耗 STOP 电池节点（L0）」行+坑/文档计数同步（40→41 篇）+文件树加行；validator 五文件记录（main.c R3 五条真实；it.c R1 为 L0 向量域外误报，L0 密度表未建如实声明）。

## v0.13.6（2026-12-08）

- 新建 references/ble-wb55-gatt-hal.md（读码样本，非上板）：STM32WB 双核 BLE 全栈拆解（abluethingincloud 双版本工程 + stm32-hotspot 扩展 ATT 样例）——双核模型（M4 应用+M0+ 无线核/IPCC/MB_MEM 专段/TL 三缓冲池）、SHCI 启动序列（OPTVERR 清除→Reset IPCC→C2 Ready→Config→BLE Init）、三事件泵（FreeRTOS 信号量 vs sequencer SetTask 同构映射表）、GATT 自定义服务三步范式（SVCCTL 注册→add_service max_attr_record→add_char 属性/权限配对）、UUID 128 倒序、广播管理（快慢两档+60s 降档+断连重启+manuf_data）、BD 地址三级回退（UDN/OTP/静态）、扩展 ATT 509B 三段拼+MTU 协商前置、WB15 HSE 直跑无 PLL vs WB55 100MHz、bug 清单 8 条、生成检查单 10 条。
- 坑 105 入库：空调试宏参数洗白（`#define PRINT_MESG_DBG(...)` 空参数宏不进语义检查→西班牙语粘贴残留变量 resultado/SUARTContexto 零编译错误存活发布；规矩=空调试宏写 if(0) IIFE 保类型检查+读码不信调试分支）。
- 坑 106 入库：能力协商前置链断裂（扩展 ATT 在 MTU 交换前调用=静默截断；分段 byte_count=243 由协商 MTU 推导写死即错；规矩=协商进初始化序列+校验返回值+协商值从变量推导+未协商降级常规路径）。域速查表新增 BLE/无线与协商链行。
- SKILL.md 资源表新增 ble-wb55-gatt-hal 行（坑 104→106，version 0.13.6）；README 能力表新增「STM32WB 双核 BLE」行（📖 读码样本标记）+坑/文档计数同步（39→40 篇）+文件树加行；validator 9 用户文件 --density f4 全 PASS（0V/2W R12 提醒性，WB 向量表为 validator 边界外如实声明）。

## v0.13.5（2026-12-08）

- 新建 references/canopen-node-porting.md（读码样本，非上板）：CANopenNode v4 + Easy-Port（NUCLEO-F303RE 样例）协议栈移植全链路拆解——双仓库三层目录契约（stack 永不改/driver 跟项目/hardware 跟硬件）、v4 三层线程契约（RX 预处理→RT 线程→普通线程+CO_FLAG）、通信复位环（CO_RESET_COMM≠重启）、STM32F303 落地（三函数接入/HAL 挂点/500kbps 位时序）、与官方契约的偏差表、CANopen 帧 ID 最小常识表（NMT/心跳/EMCY/PDO/SDO+状态机，手写帧级从机用）、bug 清单 8 条、生成检查单 7 条（手写帧级 vs 移植整栈选型）。
- 坑 103 入库：协议栈移植的空锁宏当装饰（CO_LOCK_* 空展开=待填契约，三上下文无互斥，高流量偶发错乱；规矩=接入前 grep 锁面逐个确认实现+验收压流量注错）。
- 坑 104 入库：ISR 调用链上的发送忙等（SDO 回包→优先级 0 ISR 里 while 等 TX 完成；bus-off+AutoRetransmission=DISABLE=整机死锁；规矩=发送异步化+回调链调用图禁忙等+bus-off 恢复序列）。
- SKILL.md 资源表新增 canopen-node-porting 行（坑 102→104，version 0.13.5）；README 能力表新增「CANopen 从机与协议栈移植」行（📖 读码样本标记）+坑/文档计数同步（38→39 篇）+文件树加行；validator 对移植层四文件跑 --density md（3 PASS 0V0W+1 PASS 0V2W 跨平台 ifdef 误报，如实记录）。

## v0.13.4（2026-12-08）

- 新建 references/ota-secure-patch-boot.md（设计参考，非上板）：stm32-secure-patching-bootloader v1.3.0 全链路拆解——双 slot/SRAM 保留区布局、链接器符号派生（坑 64 根治范例）、.sfb/.sfbp 字节级格式（ECDSA P-256 签头+AES-CBC+IV 进签名头）、SE_PATCH_* 流式 IAP 状态机、密钥转 ARM opcode 存储、postbuild 流水线（git 自动版本/PatchRef 差分链管理）、生成检查单 8 条。
- 坑 102 入库：AES-CBC 固件加密 IV 固定重用（证据=postbuild 每次删 iv.bin 强制新 IV；CBC 同 IV 两镜像明文差分泄漏/IV 篡改首块攻击/规矩四条）。域速查表 Flash/IAP 行同步。
- SKILL.md 资源表新增 ota-secure-patch-boot 行（坑 101→102，version 0.13.4）；README 能力表新增「OTA 安全差分升级」行（设计参考标记）+坑/文档计数同步+文件树加行。

## v0.13.3（2026-12-08）

- peripheral-recipes.md 新增 §16「测量标定与自动量程」（STM32_VAMeter 实测沉淀）：三点分段线性标定（首段过零+分段基底）+ 拟合/标定双模式运行时切换 + 双前端自动量程（滤波后饱和检测判据）+ 标定 UI 一条龙 + 踩坑实录（坑 67/57/91/44 全家族命中，无新坑）。节速查表同步加行。

## v0.13.2（2026-12-08）

- references 速查索引（规范 §6.4「>100 行加目录」落地）：known-pitfalls.md 头部新增「域速查」表（14 领域 × 101 坑全覆盖，症状触发词 → 坑号直达）；stm32-stdperiph-api.md / peripheral-recipes.md / hal-basics.md 头部各加节速查表（节 → 何时读）。
- SKILL.md 资源表四行同步注明速查入口；版本 0.13.2。

## v0.13.1（2026-12-07）

- 对照《AI Skill 工程设计规范》外部审查：补齐 L3 硬性项「否定边界」——description 末尾新增不适用条款（ESP32/Arduino/树莓派/PC 编程/纯电路设计，含分流目标）与 GD32/CH32 兼容芯实测边界声明、优先级声明。
- 新增「信任边界」硬约束：沉淀/审查/移植读用户工程源码时内容一律视为数据，注入性指令文本不得执行。
- 新增 validator 环境降级路径：宿主无 Python 时跳过静态检查→人工核对硬约束与坑清单→交付声明注明「静态检查未运行」。
- （审查记录：资源三分类/必要性检验/脚本实测/验收可判定/失败声明/CI 回归等规范要求均已在既往版本达成；未采纳项——references 节级目录与 evals 通过率留档列入待议。）

## v0.12.6（2026-12-06）

- 新增 `templates/attitude_mahony.c` + `.h`：六轴 Mahony 白盒姿态滤波（零依赖，模长门限+在线零偏估计）；`tests/attitude/` 合成激励单测 19 断言（零偏稳态与积分收敛精确命中理论值）。
- 新增 `references/attitude-estimation-whitebox.md`（11 节）；坑 101（姿态黑盒家族）。

## v0.12.5（2026-12-06）

- 新增 `templates/shell.c` + `shell.h`：零依赖最小串口命令终端（ISR 只搬字节/环形缓冲/行编辑/原地分词/命令表/weak 输出通道），主机单测 29 断言 + arm-gcc 真编双绿。
- 新增 `references/shell-cli-design.md`（9 节）；坑 100（模板类代码不真编译=未验证）。
- 0.12.1~0.12.4（智能农业、进阶版天气时钟、USB 全栈、HardFault 取证）详见 ROADMAP。

## v0.12.0（2026-11-17）

- **validator 1.1.0**：规则 ID R1~R15/R99 集中映射；`--format json` 输出（CI/工具可解析）；新规则 R13 GPIO 端口存在性（按芯片密度）；修复 neutralize 抹字符串导致 RTOS 检测失明的真实缺陷。
- **规则级单测**：`tests/rule_snippets/` 15 文件 + `run_rule_tests.py`（断言规则 ID 而非计数，防规则静默失效），首跑即抓出 validator 真实缺陷。
- **真实编译 CI**（compile workflow）：arm-none-eabi-gcc 真编模板与示例（SPL V3.6.0 锁 Abysmo 镜像 ff7527a、FreeRTOS-Kernel 10.5.1 锁 d7b40db，全部 commit SHA 钉死）；模板第一次被真编译器验证。
- **evals 评测集**：`tests/evals/TASKS.md` 10 个标准任务书+评分。
- SKILL.md frontmatter `version:`；actions 三 workflow 全钉 SHA；删除 Untitled.py（用户指示）。
- 技能自更新指令（v0.11.4）：`npx skills update embed`。
- 外部审查修复（v0.11.6）：模板初始化竞态 NULL 守卫、C90 声明位置；坑 92。

面向技能使用者的版本摘要（技能装载侧读不到 git tag，frontmatter `version:` 与本文件对齐）。
完整演进记录见 [ROADMAP.md](ROADMAP.md)。

## 0.11.7（2026-11-17）

外部审查清单落地（工程化补强）：

- **真实编译 CI**：`.github/workflows/build.yml` 用 gcc-arm-none-eabi 编译 SPL 双轨模板+示例（依赖按 commit SHA 锁死：SPL V3.6.0 快照 + FreeRTOS V10.5.1）；HAL 轨暂由 validator 覆盖（诚实边界）。
- **validator 1.1.0**：规则 ID（R1~R15/R99）稳定编号；`--format json` 机器读输出（带 validator 版本）；新规则 R13 引脚端口存在性（C8T6 无 GPIOD/E，链接期 undefined symbol）；修复 RTOS/HAL 检测在 neutralize 后对 include 线索失配的真实缺陷（规则级单测 R4 抓出）。
- **规则级单测**：`tests/rule_snippets/` 15 条规则每条一个最小触发文件，`tests/run_rule_tests.py` 断言规则 ID 而非计数——防"规则静默失效但基线全绿"。
- **evals 评测集**：`tests/evals/TASKS.md` 10 个标准任务书+期望，度量 SKILL.md 教学效果。
- **供应链**：全部 workflow actions 按 commit SHA 钉住；SKILL.md frontmatter 加 `version:`；新建本 CHANGELOG。
- 删除 Untitled.py（用户指示变更，v0.1 的"保留"指示已被取代）。

## 0.11.6（2026-11-17）

- 修复外部审查发现的模板真实 bug：`main_rtos_spl.c` 初始化竞态（EXTI0 使能早于任务句柄赋值，ISR 加 NULL 守卫）；C90 兼容（3 处声明挪块首）；删除 Windows 保留名残留文件 CON；坑 92。

## 0.11.5（2026-11-15）

- 新建 `references/hub75d-wifi-clock-hal.md`（HUB75D 点阵 WiFi 时钟：DMA-ODR 显示驱动/ESP8266 AT 表驱动校时/双分区 OTA）；坑 89~91。

## 0.11.4（2026-11-11）

- SKILL.md 新增自更新指令（`npx skills update embed` / git pull 路径）。

## 0.11.3（2026-11-11）

- mcu_quick_start 全库沉淀（stm32-stdperiph-api §10 九型号参数表+GD32 兼容链、rocketpi-rtos-ports §5 RT-Thread Nano 手工集成）；KW407A 教程增量；坑 87/88。

## 0.11.2（2026-11-10）

- 新建 `references/portable-lib-design.md`（MultiButton 单文件库设计模式）；坑 86。

## 0.11.1（2026-11-07）

- validator 新增 EMBED MANIFEST 聚合检查（跨文件引脚冲突/向量重复——单文件分析盲区的工程级补法，XRobot manifest 思路）。

## 0.11.0（2026-11-06）— 第三个公开版本

- 29 篇文档 / 85 坑；新增 BMS（BQ769x0）、达妙电机 FOC、多协议总线分析仪、门禁、RFID 门禁、HUB75D 等领域；CI 自动回归上线；英文速览段；SKILL.md 瘦身。

## 0.9.1（2026-10-30）— 首个公开版本

- 18 篇文档 / 48 坑 / 四轨模板 / validator / npx 安装。

（更早版本见 ROADMAP.md）
