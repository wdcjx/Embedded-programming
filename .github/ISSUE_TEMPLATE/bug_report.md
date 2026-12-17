---
name: 问题反馈
about: 生成代码不符预期 / 技能没触发 / validator 误报或漏报 / 安装问题
title: ''
labels: ''
assignees: ''
---

<!-- 中文或英文都可以。填不出来的写「不清楚」就行，别删掉那一行——这几行决定了我们能不能复现。
     一条 Issue 报一个现象。多个现象请分开提。 -->

## 1. 一句话概括

<!-- 例：F103C8T6 串口回显，validator 报 R3 非 volatile，但变量已经加了 volatile -->
<!-- 例：装了插件包后，技能没有出现在技能目录里 -->

## 2. 影响范围（勾选，可多选）

- [ ] 安装 / 更新（npx skills、DSH 技能库面板、`dsh plugin add`）
- [ ] 技能没触发（该用 embed 的时候没用上）
- [ ] 芯片 / 库 / 工程结构的判断错了（`detect_mcu_project.py`）
- [ ] 生成代码不符合预期（编译不过 / 运行不对 / 外设没工作）
- [ ] validator 误报（正确代码被判 VIOLATION）或漏报（明显违规没报）
- [ ] 交付格式问题（缺引脚分配表 / 接线表 / 交付契约 / 未编译声明）
- [ ] 危险动作或安全相关（整片擦除、解除读保护、首次上电带执行器）
- [ ] 文档错误（`references/` 里写的事实不对）
- [ ] 其它：

失败频率：[ ] 必现  [ ] 偶发  [ ] 只在我这台机器 / 这个工程

## 3. 环境

| 项 | 值 |
| --- | --- |
| embed 版本 | `SKILL.md` 的 `version`，或插件包版本 `0.16.x` |
| 安装方式 | npx skills / DSH 技能库面板 / DSH 插件包（`dsh plugin add github:wdcjx/Embedded-programming`）/ 手动放入 `~/.dsh/skills/` |
| 宿主 | DSH、Claude Code、Codex 或其它（写名称与版本） |
| 操作系统 | Windows 10/11、macOS、Linux |
| Python | `python --version` |
| Node.js（仅插件包装了） | `node --version` |
| 芯片型号 | 例：STM32F103C8T6；丝印看不清就直接写丝印 |
| 库轨 | SPL / HAL / LL，是否 FreeRTOS（及版本） |
| 工具链 | Keil MDK 版本 / arm-none-eabi-gcc 版本 / CubeMX + 固件包版本 |
| 上板状态 | 已在板子上验证 / 仅编译过 / 未编译 |

## 4. 工程事实（改造既有工程时）

<!-- 把检测器输出原样贴出来（整段贴，不要只贴结论行）： -->

```
python scripts/detect_mcu_project.py <工程目录>
```

<!-- 输出贴这里。检测器本身报错的话，把完整 traceback 也贴上。 -->

## 5. 怎么复现

1.
2.
3.

期望：
实际：

<!-- 最近改过什么？此前能正常工作的话，是哪一步之后坏的（升级了技能？改了芯片 / 库 / 时钟？） -->

## 6. 生成的代码与 validator 输出

<!--
- 粘贴你用的原始需求（保持原话，不要改写）
- 粘贴生成的关键文件（main.c / 外设初始化 / ISR 等）
- validator 必须用工程级调用方式：一次传齐全部应用 .c 文件，不要分目录各跑一次（坑 110）
- 贴完整输出：包含每条 [VIOLATION] 行和结尾的 违规/警告/结果 统计
-->

```
python scripts/validate_generated.py --dir <工程目录> --density md|hd|xl|f4|l0
```

## 7. 已试过什么（勾选已做的）

- [ ] 查过 `references/known-pitfalls.md`（命中哪几条坑：）
- [ ] 查过 `references/symptom-quickref.md`
- [ ] 按 `SKILL.md` 交付契约逐条核对过
- [ ] 更新过技能（`npx skills update embed`，或重装插件包）
- [ ] 新开一个会话重试过
- [ ] 最小化：去掉无关外设 / 文件后仍能复现
- [ ] 其它：

## 8. 其它线索

<!-- 按需写，没有就删掉这段：
- `SKILL.md` 实际路径、技能是否被正确加载
- 工程目录里有没有 .ioc、Keil/IAR/CMake 工程文件
- 怀疑是哪个已知坑号
- 报错 / 日志 / 截图
-->

## 9. 提交前确认

- [ ] 上面的输出 / 代码是**原样**粘贴的（没裁剪、没只挑报错行）
- [ ] 搜索过现有 Issue，没有重复
- [ ] 不含密钥、令牌、个人隐私
