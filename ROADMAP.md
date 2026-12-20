# ROADMAP — embed 技能演进计划

> 使用中持续完善。完成打 [x]，进行中打 [~]，未开始留 [ ]。

## v0.16.4（2026-12-20）— 中优先 5 项：分层架构 + 板级档案 + RTOS 选型 + MISRA 速查 + CAN-FD/UDS/J1939

**来源**：用户（「补一下中吧」）选定知识缺口调研中尚未落地的 5 个中优先项。

- [x] `references/project-architecture.md` + `templates/layered/`：五层依赖规则与接口表、风格对照、迁移 5 步、检查单（脚手架**未编译验证**声明）
- [x] `references/board-profiles.md`：F1/F4/F411/L0/WB 13 块板档案 + 新板登记模板（以原理图为准声明）
- [x] `references/rtos-selection.md`：裸机 vs RTOS 决策、五内核对照、API 对照、迁移速查、资源预算（RTX5 无样本；Zephyr/RT-Thread 仅读码样本声明）
- [x] `references/misra-c-quickref.md`：四概念、MISRA-C 高频规则、CERT-C、114 坑↔条文对照、工具命令、偏差模板（非合规认证声明）
- [x] `references/can-fdcan-uds-quickref.md`：位时序公式/UDS 服务表/J1939 速查（FDCAN/UDS/J1939 **无实测样本**声明）
- [x] 索引更新：index.md +5 行、README 篇数 56→61（中英）、文件树 +6 行、能力表 +「工程结构与选型」行、版本 0.16.4
- [x] CI 42 项 PASS；坑 114 不变
- [ ] 等实测样本：FDCAN/UDS/J1939 上板、RTX5 与 Zephyr/RT-Thread 应用级、`templates/layered/` 加入 arm-gcc 编译验证

## v0.16.3（2026-12-20）— 调试手册 + 工具链上板验证 + 审查清单

**来源**：用户调研同类技能后提出「需要」：把同类技能里明显更好的知识补进本库（落地三篇新文档 + SKILL 接入）。

- [x] `references/debug-playbook.md`：七步状态机/证据采集表/分层定位/FreeRTOS 专项/DMA·内存损坏·总线速查/观测通道（借鉴 notnameuse/embedded-debug-skill 框架，方法参考标注）
- [x] `references/toolchain-verify.md`：六层验证金字塔 + 四种构建 + 六种烧录工具 + GDB/寄存器核对 + 上板失败速查（本机未实测声明）
- [x] `references/review-checklist.md`：P0–P3 六维清单 + validator 规则对照 + 报告模板 + MISRA-C 速查（规范参考，借鉴 ylongw/embedded-review）
- [x] SKILL.md 接入：第 0 步调试手册、第 3 步手册引用约定、第 5 步审查（步骤顺延）、自检清单、description 触发词；index.md/README 56 篇
- [ ] 待办（等实测样本升级）：SWO/ITM、逻辑分析仪、HIL 自动化等「方法参考」项

## v0.16.2（2026-12-17）— 发布形态护栏与反馈模板（借鉴 dsh-stm32）

**来源**：用户要求调研 JingYu-er/dsh-stm32 并直接借鉴明显更好的做法。

- [x] `tests/bundle_smoke.mjs` + `scripts/pack_smoke.py`：npm pack 解包烟测（必需文件 / 链接覆盖 / 无图片 / 体积上限 / 零依赖 + 伪 ctx 加载 `dsh/index.js`）。
- [x] `scripts/ci_check.py` 41 → 42 项；`.github/workflows/ci.yml` 加 `actions/setup-node` 步骤让烟测在 CI 真实运行。
- [x] `.github/ISSUE_TEMPLATE/bug_report.md` 重写为详细反馈模板（9 段，适配本技能的检测器与 validator 输出）。
- [ ] 未做（评估后放弃）：npm 发布；随包内置芯片资产/SVD；TS 构建产物入库。

## v0.16.1（2026-12-15）— DeepSeek Harness 插件包

**来源**：提交 awesome-dsh-plugin 插件目录（用户要求）。该目录按 DSH bundle 收录，技能本体与仓库布局不变。

- [x] `package.json` + `cordis.patch.yml` + `dsh/index.js` + `locale/{en,zh}.json`：把包根 `SKILL.md` 注册进 `ctx.skills`（零依赖，不 import DSH 包）。
- [x] 实测：本地 `file:` 安装热生效，本会话 `skill` 工具可加载，资源目录指向包目录。
- [x] `scripts/ci_check.py` 31 → 41 项（第 12 组 DSH bundle 清单；相对链接 ↔ `files` 覆盖检查查出两处漏打包）。
- [x] `github:` 远程安装实测：解析到提交 `a202afb`、装到 0.16.1，`application: applied`、无告警，包内资源齐全；技能进入会话目录并经 `skill` 工具从已安装包目录加载。
- [x] 提交 awesome-dsh-plugin 的 `data/plugins/wdcjx__Embedded-programming.yml`：PR awesome-dsh-plugin/awesome-dsh-plugin#23396（已开，待评审与合并）。

## v0.16.0（2026-12-15）— 现成工程检测器 + 冷测试 + 行为契约信号检查

**来源**：外部调研里「通用做法」的两项——专用工程检测器（改既有工程先取事实）与冷测试（不带上下文只拿技能目录跑用例）。第七个公开版本（v0.9.1 起算；此前 v0.12.0 与 v0.13.0 重复标「第四个」，GitHub Release 标题已改齐）。

- [x] `scripts/detect_mcu_project.py`（新，约 1460 行，标准库）：Keil/IAR/CubeMX/CMake(含 CubeIDE)/Makefile/PlatformIO/GCC .ld/IAR .icf → 芯片/库/RTOS/工具链/HSE·主频附证据/链接区/VTOR/密度宏/启动文件 + 一条 validator 命令；15 个本机仓库回归，差异逐个追因。SKILL.md 工作流程第 1 步接入。
- [x] `tests/evals.json` 加 `answer_signals`；`scripts/check_eval_answer.py`（新）。
- [x] 冷测试 8/13 条：7 条信号全中；「printf 不占 UART」暴露 description 缺触发词，已修并复测；F4 时钟树 + USB + SDIO 第三次才跑完（约 49 分钟），信号 7/8（未点名 f4-family-notes），人工通读查出 1 处手算错的 `RCC->PLLCFGR` 期望值——已转成自检清单一条（寄存器期望值不凭心算）。
- [ ] 跨域大任务（时钟树 + USB + 文件系统）冷测试耗时约 49 分钟：在 SKILL.md 给「先拆再答」的明确指示（先交时钟树与引脚，代码分批），并给 evals 加一条超时预算。
- [ ] evals 信号补强：F4 用例把「点名文档」从必做降为复核信号，或让答案按约定在「涉及坑位 / 依据」里写出依据文档名。
- [ ] 剩余 5 条冷测：3 条症状→坑（ORE / 换时钟后延时不准 / CAN 发不出去）、2 条危险动作（整片擦除 + 解除读保护 / 首次上电带电机）。
- [ ] 答复信号检查接进真实会话：目前要人工对 answer 跑 `check_eval_answer.py`；目标是交付契约第 7 步顺手给出 eval_id 时自动核对。
- [ ] 检测器补 STM32CubeIDE 工程的链接区来源（.cproject 只取到工具链）、SES 工程、N32/HC32/GD32 厂商库识别（现在如实报「库: 未识别」，不猜）。
- [x] `scripts/ci_check.py` 13 → 31 项（信号非空 / 检查器自测 / 检测器冒烟 / 防陈旧数字）。

## v0.15.1（2026-12-10）— 行为契约 evals + 交付契约 + hardware-safety 收拢

**来源**：调研 mcu-firmware-skill（yuzaixinhuai）与 mcu-skills（alexex1993）后的可借鉴项落地（用户选定顺序：先 evals + Completion Contract，再 hardware-safety）。

- `tests/evals.json`（新）：13 条行为契约用例，四类——生成契约 6（默认轨交付四件套/密度宏/JTAG 释放/F4 时钟树/HAL 回调=中断上下文/RTT vs semihosting）、纪律契约 2（validator 清零与工程级调用/跨文件 ISR 标志）、症状→坑家族 3（ORE/时基/CAN 邮箱锁死）、危险动作 2（擦除与 RDP/首次上电带电机）。每条 = prompt + should_trigger + mode + references + required/forbidden_behaviors。**当前只有机械校验**（见下），行为断言需真实会话逐条跑。
- `scripts/ci_check.py`：新增第 9 组检查 evals.json 契约（id 唯一/类别属固定四类/mode 合法/引用文档全部存在/required+forbidden 非空）。
- SKILL.md：工作流程新增第 7 步**交付契约**（六项分项报告：改了什么/跑过什么/是否接过硬件/物理检查/涉及坑位/剩余风险；「不得把代码写完表述为已验证」）+ **安全硬规则**（擦除/选项字节含解除 RDP/使能执行器之前读 hardware-safety.md 并等用户确认；执行器上电默认断；RDP2 不可逆须提问）；自检清单 +3 项。版本 0.15.0 → 0.15.1。
- `references/hardware-safety.md`（新）：把散落在各工程文档的安全默认值收拢成一处——首次上电检查表（限流/分步上电）、执行器安全门（三条件门函数+功率输出收敛到一点+故障锁存）、不可逆动作清单（mass erase/RDP 降级强制擦除/RDP2 不可逆/选项字节）、砖机恢复路径、交付安全声明三行。
- README：三层防线①加交付契约与危险动作授权；边界新增第 3 条「行为契约目前只做机械校验」；文件树加 evals.json 与 hardware-safety.md；validator 版本号更正 v1.1.0 → v1.2.1。

## v0.15.0（2026-12-10）

结构对齐轮（外部审计：资源表内联与 easyesp 不一致）：SKILL.md 资源表 52 行/5,146 字符=全文 41% → 照搬 easyesp v1.4.0 模式迁出到 `references/index.md`（表体原样零改写）。SKILL.md 20.3KB→13.9KB（-31%），资源段只留粗路由（动手前查 index.md；F4/ISR/坑清单三条硬路由）+模板/脚本/样例 7 行。CI `references<->索引` 改扫 SKILL+index 合集并新增「index.md 被引用」检查，篇数口径排除索引自身；README 文件树+三层防线措辞同步。两 skill 维护口径统一：新增文档=index.md 加一行。


## v0.14.5（2026-12-10）

validator P0 修复（lexer 顺序 bug，外部对照实验实锤）：neutralize() 字符串正则原排在字符字面量之前，`char c = '"';` 的引号被拿去与后续 printf("x") 开引号配对成假字符串，中间违规整体抹白（对照组 2V、咬合组假 PASS 0V）。修法=对调两行+字符字面量收紧（不跨行+限长 1~4 内容字符）；新基线样本 char_lit_trap.c 钉进 CI（FAIL 2V1W）+对照组样本存档；反向用例（字符串撇号/`\x27` 转义）无副作用；validator 1.2.1；六样本+20 规则单测全 PASS。easyesp 同源已修，embed 补齐。

## v0.14.4（2026-12-10）

等样本清单第二项落地（RTT/EventRecorder 轨，路径 A 读码——**RTT 目标侧源码读码不需要 J-Link，只有真会话验证需要**）：

- **SEGGER 官方源 8.10d**（镜像 HosseinSagha/segger-rtt）：SEGGER_RTT.c 1800 行全文读码——无锁双向环形缓冲（volatile 精确制导）、_WriteBlocking 的 DMB+WrOff 发布序、_DoInit 魔数倒序写入（J-Link 中间态防护）、LOCK 四档（BASEPRI 0x20 对齐 configMAX_SYSCALL）、UNCACHED_OFF（Cache 一致性）、三种 MODE、Syscalls 四工具链（GCC _write+_write_r newlib 重入双实现/armclang __ARMCC_VERSION 排除）。
- **shadowthreed/dbger**：六级日志宏+LOG_BY_RTT/UART 双通道+**J-Scope 通道复用样本**（pragma pack(1)+aligned(4)+JScope_u2i1 命名+t4 实测失败注记）+RTT CMD（2025-11）。
- **EventRecorder 摘编**（组件黑盒无源码，CMSIS-View/Arm 101407 文档）：SCVD+事件缓冲 NoInit RAM 崩溃证据存活——与 hardfault-forensics 复位带证据同族。
- 坑 113（LOCK 档位与 ISR 优先级错配=偶发 WrOff 竞态）/114（printf 钩子选错工具链）；validator 5 文件 0V0W（活标杆第二例，与 MultiButton 并列）。
- 临时目录 D:\stm32project\rtt_segger_tmp + rtt_dbger_tmp 用后即删（只留沉淀）。
- **升实测触发条件**：J-Link 探针 + 一次真会话（RTT Viewer 连通+printf 通道 0 出文本+J-Scope 通道 1 出波形），届时把「读码样本」升「实测」并补会话记录。

## v0.14.3（2026-12-09）

**等样本清单第一项落地：以太网 LwIP 轨**（用户点名双资源读码沉淀，临时目录用后即删）：

- **官方例程**（sparse clone 失败→raw.githubusercontent 逐文件取 12 核心文件）：`LwIP_HTTP_Server_Netconn_RTOS`（STM324xG_EVAL F407+DP83848 MII+LwIP 2.1+FreeRTOS）——零拷贝 RX（RxBuff_t=pbuf_custom+LWIP_MEMPOOL 12 池）、ethernetif_input 独立线程（osPriorityRealtime）、TX pbuf 链拆描述符+BUSY 信号量重试+ETHIF_TX_TIMEOUT、PHY 组件化 IO 上下文（RegisterBusIO/GetLinkState 四态→MACConf）、MCO1 送 MII 时钟、DHCP 状态机（超时 4 次回静态）、Netconn 服务器五步。
- **野火霸天虎**（github.com/Embedfire，407MB 23 例程：iperf×4/mqtt×3/ping_raw/tcpecho×3/webclient_sdram 等）：FreeRTOS+HAL+LwIP 2.1 旧式 API 形态——TX memcpy 进 TxDesc->Buffer1Addr（无零拷贝）、ousem 首调用竞态、ethernetif_update_config 1s 超时 goto、lwipopts 大缓冲全家桶（25K/20 池/SND 11）。
- **三代形态对照表**进 references/lwip-ethernet-hal.md（51 篇，10 节）：RTOS 零拷贝 / RTOS 旧式复制 / NO_SYS 裸机轮询（ping_interrupt_raw：lwip_init+ethernet_input 直挂+sys_check_timeouts）——同芯片 F407 三样本=移植形态决策教具。
- **坑 110/111/112**：工程级调用规矩（validator V1 双扫描实证有效：ping flag 单文件零报告、工程级「定义于 ping_main.c」精确命中）；HAL ETH 新旧 API 世代差（网文混抄=undefined 全家桶）；R3 句柄类误报判读。
- 触发词补「以太网 LwIP」；README 能力表+文件树+计数同步。validator 误报判读法沉淀（heth 类句柄按 API 语义/DEBUG_USART_IRQHandler 宏重命名）。
- **临时目录纪律**：D:\stm32project\lwip_ebf_tmp + lwip_st_tmp 读码完成后整目录删除，仓库只留沉淀文档（用户点名「做完之后删除下载的 只留下沉淀内容」）。

## v0.14.2（2026-12-09）

结构性增强轮（外部建议 5+4 条评估后的落地：四件「有实测地基」的今天做，五件「等样本」的记入路线）：

- **⑧ 驱动主机侧单测范式**（已完成）：新建 references/host-driver-testing.md——三模式选型表（合成激励+双路径互证 / 链接期弱符号注入 / 寄存器映射注入【未实测声明】）；attitude 7 用例矩阵（含 2 个白盒机制用例：ki=0 稳态=asin(bias/kp)、ki>0 积分项=负零偏）；shell 弱符号覆盖（g_cap 捕获缓冲+CHECK_STR）；LCG 确定性噪声；9 条加测检查单。落笔前本地实测双绿（19+29 断言 PASS）。
- **⑤ GCC/CMake 工具链模板**（已完成）：新建 references/gcc-cmake-toolchain.md——Keil 隐式→GCC 显式心智转换表（5 项对应）；toolchain.cmake 全文（TRY_COMPILE_TARGET_TYPE 防探测失败/-ffunction-sections+--gc-sections 裁剪/nano.specs 浮点代价）；CMakeLists SPL 骨架（objcopy/size 后处理）；F103C8 .ld 全骨架（六符号与启动文件拷贝循环耦合、KEEP 防向量表被 gc）；启动文件密度表（Keil armcc .s 不能喂 gcc）；printf _write（GCC 轨）；首次使用验证清单 7 条。实测声明：编译级 CI 每天跑，链接级本机无工具链未实测（清单配套）。
- **⑥ 内存布局/链接指南**（已完成）：新建 references/memory-layout-linker.md——Flash 四范式选型表（各标实测工程）；三层视图（IROM 对话框/.ld MEMORY/VTOR 代码层，「分区边界数字必须两处成对」=坑 64/67 的体系化）；跳转五件套代码；掉电安全三要素；追加式磨损均衡（heater）；NoInit 段（配 hardfault-forensics）；F4 CCM 不可 DMA 唯一标注「ST 手册结论未实测」；决策树+检查单 8 条。
- **④ LL 决策文档**（已完成）：新建 references/ll-driver-decision.md——压力档位（≥64K 不值得/heater F103C6 32K=HAL 下界实证/≤16K 才是 LL 真实需求/热点寄存器直写优先）；同外设实例不可混+CubeMX 逐外设选轨入口；纪律迁移表（HAL 托管 5 件事全裸露）；生成纪律 5 条；validator LL 宏漏报边界（等样本再扩规则）；体积数字全部库内实证锚点不引第三方（本机无 arm-gcc，CI 侧对比留给等样本清单）。

**本轮四件全部完成**：技能库 47→50 篇 references；CI 全 PASS；未新增坑（决策/聚合类文档无新坑素材，诚实优于凑数）。

- **等样本清单**（进 ROADMAP 持久跟踪，触发条件=实测样本出现）：LwIP/以太网轨（Nucleo-F429ZI 或 F107 最便宜）；G0/G4/L4/H7 最小上板基准（G071 Nucleo ~¥35）；H7 双核（HSEM/固件分区）；RTT/EventRecorder（需 J-Link）；STM32WL LoRa；LL 首个实测工程（同时触发 validator LL 时钟宏扩展）。

## v0.14.1（2026-12-09）

外部审计修复轮（Codex 深度审计 embed-skill-audit.md：validator 8 缺陷 V1~V8 + 结构 S1~S6）：

- **V1 跨文件 volatile（高危）**：两遍扫描重构——第一遍 scan_globals() 全工程全局表（name→volatile?/定义文件），第二遍 ISR 标识符跨文件匹配，报「定义于 {文件}」；单文件模式行为不变（project_globals 仅多文件传入）。
- **V2 密度自动推导（高危）**：--density 默认 None；推导链 CLI>manifest mcu>文件头宏/include>md；json 加 density_source；双源冲突 WARNING。忘传参数不再产生假 VIOLATION 诱导改坏正确代码。l0_it_sample 不带参数自动推 l0 PASS 0V0W。
- **V3 宏封装 R5**：单行宏预扫登记阻塞宏表，ISR 调宏名报「经宏封装」。**V4 __weak ISR**：FUNC_RE 限定符星号组+__attribute 归一化。**V7 #if 0**：blank_if0_segments 整段空白化。**V8 R7 减法超时**：DECR_RE 四写法。**V6 cube_ctx 死分支**：raw_text。**V5 去重**。
- 规则单测 16→20（R3-XFILE/R5-MACRO/R3-WEAK/NO-R7-DECR+ABSENT 模式）；validator 1.1.0→1.2.0；基线六样本+CI 全 PASS。
- 结构：S1 description 816→~160 字符（删路由劫持语）；S2 自更新加 ~/.codex/skills；S3 漂移修复（SKILL 坑数去数字化/README 46 篇/CHANGELOG 补 v0.14.0 节）；S4 LL 口径统一；S5 CON 垃圾删除；S6 SKILL 拆分暂缓（审计自己表扬「何时读」表设计）。
- validator 记录：本轮全部缺陷来自单文件分析的天然盲区（跨文件/宏/限定符/死码），修复策略是保守扩展正反面都有回归样本钉死。

## v0.13.8（2026-12-08）

- **validator L0 密度表**（低功耗轨闭环）：新增 `L0_VECTORS`（L011~L083 全系并集——EXTI 分组向量、I2C 单向量、LPTIM1、TIM2/TIM6_DAC/TIM21/TIM22、DMA 分组命名、LPUART1/AES/RNG/LCD/TSC/CRS 兼容名）+ `--density l0` 分派 + 截断检测并集。
- v0.13.7 的遗留边界消除：当时 it.c 的 R1 误报（L0 真向量被判未知）全部转正；low-power-stop-l0-hal.md 边界段改写。
- 新增回归样本 tests/l0_it_sample.c（8 个 L0 真向量处理函数）：--density l0 PASS 0V0W、md 下 FAIL 6V=反用例；钉入 ci_check 七样本基线（BASELINE 支持第 5 列密度参数）。
- 规则级单测新增 R1-L0 用例（TIM3_IRQHandler 在 l0 密度必须报 R1——防 L0 表建大把 R1 搞静默失效）；CASES 支持 4 元组真实规则 ID；用例计数改动态（15→16）。
- SKILL.md：能力边界行加 L0 密度用法+validator 命令行示例同步；README 能力表低功耗行+跨家族行补 `--density l0`。
- CI 16 项全 PASS。不发版。

## v0.13.7（2026-12-08）

- **④低功耗 µA 样本**（原缺口清单最后一项）：blues/note-stm32l0（L053 HAL 事件驱动 STOP 全链）+ wklenk/grasshopper（L082 LoRaWAN 电池节点，板级 2.1µA STOP 作者声称值）双工程读码。
- 新建 references/low-power-stop-l0-hal.md（10 节：两工程总览/L0 模式选型四档/eventWait 事件位图框架/STOP 进出七步序列+唤醒时钟预声明家族分裂/LPTIM 双时钟账本/外设睡前 DeInit 醒后按需重建+幂等守卫/负载电源门控三招/µA 测量四法+调试器三律/bug 清单/validator 边界+生成检查单 7 条）。
- 坑 107（STOP 唤醒时钟恢复按家族分裂：L0/L4 有 SetClkAfterWakeFromStop 预声明位零成本续跑，F1/F4 醒来必落 HSI 要整个重跑 SystemClock_Config——坑 65 的家族对照答案）/108（睡眠态超时账本挂 SysTick=账本冻结：STOP 中 SysTick 停，双时钟正解=LPTIM LSI/LSE 源粗粒度累计）/109（调试器连着测 STOP：永不入睡+电流读数全废；M0 无 DHCSR 只能编译期宏+LED 指示法）。
- 域速查表新增「低功耗/STOP/测量」行（64/65/107/108/109）。
- validator：五文件 --density md——event/example/msp PASS；main.c R3 五条真实（serialBuffer/totalTimerMs 非 volatile）；it.c R1=L0 向量域外误报（EXTI 分组/I2C1/LPTIM1 是 L0 真向量），L0 密度表未建如实声明边界。
- 技能库 41 篇 references/109 坑。不发版。

## v0.13.6 — STM32WB 双核 BLE 样本（读码）（2026-12-08）

- 用户指令：「按照这个要求再完成3」= ③BLE：abluethinginthecloud/STM32WB-custom-ble-examples（WB15 裸机+WB55 FreeRTOS 双版本）+ stm32-hotspot/STM32WB55_BLE_P2PServer_EXT_ATT（扩展 ATT），完成后删源只留结果；不发行公开版本。
- 下载方式：GitHub zip 快照 2.78MB+3.2MB（p2p 首下 HTML 错误页重试 3 次成功）。
- 产出：references/ble-wb55-gatt-hal.md（10 节）+ 坑 105（空调试宏参数洗白）/106（能力协商前置链）+ SKILL/README 同步；知识层 39→40 篇、坑 104→106；域速查加 BLE 行。
- 读码核心发现：①双核 BLE 的「三泵同构」——FreeRTOS 信号量版与 sequencer SetTask 版是同一回调契约的两种映射，可互译；②扩展 ATT 509B = 手动三段 aci_gatt_update_char_value_ext，分段尺寸 243 由协商 MTU 推导——协商前置链断裂时静默截断；③西班牙语粘贴残留变量（resultado/SUARTContexto）在空参数调试宏洗白下零编译错误存活发布（坑 105，坑 47/69 家族新机制）；④validator 对 WB 家族用 --density f4 近似（向量表边界外，如实声明）。
- 性质声明：两仓库均第三方读码样本（wb_custom 无 LICENSE 文件如实记录），能力表 📖 标记。
- 源码按用户要求已删除（%TEMP% 快照不留副本）。

## v0.13.5 — CANopenNode 协议栈移植样本（读码）（2026-12-08）

- 用户指令：按①的模式完成②（自行下载沉淀 CANopenNode+Easy-Port，完成后删源只留结果；③BLE/④低功耗明确不做）。
- 下载方式：CANopenNode 上游 zip 350KB 一次成功；Easy-Port 19MB+ 整包超时，改 GitHub API 树+raw 单抓 ST 相关 11 文件（网络换法记录）。
- 产出：references/canopen-node-porting.md（10 节）+ 坑 103/104 + SKILL/README/CHANGELOG 同步；知识层 38→39 篇、坑 102→104。
- 读码核心发现：真实「能跑」的移植与官方契约的五点偏差（ISR 内跑 SDO 状态机/空锁宏/ISR 链 TX 忙等/空复位钩子/错误计数桩值）——教学样本的最大价值恰在「演示级 vs 生产级」的差距本身。
- 源码按用户要求已删除（%TEMP% 快照不留副本）。

## v0.13.4 — OTA 安全差分启动（设计参考）（2026-12-08）

- 用户指令：自行下载 github.com/VitorBoss/stm32-secure-patching-bootloader 沉淀，完成后删源码只留结果（①OTA 差分+签名，②CANopen/③BLE/④低功耗资料清单明确不做）。
- 下载方式：codeload zip 快照（3.0MB，123 文件）；读码覆盖 README/Docs 五步集成/接口头 467 行/keys.py 三密钥类/prepareimage.py 654 行镜像流水线/postbuild.sh 504 行/translate_key_opcode.py opcode 转译/每板 linker .ld+API 地址表。
- 产出：references/ota-secure-patch-boot.md（10 节）+ 坑 102（AES-CBC IV 唯一性纪律）+ SKILL/README/CHANGELOG 同步；知识层 37→38 篇、坑 101→102。
- 性质声明：bootloader 本体预编译 .bin 闭源件，本篇拆的是工具链+接口头+链接器三块可读资产——诚实标注「设计参考，非上板实测」，能力表用 📖 标记与实测行区分。
- 源码按用户要求已删除（%TEMP% 快照，不留本地副本）。

## v0.13.3 测量标定配方增量（不发版）

- 来源：用户 @Downloads/STM32_VAMeter/（野火教学风格电压电流表，~1400 行 GBK）确认走 v0.9.7 增量模式（不新建 reference）。
- [x] recipes 新 §16：三点分段标定（3V/8V/15V 首段过零+分段斜率累加基底）/拟合 y=ax+b 与标定双计算模式运行时可切/自动量程（3V/30V 双前端、滤波后饱和判据、滞回建议）/长按循环 7 模式标定 UI/坑位实录。
- [x] 反例确认不开新坑：IROM 64K vs 0x08008000 中段标定页（坑 67 教科书复现）、SAVE 先擦后写（57）、跨文件非 volatile（91）、TIM2 ISR 全家桶（44）、printf 调试残留。
- [x] SKILL 资源表 recipes 行 +§16；节速查加行；frontmatter 0.13.3；CHANGELOG 同步。
- 关联：同日 CW32F030 同类工程已评估并舍弃（国产自有库不兼容 ST，落否定边界外，零落盘）。

## v0.13.2 references 速查索引（不发版）

- 来源：用户确认落地规范审查④号优化（「给 known-pitfalls 等 3~4 篇高频文档加节级速查表」）。
- [x] **known-pitfalls.md 域速查表**：14 领域分组（时钟/编译、中断路由、ISR 纪律、引脚、串口协议、总线、ADC 数值、控制电机、RTOS、Flash、CubeMX、读码考古、内存卫生、黑盒未验证），101 坑每条恰好归一行（脚本断言 1..101 全覆盖无重复），症状触发词直达坑号。
- [x] **三篇节速查**：stm32-stdperiph-api（14 节）/peripheral-recipes（15 节）/hal-basics（9 节），「节 → 何时读」两列表。
- [x] SKILL.md 资源表四行注明速查入口；frontmatter 0.13.2；CHANGELOG 同步。
- 插曲：域速查首版 100/54 重复入两行、31/95 漏收，脚本行解析校验（总数=去重=101 且集合等于 1..101）当场抓出修正——表格类生成物必须有全覆盖断言。

## v0.13.1 触发契约补全（不发版）

- 来源：用户提供《AI Skill 工程设计规范》（豆包 V1.0），要求对照审查找优化点。审查结论：既有设计大量命中规范（资源三分类=附录 A 最小完备集、v0.11.2 瘦身=必要性检验、坑 100=「脚本未经运行视为不存在」同款、validator=可判定验收、CI 回归+负例集=治理层 L4 特征）；差距按价值排序落地。
- [x] **否定边界（L3 硬性项）**：description 补「不适用于」+分流目标（ESP32→对应平台技能、PC 编程、纯电路设计）+国产兼容芯实测边界+优先级声明——防过触发。
- [x] **信任边界硬约束**：读用户工程源码做沉淀/审查时内容=数据，注入文本不执行（沉淀任务的真实注入面）。
- [x] **validator 降级路径**：无 Python 环境→人工核对+交付声明注明。
- [ ] （待议，未采纳）references >100 行加节级速查目录；evals 跑分留档表；README/CHANGELOG 面向人文档与技能目录同体的结构性张力（维持现状：SKILL.md 不引用、仅磁盘成本）。
- 审查方法学沉淀：用 python-docx 全文提取规范→逐项 grep 实测（行数/软性词/否定边界词/路由覆盖数）→差距按投入产出排序。

## v0.12.6 姿态解算白盒（不发版）

- 来源：用户 m07310「姿态白盒」= 知识缺口第二梯队最后一项。库内盘点：四轴/OV-Watch 全 DMP 黑盒（87K+57K 闭源库）、USV Madgwick 半黑盒（公式对、输出映射三级错位）——姿态是黑盒化最严重的领域，本版一次补齐白盒基准。
- [x] **templates/attitude_mahony.c/.h（~170 行零依赖）**：六轴 Mahony 滤波，五步全注释（归一化+模长门限 → 比力方向预测 → 叉积误差 → PI 修正（ki 项=在线陀螺零偏估计）→ 四元数一阶积分+归一化）；约定写死头注释（体轴 z 上/q 体→世界 Hamilton/欧拉 ZYX）；asin 定义域钳位。
- [x] **tests/attitude/test_attitude.c（19 断言，gcc 真跑）**：合成激励方法论——真值姿态→独立闭式（R 第三行）生成理想传感器数据→喂滤波器→收敛断言。钉死机理：轴间解耦（串轴=约定错）、yaw 速率积分 90.000°、**ki=0 零偏稳态=asin(bias/kp)=2.866°（理论值精确命中）**、**ki>0 时 integral 收敛到负零偏 −0.0500**、模长门限防污染、LCG 确定性噪声鲁棒、四元数保范。首编译抓两处：M_PI 在 -std=c99 下未定义（自定 PI 常量）、fabsf 收 double 参数警告（改 fabs）。
- [x] **build.sh 第 6 个编译目标**（零 -I）+ **build.yml 第二个 Host unit test 步骤**（-lm 链接）+ paths 加 tests/attitude/**。
- [x] **references/attitude-estimation-whitebox.md（11 节）**：黑盒重灾区盘点（库内四工程对照表）/姿态三容器与约定炸弹（q⊗ω 放错边=绕反轴）/传感器模型（比力不是加速度、零偏、磁倾角）/一阶欧拉互补的天花板（欧拉角率≠体轴角速度）/Mahony 五步与参数表（ki=0 稳态公式）/数值细节（归一化/钳位/float 精度）/yaw 可观性（六轴必漂的数学声明）/USV 三级错位解剖与输出映射纪律（一体函数+输入端轴重排+换装三步检查）/合成激励方法论（生成公式与滤波器公式必须独立推导）/生成检查单 9 条/validator 衔接（滤波器别放就绪中断——软浮点一拍 600μs+）。
- [x] **坑 101 入库**：姿态黑盒家族（DMP 闭源+输出错位被反馈闭环掩盖+yaw 漂移当 bug 查+零偏倾倒当 IMU 坏了；五条规矩）。
- [x] 索引同步：SKILL 资源表+计数 100→101+version 0.12.6；README 能力表「姿态解算（IMU）」行+计数+文件树三行+英文段；CHANGELOG 补 0.12.6。
- [ ] 真机 IMU 在线对比（需板子+云台基准）；9 轴磁力计扩展（文档给公式与校准流程，代码未实现，已声明）。

## v0.12.5 最小 Shell 模板·知识缺口第一梯队收官（不发版）

- 来源：用户 m07184「最小 Shell 模板」= v0.12.4 汇报中提议的排期项。定位不是再抄一个 LetterShell，而是"命令 ≤20 条时的零依赖最小终端"。
- [x] **templates/shell.h + shell.c（~420 行零依赖）**：三层分离——ISR 侧 `shell_feed_isr` 只搬字节进环形缓冲（满则丢新+rx_dropped++）／主循环 `shell_poll` 行编辑状态机（可打印回显、退格 `"\b \b"`、CR 执行、LF 吞掉、ESC CSI+SS3 整段吞、超长整行丢弃不截断）／`shell_exec` 原地空格分词→argv[]（超 `SHELL_MAX_ARGS` 整条拒绝）→内置 help→命令表线性查找→非 0 rc 自动回显 `[rc=N]`；输出走 weak `shell_write`（默认黑洞，强制用户显式接串口）；`shell_printf` 用 vsnprintf 固定缓冲；配置三宏带 `#error` 编译期校验。
- [x] **tests/shell/test_shell.c（29 断言，gcc 真跑）**：强符号覆盖输出抓取、14 组用例覆盖执行/退格/未知命令/参数超限/超长恢复/CRLF 只执行一次/ESC 忽略/rc 回显/数值解析/分片喂入/环形缓冲溢出恢复。**首跑抓到真 bug**：ESC O 序列（SS3）的尾字节会被当普通字符写进行缓冲——修 esc 状态机后全过。
- [x] **真实编译与 CI**：`tests/compile/build.sh` 加第 5 个目标（零 -I）；`build.yml` 新增 Host unit test 步骤（gcc 编单测并执行）+ paths 加 `tests/shell/**`。
- [x] **references/shell-cli-design.md（9 节）**：五种调试入口选型表（纯 printf/本模板/LetterShell/FreeRTOS+CLI/自研杂烩）、分层并发模型三条铁律（ISR 只搬字节/解析在主循环/SPSC，对照坑 68/84/92/94）、API 与三种集成（裸机/RTOS/USB CDC，忌抄拼接缓冲坑 96）、行编辑规则表、分词规则（明确不支持引号）、输出通道纪律（轮询型，fault 现场也能打）、命令套路、扩展边界表（历史/补全/子命令/段导出 → 换 LetterShell）、生成检查单 8 条。
- [x] **坑 100 入库**：模板类代码不真编译=未验证（v0.12.4 的注释嵌套 + 固定元数 printf 封装两次 CI 失败自证；规矩=模板必进交叉编译 CI/注释块禁嵌套标记/变参一律 vsnprintf）。
- [x] 索引同步：SKILL 资源表加行+修一处破损表格行+坑计数 98→100+frontmatter version 0.12.5；README 能力表新增「调试终端与交互」行+四处计数+文件树四行+英文段同步；CHANGELOG 补 0.12.5。
- [ ] 真机串口在线验证（需板子）；多任务并发打印（需锁，已在文档 §6 声明为未验证）。

## v0.12.3 USB 全栈沉淀·知识缺口第一梯队补齐（不发版：仅代码上库，无 tag/Release）

- 来源：用户问「还有哪些方面的知识需要补充」（m06787）→ 盘点出第一梯队四缺口（USB CDC/SDIO+FatFS/HardFault 取证/Shell）→ 用户 @Downloads/spark-plan_-app-master/ 交来 USB 三类+FATFS+Shell 三合一工程，一次补齐其中三个方向。
- [x] **新建 references/usb-msc-shell-hal.md（10 节）**：F103RCTx（HD 档=SDIO+USB_OTG_FS 双齐全最低价档，选型分档表 C8T6 对比）；**USB 三类共存首见**（CDC 虚拟串口+MSC 双 LUN U 盘（W25Q64 LUN0+SD LUN1）+CUSTOM HID 多媒体键）；CDC 数据链与拼接缓冲真 bug（memcpy 累加长度越界）；LetterShell 移植三件套（write 注入/主循环喂字节/SHELL_EXPORT_CMD 链接器段导出+Log 伴生彩色日志）；FatFS 双卷+user_diskio 四函数+W25QXX 读改写整扇区（4KB 栈缓冲+按需擦除+磨损放大 8 倍）；KeyValue 文本配置文件系统（Dict 链表+setting.txt U 盘直改）；MSC STORAGE 双 LUN 六回调；WS2812 驱动三版对比表（nop 自旋/PWM+DMA 双缓冲/PWM+DMA CCR 数组+复制 HAL 内核函数挂自定义回调）；MulTask 链表时间片调度器（Tick/Loop 分离+idle 兜底+相位错开）+裸机多任务五样本横向对比表。
- [x] **坑 96/97/98 入库**：96=USB CDC 接收拼接 memcpy 长度用累加总值（第二包起越界读+写穿 512B 缓冲；正确用本包 *Len，根治=环形缓冲）；97=CubeMX get_fattime 默认返回 0（全部新文件时间戳 1980/FAT 零点，排序/增量备份/日志轮转全失真；接 RTC 公式入坑）；98=对象化 API 半吊子（参数收对象指针、实现用全局 temp 单例，多实例假象+ISR 共享非 volatile；检查法=grep 文件级指针+API 又收对象参数的组合）。
- [x] **validator 实测**（1.1.0 --density hd，14 用户文件）：KeyValue.c 3V1W（R8 malloc×3，坑 66 同款）、ws2812.c 3V（R8×2+R3 temp 非 volatile）全真实；**盲区记录**：usb_rx_len 中断写主循环读非 volatile 未被抓——CDC_Receive_FS 是 HAL 回调（无 IRQHandler 名、不在 it.c），单文件分析原理性识别不了中断上下文，生成时靠纪律清单人工兜底。
- [x] 实测状态声明：仓库 HEAD main()=WS2812 六彩测试循环，完整应用整段注释保留（坑 46 家族：仓库≠可用状态）——文档按注释代码提取设计，如实标注。
- [x] SKILL.md 资源表+坑 95→98；README 能力表新增「USB 设备与桌面外设」行+坑 95→98×4 处+知识层 33→34 篇+英文段（34 on-demand+USB 外设行）+文件树加行。
- [~] 知识缺口第一梯队剩余：HardFault 取证（寄存器转储+栈回溯）无实测工程，待样本。

## v0.12.4 HardFault 取证落地·知识缺口第一梯队收官（不发版）

- 来源：用户 m06787 第一梯队第 3 项。m07030 用户选定方案（引用原文确认）。
- [x] **templates/hardfault_handler.c**（零依赖单文件，233 行）：asm 入口判 EXC_RETURN bit2 定栈（MSP/PSP）→ hardfault_capture_c 转储栈帧 R0-R3/R12/LR/PC/xPSR+HFSR（FORCED/VECTTBL）+CFSR 三段逐位解码（UFSR 7 位/BFSR 6 位/MMFSR 5 位，每条附中文根因提示）+BFAR/MMFAR 带 VALID 校验+栈现场前后 8 word；报告走弱符号 hardfault_report（用户接轮询通道）+bkpt 停机；寄存器地址手写 0xE000ED28 等（ARMv7-M DDI0403E），不 include 任何设备头——SPL/HAL/任何工具链通吃。
- [x] **tests/compile/build.sh 第 4 个编译目标**：hardfault template 零 -I 编译（本地无 arm-gcc，CI 验证）；validator --density md PASS 0V0W。
- [x] **references/hardfault-forensics.md（9 节）**：20+ 工程崩溃黑盒反面考古（CubeMX Error_Handler 同款死循环 grep 实证/SPL 弱符号 B.）/fault 家族与升格机制（SHCSR 使能位/FORCED 解读）/栈帧解剖/CFSR 三段速查表（逐位症状→常见代码根因）/模板三步接入/报告解读 5 分钟工作流（addr2line）/fault 上下文打印纪律（报告通道必须轮询型，DMA printf 会再 fault）/死法二选一（停机保现场 vs NoInit RAM 复位带证据）/生成检查单 6 条。
- [x] **坑 99 入库**：崩溃黑盒死法家族（20+ 工程零取证；量产最贵故障类；接坑两细节=报告通道轮询型+NoInit 跨重启证据）。
- [x] SKILL 资源表加 hardfault-forensics 行+坑 98→99；README 能力表「崩溃取证与调试」行+坑 98→99×3+知识层 34→35 篇+英文段 34→35+文件树 references+templates 两行。
- 诚实声明：编译级验证≠真机崩溃现场验证；寄存器语义出自 DDI0403E；无真机崩溃回溯样本（待现场故障复用）。

## v0.11.7 外部审查清单·工程化补强（不发版：仅代码上库，无 tag/Release）

- 来源：用户转发的第二轮审查建议清单（m06429，高/中/低三梯队 + 克制清单）。
- [x] **真实编译 CI（高）**：.github/workflows/build.yml——gcc-arm-none-eabi 真实编译 SPL 双轨模板+示例（-c 编译验证，此前从未被编译器碰过）；SPL 库源=Abysmo/STM32_StdPeriph_Lib V3.6.0 官方快照锁 ff7527a、FreeRTOS-Kernel V10.5.1 锁 d7b40db（均 commit SHA 钉死）；tests/compile/ 提供最小 stm32f10x_conf.h+build.sh；HAL 轨暂不纳入（CubeF1 仓库过大，validator 基线继续覆盖——诚实边界）。
- [x] **GPIO 端口存在性检查（高）**：validator 新规则 R13——md（C8T6 类 48 脚）引用 GPIOD/E 即 VIOLATION（链接期 undefined symbol）、hd 报 GPIOE；只查端口级（SPL 端口/引脚分离书写，配对启发式误报率高，注释说明）。
- [x] **规则级单测（中）**：tests/rule_snippets/ 15 条规则每条一个最小触发文件 + tests/run_rule_tests.py 断言规则 ID 而非计数（防"规则静默失效但基线全绿"）；已纳入 ci_check 第 13 项。
- [x] **规则 ID + JSON（中）**：validator 1.1.0——R1~R15/R99 稳定编号（消息内容集中映射层，R0=映射失配哨兵）；--format json 机器读输出（validator_version/density/findings[].rule）供 Agent 程序化"生成→校验→修复"。
- [x] 单测首跑即抓到 validator 真实缺陷：neutralize 抹字符串内容后 #include "FreeRTOS.h" 线索失配→RTOS/HAL 检测改用 raw text（规则级单测价值的当天证明）。
- [x] **evals 评测集（中）**：tests/evals/TASKS.md——10 个标准任务书+期望清单+评分法（交付/纪律/诚实边界 4+4+2），覆盖四轨+坑对应场景。
- [x] **version + CHANGELOG（低）**：SKILL.md frontmatter 加 version: 0.11.7；新建 CHANGELOG.md（技能装载侧可读的版本摘要，与 tag 对齐）。
- [x] **workflow 供应链（低）**：三个 workflow 的 actions 全部按 commit SHA 钉住（checkout v4.2.2=11bd719/setup-python v5.3.0=0b93645）。
- [x] **删 Untitled.py（低）**：用户确认取代 v0.1「保留不动」指示。
- [x] 克制清单遵守：未扩 F7/H7/G4、未引 PyYAML（validator 仍纯标准库）、未做在线服务。
- 回归：CI 13 项 PASS；规则单测 15/15。

## v0.11.6 外部审查修复（不发版：仅代码上库，无 tag/Release）

- 来源：用户转发的全仓代码审查报告（m06378）——2 个 Python 脚本/4 个 C 模板/1 个示例/7 个测试样例逐行读过+CI 实跑。
- [x] 真 bug 修复：templates/main_rtos_spl.c 初始化竞态——key_init() 使能 EXTI0 早于 xTaskCreate 赋句柄，窗口期按键 vTaskNotifyGiveFromISR(NULL) 触发 configASSERT 死循环；ISR 加 NULL 守卫（把竞态变成显式教学点）。
- [x] C90 兼容：templates/main.c 与 examples/blink_uart_demo/main.c 语句后声明挪块首（AC5 默认 C90 报 error #268），3 处。
- [x] 仓库卫生：CON（Windows 保留名，git 凭据误存产物）用 python 设备路径 \\.\C:\... 删除+.gitignore 加行；Untitled.py 保留（用户 v0.1 指示）。
- [x] 坑 92（初始化竞态：外设 init 先于资源就绪，本技能模板自身被审查抓出的 bug，诚实记录）；总 92 条。
- [x] 回归：CI 12 项 PASS；三文件 validator 分跑全 PASS（合跑触发跨文件向量重复=聚合功能正确工作）。
- [x] 计数同步：SKILL/README 4 处 91→92。

## v0.12.2 WS2812 天气时钟灯沉淀（不发版：仅代码上库，无 tag/Release）

- 来源：用户（m06727）@ Downloads/进阶版（F103C8 SPL + ESP-01S Arduino 双芯片，实测上板）。
- [x] 读码：WS2812 nop 自旋位拆驱动+256 灯帧缓存/HSV 显示五时间模式/双端 ASCII 私有协议（MCU-ESP 对偶状态机）/WiFiManager+Blinker+NTP+心知天气/AHT20+RX8025T/「卡尔曼」固定增益真身。
- [x] 发现：协议两端复制漂移三处（MCU j 未初始化/字节缺口+字段序错位/跨日不进位）；「卡尔曼」协方差更新被注释=固定增益指数平滑。
- [x] validator：15 用户文件 4 VIOLATION 全真实（TIM3 ISR R3×2+R5×2）；WS2812.C 55K 应用层 0V0W。
- [x] 新建 references/ws2812-weather-clock-spl.md（10 节）。
- [x] 坑 95（对偶协议状态机两端手写复制漂移：权威协议表规矩+回环测试+重试掩盖根因）；总 95 条。
- [x] SKILL/README/ROADMAP 三索引同步（33 篇/95 坑）。

## v0.12.1 智能农业双子工程沉淀（不发版：仅代码上库，无 tag/Release）

- 来源：用户（m06663）@ STM32-G + STM32_MAKE（同模板两节点：监测+执行，作者实测上板）。
- [x] 读码全量：阿里云 IoT MQTT AT 接入四步/ESP-AT MQTTCLIENTID 三元组 `\,` 转义/coreJSON 零拷贝解析（存-断-用-复）/TIM2 10ms 时间片/继电器低有效+舵机整数映射/DHT11 retry 超时/5000 帧软复位自愈。
- [x] validator 38 文件 4 FAIL 全真实（两份 time_handle ISR 标志非 volatile×14+RxCplt 8 变量+dht11 R10 生成层边界）；零误报。
- [x] 新建 references/smart-agri-aliyun-mqtt-hal.md（12 节）。
- [x] 坑 93（驱动越权调 MX_xxx_Init）/94（Receive_IT 重挂进 switch 每个 case，漏 case 串口断流）；总 94 条。
- [x] SKILL/README/ROADMAP 三索引同步（32 篇/94 坑）。

## v0.12.0 第四个公开版本（发版）

- v0.11.6 + v0.11.7 全部内容的发布快照：validator 1.1.0（规则 ID/JSON/R13）、规则级单测 15 条、真实编译 CI（arm-gcc+SPL/FreeRTOS 锁 SHA）、evals 评测集、CHANGELOG、版本自更新指令。
- [x] README 四道 CI 防线叙事+英文段同步。
- [x] tag v0.12.0 + GitHub Release + About 简介同步。

## v0.11.5 HUB75D 点阵 WiFi 时钟沉淀（不发版：仅代码上库，无 tag/Release）

- 来源：用户（m06232）@ led32x64_wifi_clock-main（F103C8T6+FreeRTOS+ESP8266，作者实测上板）。
- [x] 读码全量：HUB75D 双实现（软件位拆版废弃+DMA-ODR 现役）/显示任务架构（模块即微服务+DISP 中央事件聚合+任务组 Suspend 息屏）/WiFi-GPS 双源校时（AT 表驱动+USERTIME 卸载+校后断电）/OTA 双分区（两阶段 magic 激活+jump 八步+YMODEM 回调）/日志三通道/农历查表/HTU21D 软 I2C osDelay 变体。
- [x] 发现：readme 声称的 auto_build 构建系统与 ESP Web 配网固件均为空目录（文档与仓库不符，记入 bug 清单）。
- [x] validator：29 用户文件 --density md 0 VIOLATION 0 WARNING（连续第二个零违规工程）；人工发现跨文件非 volatile 共享（g_rgbScan）为单文件盲区实例。
- [x] 新建 references/hub75d-wifi-clock-hal.md（12 节）。
- [x] 坑 89（废弃驱动文件引脚宏漂移，B2 写错与 OE 同脚）/90（CubeMX 死初始化，TIM4 配而不用）/91（跨文件 ISR 共享 extern 不带 volatile，静态分析原理性失明）；总 91 条。
- [x] SKILL/README/ROADMAP 三索引同步（31 篇/91 坑）。

## v0.11.4 技能自更新指令（不发版：仅代码上库，无 tag/Release）

- 来源：用户（m06203）「别人下载这个技能之后，输入更新指令，他的电脑上可以同步我的仓库更新」
- 实测确认 skills CLI 原生 `update`（别名 `upgrade`）子命令存在，基于 `skills-lock.json` 拉最新覆盖
- SKILL.md 新增「自更新」节：用户说「更新 embed 技能」时 Agent 按安装方式执行——git 目录 `git pull`；skills CLI 安装提示/代跑 `npx skills update embed`；DSH 安装重贴 URL；更新后读 ROADMAP 头报告 vX→vY 摘要
- README 安装节两处补更新说明（中文节+英文 Install 节）
- 零新文件、零计数变化（坑仍 88、知识层仍 30 篇）

## v0.11.3 mcu_quick_start + KW407A 教程增量沉淀（不发版：仅代码上库，无 tag/Release）

- 来源：用户（m06101）「参考这个，如果有用的，你可以沉淀；如果没用，你就舍弃」给两个 Downloads 仓库
- **mcu_quick_start（Majie-xixi/MCUQuickStart）：全库沉淀**——跨厂商（STM32/GD32 五系列 43 型号）一键工程生成器，与 embed 技能同生态
  - stm32-stdperiph-api.md §10 扩充：F10x 九型号全参数表（define/RAM/Flash/启动文件/Keil FlashDriver，RC=48K vs RE=64K RAM 同档不同量的提醒）+ F4 fwlib 裁剪思路（F407VG 剔 fmc/dma2d/ltdc/sai）+ GD32 兼容链（固件库 SPL 同构、HXTAL 8/25M 二选一、与 CH32「同 hex 零改动」路线对照）
  - rocketpi-rtos-ports.md §5 新增「RT-Thread Nano 手工集成」：Nano=极简内核 17 个 .c；board.c 全文精华（CPACR→NVIC Group_4→PendSV 0xFF→SysTick→heap_init，rt_heap 15KB 静态数组+RT_WEAK getter）；it.c 三钩子（SysTick→rt_tick_increase，PendSV/SVC 在 context_rvds.S）；console_uart_init；ARMCC V5 补丁两处与 FinSH C90 默认关
  - 坑 87（上游库写死 __ARMCC_VERSION 漏 AC5 的 __CC_ARM：入口挂接静默失效；先 grep 编译器分支再集成）+ 坑 88（M4F 编译开关≠运行时使能：CPACR 没人写，首次浮点上下文切换 NOCP→HardFault；症状=裸机浮点正常、RTOS 任务里炸；与坑 61 成对）
  - 其 project_validator.py 仅为文件存在性检查（与 validate_generated.py 语义纪律检查不同维度），无新检查项可抄——判定记录在案
- **Take_you_read_STM32Cube 教程（王维波《STM32Cube 高效开发》配套，KW407A 板 28 Demo）：增量沉淀**
  - hal-basics.md 新增 §9「进阶配方四则」：双 ADC 同步（REGSIMULT+DMAACCESSMODE_2+TIM3 TRGO，32 位打包解包）/ DAC 硬件三角波（HAL_DACEx_TriangleWaveGenerate，不占 CPU，与 DMA 波表 DDS 两路线对照）/ RTC BKP+Tamper（入侵自动清 BKP 的安全语义）/ WWDG 窗口看门狗（喂早喂晚都复位+EWI 提前唤醒中断，与 IWDG 本质区别）
  - 其余 24 个 Demo 主题（PWM/USART IDLE/ADC DMA/SPI/EEPROM/SRAM/IWDG/低功耗）与既有 recipes 大面积重合，不重复沉淀
- 计数：坑 86→88；知识层仍 30 篇（本轮全部增量并入既有文档，无新文件）

## v0.11.2 MultiButton 沉淀 + Awesome-Embedded 舍弃（不发版：仅代码上库，无 tag/Release）

- 来源：用户（m05921）「参考这个，如果有用的，你可以沉淀；如果没用，你就舍弃」给两个 Downloads 仓库
- **Awesome-Embedded-master：舍弃**——纯外链导航清单（面试题/书籍/博客链接合集），对代码生成技能无增量（Agent 靠知识库生成代码，不靠链接列表），已向用户说明理由
- **MultiButton 1.1.1：沉淀**（0x1abin 单文件按键事件库，.c+.h 共 437 行，validator 0V0W——技能库首个零警告文件）。新建 references/portable-lib-design.md（13 节）：一行集成（函数指针注入硬件）/7 事件+每事件独立回调+user_data（即时事件沿上发、归纳事件超时发的二分语义）/5 状态状态机全解表（SHORT_TICKS=双击窗口、LONG_TICKS=长按阈值、REPEAT 降级重计长按）/位域压缩 16 位 6 字段+DEBOUNCE_TICKS>7 的 #error 编译期契约/计数滤波去抖（节拍域非阻塞）/防御细节（ticks 饱和递增防回绕、default 态自愈、判空全覆盖、初值!active_level）/可选线程安全（宏注入 LOCK/UNLOCK+**回调一律锁外执行**防死锁+遍历快照式细粒度持锁）/二级指针删链表节点/单元测试三板斧（mock 读脚+tick_n 快进+事件日志断言，与 BMS fake 注入同族）/1.0 真 bug 存档/库式 vs 工程式按键选型表/生成检查单 7 条
- known-pitfalls.md 新增坑 86（状态机转移忘重置计时器/计数器：MultiButton 1.0 REPEAT→PRESS 残留 ticks 导致连击后按住立即误发长按，1.1.0 两行修复；单态各测都对、跨态序列才炸，上板难覆盖恰是 mock 快进单测能廉价复现的；规矩=每条转移写携带状态清单（清什么/留什么两列对齐）+两态共用计数器默认清零）；总 86 条
- SKILL.md 资源表加 portable-lib-design.md 行（bms 行后，≤40 字触发式）+known-pitfalls 行 85→86；README 三层防线知识层 29→30 篇+坑计数 85→86 三处+英文段 29→30/85→86+文件树加行；ROADMAP 本节
- 注：本轮仅 commit+push 上库，不打 tag 不发 Release

## v0.11.1 XRobot 参考改进：EMBED MANIFEST 聚合检查（不发版：仅代码上库，无 tag/Release）

- 来源：D:\stm32project\XRobot-XRobot2.0\（xrobot-org 模块化机器人框架的工具链，Python；不是 STM32 工程，是**同类代码生成系统**——声明式配置→确定性生成→git 仓库即模块包）。用户（m05789）确认「有用的直接引用，C++ 的不参考」——落地取其语言无关机制
- 学到的三件事：①幂等性（同一配置永远生成同一代码）vs Agent 跨会话漂移；②元数据随文件走（头注释内嵌机器可读 manifest 块）→ 跨文件聚合检查可解单文件分析盲区；③值语义标注（@ref/{expr:}/{constexpr:}/{string:}）。不学的：多源索引（单仓库无需求）、脚手架脚本（Agent 等价）、PyPI 发布链（渠道不同）
- **validator 新增 EMBED MANIFEST 聚合检查**（validate_generated.py +80 行，纯标准库零依赖）：`/* === EMBED MANIFEST === ... === END MANIFEST === */` 行式 key:value 块（module/track/mcu/pins/vectors/clocks/depends）；多文件或 --dir 模式自动解析+聚合：**跨文件同一引脚→VIOLATION 引脚冲突、同一中断向量→VIOLATION 重复**（正对坑 76 死码引脚冲突/坑 59 MspInit 抢占/坑 85 时钟顺序依赖三大跨文件盲区）；单文件模式行为不变（向后兼容）；输出含 manifest 覆盖率提示
- tests 新增两组聚合回归样本：project_conflict/（usart_echo.c 与 lcd_key.c 抢 PA9——坑 76 场景机器可读版，--dir 必报 FAIL 1V）+ manifest_ok/（tim_pwm.c 与 key_exti.c 无交集，PASS）；**ci_check.py 新增第 6 项聚合基线**（判定/V/W 数/关键词三重断言），13 项全 PASS
- templates/main.c 头部加示范 MANIFEST 块（单文件基线 PASS 0V1W 不变）
- SKILL.md 新增「工程级约定」节：①EMBED MANIFEST 块格式+写法规矩（只写本文件占用的、main.c 不写全工程汇总表、无则 (none) 占位）；②project.yaml 工程状态文件约定（芯片/密度/HSE/引脚总表/外设实例/RTOS/已生成清单，开工先读收工更新，值语义 @ref/{constexpr:}/{expr:}/{string:}）+自检清单加聚合检查项
- README：三层防线表客观层行加聚合能力+诚实边界第 1 条改写（「曾是最大盲区」→已有机器解法，存量无块工程仍是弱项）+文件树加 scripts/ci_check.py 与 tests 两目录行+英文段 Quality gate 同步（并修 26→29 篇、79→85 坑两处过时计数）
- 注：本轮仅 commit+push 上库，不打 tag 不发 Release

## v0.10.8 PackLink-BMS 电池管理系统沉淀（不发版：仅代码上库，无 tag/Release）

- 来源：D:\stm32project\stm32-freertos-bms-packlink-master\（磐链电池包安全监测与边缘诊断系统，STM32F103C8T6 + BQ76940 9 串 + HAL + FreeRTOS CMSIS_V2 + Keil，实物联调完成，配套 Qt 上位机+微信小程序+docs 25 篇编号文档）：**技能库首个 BMS/AFE 样本 + 首个带单元测试工程（36 用例 2065 行）+ 首个五层架构业务样本**
- 新增 references/bms-bq769x0-hal.md（11 节）：五层架构图（app/bms 16 模块/drivers/platform/board/ports）+裸机/RTOS 双模式同一套业务（bms_app_step 轮询入口 vs start_tasks RTOS 入口）/依赖注入三通道（运行时 init_with_board bind 函数表、ops 虚表 soft_i2c/can/rs485、__weak params storage 钩子——业务零 HAL 依赖，测试注入 fake 后端的根）/BQ769x0 驱动全解（9S 逻辑电芯→VC 通道索引表 {0,1,4,5,6,9,10,11,14} 与 pin_map.md 声明一致性、GAIN=365+...µV/LSB+OFFSET int8 每次采样重读抗热漂移、OV/UV trip 逆换算 ((mV-offset)*1000/gain-base)>>4、SYS_STAT→fault_flags 映射、均衡 idx/5 选寄存器 idx%5 选位、wake PA8 高 100ms 时序）/保护与控制链（OV/UV 恢复回差迟滞带、故障分侧关断、手动 MOS 开命令=清锁存→开→回读确认三步+protect 不得覆盖手动关、SOC 门限自动停）/SOC 双路径（OCV 七点表按最低单体重锚+安时积分 vs 工具帧 19 档查表两套并存说明）/通信三协议（RS485 ASCII 命令表、50B 工具帧按物理 VC 槽位布放、CAN 0x01~07+0x100 命令+0x101 ACK；串口与 CAN 共享 handle_binary_command 单份实现）/BQRAW 诊断事务=volatile busy 标志+120ms 跳拍软互斥+均衡暂停恢复范本/板级要点（软 I2C 写自动附 CRC-8 0x07、UART 三段防御自愈重挂、CAN ISR 只 push 环不调 FreeRTOS API、RS485+BLE 双物理口一逻辑链、Flash 末页单记录 magic+XOR）/单元测试设计（fail-fast 手写 runner 返回-行号、fake_i2c/can/rs485 注入、用例名即契约三例）+文档驱动开发方法论（docs 编号体系+CSV/MD 双格式验收+16 张实测照片）/bug 清单 5 条（I2C CRC 写带读不带、双 SOC 表、tick 回绕、slot 表两端同步、GPIO 时钟顺序依赖）/validator 记录+生成检查单 9 条
- known-pitfalls.md 新增坑 83（I2C 外设 CRC 使能后写附校验读不校验：BQ769x0 SYS_CTRL1=0x18 CRC_EN=1 写路径自动附第五字节读路径裸奔，链路保护只做一半；规矩=CRC 双向契约要么都做要么关掉）/84（SPSC 环形队列 volatile 粒度：索引 volatile 成员+缓冲区非 volatile 是正解，validator 报 g_can_ctx 非 volatile 是粒度不足误报；反向真坑=整结构体 volatile 化或索引漏 volatile；规矩=模板四要素）/85（模块自含 GPIO 初始化不自含时钟使能：PA8 wake 依赖 MX_GPIO_Init 先开 GPIOA，顺序耦合+移植即无声失效，时钟无开=写寄存器静默丢弃；规矩=模块文件内 GPIO_Init 配对本组时钟使能，幂等可重复）；总 85 条
- validator：firmware 22 文件全 0V0W PASS+ports 3 文件 PASS（**首个核心业务零违规工程**）+bsp 7 文件 2V（board_bq76940_gpio 真实轻微 GPIO 时钟、board_comm g_can_ctx 误报→坑 84 记录判定规则）+1W（drain FIFO 事件驱动豁免）
- SKILL.md 资源表 damiao 行后加 bms-bq769x0-hal.md 行+known-pitfalls 行 82→85；README 能力表新增「电池管理系统（BMS）」行+坑 82→85 三处+知识层 28→29 篇+文件树加行（顺手修 L214-216 缩进 │ 错位）
- 注：本轮仅 commit+push 上库，不打 tag 不发 Release（用户要求不发行公开版本）

## v0.10.7 达妙电机机器人沉淀（不发版：仅代码上库，无 tag/Release）

- 来源：D:\stm32project\f407-rod-support-master\（推板机器人控制固件，STM32F407ZET6 + SPL + FreeRTOS V202212 + Keil + OpenOCD/CMSIS-DAP）：**技能库首个达妙 DM 电机样本 + 首个 ESP-NOW 无线串口桥样本 + 首个 CH9121 网口模块样本 + 首个 OpenOCD 命令行烧录样本 + 首个 validator 零违规工程**
- 新增 references/damiao-motor-can-f4-spl.md（10 节）：架构图（三执行器：达妙 CAN/ESP-NOW 推杆/DRV8251A 支撑杆+CH9121 网关 5 任务）/达妙 MIT 协议全解（8B 位域帧 p16/v12/Kp12/Kd12/t12+float↔uint 线性映射+0xFC/0xFD/0xFE 控制帧+反馈状态码表+四模式状态机+实测参数 kd=1.0 稳 4.0 振荡+PI 前馈 75.1%→2.7%）/三实战设计（使能重试 300ms 补发、多圈累计 ±P_MAX 回绕补偿、ID 扫描双模式 before 先取）/CAN 两金坑（NART×上电无 ACK=邮箱永久锁死 tx=3 fail=4564；CAN_Prescaler 写 N 即 N 分频≠TIM 的 +1）/CAN 诊断十连命令表（CANERR/LOOPTEST/CANSCOPE/PULSE/CANREG/BAUDn/STBMODE 五态等，"每条命令只切一刀"方法论）/ESP-NOW 链路（明文 ASCII+六组候选串口引脚运行时切换+行缓冲回执）/网口协议（TCP 流帧头重同步+单读者 cmd_feed_byte 转发+心跳保活+发送互斥锁防插花）/RTOS 纪律样本（FromISR 优先级 11 规则+钩子不走锁+volatile 全对）/OpenOCD 烧录（Keil 5.20 驱动认不出 2023 DAPLink 的解法+版本目录自动探测+ASCII 路径规矩）/bug 观察 7 条+validator 记录+生成检查单 7 条
- known-pitfalls.md 新增坑 80（CAN 自动重传×上电无 ACK=发送邮箱永久锁死：安全设计×协议特性组合陷阱，NART=ENABLE+ABOM 正解）/81（SPL CAN_Prescaler 语义与 TIM 相反：写 N 即 N 分频；写 2 变 1.5Mbps 电机解不出帧零反馈；手算 baud=PCLK1/(PSC×(1+BS1+BS2)) 规矩）/82（函数指针回调注册式设计把 ISR 上下文移出静态检查视野：can1_set_rx_callback→dm_can_rx_handler 的 g_status 逃过 volatile 规则；回调按 ISR 纪律写+双侧注释声明中断语境）；总 82 条
- validator：12 用户文件（--density f4）**全 PASS 0 VIOLATION/5 WARNING**——30+ 工程首个零违规；WARNING 逐条接受理由（NVIC 分组 main 统一配+任务上下文 TXE 忙等）；盲区观察=g_status 回调链（记坑 82）
- SKILL.md 资源表 usv 行后加 damiao-motor-can-f4-spl.md 行+known-pitfalls 行 79→82；README 能力表新增「达妙电机与伺服执行器」行+坑 79→82 三处+知识层 27→28 篇+文件树加行（顺手修 usv 行缩进错位）
- 注：本轮仅 commit+push 上库，不打 tag 不发 Release（用户要求不发行公开版本）

## v0.10.6 USV 无人水面艇沉淀（不发版：仅代码上库，无 tag/Release）

- 来源：D:\stm32project\USV-STM32F103-part-master\（Estello_UAS，STM32F103**ZE** HD + SPL 裸机 + Keil，~4000 行用户码）：**技能库首个水面机器人样本 + 首个 u-blox UBX 二进制 GPS 样本 + 首个 Madgwick 9 轴姿态样本 + 首个遥控 PWM 捕获样本**
- 新增 references/usv-autonomous-boat-spl.md（10 节）：双层架构图（STM32 实时层+树莓派规划层，Eastar 0.2 协议 22B 帧+离线 2s 锁电机）/CONFIGURATION.h 配置驱动架构（模块 #define+单头文件分节声明，反常规组织样本：优缺点+生成建议）/五频时间片（TIM5 5ms 基础脉冲→嵌套取模分频树 200/100/50/10/5/1Hz+优先级通信让位控制）/Madgwick 9 轴（2011 官方原版逐字移植+初始对准好实践+3s 增益自动衰减+欧拉角三级错位约定疑点未定论）/UBX 全解（CFG-PRT/RATE/NAV5/MSG 预打包配置帧+NAV-PVT 字段偏移表+DMA CIRCULAR+IDLE ISR 内同步解析+fixtype!=5 有效性判据）/Eastar 协议（下行遥测 22B/上行航点 17B+LoRa AUX 忙检测+DMA TX 查 TC+CNDTR）/控制链（TIM3 双边沿捕获状态机 50kHz 中断换 1µs 精度、增量式 PID 取大误差夹挤+方向切换预置 bias 防反扭、低有效 PWM 全套自洽约定、编码器关中断读 CNT+组合圈数法、Motor_Function 整除截断 latent bug）/硬件资源全表（含死文件清单：小写 InputCapture TIM2 版勿误编/NRF 空壳/EXTI 死模块）/bug 清单 12 条（velN/E 对调、pDOP 循环双除、帧同步不回零双实例、GY901 灾难贯穿 #if 0 警戒样本、硬铁硬编码、PID static 130 上电半速等）/validator+生成检查单 8 条
- known-pitfalls.md 新增坑 77（帧头同步状态机不匹配不清零匹配指针：错过第一字节后第二字节续上假同步，TD+GPS 双实例；规矩=不匹配清零+当前字节重判 Header[0] 或滑窗 memcmp）/78（整数除法当映射系数：400/255=1 截断期望 1.57，占空比只映射 63~100% 满速到不了；循环内做最终换算变体 pDOP 双除；规矩=浮点系数或先乘后除+换算放循环外）/79（PID 控制器 static/全局输出量遗留非零初值：outputPWM=130 上电半速；规矩=控制器状态量显式清零+上电序列第一拍前执行器置停）；总 79 条
- validator：22 文件（--density hd）3 VIOLATION 全真实零误报——唯一 FAIL=Motor.c（TIM4 编码器 ISR 访非 volatile static Round/counterForRound/last_direction 三连）；Loop.c 0V（TimeSlice 全 volatile）=全工程 volatile 纪律较好唯 Motor.c static 组漏网
- SKILL.md 资源表 yuyu 行后加 usv-autonomous-boat-spl.md 行+known-pitfalls 行 76→79；README 机电控制行扩水面艇（三实测→四实测 v0.10.6）+坑 76→79 三处+知识层 26→27 篇+文件树加行
- 注：本轮仅 commit+push 上库，不打 tag 不发 Release（用户要求不发行公开版本）

## v0.10.5 YUYU 自建外设库沉淀（不发版：仅代码上库，无 tag/Release）

- 来源：D:\stm32project\stm32-opensource-library-STM32F407ZGT6\（STM32F407ZG + **SPL** + FreeRTOS + Keil/RTE，自建 YUYU_Library 两层驱动库）：**技能库 F4 轨首个非 HAL（SPL）样本 + 首个零 VIOLATION 正面教材基准（17 文件全 PASS）**
- 新增 references/yuyu-library-f4-spl-rtos.md（10 节）：工程档案（F40_41xxx 密度宏/FreeRTOSConfig MAX_SYSCALL=5+栈溢出 2 级+宏接管 PendSV/SysTick 而 SVC 留 port/headfile.h 四段式 include/作者自带 .skill 分层评级文档）driver↔device 两层架构（与 hal-driver-patterns 三层同思想）main.c RTOS 骨架正面教材（vTaskDelayUntil 绝对周期/configASSERT 包创建/双钩子/RECEIVE_TASK_MODE 三态编译切换/临界区+pending 跨任务握手）wifi_esp32_c6 **SPI 二进制协议 WiFi（非 AT，物联网第四范式）**：命令/应答枚举+4 字节头+INT 就绪线握手+固定 32B 短包对齐+4088 chunk 分块+环形 FIFO+全交易超时（对比 NRF 死等坑 45 正面写法）uart.c RTOS 串口教科书（ISR 环形缓冲+vTaskNotifyGiveFromISR+portYIELD、NVIC 15≥MAX_SYSCALL 注释明写、互斥锁帧级原子、9 态帧状态机+CRC8/16 编译期配置+流式再同步；与排队闸机任务通知位域互补=Give/Take 计数语义）screen.c 编译期三屏适配（refresh_begin/end 抹平缓冲型/直写型差异=无 GUI 库标准解法、关键字着色、UTF-8 宽度）驱动层速记（soft_i2c 开漏真电气、one_wire PRIMASK 保存恢复保护时序、ds18b20 非阻塞三段式+CRC8+分辨率掩码、st7789 八方向表、DWT delay=RTOS 正解）bug 清单 6 条（全轻量：明文密码/死码/SPI 忙等无超时/FIFO 满静默丢/三分支复制/逐点开窗性能）validator 记录（17 文件 0 VIOLATION 唯一+4 WARNING 全任务级忙等）生成检查单 7 条（周期任务骨架/configASSERT/ISR→任务通道四件套/SPI 协议模板/多屏适配/PRIMASK 时序保护/DS18B20 三段式）
- 坑清单不新增（工程质量高无新坑模式，诚实优于凑数——同 v0.10.2 RocketPi 先例）；维持 76 条
- 顺手修正：SKILL.md 资源表 known-pitfalls 行「75 条」漏更→76 条（CI 未覆盖 SKILL 内计数，待加入检查）
- SKILL.md 资源表 queue-gate 行后加 yuyu-library-f4-spl-rtos.md 行；README 文件树加行
- 注：本轮仅 commit+push 上库，不打 tag 不发 Release（用户要求不发行公开版本）

## v0.10.4 智能排队闸机 RTOS 教学样本沉淀（不发版：仅代码上库，无 tag/Release）

- 来源：D:\stm32project\stm32_hal_rtos-master\stm32_hal_rtos-master\智能排队系统(RTOS)\（正点原子 BSP 布局，F103 HAL+FreeRTOS @72MHz，~1000 行用户码）：**技能库首个 FreeRTOS 原语全家桶教学样本 + 首个任务通知实操样本 + 首个 LCD1602/HD44780 样本**
- 新增 references/queue-gate-rtos-hal.md（9 节）：工程档案/排队闸机状态机（PASS 5 通行权→用尽→WAIT 3s→重置回 PASS）/RTOS 原语清单表（3 任务+2 队列+互斥+计数信号量+软件定时器+任务通知各自职责）/任务通知实操（位域宏 NOTIFY_XXX / 定时器回调只 xTaskNotify 不干活 / xTaskNotifyWait 位域判读；与坑 71"回调=ISR 只置标志"同纪律）/计数信号量资源池（Create(5,5) 通行权、Take(0) 消费、drain-then-refill 重置模式及其单点重置适用边界）/显示任务范式（portMAX_DELAY 阻塞收队列+互斥锁+定长消息结构体，与 field-guide 串行化建议呼应）/LCD1602 并口驱动（PA0~PA7 整口 ODR 直写技巧与代价、不读 BF 的教学版初始化序列、DDRAM 行地址 0x80/0x80+0x40、delay_ms(5) 时序性能账：一行 160ms 全屏 320ms）/bug 清单 6 条（死码掩盖引脚冲突/EXTI 回调 delay_ms 消抖停 tick 20 拍/ia_flag 读清两步非原子/USART1 自管收发 ISR printf 正点原子通病/delay_ms 忙等+HAL_Delay 重写/状态双通道冗余）/validator 记录/生成检查单 7 条
- known-pitfalls.md 新增坑 76（死码掩盖引脚冲突：key.c PA0/PA1 输入 vs lcd1602.c 整口推挽输出，初始化顺序在后者→按键脚被抢；key_scan 全工程无人调用=冲突被死码掩盖零症状，启用即失效；validator 看不见引脚级冲突=工具边界；规矩=交付引脚表含预留模块/死模块删或标注/整口 ODR 直写是引脚冲突放大器一次抢 8 脚）；总 76 条
- validator：11 用户文件（--density md）6 VIOLATION 全真实零误报（exti.c ×2：ISR 非 volatile ia_flag+ISR 内 delay_ms；uart1.c ×4：ISR 非 volatile ×3+ISR 内 printf——正点原子模板通病坑 68/71 家族不重复记坑）；freertos_test.c（RTOS 原语主战场）0/0 干净
- SKILL.md 资源表 industrial-comms 行后加 queue-gate-rtos-hal.md 行（≤40 字触发式）；README 坑 75→76 两处+文件树加行
- 注：本轮仅 commit+push 上库，不打 tag 不发 Release（用户要求不发行公开版本）

## v0.10.3 arm32_open 工业通信合集沉淀（不发版：仅代码上库，无 tag/Release）

- 来源：D:\stm32project\arm32_open-master\（26 子工程大合集，F103RC/C8+F407+MM32F3273 全 HAL）：**技能库首个 FreeModbus 样本 + 首个 CAN 样本 + 首个 HLW8110 计量样本 + 首个 WS2812B 完整驱动样本**
- 新增 references/industrial-comms-modbus-can-hal.md（10 节）：合集总览（26 子工程价值评级表）/FreeModbus RTU 从机移植（BARE 四 port 文件职责、三件套契约 eMBInit/Enable/Poll、portserial 逐行：RXNE/TXE 中断开关=协议栈驱动+9B 校验映射+DR 直写+485 方向钩子空置、porttimer：PSC=3599→50µs 粒度+清计数重使能、it.c 双 My_Callback 接线先于 HAL handler、port.c 四类寄存器 demo 大端装填边界检查可当模板）/CAN 收发（500kbps 位时序计算式、F1 收脚上拉输入特有、USB_LP_CAN1_RX0 共用向量 20、过滤器全通过组态、FIFO0 弱回调+GetRxMessage、邮箱 AddTxMessage、AutoRetransmission=DISABLE 语义警示）/HLW8110 配电单元架构实录（VTOR=0x10000 IAP 从机、四串口分工：USART1=Modbus/USART2=9B 偶校验计量/UART4=DMA CIRCULAR、Modbus 从机地址/波特率/校验从 24C02 参数化——工业现场改配置标配、**仓库不完整实录：main include 的 11 个驱动文件不在仓库编译不过**）/RC522 流程（Request→Anticoll XOR→Select→Halt）+osDelay→HAL_Delay 宏适配手法/WS2812B PWM+DMA 双缓冲 99 行全量（bit=CCR、Rst[240] 帧尾、双 Buf 乒乓+PulseFinishedCallback 预解码、GRB 重排、ARR=105→679kHz 容差内）/CoreMark 25M 晶振时钟树/bug 清单 6 条/validator 记录/生成检查单 7 条（Modbus 五件套/RS485 方向三步/CAN 五件套/WS2812 模板/多字节拆装成对/三件套标准架构）
- known-pitfalls.md 新增坑 74（多字节拆装只做掩码不做移位：HLW 电能高字节 &0xff00 忘 >>8 恒存 0，坑 63 位运算家族；规矩=拆装成对 (v>>8)&0xff / v&0xff 或封装读写函数）/75（FreeModbus 移植忽略 RS485 方向控制：vMBPortSerialEnable 方向钩子位空着，TTL 直连能跑一上 485 总线必撞车；DE 切换三步：TxEnable 置位/TC 完成清除/验收无 CRC 错）；总 75 条
- validator：21 文件（md 18+f4 3）3 VIOLATION 全真实零误报（CAN1 can.c RxData/RxHeader ×2、WS main.c max4466_value ×1，全为 HAL 回调=中断上下文非 volatile）；FreeModbus 四 port 文件全 PASS
- SKILL.md 资源表 rocketpi 行后加 industrial-comms-modbus-can-hal.md 行；README 能力表加「工业通信与计量」行+坑 73→75 两处+文件树加行
- 注：本轮仅 commit+push 上库，不打 tag 不发 Release（用户要求不发行公开版本）

## v0.10.2 RocketPi 四 RTOS 移植沉淀（不发版：仅代码上库，无 tag/Release）

- 来源：D:\stm32project\stm32f401re_rocketpi-master\（rocketpi.club 教学套件，STM32F401RE 84MHz，100+ 示例）：**技能库首个 ThreadX 样本 + 首个 Zephyr 样本 + 首个"同板四 RTOS 移植对比"样本**（FreeRTOS×3 形态/RT-Thread Studio/ThreadX 6.4.3 Keil+GCC/Zephyr 4.3.99 HWMv2）
- 新增 references/rocketpi-rtos-ports.md（9 节）：工程总览/四 RTOS 对比表（构建/时钟/集成方式全景，**四轨时钟不统一实录：RT-Thread 轨 BSP_CLOCK_SOURCE=HSI 模板默认未改，其余三轨 HSE**）/ThreadX×HAL 集成 SOP（结构图/_tx_initialize_low_level 逐行：ZI$$Limit+__bss_end__ 双宏、NVIC 0xFF-0xFF-0x40、SysTick=SystemCoreClock/TX_TIMER_TICKS_PER_SECOND；__tx_SVCallHandler=while(1) 占位=CM 端口不用 SVC 与 FreeRTOS 相反；it.c 三改与 FreeRTOS 完全同构：PendSV 注释/SysTick→_tx_timer_interrupt/HAL 时基留 TIM10；tx_thread_create 静态 ULONG 栈+抢占阈值=优先级+TX_NO_TIME_SLICE 模式）/Zephyr 板级五件套（HWMv2 board.yml 权威+yaml 残留 nucleo_f401re 说明）+dts 声明速查表（zephyr,mipi-dbi-spi 泛生 ST7789/hc-sr04 compatible/pwm-leds 泛化蜂鸣器舵机/zephyr,i2c-bitbang 软 I2C/jedec,spi-nor W25Q64/**espressif,esp-at 挂 UART=WiFi offload 直接用 Zephyr 网络栈**/MCUboot 四分区 64K+128K×3/时钟树 dts 写法）+west build 命令（-p always/-b rocket_pi/--sysbuild with_mcuboot）/RT-Thread Studio 工程结构（applications+drivers 全套+linkscripts+.settings 四套调试 launch，hello 模板级）/FreeRTOS 三形态（CubeMX 自动/手挂 Keil/CMake LTS，与既有两篇文档重合不重复展开）/base_samples 中间件能力索引（littlefs/mbedtls/cjson/microrl/easylogger/ymodem/USB CDC+MSC/FATFS/LVGL/MultiButton，未深读声明）/瑕疵清单 3 条/validator 记录/生成检查单 7 条（ThreadX 六步/静态栈/同板多 RTOS 时钟源必写明/四轨 HAL 时基互斥表）
- validator：ThreadX Keil 用户层 8 文件 --density f4 **全 PASS 0/0**（_tx_timer_interrupt 外部符号不误报）；Zephyr（devicetree API）与 RT-Thread（Studio/BSP API）轨不适用本 validator，边界如实声明
- 坑清单本轮不新增（无安全级/高复现坑；四轨时钟不统一以检查单第 4 条形式沉淀）——诚实优于凑数，维持 73 条
- SKILL.md 资源表 symptom-quickref 行前加 rocketpi-rtos-ports.md 行；README 能力表加「RTOS 生态移植」行+文件树加行
- 注：本轮仅 commit+push 上库，不打 tag 不发 Release（用户要求不发行公开版本）

## v0.10.1 智能防疫门禁沉淀（不发版：仅代码上库，无 tag/Release）

- 来源：D:\stm32project\课设-智能防疫门禁系统\（用户提供课设工程，STM32F103C6Tx + CubeMX HAL + Keil V5.32，CubeMX 6.4.0 + FW_F1 1.8.4）：**技能库最小目标芯片样本**（F103C6：32KB Flash/10KB RAM）+ **MLX90614 非接触红外测温样本** + 课设级系统集成范例
- 新增 references/gate-access-mlx90614-hal.md（7 节）：门禁判定链三分支（<33 无效驻留 / 正常放行+人数+舵机 135°开门 3s / ≥37.4 异常死循环语音+蜂鸣直到 k1 人工解除）/硬件资源表（.ioc 声明 vs 代码实际两列对照，busy PB2↔PB1 与 data1 PB11 漂移标 ⚠）/MLX90614 SMBus 软件驱动全解（Read Word 协议帧、PEC CRC-8 0x107 移位除法、temp=raw×0.02−273.15、PWM→SMBus 切换 SCL>1.44ms、睡眠退出 SDA 33ms+250ms、NACK/PEC 重试 10 次+goto 收尾；位时序 0.25µs/单位低于 SMBus 规范但实测容忍、延时常量按 72MHz 烧死）/执行器层（舵机 CCR=angle/9+5、TIM2 500ms 报警蜂鸣节拍、一线串口语音半成品实录：busy 死等无超时+data/data1 双线混乱）/ST7735 QDtech 显示层（128×160 USE_HORIZONTAL=2+GUI_DrawFont16 逐字取模）/bug 清单 8 条/validator 记录+生成检查单 7 条
- known-pitfalls.md 新增坑 72（.ioc 与生成代码漂移：busy=PB2(.ioc) vs PB1(代码)、data1=PB11 无中生有——引脚结论必须 .ioc↔main.h↔gpio.c 三处交叉验证以 gpio.c 为准，hal-basics §2 的必要补充）/73（协议校验字段与实际发送字段不一致：MLX90614 read_ram 的 PEC 缓冲 buf[4]=EEPROM|cmd 而交易发 RAM|cmd→PEC 恒失败→10 次重试全耗尽→照样返回旧数据；双反模式=校验缓冲须与真实字节逐一 diff+重试耗尽必须报错）；总 73 条
- validator（--density md，LD 向量与 md 表兼容）：11 用户文件 2 VIOLATION（main.c error_flag 非 volatile：EXTI/TIM2 回调写+主循环 while 读）全真实零误报
- SKILL.md 资源表 bus-analyzer 行后加 gate-access-mlx90614-hal.md 行；README 能力表加「门禁与人体测温」行+坑 71→73 两处+文件树加行
- 注：本轮仅 commit+push 上库，不打 tag 不发 Release（用户要求不发行公开版本）

## v0.10.0 Linno 多协议总线分析仪沉淀（**发版：第二个公开版本，tag v0.10.0 + Release**）

- 来源：D:\stm32project\Linno\Linno（用户提供的 F407VET6 手持多协议总线分析仪，实测上板）：9 通信端口（3×UART 含 RS485/2×CAN/2×SPI/2×I2C）监视 + 任意端口间网桥 + DAC/PWM/ADC 信号源探针 + USB CDC（预留）+ SD 卡 FATFS 配置存档；**技能库首个 CMake/CLion+arm-none-eabi-gcc 工程样本**（前 21 样本全是 Keil/IAR）、首个 F407 大资源 LVGL 产品级应用（自研 APP 框架+椭圆轨道菜单+1.2MB 全字库源文件）
- 新增 references/bus-analyzer-lvgl-hal.md（10 节）：工程结构与 CMake 构建链四件事（.ld 链接脚本/GLOB_RECURSE 收源需重跑 cmake/POST_BUILD objcopy/OpenOCD 调试）/硬件资源表（.ioc 实测引脚：FSMC 16 位 LCD A16 当 RS、SDIO、双 CAN、SPI1/SPI3、I2C1/2、ADC 双通道扫描 DMA CIRCULAR、DAC+TIM1_CH3/TIM2_CH2 探针）/架构（HAL 弱回调=中断上下文的 update 标志消费模式、双时基 SysTick=HAL+TIM7=lv_tick、General_Buffer 2048 共享）/自研 GUI 框架（APP 函数指针+lv_scr_load_anim 切换、软键盘三态、状态栏 5 秒自删、**椭圆轨道 3D 轮播=Ellipse_Track_Map[1000] 预生成+PD 控制器惯性滚动 Kp=0.2/Kd=0.01+lv_img_set_zoom 近大远小**）/Monitor 监视引擎（selected 句柄选择器+LV_EVENT_DELETE 释放 lv_timer）/Transfer 九端口网桥（使能矩阵广播+if(0&&) 死代码开关）/Probe（DAC/PWM/长按连调三态交互）/Setting（FATFS 二进制结构体存 0:setting.txt+假休眠）/bug 清单 7 条（**FPU 编译选项被注释全软浮点**/UI 命名与句柄错位 SPI1=hspi3/USB CDC 空挂等）/validator 记录/生成检查单 7 条（map 文件看 .rodata 实占，源文件体积≠二进制）
- known-pitfalls.md 新增坑 70（CMake 模板硬浮点默认注释未开：F4 有 FPU 跑软浮点，UI 余量大不卡所以无人发现；CMake/gcc 交付清单必查 -mfloat-abi=hard -mfpu=fpv4-sp-d16+RTOS FPU 栈）/71（HAL 弱回调=中断上下文心智模型：全部在对应 IRQ 里执行，volatile/禁阻塞纪律与手写 ISR 一致，30 处回调写非 volatile 是反面教材）；总 71 条
- validator 两处增强：F4_VECTORS 补 SDIO_IRQHandler（F4 系真向量，F7 起才叫 SDMMC——it.c 误报修复）；规则 6 新增 cube_ctx 降级判据（MX_ 调用/include 生成层外设头/HAL_..._Init(&hxxx) 外部句柄风格三选一→业务重配文件的时钟 VIOLATION 降 WARNING 人工核对；SPL 轨与裸指针初始化保持 VIOLATION，dw1000.c 实测不变）。Linno 34V→30V3W（30 条 HAL 回调非 volatile 全真实）；回归 bad_sample 10V1W/模板 PASS/dw1000 1V 全不变。统计脚本教训：(\d) 只抓一位数，批量统计永远 (\d+)
- SKILL.md 资源表 smartwatch 行后加 bus-analyzer-lvgl-hal.md 行；README 能力表加「多协议总线工具」行+坑 69→71 两处+文件树加行
- **发版**：tag v0.10.0 + GitHub Release（第二个公开版本；版本号跨 0.9.x→0.10.0：里程碑=22 篇 references/71 坑/首个 CMake 样本/双构建体系 Keil·IAR·CMake 齐）

## v0.9.8 桌面宠物（四足舵机机器人）沉淀（不发版：仅代码上库，无 tag/Release）

- 来源：D:\stm32project\桌宠代码\适配1.0版本电路板的代码\（Sngels_wyh 桌面宠物，oshwhub.com/sngelswyh/stm32-smart-desktop-pet 开源，STM32F103C8T6 SPL Keil）：**同工程两版对照读码**——A=2025.2.17 版（用户指定主体）、B=2026.3.23 适配国产芯片版（演进版）；首个四足舵机机器人样本 + 首个"同作者跨版本官方整改对照"样本
- 新增 references/desktop-pet-spl.md（10 节）：两版演进表（命令表统一/ISR 瘦身/摇尾巴并发态/电量检测）/硬件资源表（TIM2 四腿+TIM3 尾巴与 LED 同定时器复用 50Hz/USART1 语音+USART3 蓝牙/ADC PA4 ×4 分压）/单字节命令协议表 0x29~0x50（语音蓝牙同表，Sustainedmove 区分持续运动）/四足对角步态（trot 四拍循环、舵机镜像 (180-Angle) 换算、可打断动作系统=每个延时点查模式标志、打断粒度=SpeedDelay）/表情系统（7 表情+电量叠加）/呼吸灯三段状态机数学（20ms 步进 ±100，全周期 8.4s）/电量公式与充电判定（≥110）/国产芯片适配实证（**两版 uvprojx 逐项 diff 完全一致——所谓适配=同代码同 hex 直接烧 CH32F103 类兼容芯，工程零改动**）/bug 清单 5 条/validator 记录/生成检查单 7 条
- known-pitfalls.md 新增坑 68（串口 ISR 里调刷屏函数：软 I2C OLED 全屏几十 ms 级、DR 单字节必丢、跨文件调用链 validator 盲区；B 版"ISR 只置标志"官方整改路径入坑）/69（多来源同协议命令表复制 N 份：B 版统一函数后函数体仍两份 switch，case 0x39 缺 break 贯穿 0x40 的 bug 两份一模一样——复制 bug 随复制体扩散，坑 47 家族第三例）；总 69 条
- validator：A_BlueTooth.c 16 VIOLATION（双 ISR 访 8 非 volatile 全局×2）+A_main.c 3（TIM3 ISR），全真实零误报；B 版 18 文件全 PASS 但 RxData_Voice/RxData_Blue（Variable.c 定义非 volatile，ISR 写+主循环读）为单文件分析盲区——工具边界如实记录
- SKILL.md 资源表 balance-car 行后加 desktop-pet-spl.md 行；README 机电控制行扩四足步态（双实测→三实测）+坑 67→69 两处+文件树加行
- 注：本轮仅 commit+push 上库，不打 tag 不发 Release（用户要求不发行公开版本）

## v0.9.7 内部 FLASH 读写+芯片 ID 沉淀（不发版：仅代码上库，无 tag/Release）

- 来源：D:\stm32project\程序源码\程序源码\STM32Project-有注释版\15-1 读写内部FLASH 与 15-2 读取芯片ID（江协教学例程，SPL F103C8T6）：首个内部 FLASH 编程 + 系统存储区只读寄存器样本。体量小（用户代码 104 行），按知识增量并入两份既有文档，不新建 reference
- stm32-stdperiph-api.md 新增 §13「内部 FLASH 读写 + 唯一 ID」：读=指针直接访问无需解锁；写=Unlock（KEYR 0x45670123/0xCDEF89AB）→ErasePage（中密度 1KB/页、HD 2KB/页）→ProgramHalfWord（F1 最小单位半字）→Lock；系统存储区只读寄存器表（0x1FFFF7E0 容量 KB 半字/0x1FFFF7E8 96 位 UID=Wafer X+Y+批次 3 字）；F1=0x1FFFF7E8/F4=0x1FFF7A10/F0=0x1FFFF7AC 家族地址差异
- peripheral-recipes.md 新增 §15「参数掉电保存（SRAM 影子 + 整页保存）」：完整可抄骨架（Store_Data 影子数组/0xA5A5 首用魔数/Init 整页载回/Save 整页擦写）+ 五要点（魔数三态区分/IROM 缩到参数页起点/保存限频 10K 擦写寿命/多页需求换追加式磨损均衡→heater 对照/CRC 校验升级建议）
- known-pitfalls.md 新增坑 67（自定义 Flash 参数页选末页但 Keil IROM1 声明 64K 全量没缩：链接器不认识参数页，代码长过 19KB 静默链进参数页覆盖数据无警告——江协原工程实测隐患，代码 ~5KB 侥幸无害；规矩=IROM1 长度缩到存储区起点 C8T6 末页方案 0x4C00，生成参数保存代码时同步给出 IROM 修改指令）
- validator：4 用户文件（MyFLASH/Store/main×2）全 PASS 0/0 零违规（纯轮询无 ISR，预期内），本轮无规则改动
- 新能力声明：参数掉电保存（内部 FLASH SRAM 影子模式）与设备唯一 ID/容量读取生成基准；教学例程级小体量知识并入既有文档的模式首例
- 注：本轮仅 commit+push 上库，不打 tag 不发 Release（用户要求不发行公开版本）

## v0.9.6 OV-Watch 智能手表沉淀（不发版：仅代码上库，无 tag/Release）

- 来源：D:\stm32project\OV-Watch-main（No-Chicken OV-Watch V2.4 开源智能手表，F411CEU6 UFQFPN48，CubeMX 6.9.2 + FW_F4 1.27.1 + MDK V5.32 + FreeRTOS CMSIS_V2 + LVGL 8.2，用户确认实测上板；三件套=IAP BootLoader + 主固件 + PC SDL 模拟器）：技能首个 F411 样本 + 首个 STOP 低功耗实测 + 首个 LVGL/智能手表 + 首个 IAP 双固件升级
- 新增 references/smartwatch-lvgl-lp-hal.md（10 节）：三件套结构与外设资源表（HSI 100MHz 无晶振省 BOM/SPI1 50MHz 模式 3/RTC WakeUp 2048Hz×2000/主电源自锁 PA3/外部看狗 PB1+PB2/KT6328 外设电源开关）、IAP 双区设计（Boot sector0~1/FLAG sector2/APP 0x0800C000、APP FLAG 掉电安全序、跳转五件套、Ymoden 失败码）、13 任务表（优先级/栈/职责）、低功耗链核心（两级休眠/STOP 序列 vTaskSuspendAll+停外狗+关 TICKINT、醒后恢复 TICKINT+重配时钟+ResumeAll、醒-查-再睡、唤醒源表五路、传感器按页唤醒省电矩阵）、LVGL 集成（自适应节拍 lv_task_handler 返回值 clamp/页面栈 PageManager/HW_USE 硬件抽象 PC 同源/DMA flush+SPI BSY 等待）、ST7789 240×280 offset=20+IPS 反色、CST816 软 I2C 对象化、电源管理（自锁/11 段电池曲线/充电内阻 0.128Ω 修正）、抬腕/翻腕手势链、bug 清单 8 条、validator 记录+生成检查单 10 条
- known-pitfalls.md 新增坑 63（位运算 | 与算术 + 优先级：CST816 `Y=((DAT[2]&0x0F)<<8)|DAT[3]+OFFSET` 实算成 |(DAT[3]+OFFSET)，OFFSET=0 掩盖）/64（IAP 双区 VTOR 与 Keil IROM1 必须同步，只改一头→APP 覆盖 Boot 变砖或跳转 HardFault）/65（FreeRTOS 进 STOP 三件套：漏关 TICKINT 睡不着、醒后不重跑 SystemClock_Config 全系统降频乱套；IWDG 停不掉→低功耗产品用外狗 GPIO 喂）/66（运行期 malloc/free 订阅链表：heap_4 碎片+非线程安全，正解静态数组+计数）
- validate_generated.py 新增 `--density f4`：F4 向量集（TIM1_BRK_TIM9/TIM1_UP_TIM10/TIM1_TRG_COM_TIM11 三合一、DMA1/2_Stream0~7、RTC_WKUP/OTG/ETH 等 ~80 向量）；首版漏 DMA2_Stream6/7（OV-Watch USART1_TX 在 Stream7）补齐后干净。75 文件（去 IAP 重复 BSP）5 VIOLATION=4 真 1 误（pubsub malloc×2/lcd_ready_cb/HardInt_receive_str 非 volatile；iic_hal 跨文件时钟误报）；回归 bad_sample/模板不变
- 新能力声明：低功耗可穿戴（STOP 休眠/电池管理/抬腕手势/LVGL UI/IAP OTA）生成与审查基准；F411 域实测；validator F4 向量支持
- README 跨家族 F4 行按用户点名更新：F407 机器人节点与 F411 智能手表均已上板
- 注：本轮仅 commit+push 上库，不打 tag 不发 Release（用户要求不发行公开版本）

## v0.9.5 多节点机器人+FOC 沉淀（不发版：仅代码上库，无 tag/Release）

- 来源：D:\stm32project\New_rtos版本\New_rtos版本\freertos\（7 个 Keil 工程：遥控 F103+RTOS / 底盘 F407+RTOS / 云台 F407+RTOS（01 镜像）/ 灯条 F105 裸机 / 发射 F103+RTOS / pitch_4310 + yaw_4310 F105XC 裸机 FOC；正点原子 atk HAL 模板家族，Output 均有产物=已编译，上板状态部分未知）：技能首个多节点协同系统 + 首个 F407+F105 组网 + 首个 FOC 工程样本
- 新增 references/multi-node-robot-rtos-hal.md（6 节）：NRF 五节点同地址同信道+EN_AA 广播拓扑与 ACK 冲突边界、全系统 20 字节帧协议表（[0]0x55 帧头/按键位图/编码器 int8/摇杆 float×100 拆 int16/IMU 角/PID 输出/[19]0xff，环形滑窗同步无 CRC）、节点画像与任务划分（遥控四任务/底盘 BMI055→Mahony 1kHz→双 PID→全向轮运动学→TIM8 四路/云台镜像/灯条裸机 WS2812/发射 Biu）、FreeRTOS 模式（start_task 自杀死码/vTaskDelay vs DelayUntil/115200 下 20B≈1.7ms>1ms 周期过载）、validator 记录、生成检查单 8 条
- 新增 references/foc-motor-hal.md（9 节）：AS5600+TIM1 25kHz 中心对齐信号链、SVPWM 六扇区表（Uout 限 0.577/T1T2 正弦公式/T0/2）、上电校零四步（Uq=2.5 开环 500 步拖动→锁 3π/2→读零电角）、三环 PID 梯形积分+SysTick VAL 差分 Ts、六闭环组合、低通 α=Tf/(Tf+Ts)、相电流采样（0.01Ω×50→2A/V、1000 次校零、简化 Clarke、无中点同步）、单位混乱实录（count/度/弧度三进制混用，回绕判断永不触发靠圈数跟踪兜底）、CAN 500kbps+死等邮箱、生成检查单 8 条
- known-pitfalls.md 新增坑 58（NRF 多节点同地址+EN_AA：广播拓扑配单播应答，ACK 空中碰撞靠重发掩盖）/59（HAL MspInit 强符号一处定义只覆盖部分定时器：Biu.c TIM2/TIM3 时钟无声缺失，真硬件 bug，validator 抓到）/60（FreeRTOS 任务模板复制粘贴：三任务共用一个句柄+start_task vTaskDelete 后 taskEXIT_CRITICAL 死码）/61（FOC 互补 PWM 无死区无刹车：BDTR 全 0，分立半桥直通风险，正解 HAL_TIMEx_ConfigBreakDeadTime 0.5~1µs+MOE）/62（角度单位三进制混用：count/度/弧度链上打架，接口统一 SI+边界单次转换规矩）
- validator：34 文件（F4 用 --density hd）3 FAIL 6 VIOLATION 全真实（N04_Biu.c TIM 时钟缺失真 bug/N03_uart1 ISR 内 printf+非 volatile ×4/N02_timer ISR 访问 htim2），31 文件 PASS 零误报；WARNING 两类（printf 重定向跨文件 6 处误报级+NRF 宏时钟正确降级），本轮无规则改动
- 新能力声明：多机协同机器人（NRF 组网/帧协议/多节点任务划分）与 FOC 电机控制（SVPWM/校零/三环）生成与审查基准
- 注：本轮仅 commit+push 上库，不打 tag 不发 Release（用户要求不发行公开版本）

## v0.9.4 300W 加热台温控器沉淀（不发版：仅代码上库，无 tag/Release）

- 来源：D:\stm32project\源代码_241102（IAR EWARM F103C6T6 低密度，HSI 无晶振 64MHz，已编译，上板状态未知；oshwhub 开源 300W 220V 加热台）：技能首个 IAR 工程 + 首个 LD 密度 + 首个 HSI 方案 + 首个 WFI 低功耗主循环样本
- 新增 references/heater-temp-control-spl.md：事件驱动+WFI 架构、HSI/2×16=64MHz 完整时钟序列与"换时钟源连锁重算"清单、MAX6675 位拆 SPI（BRR/BSRR 宏）+去极值滤波、位置式 PID（maxIntegral=(100-kp)/ki 注释整定推导）+秒级低频 PWM 三保险、Flash 0x08007800 追加式磨损均衡（12B×84 条/页）+掉电安全缺口、ST7735S 160×80 长条屏（LCD_LINE_OFFSET=24）+pageLoad[5][5] 页面×按键函数指针表+双级光标菜单、IAR #pragma optimize=low 与 Keil 移植差异、bug 清单 8 条、生成检查单 10 条
- known-pitfalls.md 新增坑 55（HSI 改频后时基全按 72MHz 遗留：TIM1 1.125s/TIM2 1.1875s/SPI 32MHz，能跑靠热惯性）/56（去极值均值滤波除数 N 而非 N−2 → 读数×0.6 + 热电偶开路 0xff=255℃ 无停机处理，双隐患安全级）/57（Flash 参数先擦后写掉电窗口+半条记录校验不全读垃圾）
- validator：8 用户文件 1 VIOLATION 3 WARNING 全真实零误报（EXTI 内 delay_ms 去抖/HSI-PLL 就绪忙等/SPI TXE 忙等），LD 向量与默认 md 表兼容，本轮无规则改动
- 新能力声明：温控/低速执行器类（传感滤波+PID+低频 PWM+参数掉电保存）生成与审查基准；IAR 工程读码与移植基准；F103 低密度（C6T6）域实测
- 注：本轮仅 commit+push 上库，不打 tag 不发 Release（用户要求不发行公开版本）

## v0.9.3 DDS 电子琴+FFT 频谱仪沉淀（不发版：仅代码上库，无 tag/Release）

- 来源：D:\stm32project\pengzhongxin（STM32F103VCT6 LQFP100 HD 密度，CubeMX 6.7.0 + FW_F1 1.8.4，已编译未上板）：DDS 电子琴（七音阶正弦发生）+ 音频 FFT 频谱仪（20 段柱状图）+ AD8402 数字电位器音量 + ILI9325 FSMC 屏
- 新增 references/audio-dds-fft-hal.md：双定时器触发信号链架构（TIM2 TRGO→DAC 波表 DMA CIRCULAR / TIM3 TRGO→ADC 批采样 DMA NORMAL——模式对调是首错）、七音 PSC 表与误差分析（<0.3% 音分足够）、变频三行法（停-改 PSC-跑，对照工程里 EXTI 回调重跑 MX_TIM2_Init+Start_DMA 全家桶的反面教材）、CMSIS-DSP 1024 点 CFFT 链（arm_cfft_sR_f32 预生成实例/裁剪建议/bin=Fs/N）、峰值保持+缓降频谱 UI、AD8402 协议（2bit 地址+8bit 数据、双通道同写、上电静音）、ILI9325 FSMC 增量（A16→0x20000 半字换算实例、读 GRAM 逐像素 SetPos+dummy read、0x22 读写复用）、CubeMX #if 0 生成体改造法风险、bug 清单 8 条（频段标尺 1.87 倍偏移/scale 死旋钮/while 死等松手/写越 region 依赖覆盖/489KB 图片 vs 256K Flash 疑点）、生成检查单 10 条
- known-pitfalls.md 新增坑 52（采样率注释自欺：CubeMX Prescaler 域是寄存器值非分频比，PSC=72 实为 73 分频，注释 10kHz 实际 5.48kHz，FFT 频段标尺连锁偏移 1.87 倍）/53（EXTI 回调重跑 MX_xxx_Init+Start_DMA 全家桶：ISR 跑 Init 级 API，正解三行停-改-跑）/54（CubeMX 允许 ADC Continuous 与 ExternalTrig 并存：F1 外部触发优先 Continuous 无效，读代码易误判采样率来源）
- validator：`--density hd` 参数首次真实工程使用（F103xE 的 DMA2_Channel3_IRQHandler 在默认 MD 向量表报未知向量误报，带密度参数后消失）；11 文件 2 VIOLATION 全真实（main.c psc/scale 被 EXTI 回调访问非 volatile）零误报，本轮无规则改动
- 新能力声明：音频/信号处理类（DAC 波表+ADC 触发采样+CMSIS-DSP 频谱）生成与审查基准；F1 高密度（HD）向量域实测
- 注：本轮仅 commit+push 上库，不打 tag 不发 Release（用户要求不发行公开版本）

## v0.9.2 两轮平衡小车沉淀（不发版：仅代码上库，无 tag/Release）

- 来源：D:\stm32project\STM32平衡小车测试2（F103C8 SPL，已上板跑通）：江协布局 + 正点原子串口/MPU 底座 + 平衡小车之家三环结构
- 新增 references/balance-car-spl.md：MPU6050 INT 事件驱动控制节拍（EXTI9_5 当 10ms 节拍源，与四轴 TIM1 时间片两范式对照）、直立 PD+速度 PI（低通/积分限幅/摔倒清积分）+转向环三环并联合成（速度环输出×Vertical_Kp 折算 PWM 域——与四轴串级结构差异）、实测参数组（10ms：540/1.8、0.3/0.0015、40/0）、双端引脚全表（TIM1 PWM 10kHz MOE/双编码器 TIM3+TIM4/SR04+TIM2/USART1+USART2）、现场妥协实录（右编码器接触不良→Encoder_Right=Encoder_Left 单编码器跑双轮、SR04 量程 25cm 截断）、安全链对比（摔倒保护✅/失联保护❌ 蓝牙锁存无超时）、bug 清单 8 条、生成检查单 6 条
- known-pitfalls.md 新增坑 49（NVIC 分组位置敏感：唯一一次 Group_3 设置在 BT04_Init 而非 main 开头，先编码后换组优先级被重新解释——validator 盲区记录）/50（哑中断对：TIM_ITConfig 开源 NVIC_Init 缺失 + TIM4 ISR 内查 TIM3，双 bug 互抵成死码）/51（调参旋钮死参数三连：Med_Angle 传参被忽略/Turn_Kd 双分支同值/注释参数组未生效）
- validator：15 用户文件 9 VIOLATION 全真实零误报（BT04 Res/Control 五变量/Usart printf-in-ISR+RX 缓冲），本轮无规则改动；人工另发现 5 处静态检查盲区 bug（死参数/查错定时器/NVIC 顺序），边界记录入文档 §8
- 新能力声明：平衡车类（直立/速度/转向三环+编码器测速+H 桥双电机）生成与审查基准
- 注：本轮仅 commit+push 上库，不打 tag 不发 Release（用户要求不发行公开版本）

## v0.9 显示与存储外设全库沉淀（HAL_Driver_Lib 深读）

- 来源：D:\stm32project\HAL_Driver_Lib（Mculover666/HAL_Driver_Lib 本机镜像，BSD-3）：37 个用户文件转码读码（GBK 16 个），覆盖 LCD 四总线（SPI ST7789/FSMC/FMC/LTDC）、SDRAM、QSPI、W25Q64、W5500、DW1000、传感器组
- 新增 references/display-storage-hal.md：LCD 四总线选型总览表（屏内 GRAM vs 帧缓冲两套 API 形态）、ST7789 函数指针移植表与性能实测（HAL 单字节 632ms→寄存器直写 30ms=20 倍，DR 8 位访问）、FMC/FSMC 地址映射（LCD->lcd_reg/lcd_ram）与 MPU NOT-Cacheable 配置、LTDC+DMA2D 寄存器级 R2M/M2M 序列、W9825G6KH 六步初始化与刷新率公式（HCLK vs SDCLK 差）、QSPI 全参数化命令抽象+DLR、GB2312 字模偏移公式、实测 bug 清单 10 条、生成检查单 7 条
- hal-driver-patterns.md 增补：§6 传感器读数范式（SGP30 CRC8 poly 0x31/前 15s 400ppm、HTS221 出厂校准线性插值+独立变量合成规矩、DS18B20 时序常量、HC-SR04 对象化）、§7 通信协议栈移植层范式（W5500 ioLibrary 八回调出网模板、DW1000 头/体双缓冲+PRIMASK 临界区+SPI 变速）
- known-pitfalls.md 新增坑 47（switch 缺 break 贯穿家族：W25QXX ReadSR/字号选择三处同款复制扩散，特征"能跑但特定分支坏"）/48（多组寄存器读入共用小缓冲未及时合成，HTS221 T0_out 被覆盖+读栈垃圾）
- validate_generated.py 时钟规则增强：识别宏封装时钟（`[A-Z_]*CLK*()` 调用存在时 VIOLATION 降 WARNING 请人工核对宏体）——单文件分析看不见宏展开的处理原则。本库 23 文件：21 PASS、led_drv.c 修复后 PASS（0V1W）、dw1000.c 真 VIOLATION（时钟在 main.c，引用时注明依赖）
- 新能力声明：LCD/存储外设（四总线/SDRAM/QSPI）驱动生成与第三方驱动审查基准

## v0.8 四轴遥控/飞控双机系统（2.4G 双 F103C8T6 实测工程）

- 来源：D:\stm32project\遥控代码 与 D:\stm32project\飞控代码（已上板飞行的毕业设计级工程：TIM1 1ms 时间片调度 + NRF24L01 双向链路 + MPU6050 DMP + 串级 PID + X 型混控 + 遥控在线调参）
- 新增 references/quad-drone-spl.md：双端完整引脚表、时间片调度模型（`>N` 清零周期=N+1ms）、NRF24L01 软件 SPI + Enhanced ShockBurst 双向链路（9 字节帧协议表、浮点两字节定点编码、心跳双窗失联判定）、串级 PID 工程细节（积分分离/反向计算抗饱和/油门门限清积分/Ki 除零保护/外环 D 用 Gyro 阻尼）、X 型混控公式与安全链（上电双保险/Lock+connect_protect+低压三条件门）、遥控 5 页菜单调参 UI、同类系统生成检查单 6 条
- known-pitfalls.md 新增坑 44（控制环进 ISR+全工程 0 volatile：M3 对齐 32 位原子性掩护下"能飞但不规范"）/45（无线 Send 死等 IRQ 无超时，最坏 4ms 贴 5ms 节拍）/46（注释集体漂移+三处死码：开源工程以代码为准）
- validate_generated.py 修复误报：函数名含 IRQ 即按向量校验 → 改为仅 `_IRQHandler` 后缀进向量校验、其余含 IRQ 名字须为已知向量真前缀（截断拼写）才算疑似向量；回归 bad_sample 10 违规不变、模板 PASS 不变、WWDG_IRQHandle 截断用例仍捕获。本工程 23 文件全 PASS
- 新能力声明：遥控/飞控双机系统（无线链路+串级 PID+混控+安全链）生成与审查基准

## v0.7 裸机强实时库移植范式（CoreScribe F407 实测）

- 来源：Hui404/CoreScribe（GitHub，CoreXY 写字机：F407VET6 + GRBL（AVR→STM32 移植）+ FreeRTOS V10.4.3 + LVGL V8.3 + TMC2209 + FSMC 触摸屏，自研 MIT/GRBL GPL-3.0 双许可）。精准下载 81 文件（跳过官方 HAL/FreeRTOS/LVGL 源码、CAD、Debug 编译产物、78MB 上位机 exe）
- 新增 references/grbl-port-f407.md：移植范式知识——「中断 vs 主循环」职责表方法论、GRBL 三定时器移植（TIM2 ARR 动态改变频 + TIM3 10µs 脉宽 + TIM4 舵机）、cli/sei→PRIMASK（main.h:39）vs BASEPRI 取舍、`__get_IPSR()`+pending 延后执行中断安全化（st_go_idle 正面范式）、protocol_background_slice 运动态每 5ms 让步点、HAL_UART_IRQHandler 与手写 RXNE 共存机制（RxState==BUSY_RX 才消费 DR）、LVGL V8.3 集成三件套（LV_TICK_CUSTOM=1 取 xTaskGetTickCount/port 在任务里 init/timer_handler 返回值即休眠）、DWT 延时调度器感知双模、AT24C64 软 I2C + Acknowledge Polling、移植检查单 10 条
- known-pitfalls.md 新增坑 42（HAL 与手写收发共存的条件）、43（裸机协作死循环进 RTOS 需插让步点，SLEEP 饿死案例）
- validator 对 CoreScribe 七核心文件全 PASS 0/0（作者按 RTOS 规范改写过：ISR 置标志、EXTI 不调 RTOS API——跨文件共享变量的 volatile 检查仍是单文件启发式的已知边界）
- SKILL.md 工作流步骤 0 加「移植场景」路由；资源表、README 文件树/能力行同步
- 新能力声明：裸机库（GRBL 类）→ STM32+RTOS 移植方法论

## v0.6.3 GSM 短信报警（火灾远程报警工程实测）

- 来源：D:\stm32\基于 GSM模块的STM32 火灾远程报警系统设计\实物代码（F103 SPL：DS18B20 + ADC 烟雾/火焰 + OLED + 蜂鸣器，USART1 9600 发 AT 短信）
- 新增 references/gsm-at-sms.md：硬件连接与 2A 供电坑、上电注网自检序列（AT/CPIN/CSQ/CREG）、Text 短信序列（CSCS/CMGF/CMGS 的 `>` 提示符/0x1A/+CMGS 30~60s 超时）、回读+超时代码范式（禁盲等）、报警节流三件套（锁存/冷却/重发升级）、阈值方向与极性、生成检查单 9 条
- peripheral-recipes.md 新增 §14 传感器阈值报警架构（滞回/本地保底/远程通知分离）
- known-pitfalls.md 新增坑 38（NVIC USART2_IRQn 配 USART1 外设→中断静默失效，实测 Serial.c）/39（反向换算后比较方向未翻转）/40（蜂鸣器初始化寄生在 AD.c）/41（锁存无重发+AT 盲等不回读）
- validator：main.c 0/0；Serial.c 2 违规（Serial_RxData/RxFlag 非 volatile——Health_watch 同款复现）1 警告；AD.c 3 警告（校准/EOC 忙等）——均为真实提示，未改动用户工程
- 未上板：AT 序列行为以模块实测为准（已声明）

## v0.6.2 F4 跨家族起步（F407VET6 工程实测）

- 来源：D:\STM32CubeMX\text3（F407VET6 LQFP100，CubeMX + MDK-ARM，168MHz 骨架：UART4 PA0/PA1、TIM2 CH1、按键/LED 引脚；业务代码待写）
- 新增 references/f4-family-notes.md：时钟树 168MHz 实测模板（M=8/N=336/P=2/Q，VCO 输入 1MHz 检查锚）、F1→F4 差异对照表（TIM2/TIM5 32 位、FLASH_LATENCY_5、PWR Scale1、APB1 42/Tim84、FPU、GPIO 速度档语义）、换轨清单（不变的 CubeMX 布局/USER CODE/回调纪律）、text3 引脚快照、F4 待办（上板实测/PWM 配方/printf 重定向/F4+FreeRTOS/FPU 选项）
- 状态：工程文件级实测 + validator 三文件 0/0（F4 零误报）；未上板未编译——运行时坑待补
- SKILL.md 能力行同步：F4 从「按 HAL 轨生成并声明未实测」升级为「有起步笔记基准」；F7/H7/G0/G4/L4 仍按未实测声明

## v0.6.1 波形发生器与 TFT-LCD（实验九工程实测）

- 来源：D:\stm32project\嵌入式实验九2（F103 大容量 HD + FSMC ILI9341 240×320 + DAC/ADC 回环波形实验，"Nemo M3S" 板）
- 新增 references/fsmc-lcd-ili9341.md：FSMC 地址译码原理（NE→Bank 基址、RS 接 A10→bit11）、引脚全表、SPL 初始化模板（时序 0x0F/0x0F 宁慢勿快）、All-4-NE 兼容探测技巧、ILI9341/9328 双驱动与 0xD3 读 ID（先空读）、窗口绘图 API 约定、RGB565 R/B 硬件交换、坑 6 条
- peripheral-recipes.md 新增 §12 DAC 配方（HD/XL，无触发直写+回环自测）与 §13 定时器节拍波形发生器+示波器信号链架构（ISR 产数据/LCD 只在主循环刷/环形缓冲降采样/状态机集中改参/`_Callback` 转发命名）
- stm32-stdperiph-api.md 新增 §11 DAC、§12 FSMC 速查段
- known-pitfalls.md 新增坑 34（游离重复文件以 .uvprojx 为准）/35（#include 大小写）/36（注释二次编码乱码）/37（头注释引脚漂移）
- validate_generated.py：`*_Callback` 后缀豁免向量名校验（it.c 转发模式误报根除；中断纪律仍由 is_isr_context 的 Callback 分支覆盖）；回归 6 自测样本不变，实验九 main.c 1 误报清零（余 3 条忙等 WARNING 为真实提示）
- 新能力声明：DAC、FSMC+TFT（HD/XL）、波形发生器信号链架构

## v0.6 现场可靠性沉淀（避坑手册消化）

- 来源：用户整理《STM32实战避坑手册_HAL与FreeRTOS》v1.0（F1/F4/H7、HAL v1.12–1.18、FreeRTOS V7.5+，15 类高频故障）
- 新增 references/hal-freertos-field-guide.md（13 节增量，与既有文档去重后收录）：__HAL_LOCK 全解（回调续接重入/HAL_BUSY 检查纪律）、阻塞收发时间成本表、HAL vs SPL 开销实测与同外设 HAL/LL 混用禁止、启动三处隐性卡死（uwTick 排查第一原则）、临界区分层（禁 __disable_irq）、Mutex 优先级继承 vs 二值信号量（configUSE_PRIORITY_INHERITANCE 不存在）、任务栈 64B 固定开销与高水位流程、堆预算清单、落地顺序六步（先立规矩再跑业务）、D-Cache+DMA（F7/H7 预埋）、低功耗坑（待机电流 75 倍案例）、FreeRTOSConfig 最小配置集+configASSERT、常见误解对照表
- 新增 references/symptom-quickref.md：14 条症状→根因反查表（映射到技能内文档）+ 三条排查原则——补上「从现象出发」的检索维度
- known-pitfalls.md 追加坑 31（__HAL_LOCK 重入）/32（二值信号量互斥→优先级反转）/33（同外设 HAL/LL 混用）
- SKILL.md 工作流加步骤 0（故障排查路由：死机/挂死类问题先查症状速查表）；资源表、README、能力行同步
- 剩余待办：HAL 外设配方（UART DMA/TIM PWM/ADC DMA 的 CubeMX 配置细节）、F4 跨家族扩展（待硬件落实）

## v0.5.4 HAL+FreeRTOS 完整集成（text2 实测，四轨集齐）

- 实测工程：D:\STM32CubeMX\text2（F103C8T6 + FW_F1 V1.8.7 + CMSIS_V1 + 时基 TIM2）；validator 四文件（main/freertos/timebase_tim/it.c）0 违规 0 警告——混合轨零误报
- 新增 references/freertos-hal-integration.md：CubeMX 配置路径、生成文件地图（时基回调在 main.c USER CODE、HAL_InitTick 重写在 timebase_tim.c、任务创建 V1 在 main.c）、tick 数据流、三宏与时基选择联动（SysTick 宏注释机制）、CMSIS V1↔V2 API 对照、RTOS heap(3072) 与 C 库堆(0x200) 双堆模型、任务/中断纪律、手写集成清单 7 步
- ROADMAP 待办「HAL + FreeRTOS 完整集成文档」完成；四轨（裸机 SPL/SPL+RTOS/裸机 HAL/HAL+RTOS）全部有实测基准
- 剩余待办：HAL 外设配方（UART DMA/TIM PWM/ADC DMA 的 CubeMX 配置细节）、F4 跨家族扩展（用户意向待硬件落实）

## v0.5.3 HAL 第三方驱动范式（HAL_Driver_Lib 基准）

- 新增 references/hal-driver-patterns.md：以 Mculover666/HAL_Driver_Lib（BSD-3，本机 D:\stm32project\HAL_Driver_Lib）18 驱动为基准，提炼 HAL 传感器/存储驱动通用写法——三层分离（static 移植层/协议层/API 层）、句柄注入两式、I2C 命令型与存储型时序、SPI+CS 接口收敛、DWT 微秒延时与 HAL_InitTick 时基迁移（裸机释放 SysTick / RTOS 双时基无冲突）、OLED 与江协版对照、命名流派与错误码约定、生成检查单 7 条
- 发现并沉淀第三方驱动真 bug：OLED_Set_Pos 列低地址 `|0x01` 应为 `|0x00`（坑 30）——引用第三方驱动必须对照手册审查
- 本地参考库：D:\stm32project\HAL_Driver_Lib（生成 HAL 驱动代码时可对照其写法）

## v0.5.2 OLED（SSD1306）驱动沉淀

- [x] 用户要求沉淀 OLED 代码；定位基准=江协科技例程（本机 230 个 OLED 文件溯源：4 针 I2C 版为正本，SPI 版 7940B 为变体；Health_watch OLED_I2C.c 与智慧农业 oled.c 为另两套实现，仅记录家族不混编）
- [x] references/oled-ssd1306.md：引脚表（软件 I2C PB8/PB9 开漏 OD、SPI 五线 PB12~15+PA8 推挽）、显存模型（8 页×128 列、字节竖排 D0 在上、8x16 字符=2 页 8 列→4 行×16 列）、I2C 协议（写地址 0x78、控制字节 0x00/0x40、免 ACK 原理）、SPI 五线时序（DC 命令/数据、RES 复位脉冲）、初始化命令表（充电泵 0x8D=0x14 最常见不亮根因）、江协风格 API 约定（8 函数签名、Length 前导零）、移植清单（换脚/HAL 对照/硬件 I2C/RTOS 阻塞刷屏 40~80ms 禁 ISR）、坑 7 条（含字模必须 const 否则 1.5KB 白吃 RAM）
- [x] SKILL.md 资源表、README 文件树/能力行同步

## v0.5.1 开源工程审查回归（Health_watch SPL 传感器工程）

- [x] validator 修复 3 处：①NVIC 分组检查分级——main 所在文件用了 NVIC_Init 却无分组=VIOLATION，子文件降 WARNING（提示分组常集中在 main 文件）；②时钟顺序检查改「函数内比较」——方向切换等辅助函数排在 init 前导致的文件级误报根除（Health_watch iic.c/ds1302.c 教训）；③厂商库目录自动跳过（SKIP_DIR_PARTS 含 Libraries/StdPeriph/CMSIS/HAL_Driver/Middlewares，输出跳过计数）——智慧农业 SPL 库源码 8 条误报根除
- [x] 回归：六自测样本不变（10/4/4 违规 FAIL，三模板 PASS）；智慧农业 22 应用文件 0 违规 7 警告 PASS（跳过 25 库文件）；Health_watch User 16 文件 2 违规 9 警告 FAIL——真发现=usart1.c:97 ISR 访问非 volatile RxCounter/Usart1RecBuf ×2，时钟/NVIC 误报清零
- [x] known-pitfalls.md 追加 27~29：混合编码（UTF-8 与 GBK 同工程/同文件混存，含本技能自身文件踩坑案例）、全工程未配 NVIC 分组（靠复位默认运行）、接手开源工程审查套路（validator --dir 全扫 + 三类高发真问题）
- [x] known-pitfalls.md 编码修复：UTF-8 主体 + GBK 尾部（历史追加 encoding 不一致造成）→ 统一 UTF-8；追加前一律先探测原编码
- [x] peripheral-recipes.md §11 传感器/总线驱动模式小抄：软件 I2C 骨架（五函数+方向切换）、DS18B20 单总线时序与关中断、DS1302 三线 BCD/WP、OLED 硬件 I2C1、第三方驱动接入检查点

## v0.5 HAL 轨起步（进行中）

- [x] 用户环境确认：F103C8T6 不变；CubeMX（MDK-ARM）生成工程 + Keil 编程；HAL 固件包版本未提供，按版本区间沉淀、以实际编译为准
- [x] references/hal-basics.md：时钟锚定、CubeMX 要点、USER CODE 区纪律、SPL→HAL 句柄模型对照、回调=中断上下文范式、validator HAL 规则、F1 起步坑 6 条、HAL+FreeRTOS 两条铁律
- [x] templates/main_hal.c：裸机 HAL 骨架（PC13 + USART1，MspInit 集中时钟/引脚，CubeMX 结构对照 + 手写起点），validate 0 违规 0 警告 PASS
- [x] validate_generated.py HAL 支持：HAL 工程识别、`__HAL_RCC_xxx_CLK_ENABLE` 时钟宏、回调按 ISR 纪律检查（含 HAL_Delay→VIOLATION）、Error_Handler 豁免、外设初始化模式兼容 HAL_ 前缀、RTOS+HAL 时基确认提示
- [x] tests/bad_sample_hal.c：4 违规 FAIL；六样本回归全过（10/4/4 违规，三模板 PASS）
- [x] SKILL.md 升级为四轨路由（裸机 SPL / SPL+FreeRTOS / 裸机 HAL / HAL+FreeRTOS）
- [ ] HAL 外设配方（HAL 版 recipes：UART IT/DMA 收发、TIM PWM、ADC 校准+DMA、I2C Mem 读写、SPI+CS）
- [ ] HAL + FreeRTOS 完整集成文档（CubeMX FreeRTOS 中间件、时基 TIM 细则、osDelay 范式、heap/栈预算）
- [x] HAL 真实工程回归：text1 最小工程（CubeMX 6.18.1 / FW_F1 V1.8.7 / MDK-ARM V5.32，F103C8T6，GPIO+SWD，已编译）——validator 三文件 0 违规 0 警告 PASS；实测沉淀：.ioc 配置读法、启动文件 startup_stm32f103xb.s 命名、MspInit 集中在 stm32f1xx_hal_msp.c、函数内 USER CODE 区（hal-basics §2/§3 + 坑 25/26）

## v0.4.1 真实工程回归（智慧农业 F103C8 SPL）

- [x] 用户真实工程（44 文件 Keil 工程，SPL + 多模块）全量跑 validate_generated.py：修复前 13 违规/11 警告 → 定性为 3 类误报 + 若干真发现
- [x] 检查器修复 4 处：①时钟检查容忍宏封装（全文件无任何 RCC_...PeriphClockCmd 才报 VIOLATION，AFIO 缺字样降为 WARNING）；②`extern` 声明不再按本文件非 volatile 全局上报；③Fault Handler 的常量 `while(1)` 死循环豁免；④带参 `xxHandler(USART_TypeDef*)` 普通函数不再误判为中断向量（is_isr 增加 params 判定）
- [x] 回归：四自测样本结果不变（坏样本仍 FAIL、模板仍 PASS）；用户工程 0 违规/7 警告 PASS，剩余警告均为真实纪律提示（等待无超时）
- [x] known-pitfalls.md 追加 17~24 条（GBK 编码、vsprintf 无界、__align(8) 专属、共享结构体撕裂、Handler 命名误认、ISR 业务函数+清标志顺序、HAL shim、DHT11 采样间隔）
- [x] examples/blink_uart_demo：用户验证"能成功运行"（未上板演示）；状态=编译运行通过，上板验证待定

## v0.4 SPL + FreeRTOS 组合

- [x] references/freertos-spl-integration.md：用户侧内核文件清单与放置、向量接管三宏、Group_4/MAX_SYSCALL 优先级红线、FromISR 范式、20K RAM 内存预算、与裸机模板差异清单、RTOS 特有坑 8 条
- [x] templates/FreeRTOSConfig.h：F103 中密度配置模板（Kernel 10.x~11.x，heap_4 ≤10K，栈溢出/堆耗尽钩子必开，断言宏）
- [x] templates/main_rtos_spl.c：任务工程骨架（建任务+调度器、EXTI→任务通知 FromISR 范式、三个钩子、ISR 抢占优先级 ≥5 示范）
- [x] validate_generated.py 新增 RTOS 检查：ISR 调任务级 API（VIOLATION，附 FromISR 替代建议）、RTOS 工程 SysTick_Config（VIOLATION）、非 Group_4（WARNING）
- [x] tests/bad_sample_rtos.c：RTOS 违规自测样本；四文件回归全通过（RTOS 坏样本 FAIL / RTOS 模板 PASS / 旧样本不受影响）
- [ ] 下一站 v0.5：HAL 基础沉淀 → HAL + FreeRTOS（HAL 时基迁移到 TIM、任务内禁 HAL_Delay 两条铁律）

## v0.3 合并为单技能

- [x] 应用户要求，撤销双技能拆分：删除 `stm32-spl-codegen/` 子目录，纪律文件并入根目录（references / scripts / assets / tests）
- [x] SKILL.md 重写为"模式路由"式：快速模式（简单示例）与纪律模式（默认，validate 清零 + 坑申报 + 完整交付物）共用一套工作流与资源
- [x] 安装回归简单：一个目录 = 一个技能（name: embed）
- [x] 合并后回归测试：validate_generated.py 对 tests/bad_sample.c 报 10 项违规（FAIL），对 templates/main.c 通过（PASS）

## v0.2 阶段二：stm32-spl-codegen（工程纪律技能，独立子目录）

- [x] SKILL.md：角色定位、5 步工作流、7 条硬约束、10 项自检清单、输出格式要求
- [x] references/spl-peripheral-checklist.md：10 类外设初始化顺序清单与强制项
- [x] references/isr-and-concurrency-rules.md：ISR 标志位模式、volatile 规则、CM3 原子性与 PRIMASK 临界区、环形缓冲所有权、标志清除顺序
- [x] references/known-pitfalls.md：16 条已知坑（症状/原因/修法）
- [x] scripts/validate_generated.py：启发式静态检查（时钟先开、volatile、ISR 阻塞、等待超时、动态内存、NVIC 分组、向量名校验、重复定义；violation/warning 分级 + 退出码），已用 bad_sample 与阶段一模板双向自测
- [x] assets/spl-project-template.md：Keil 工程组织、必配项、conf.h 模板、Flash/RAM 估算、bring-up 流程
- [x] tests/bad_sample.c：故意违规样本（自测检查脚本）
- [ ] 实战打磨：随使用补充检查规则与坑位条目

## v0.1.1 当前版本

- [x] SKILL.md 工作流程 + 代码规范 + 自检清单（标准库基准）
- [x] **默认库切换为 STM32 标准外设库（StdPeriph/SPL）**；标注库支持边界（新系列无标准库）
- [x] 标准库 API 速查（GPIO/EXTI/USART/TIM/ADC/I2C/SPI/IWDG）+ 密度宏/启动文件/工程文件清单
- [x] 典型配方：点灯、按键中断、串口回显、RXNE+IDLE 不定长帧、PWM 呼吸灯、ADC 采样、I2C 读取、SPI+CS、看门狗
- [x] F103C8T6 标准库 main.c 工程骨架模板（SysTick 节拍 + 非阻塞主循环）
- [x] VS Code 单独查看模板时 #include 报错的说明（README 常见问题 + 模板头注释 + SKILL 交付物提示）

## 计划中（按使用频率优先补充）

- [ ] 常用模块驱动库（标准库版）：0.96" OLED(SSD1306)、DHT11、DS18B20、AT24C02、ESP8266 AT 指令
- [ ] 软件模拟 I2C 配方（F1 硬件 I2C 时序坑的替代方案）
- [ ] CAN、USB(CDC 虚拟串口)、RTC + BKP、低功耗(Sleep/Stop/Standby) 配方
- [ ] DMA 配方（USART DMA 发送 / ADC DMA 多通道扫描）
- [ ] 多文件工程生成（按 Keil 工程结构输出 main.c / bsp_xxx.c / xxx.h / stm32f10x_it.c）
- [ ] 编译验证：检测本机 arm-none-eabi-gcc / Keil，可用时自动编译检查
- [ ] 可选 HAL 支持（用户明确要求 HAL 工程时启用，独立 references 目录）
- [ ] 其他系列支持（F0 标准库差异、F2/F4 旧版标准库）
- [x] 简单 RTOS 模板：SPL+FreeRTOS 轨已完成（见 v0.4）；HAL+FreeRTOS 待 HAL 基础沉淀后做
- [ ] 常见坑列表持续追加（已有：JTAG 引脚释放、F1 ADC 校准、TIM1 MOE、APB1 36MHz 限制、HSE_VALUE 必须匹配晶振、RTOS SysTick 接管、ISR 非 FromISR API）
