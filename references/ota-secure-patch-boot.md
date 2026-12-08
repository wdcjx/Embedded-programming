# OTA 安全差分启动参考：stm32-secure-patching-bootloader 设计拆解

> 来源：firmwaremodules（VitorBoss 镜像）stm32-secure-patching-bootloader v1.3.0（Apache/MIT 双许可）。
> **性质：第三方设计参考，非上板实测**。bootloader 本体为预编译 .bin 闭源库（Libs/ 按板卡分发），可读部分是工具链（Python+shell）、应用接口头、链接器布局——本篇拆的就是这三块。
> 何时读：用户要求 OTA 升级、差分升级（delta patch）、固件签名/加密、防回滚、双 slot 备份区设计、安全启动时。

## 1. 总体架构（为什么它和技能库其它 IAP 样本不同）

```
0x08000000 ┌──────────────── bootloader 40~80KB（预编译 .bin，含密码引擎）
           │  前部：代码+每板 API 地址表          ┐
0x08000200+ │  0x200 偏移处起：用户个性化区       ├─ 密钥/个性化注入点
           │  （AES 密钥+ECC 公钥，opcode 编码）  ┘
           ├──────────────── SLOT0 活跃区（当前固件+头部）
           ├──────────────── SLOT1 下载区（可在外部 Flash）
0x20000000 ┌──────────────── 头部 5KB SRAM（bootloader 栈+状态，应用不碰）
```

- **双 slot**：SLOT0=正在运行的固件；SLOT1=下载区（可选外部 Flash / MultiSegment 跨内外部 Flash）。更新永远写 SLOT1，校验通过后才在下次复位装进 SLOT0——运行中的固件全程安全。
- **流式 IAP**：应用运行时调用 `SE_PATCH_Data()` 把 .sfb/.sfbp 逐块喂给引擎（每次最少 1 字节，无缓冲要求），引擎落在 bootloader 的 SRAM 保留区+Flash 驱动里。
- 防回滚：镜像头里的版本号必须 ≥ 当前版本，旧版本镜像直接拒绝（`StatusCode_IMAGE_VERSION_FAILURE`）。
- 量产建议：RDP level 2（芯片级读保护）保护板上 ECC 公钥与 AES 私钥。

与技能库既有 IAP 样本的关系：OV-Watch（Ymodem+FLAG 两页跳转）、rocketpi（boot+app 双区）、坑 64/65 都是无签名最小方案；本篇是带密码学的完整方案。**生成建议分层**：用户只要断电安全的升级（教学/课设）→ OV-Watch 模式；要求签名/差分/防回滚（产品）→ 本模式（但要向用户如实声明 bootloader .bin 是预编译闭源件，需评估供应链风险）。

## 2. Flash/RAM 布局：链接器是唯一事实源

`Libs/<板卡>/stm32-secure-patching-bootloader-linker-gcc_<板卡>_v1.3.0.ld`（NUCLEO-L412KB 实例，15 行全是地址符号）：

```ld
SE_APP_GetActiveFwInfo       = 0x08007500;   /* 每板 API 入口地址表（.bin 固定） */
SE_APP_GetBootVer            = 0x0800758c;
SE_PATCH_Init                = 0x08007f54;
SE_PATCH_Data                = 0x08007fa4;
STM32_SECURE_PATCHING_BOOTLOADER_RAM_START   = 0x20001700;  /* SRAM 头部保留区 */
STM32_SECURE_PATCHING_BOOTLOADER_SLOT0_START = 0x08010000;
STM32_SECURE_PATCHING_BOOTLOADER_SLOT0_END   = 0x0801ffff;
VECTOR_SIZE = 0x00000200;                                    /* 中断向量表最大 512B */
```

应用链接器脚本 `INCLUDE` 这个文件后推导自己的区域（这是坑 64「VTOR 与 IROM 只改一头」的**正解范例**——边界全部由单一 .ld 派生，不可能两头漂移）：

```ld
INCLUDE stm32-secure-patching-bootloader-linker-gcc_<板卡>.ld
APPLI_region_intvec_start__ = SLOT0_START + VECTOR_SIZE;          /* VTOR */
APPLI_region_ROM_start      = SLOT0_START + VECTOR_SIZE + VECTOR_SIZE; /* 头部占一个 VECTOR_SIZE */
```

要点：镜像头部（§4）恰好占一个 VECTOR_SIZE，所以应用向量表=头部之后；`system_stm32xxxx.c` 的 `SCB->VTOR` 同步用同一符号。生成时给用户的接线表要注明：bootloader 区=40~80KB、SRAM 头部保留≈5KB（应用链接脚本 RAM ORIGIN 必须从 RAM_START 开始）。

## 3. 运行时 API（应用 ↔ bootloader 接口头）

`Include/stm32_secure_patching_bootloader_interface_v1.3.0.h`（467 行，MIT，可直接引用）：

**流式更新状态机**（`SE_PATCH_Stage`: IDLE→UPDATE→VERIFIED）：

| API | 语义 |
|---|---|
| `SE_PATCH_Init(status, StartInfo)` | 开始更新。StartInfo{type, rebootDelay, totalLength}；rebootDelay=IMMEDIATE(0)/NEXT(1)/COMMAND(0xFFFF) |
| `SE_PATCH_Data(status, data, len)` | 喂任意长度数据块（≥1 字节）；阻塞直到 Flash 写/擦完成 |
| `SE_PATCH_InstallAtNextReset(status)` | COMMAND 模式下手动标记「就绪安装」；不标记 bootloader 无视下载的镜像 |
| `SE_PATCH_Abort(status)` | 取消并作废已写镜像（含擦除；失败码见注释） |
| `SE_PATCH_Poll(status)` | 查进度：Status{completed, error, code, stage, accumBytes, totalBytes} |
| `SE_APP_GetActiveFwInfo` / `GetBootVer` / `GetSecureUserData` | 查活跃固件版本/大小/SHA256 tag、bootloader 版本串、OTP 区 128B 用户安全数据 |

- 27 个 `SE_PATCH_StatusCode` 枚举覆盖全失败面（版本旧/section key 不匹配/解密失败/parser 错/安装失败/外部 Flash 段错误…），生成错误报告时应照抄语义而不是自造文案。
- **线程不安全**：所有调用必须在同一上下文（RTOS 下建议单任务串行调用）。
- 版本 u32 布局：`major<<24 | minor<<8 | patch`（minor 16 位宽）——`FW_VERSION_MAJOR(x)` 等三宏直接可抄。防回滚比较就是 u32 数值比较（1.2.15 > 1.2.3 但 1.12.0 > 1.2.255 靠 minor 位宽）。

## 4. .sfb / .sfbp 镜像格式（字节级，来自 Tools/prepareimage.py）

**.sfb（全量镜像）**：

| 偏移 | 字段 | 大小 | 值 |
|---|---|---|---|
| 0 | magic | 2B | "SU" |
| 2 | protocol | u16 | 0x1 |
| 4 | IV/nonce | 16B(AES-CBC) | 每次构建随机，随头分发 |
| 20 | version | u32 | from-version（见下） |
| 24 | size | u32 | 密文长度 |
| 28 | tag | 32B | **明文**固件的 SHA256 |
| 60 | reserved | 4B | MultiSegment 时=外部段偏移 |
| 64 | signature | 64B | ECDSA P-256 对以上头的签名 |
| 88~512 | pad | 0xFF | 到 VECTOR_SIZE 偏移 |
| 512 | body | … | AES-CBC 加密的固件 bin |

关键设计：**IV 明文放在被签名的头里**——攻击者改不了 IV（签名覆盖），但可以读到（解密需要）；tag 是明文 SHA256 而不是密文 MAC，因为完整性由 ECDSA 签名+SHA256 双重保证，AES 只承担保密。

**.sfbp（差分包）**= 同样的头（version 字段填 **from 版本**）+ 目标版本安装头的**前 128B** + jdiff 差分体的 AES 密文。tag 字段=**from 固件的 SHA256**——设备端先核对本机固件 digest 与签名的 from-version 都匹配才应用；任何不匹配立即拒绝（头是被签名的，无法伪造 from 身份）。产线意义：.sfbp 只对「正在跑 v1.1.2 的设备」生效，广播错包零副作用。

## 5. 密码学与密钥工程

`Tools/keys.py`（三密钥类）：
- **ECDSA256P1**：`python-ecdsa` NIST256p，`sign(header, hashfunc=sha256)` 输出 64B raw r||s（非 DER）。公钥 64B `vk.to_string()` 注入 bootloader。
- **AES_CBC**：16B key + 16B 随机 IV；**明文必须是 16 的倍数**（否则直接 raise——工程选择了对齐约束而不是 CBC-CS2 密文窃取）；sha256(明文) 作 tag。
- **AES_GCM**（变体轨）：12B nonce，GCM digest 16B 兼作签名/加密 tag。密钥文件命名约定：路径含 `AES_CBC` 判定 CBC 否则 GCM（16 字节文件歧义消歧）。

**密钥转 opcode 存储**（`Tools/translate_key_opcode.py`，最值得学的一手）：密钥字节不走 `.data` 数组，而是编译成 ARM 机器码——`STM.W R0,{R1..Rn}`（v7M 0xE8800000|reglist）或 Thumb `STM R0!,{R1..}`（0xC000|reglist）每条指令把两个密钥字写到 R0 指向的缓冲。**效果：二进制里 grep 不到密钥连续字节**，静态扫描/逆向工具看不到任何密钥数组；密钥以代码段形式存在，运行时自解。BOOT_USER_PERSO_OFFSET=0x200+向量表偏移是每板统一的注入点（`prepareimage merge -k` 把转译后的密钥字节插进 boot.bin）。
- 生成提示：对称思想可用于任何「密钥不想在 .bin 里裸奔」的场景——把常量编进指令流比 XOR 混淆强（XOR 后仍可差分），代价是可维护性归零，只用于出厂密钥注入这种一次性场景。

## 6. postbuild 流水线（Scripts/STM32CubeIDE/postbuild.sh，504 行）

```
elf ──(objcopy)──> bin ──(elf2segbin, MultiSegment)──> bin+segoff
  transbin -k AESkey -v V7M boot_keys.bin   # 密钥1转opcode
  transbin -k ECCkey -v V7M boot_keys.bin   # 密钥2追加
  enc  -k AES -i iv -p 16 bin  .sfu         # AES-CBC 加密(16对齐)
  sha256 bin  .sign                          # 明文tag
  pack  -k ECC -r 4 -v ver -i iv -f .sfu -t .sign  app.sfb
  merge -i headerbin -s bootbin -k keys ...  BOOT_app.bin（可选合并单烧）
  jdiff patchref.bin rawbin patch.bin        # 差分（仅 from 版本存在且 ≠ 新版本）
  enc -p 16 patch.bin .sfup                  # 差分体加密
  sha256 patchref.bin signpatch              # from 固件 digest
  packpatch -k ECC -v fromver --encpatch --header  app_from_to.sfbp
```

- **git 自动版本**：`git describe --tags --always --dirty` → 正则抽 `vMAJOR.MINOR.PATCH`，中间提交数加进 PATCH（v1.2.3-12-g1a2b3c4 → 1.2.15）。没 tag 的仓库=0.0.0，postbuild 注释明确警告「不要在无 tag 时用 auto 模式」。
- PatchRef 目录约定：`Binary/PatchRef/App_v1.1.2.bin` 存历史版本原文；本次构建顺手把新 bin 拷进去当未来差分的 from。**差分链的可追溯性靠目录管理**，不是数据库。
- postbuild 末尾清中间产物（.sign/.sfu/headerbin/iv/keys）；失败时删 .elf 防止 IDE 把失败的构建当产物。
- IV 纪律（坑 102 素材）：每次构建前 `rm iv.bin` 强制随机新 IV；加密后把实际用的 IV 写回文件供 pack 读——**IV 每镜像唯一是 AES-CBC 的命门**。

## 7. 应用侧五步集成（Docs/README.md 官方路径）

1. 仓库根建 `Bootloader/`，拷 Include/Linker/Scripts/Tools/Libs（只留自己板卡）；
2. IDE 加 postbuild 命令行（8 参数：elf 名/Keys 目录/Binary 目录/Libs 目录/BuildVer/PatchRefVer/板名/boot 版本）；
3. 应用链接器 `INCLUDE` bootloader .ld（§2）；
4. `system_stm32xxxx.c` 的 VTOR 偏移同步；
5. `prepareimage.py keygen` 生成密钥对（Keys 目录**必须进 .gitignore**）。

## 8. 与技能库坑清单的互证

- 坑 64（VTOR/IROM 只改一头）→ 本体系 linker 符号派生是根治方案；
- 坑 57/61（Flash 掉电窗口）→ 双 slot+SLOT1 作废标记+「未标记 ready 就无视」三重门；
- 坑 66（运行期 malloc）→ 引擎全部静态内存+调用者供缓冲；
- 本篇新增坑 102（AES-CBC IV 每镜像唯一，见 known-pitfalls.md）。

## 9. 生成检查单（给用本模式的会话）

1. slot 边界/VTOR/RAM 起点全部从 bootloader .ld 符号派生，应用链接器不手写地址；
2. 版本 u32 单调性声明（防回滚开启与否是产品决策，问用户）；
3. Keys/ 目录在 .gitignore 里；密钥文件从不进 git 历史；
4. 每次构建强制新 IV（删旧 iv 文件），禁止把 IV 写死在代码里；
5. AES-CBC 镜像长度 16 对齐处理写在打包脚本里（pad 0xFF）；
6. .sfbp 发布物命名含 from→to 双版本（`App_v1.1.2_v1.2.15.sfbp`）；
7. 量产前 RDP level 2 决策向用户提问；
8. 交付时声明：bootloader .bin 为第三方预编译件（闭源），密钥注入流程依赖其工具链——供应链风险评估留给用户。

## 10. validator 记录

本篇为纯设计参考（无用户工程 .c 文件提交 validator）；引用的接口头/工具脚本不属于生成物，不跑 R1~R15。
