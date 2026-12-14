#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
detect_mcu_project.py — STM32 现成工程结构探测（只读；不编译、不执行工程代码）

回答工作流程第 1 步需要的事实，并把互相矛盾的证据列出来：
  芯片型号 / 家族 / Flash 容量 / 密度宏（F1）/ 库框架（SPL/HAL/LL）/ RTOS / 工具链 /
  HSE 晶振 / 主频 / 链接区（IROM·IRAM）/ VTOR 偏移 / 工程 Define / 启动文件 / 引脚（仅 .ioc）
  以及一条「一次调用传齐应用源文件」的 validator 命令。

识别的工程文件：Keil .uvprojx/.uvproj、IAR .ewp/.eww、STM32CubeMX .ioc、CMake（含
STM32CubeIDE .cproject）、CubeMX Makefile、platformio.ini、GCC .ld、IAR .icf。

用法：
  python detect_mcu_project.py <目录或工程文件> [更多路径...]
  python detect_mcu_project.py <目录> --json        # 单工程=扁平对象；多工程={"roots": [...]}

退出码：0 无冲突；1 发现冲突（conflicts 里有 severity=error）；2 用法错误/路径不存在
探测不到的项如实为 null——没有工程文件时请直接问用户型号，不要猜。
纯 Python 标准库，Python 3.8+。
"""
import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, OrderedDict

FLASH_BASE = 0x08000000
RAM_BASE = 0x20000000

SKIP_DIRS = {".git", ".svn", ".hg", "node_modules", "__pycache__", ".vs", ".idea", "Objects",
             "Listings", "RTE", "DebugConfig", "build"}
# 目录名（小写、整段匹配）命中即视为厂商库目录，不读其内容
VENDOR_TOKENS = {"cmsis", "hal_driver", "stdperiph_driver", "stdperiph", "fwlib",
                 "middlewares", "lwip", "third_party", "easylogger", "segger"}   # 不含 freertos：仓库常以它命名目录，内核文件由 is_third_party 认
# validate_generated.py --dir 自带的跳过目录（小写）；比本工具的厂商目录集合窄
VALIDATOR_SKIP_PARTS = ("libraries", "stm32f10x_stdperiph_driver", "cmsis", "hal_driver",
                        "middlewares", "stdperiph")
# 厂商库文件名：用户文件 stm32f10x_it.* / stm32f10x_conf.h 除外
VENDOR_FILE_RE = re.compile(
    r"^(system_stm32\w+|core_cm\w+|startup_\w+|"
    r"stm32[a-z]\d\w*xx_hal(?!_msp\.|_timebase_)\w*|stm32[a-z]\d\w*xx_ll_\w+|"
    r"stm32[a-z]\d{1,3}xx_(?!it\.|conf\.)\w+|stm32[a-z]\d{1,3}xx|stm32f10x)\.(c|h|s)$", re.I)
# 属厂商文件但必须读的配置头：HSE_VALUE / 时钟选择都在这里
CONF_FILE_RE = re.compile(r"^(system_stm32\w+|stm32[a-z]\d\w*xx_hal_conf)\.(c|h)$", re.I)

SRC_EXT = (".c", ".h", ".cpp", ".hpp", ".inc")
FAMILY_HEADERS = {
    "stm32f0xx.h": "F0", "stm32f10x.h": "F1", "stm32f2xx.h": "F2", "stm32f3xx.h": "F3",
    "stm32f4xx.h": "F4", "stm32f7xx.h": "F7", "stm32h7xx.h": "H7", "stm32l0xx.h": "L0",
    "stm32l1xx.h": "L1", "stm32l4xx.h": "L4", "stm32l5xx.h": "L5", "stm32g0xx.h": "G0",
    "stm32g4xx.h": "G4", "stm32wbxx.h": "WB", "stm32wlxx.h": "WL", "stm32u5xx.h": "U5",
    "stm32c0xx.h": "C0", "stm32h5xx.h": "H5", "stm32n6xx.h": "N6",
}
DEVICE_INCLUDE_RE = re.compile(r'#\s*include\s*[<"]\s*(stm32[a-z]\d[a-z0-9]*\.h)\s*[>"]', re.I)
HAL_INCLUDE_RE = re.compile(r'#\s*include\s*[<"]\s*stm32[a-z]\d\w*xx_hal\w*\.h\s*[>"]', re.I)
LL_INCLUDE_RE = re.compile(r'#\s*include\s*[<"]\s*stm32[a-z]\d\w*xx_ll_\w+\.h\s*[>"]', re.I)
SPL_INCLUDE_RE = re.compile(r'#\s*include\s*[<"]\s*stm32f10x_(?!it\.h)[a-z0-9_]+\.h\s*[>"]', re.I)
# 源码级兜底：只含 main.c、只 include 器件头的单文件工程，从 API 调用名判断库框架（仅对 include 了 STM 器件头的文件生效）
HAL_API_RE = re.compile(r'\bHAL_(?:RCC|GPIO|UART|USART|TIM|ADC|SPI|I2C|EXTI|DMA|PWR|CAN|RTC|FLASH)_\w+\s*\(')
LL_API_RE = re.compile(r'\bLL_(?:RCC|GPIO|USART|UART|TIM|ADC|SPI|I2C|BUS|UTILS)_\w+\s*\(')
SPL_API_RE = re.compile(r'\b(?:RCC_(?:APB[12]|AHB)PeriphClockCmd\s*\(|'
                        r'(?:GPIO|USART|TIM|ADC|SPI|I2C|EXTI|CAN|DMA|RTC|FLASH)_(?:Init|StructInit|Cmd)\s*\()')

MCU_RE = re.compile(r"STM32([A-Z]{1,2}\d[A-Z0-9_]{1,8})")
# 器件宏：STM32F103xB / STM32F407xx / STM32F40_41xxx / STM32F412Zx / STM32H7A3xQ / STM32L4R5xx / STM32WB55xx
DEVICE_MACRO_RE = re.compile(
    r"\bSTM32(?:(?:[FGHLNCUW]\d[A-Z0-9]{0,2}(?:_\d{2})?x{1,3}[A-Z0-9]{0,2}"
    r"|H7[A-Z]\d{2}x[A-Z]|L4[A-Z]\d{1,2}x{1,3}[A-Z0-9]{0,2})|WB\d{2}x{1,3})\b", re.I)
DENSITY_MACRO_RE = re.compile(r"\bSTM32F10X_(LD|MD|HD|XL|CL)\b")
STARTUP_DENSITY_RE = re.compile(r"stm32f10x_(ld|md|hd|xl|cl)(?:_vl)?\.s$", re.I)
PLL_RANGES = {"F2": (1e6, 2.1e6, 100e6, 432e6), "F4": (1e6, 2.1e6, 100e6, 432e6), "F7": (1e6, 2.16e6, 192e6, 436e6),
              "L4": (4e6, 16e6, 64e6, 344e6), "G0": (4e6, 16e6, 64e6, 344e6), "G4": (4e6, 16e6, 64e6, 344e6),
              "WB": (4e6, 16e6, 64e6, 344e6), "WL": (4e6, 16e6, 64e6, 344e6),
              "H7": (1e6, 16e6, 150e6, 836e6), "U5": (1e6, 16e6, 128e6, 560e6)}   # (PLL 输入下限, 上限, VCO 下限, 上限)，数据手册推荐范围
# 型号尾部：倒数第 2 位 = Flash 容量代码（F103C8 → C=48 脚、8=64KB；F407ZG → Z=144 脚、G=1MB）
CAPACITY_KB = {"4": 16, "6": 32, "8": 64, "B": 128, "C": 256, "D": 384, "E": 512,
               "F": 768, "G": 1024, "H": 1536, "I": 2048}
PACKAGE_LETTERS = "THUPY"          # 封装代码：在倒数第 2 位且后面跟温度位数字时一并剥掉
# 组宏覆盖的容量档（stm32f1xx.h / stm32f0xx.h / stm32f3xx.h）：STM32F103xB 同时覆盖 x8/xB，STM32F103xC 覆盖 xC/xD
GROUP_COVER = {"4": "46", "6": "46", "8": "8B", "B": "8B", "C": "CD", "D": "CD", "E": "EG", "G": "EG",
               "F": "FG", "H": "HI", "I": "HI"}
FAMILIES = ("WB", "WL", "U5", "C0", "H5", "H7", "N6", "F0", "F1", "F2", "F3", "F4", "F7",
            "L0", "L1", "L4", "L5", "G0", "G4")
FPU_FAMILIES = {"F4", "F7", "H7", "L4", "G4", "WB", "WL", "U5", "H5", "L5"}
RTOS_INCLUDES = {
    "freertos.h": "freertos", "task.h": "freertos", "queue.h": "freertos", "semphr.h": "freertos",
    "tx_api.h": "threadx", "tx_initialize.h": "threadx",
    "rtthread.h": "rt-thread", "rthw.h": "rt-thread", "rtservice.h": "rt-thread",
    "cmsis_os.h": "cmsis-rtos", "cmsis_os2.h": "cmsis-rtos",
    "zephyr.h": "zephyr", "rtx_os.h": "rtx", "rtx_config.h": "rtx", "los_task.h": "liteos",
}
RTOS_CONFIG_FILES = {"freertosconfig.h": "freertos", "tx_user.h": "threadx", "rtconfig.h": "rt-thread",
                     "rtx_config.h": "rtx", "prj.conf": "zephyr"}
PERIPHERAL_RE = re.compile(
    r"(USART|UART|LPUART|TIM|LPTIM|ADC|I2C|SPI|CAN|FDCAN|ETH|USB_OTG_\w+|SDIO|RTC|IWDG|WWDG|DAC|CRC|"
    r"RNG|SAI|QUADSPI|OCTOSPI|TSC|LCD|COMP|OPAMP|UCPD|HRTIM|AES|HASH|CRS)\w*")
HSE_DEFINE_RE = re.compile(r"^\s*#\s*define\s+HSE_VALUE\b[^\n]*?(\d{6,9})\s*[uUlL]*\s*(?:\)|\b)", re.M)   # 兼容 CubeMX 的 8000000U
FLASH_ADDR_RE = re.compile(r"\b(0[xX]08[0-9a-fA-F]{6})\b")

_READ_CACHE = {}


def read_text(path, limit=2_000_000):
    """返回 (text, encoding)。UTF-8 失败回退 GB18030（坑 17：国产工程大量 GBK）。"""
    if path in _READ_CACHE:
        return _READ_CACHE[path]
    with open(path, "rb") as fh:
        raw = fh.read(limit)
    text, enc = None, "unknown"
    if raw.startswith(b"\xef\xbb\xbf"):
        try:
            text, enc = raw.decode("utf-8-sig"), "utf-8-bom"
        except UnicodeDecodeError:
            pass
    if text is None and raw.isascii():
        text, enc = raw.decode("ascii"), "ascii"
    for e in ("utf-8", "gb18030"):
        if text is None:
            try:
                text, enc = raw.decode(e), e
            except UnicodeDecodeError:
                continue
    if text is None:
        text, enc = raw.decode("latin-1"), "latin-1"
    _READ_CACHE[path] = (text, enc)
    return text, enc


def rel(path, base):
    return os.path.relpath(path, base).replace("\\", "/")


# ---------------------------------------------------------------- 型号
def _pair_ok(s):
    return len(s) >= 3 and s[-1] in CAPACITY_KB and s[-2].isalpha()


def cap_set(p):
    """型号证据覆盖的容量代码集合：具体型号一档；组宏一档或两档；STM32F407xx 这类「子系列任意容量」与未知为空。"""
    if not p:
        return set()
    if p.get("group"):
        return set(p["group"]) if p["group"] not in ("xx", "?") else set()
    return {p["capacity"]} if p.get("capacity") else set()


def parse_mcu(text):
    """'STM32F407ZGTx' / 'STM32F103C8' / 'STM32F103xE' / 'STM32F103xB' / 'STM32F40_41xxx' → dict 或 None。

    series: 兼容的子系列前缀集合；capacity/flash_kb: Flash 容量代码与标称 KB（未知为 None）；
    group: 组宏覆盖的容量档（'STM32F103xB' → '8B'；'STM32G071xx' → 'xx'；具体型号为 None）。
    """
    m = MCU_RE.search((text or "").upper())
    if not m:
        return None
    t = m.group(1).rstrip("_")
    fam = next((f for f in FAMILIES if t.startswith(f)), None)
    out = {"raw": (text or "").strip()[:48], "family": fam, "series": set(), "capacity": None, "flash_kb": None,
           "group": None}
    if fam is None:
        return out
    body = t[len(fam):]
    out["series"] = {fam}
    dm = re.match(r"(\d{2})_(\d{2})", body)                  # STM32F40_41xxx：双子系列
    if dm:
        out["series"] = {fam, fam + dm.group(1), fam + dm.group(2)}
        return out
    if re.fullmatch(r"X{1,3}|\d?X{1,3}", body):               # STM32F1XX / STM32F10X：只有家族
        return out
    if t.endswith("TR"):                                      # 订货号的包装后缀
        body = body[:-2]
    body = body.split("_", 1)[0]                              # 丢掉文件名后缀：STM32G070RBTX_FLASH.ld
    rest = body
    if re.fullmatch(r"\d{2,3}[Xx]{2}", body):                 # 组宏 STM32G071xx / STM32F407xx / STM32WB55xx：该子系列任意容量
        out["group"], rest = "xx", body[:-2]
    elif fam == "F1" and re.fullmatch(r"\d{2}[Xx][46BCDEG]", body):   # 组宏 STM32F103xB 覆盖 x8/xB（stm32f10x.h）
        out["group"], rest = GROUP_COVER[body[-1]], body[:-2]
    elif re.fullmatch(r"\d{2,3}[Xx][0-9A-H]", body):
        out["group"], rest = "?", body[:-2]                   # F0/F3 等的组宏覆盖档随子系列而异：不据此判定容量是否矛盾
    else:
        if body.endswith("X") and body[-2:-1] not in CAPACITY_KB:
            body = body[:-1]                                  # 剥掉温度占位 x：F407VETx → F407VET
        if body.endswith("X") and len(body) >= 2 and body[-2] in CAPACITY_KB:
            out["capacity"], rest = body[-2], body[:-2]       # F103xE / STM32F412Zx 之外的定容量写法
            body = body[:-1]
    if len(body) >= 3 and body[-1].isdigit() and body[-2] in PACKAGE_LETTERS and _pair_ok(body[:-2]):
        body = body[:-2]                                      # 剥掉「封装+温度」：F103C8T6 → F103C8
    elif len(body) >= 2 and body[-1] in PACKAGE_LETTERS and _pair_ok(body[:-1]):
        body = body[:-1]                                      # 剥掉封装位：F407VET → F407VE
    if not out["group"] and not out["capacity"] and body[-1].isdigit() and len(body) >= 3 and body[-2] in CAPACITY_KB and body[-3].isalpha():
        out["capacity"], rest = body[-2], body[:-2]           # F407IH6：末位是温度数字，不是容量
    elif not out["group"] and not out["capacity"] and body[-1] in CAPACITY_KB:
        out["capacity"], rest = body[-1], body[:-1]           # F103C8 / F407ZG
    elif not out["group"] and not out["capacity"] and len(body) >= 2 and body[-2] in CAPACITY_KB:
        out["capacity"], rest = body[-2], body[:-2]           # F103C8T：末位是封装
    if out["capacity"]:
        out["flash_kb"] = CAPACITY_KB[out["capacity"]]
    series = re.sub(r"X[A-Z0-9]{0,2}$", "", rest)             # H7A3xQ → A3
    if series and series[-1].isalpha():
        series = series[:-1]                                  # F412Zx → 412：末位是引脚数代码
    series = fam + series
    if re.fullmatch(fam + r"[A-Z0-9]{1,3}", series):
        out["series"] = {series}
    return out


def series_compatible(a, b):
    """两组子系列是否可能指同一器件（任一对相等或互为前缀）。"""
    return any(x == y or x.startswith(y) or y.startswith(x) for x in a for y in b)


def f1_density_from_flash(kb):
    if kb is None:
        return None
    return "LD" if kb <= 32 else "MD" if kb <= 128 else "HD" if kb <= 512 else "XL"


def validator_density(family, density):
    """(建议传给 validator 的 --density 值, 说明或 None)。"""
    if family == "F1":
        if density == "CL":
            return "hd", "CL 向量表不在 validator 域内，借用 hd 偏保守"
        if density == "LD":
            return "md", "LD 向量表是 MD 的子集，validator 用 md 覆盖"
        return ((density or "").lower() or None), None
    if family in ("F4", "F7"):
        return "f4", "F7 向量与 F4 高度重合，借用 f4" if family == "F7" else None
    if family == "L0":
        return "l0", None
    return None, "validator 暂无 %s 向量表（--density 仅 md/hd/xl/f4/l0）" % family


def human_size(s):
    m = re.fullmatch(r"(0[xX][0-9a-fA-F]+|\d+)([KMGkmg]?)", (s or "").strip())
    if not m:
        return None
    return int(m.group(1), 0) * {"": 1, "K": 1024, "M": 1024 ** 2, "G": 1024 ** 3}[m.group(2).upper()]


def eval_addr(expr, symbols):
    """求 VTOR 表达式：仅允许数字、|、+、&、括号与已知符号；求不出返回 None。"""
    e = re.sub(r"\(\s*(?:__IO\s+|const\s+)?(?:uint32_t|u32|unsigned\s+int)\s*\)", "", expr)
    e = re.sub(r"(0[xX][0-9a-fA-F]+|\b\d+)[uUlL]+\b", r"\1", e)
    e = e.replace("FLASH_BASE", "0x08000000")
    for k, v in symbols.items():
        e = re.sub(r"\b%s\b" % re.escape(k), "0x%X" % v, e)
    if not re.fullmatch(r"[\s0-9a-fA-FxX|+&()]+", e):
        return None
    try:
        v = eval(e, {"__builtins__": {}}, {})   # noqa: S307 — 白名单字符集保证只有算术
    except Exception:
        return None
    return v if 0 <= v <= 0xFFFFFFFF else None


def is_uncommented_define(text, match, name):
    """match（宏名）所在行是否为未注释的 `#define <name>`。"""
    ls = text.rfind("\n", 0, match.start()) + 1
    return re.match(r"\s*#\s*define\s+%s(?![A-Za-z0-9_])" % re.escape(name), text[ls:]) is not None


def hal_pll(text):
    """CubeMX/手写 HAL 的 PLL 参数：PLLM/PLLN/PLLP（F4 起）或 PLLMUL（F1），取不到为 None。"""
    def num(key):
        m = re.search(r"\b%s\s*=\s*(\d+)\s*;" % key, text)
        if m:
            return int(m.group(1))
        m = re.search(r"\b%s\s*=\s*RCC_PLL(?:P_DIV|_MUL|_)(\d+)\s*;" % key, text)
        return int(m.group(1)) if m else None
    return num("PLLM"), num("PLLN"), num("PLLP"), num("PLLMUL")


DEVICE_HEADER_RE = re.compile(r"^stm32(f2|f4|f7)\d*xx\.h$", re.I)   # device header carries the library default HSE_VALUE


def is_vendor(path, base):
    try:
        parts = os.path.relpath(path, base).replace("/", "\\").split("\\")[:-1]
    except ValueError:                                    # 跨盘符
        parts = []
    if any(p.lower() in VENDOR_TOKENS for p in parts):
        return True
    return bool(VENDOR_FILE_RE.match(os.path.basename(path)))


# 第三方内核/中间件：不是 ST 库，也不是用户写的代码（FreeRTOS 内核、ThreadX/FileX/USBX/NetX、EasyLogger、
# LittleFS、FatFs、cJSON）。文件名有歧义的（tasks.c / queue.c / port.c）必须同时满足「上溯几级目录像库名」，
# 以免把 FreeRTOS_Demo/User/main.c 这类放在示例目录下的应用代码误判为第三方。
THIRD_PARTY_ANYWHERE_RE = re.compile(
    r"^(?:heap_[1-5]|mpu_wrappers(_v2_asm)?|croutine|event_groups|stream_buffer|cmsis_os2?|cJSON|[Ff]reeRTOS_\w+)\.c$")
THIRD_PARTY_PAIRS = ((r"^(?:tasks|queue|list|timers|port)\.c$", r"freertos", 6),
                     (r"^(?:elog_\w+|easylogger)\.c$", r"easylogger", 2),
                     (r"^(?:lfs|lfs_util)\.c$", r"littlefs|lfs", 2),
                     (r"^(?:ff|ffunicode|ffsystem)\.c$", r"fatfs", 2),
                     (r"^tx_\w+\.c$", r"threadx|azure_rtos|azrtos", 4),
                     (r"^[fxun]x_\w+\.c$", r"filex|usbx|netx|azure_rtos|azrtos", 4))
THIRD_PARTY_PAIRS = tuple((re.compile(n, re.I), re.compile(d, re.I), k) for n, d, k in THIRD_PARTY_PAIRS)


def is_third_party(path):
    b = os.path.basename(path)
    if THIRD_PARTY_ANYWHERE_RE.match(b):
        return True
    for nre, dre, depth in THIRD_PARTY_PAIRS:
        if nre.match(b):
            parts = path.replace("/", "\\").split("\\")[:-1]
            return any(dre.search(p) for p in parts[-depth:])
    return False


def validator_skips(path):
    return any(p.lower() in VALIDATOR_SKIP_PARTS for p in path.replace("/", "\\").split("\\")[:-1])


def walk_files(root):
    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if d not in SKIP_DIRS and not d.startswith("cmake-build-"))
        for fn in sorted(fns):
            yield os.path.join(dp, fn)


def classify_lib(basename):
    b = basename.lower()
    if re.search(r"stm32\w+xx_hal(_\w+)?\.c$", b):
        return "hal"
    if re.search(r"stm32\w+xx_ll_\w+\.c$", b):
        return "ll"
    if re.search(r"stm32f10x_\w+\.c$", b) and not b.endswith("stm32f10x_it.c"):
        return "spl"
    return None


# ---------------------------------------------------------------- 工程文件解析
def _txt(el, name):
    e = el.find(name)
    return e.text.strip() if e is not None and e.text else None


def parse_keil(path):
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError, ValueError):
        return None
    targets = []
    for t in root.iter("Target"):
        co, misc = t.find("TargetOption/TargetCommonOption"), t.find("TargetOption/TargetArmAds/ArmAdsMisc")
        irom, iram = [], []
        if misc is not None:
            for n in range(1, 11):
                oc = misc.find("OnChipMemories/OCR_RVCT%d" % n)
                if oc is None or not int(_txt(oc, "Size") or "0", 0):
                    continue
                try:
                    start = int(_txt(oc, "StartAddress") or "0", 0)
                    size = int(_txt(oc, "Size") or "0", 0)
                except ValueError:
                    continue
                is_rom = _txt(oc, "Type") == "1"
                item = {"start": "0x%08X" % start, "size_kb": size // 1024,
                        "name": ("IROM%d" % (n - 3)) if is_rom else ("IRAM%d" % (n - 8))}
                (irom if is_rom else iram).append(item)
        cpu = _txt(co, "Cpu") if co is not None else None
        if cpu and not (irom or iram):           # 老式工程只剩 <Cpu> 里的 IRAM/IROM
            for key, out in (("IROM", irom), ("IRAM", iram)):
                m = re.search(r"%s\((0x[0-9A-Fa-f]+),\s*(0x[0-9A-Fa-f]+)\)" % key, cpu)
                if m:
                    out.append({"start": "0x%08X" % int(m.group(1), 16),
                                "size_kb": int(m.group(2), 16) // 1024, "name": key + "1"})
        d = t.find("TargetOption/TargetArmAds/Cads/VariousControls/Define")
        ac6 = t.findtext("uAC6")
        targets.append({
            "name": _txt(t, "TargetName"),
            "device": _txt(co, "Device") if co is not None else None,
            "pack": _txt(co, "PackID") if co is not None else None,
            "compiler": ("AC6" if ac6 == "1" else "AC5") if ac6 is not None else None,
            "defines": [x.strip() for x in (d.text or "").split(",") if x.strip()] if d is not None else [],
            "irom": irom, "iram": iram,
            "files": sorted(set(f.findtext("FilePath") for f in t.iter("File") if f.findtext("FilePath"))),
            "scatter": (t.findtext("TargetOption/TargetArmAds/LDads/ScatterFile") or "").strip() or None,
        })
    return {"file": path, "targets": targets} if targets else None


def parse_ioc(path):
    text, _ = read_text(path)
    kv, pins = OrderedDict(), OrderedDict()
    for line in text.splitlines():
        if "=" not in line or line.lstrip().startswith("#"):
            continue
        k, v = (x.strip() for x in line.split("=", 1))
        head = k.split(".")[0]
        if "." in k and re.fullmatch(r"[A-Z]{2}\d{1,2}", head):
            key = k.split(".", 1)[1]
            if key in ("Signal", "Mode", "GPIO_Label"):
                pins.setdefault(head, {})[key] = v
            continue
        kv.setdefault(k, v)
    return {"file": path, "kv": kv, "pins": pins}


def parse_ewp(path):
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError, ValueError):
        return None
    defines, chip, files, icf = [], None, [], None
    for opt in root.iter("option"):
        name = (opt.findtext("name") or "").strip()
        if name == "IlinkIcfFile":
            icf = (opt.findtext("state") or "").strip() or None
        elif name == "CCDefines":
            defines = [(s.text or "").strip() for s in opt.findall("state") if (s.text or "").strip()]
        elif name == "OGChipSelectEditMenu":
            chip = ((opt.findtext("state") or "").split("\t")[0].strip() or None)
    for f in root.iter("file"):
        nm = (f.findtext("name") or "").strip()
        if nm:
            files.append(nm)
    return {"file": path, "defines": defines, "chip": chip, "files": files, "icf": icf}


def parse_ld(path):
    text, _ = read_text(path)
    regions = []
    for m in re.finditer(r"([A-Za-z_][\w.]*)\s*(?:\([^)\n]*\))?\s*:\s*ORIGIN\s*=\s*([^,\n]+)\s*,"
                         r"\s*LENGTH\s*=\s*([A-Za-z0-9_]+)", text):
        try:
            start = int(m.group(2).strip(), 0)
        except ValueError:
            continue
        size = human_size(m.group(3))
        if size:
            regions.append({"name": m.group(1), "start": "0x%08X" % start, "size_kb": size // 1024})
    return {"file": path, "regions": regions} if regions else None


def parse_icf(path):
    text, _ = read_text(path)
    syms = {}
    for m in re.finditer(r"define\s+symbol\s+(\w+)\s*=\s*(0[xX][0-9a-fA-F]+|\d+)\s*;", text):
        syms[m.group(1)] = int(m.group(2), 0)
    regions = []

    def pick(*names):
        return next((syms[n] for n in names if n in syms), None)

    for name, start in syms.items():
        m = re.search(r"(ROM|RAM)(\w*)_(start|begin)_*$", name, re.I)
        if not m:
            continue
        stem = name[:m.start(3)]
        size = pick(stem + "size__", stem + "size_", stem + "size")
        end = pick(stem + "end__", stem + "end_", stem + "end")
        kb = size // 1024 if size else ((end - start) // 1024 if end and end > start else 0)
        if kb:
            regions.append({"name": m.group(1).upper(), "start": "0x%08X" % start, "size_kb": kb})
    return {"file": path, "regions": regions} if regions else None


# ---------------------------------------------------------------- 单工程分析
def analyze_root(rootdir, files, base, kinds):
    R = OrderedDict()
    R["dir"] = rel(rootdir, base) or "."
    conflicts, warnings, infos = [], [], []
    mcu_ev, dens_ev, vtor_ev = [], [], []
    irom_ev, iram_ev, hse_ev, sysclk_ev = [], [], [], []
    hal_conf_hse, system_hse, user_hse = [], [], []
    defines, project_files = OrderedDict(), []
    pins, periph = OrderedDict(), set()
    enc_counter, included, fam_inc, rtos, compiled = Counter(), Counter(), Counter(), Counter(), Counter()
    api = Counter()                       # 源码级 API 调用证据（hal/spl/ll）
    keil = ioc = ewp = None
    pio_text = None
    ld_list, icf_list, gcc_texts = [], [], []
    main_dirs, flash_consts, system_sysclk = [], [], []
    dev_hdr_hse, system_pll4 = [], []
    startup_disk, startup_ref = [], []
    gbk_files = []
    ll_used = False
    R["clock"] = OrderedDict([("hse_hz", None), ("hse_source", None), ("sysclk_hz", None), ("sysclk_source", None)])
    R["keil_targets"] = []

    def add_mcu(raw, source, conf, detail=None):
        p = parse_mcu(raw)
        if p:
            mcu_ev.append({"value": p["raw"], "parsed": p, "source": source, "confidence": conf,
                           "detail": detail or p["raw"]})

    # ---- 第一遍：工程文件、启动文件、RTOS 文件（按文件名）
    for f in files:
        b, ext = os.path.basename(f).lower(), os.path.splitext(f)[1].lower()
        if b in RTOS_CONFIG_FILES:
            rtos[RTOS_CONFIG_FILES[b]] += 10
        if b in ("tasks.c", "queue.c", "timers.c", "port.c") and re.search(r"[\\/]freertos", f, re.I):
            rtos["freertos"] += 2
        if b.startswith("startup_") and ext == ".s":
            startup_disk.append({"file": rel(f, rootdir), "name": b, "source": "disk"})
        if ext in (".uvprojx", ".uvproj"):
            keil = keil or parse_keil(f)
            kinds.add("keil")
            project_files.append(rel(f, base))
        elif ext == ".ioc":
            ioc = parse_ioc(f)
            kinds.add("cubemx")
            project_files.append(rel(f, base))
        elif ext == ".ewp":
            ewp = ewp or parse_ewp(f)
            kinds.add("iar")
            project_files.append(rel(f, base))
        elif ext == ".eww":
            kinds.add("iar")
            project_files.append(rel(f, base))
        elif ext == ".conf" or b.endswith("defconfig"):      # Zephyr：板级 / 应用配置里的 SoC
            zt = read_text(f)[0]
            zm = re.search(r"CONFIG_SOC=stm32(f\d{3}[a-z]{1,3})\b", zt)
            zs = re.search(r"CONFIG_SOC_SERIES_STM32(F\d)X?\b", zt)
            if zm or zs:
                kinds.add("zephyr")
                add_mcu("STM32" + (zm.group(1) if zm else zs.group(1)).upper(), "zephyr:%s" % b, "medium" if zm else "low")
        elif ext == ".yaml":                                   # Zephyr 板级描述（boards/<板>/<板>.yaml）：板级标识 / 名称里的型号
            yt = read_text(f)[0]
            if re.search(r"^\s*identifier:\s*\S", yt, re.M) and re.search(r"zephyr", yt, re.I):
                idn = re.search(r"^\s*identifier:\s*(\S+)", yt, re.M).group(1).lower()
                nm = (re.search(r"^\s*name:\s*(.+)", yt, re.M) or re.match(r"", ""))
                ym = re.search(r"(?<![a-z0-9])(wb\d{2,3}[a-z]{1,2}|[flhg][1-7]\d{2}[a-z]{1,3})(?![a-z0-9])", idn) \
                    or re.search(r"\b((?:wb)?[FLHGW][1-7]?\d{3}[A-Z]{1,3})\b", nm.group(1) if nm else "", re.I)
                if ym:
                    kinds.add("zephyr")
                    add_mcu("STM32" + ym.group(1).upper(), "zephyr:%s" % b, "medium")
        elif ext == ".ld":
            if parse_ld(f):
                ld_list.append(parse_ld(f))
        elif ext == ".icf":
            if parse_icf(f):
                icf_list.append(parse_icf(f))
        elif b == "cmakelists.txt" or ext == ".cmake":
            gcc_texts.append((f, read_text(f)[0]))
            project_files.append(rel(f, base))
            if b == "board.cmake" or re.search(r"find_package\s*\(\s*Zephyr", gcc_texts[-1][1]):
                kinds.add("zephyr")
        elif b == "makefile" or b.startswith("makefile.") or ext == ".mk":
            t = read_text(f)[0]
            if re.search(r"arm-none-eabi|STM32|cortex-m", t, re.I):
                gcc_texts.append((f, t))
                kinds.add("make")
                project_files.append(rel(f, base))
        elif b == "platformio.ini":
            pio_text = read_text(f)[0]
            kinds.add("platformio")
            project_files.append(rel(f, base))
        elif b == ".cproject":
            kinds.add("cubeide")
            project_files.append(rel(f, base))
    if "zephyr" not in kinds and any(os.path.basename(f).lower() == "cmakelists.txt" for f, _ in gcc_texts):
        kinds.add("cmake")
    R["project_files"] = project_files

    # ---- .ioc：型号 / 时钟 / 引脚
    if ioc:
        kv = ioc["kv"]
        R["cube_toolchain"] = kv.get("ProjectManager.TargetToolchain")
        uname = kv.get("Mcu.UserName") or kv.get("ProjectManager.DeviceId")
        if uname:
            add_mcu(uname, "ioc:Mcu.UserName", "high")
        for key, out in (("RCC.HCLKFreq_Value", "hclk_hz"), ("RCC.APB1Freq_Value", "apb1_hz"),
                         ("RCC.APB2Freq_Value", "apb2_hz"), ("RCC.APB1TimFreq_Value", "apb1_tim_hz"),
                         ("RCC.APB2TimFreq_Value", "apb2_tim_hz")):
            v = kv.get(key)
            R["clock"][out] = int(float(v)) if v and re.fullmatch(r"[\d.]+", v) else None
        v, hv = kv.get("RCC.SYSCLKFreq_VALUE"), kv.get("RCC.HSE_VALUE")
        hse_state = kv.get("RCC.HSE_STATE") or kv.get("RCC.HSEState")
        if v and v.isdigit():
            sysclk_ev.append({"hz": int(v), "source": "ioc:RCC.SYSCLKFreq_VALUE", "confidence": "high"})
        if hv and hv.isdigit():
            hse_ev.append({"hz": int(hv), "source": "ioc:RCC.HSE_VALUE", "confidence": "high", "state": hse_state})
        elif "HSE" in (kv.get("RCC.PLLSourceVirtual") or ""):
            hse_ev.append({"hz": 8000000, "source": "ioc:无 RCC.HSE_VALUE 键（CubeMX 默认 8MHz）",
                           "confidence": "low", "state": hse_state})
        elif hse_state == "RCC_HSE_OFF" or kv.get("RCC.SYSCLKSource") == "RCC_SYSCLKSOURCE_HSI":
            hse_ev.append({"hz": None, "source": "ioc:HSE 关闭（用 HSI）", "confidence": "high", "state": "off"})
        if any(k.startswith("FREERTOS.") for k in kv):
            rtos["freertos"] += 10
        for pin, d in ioc["pins"].items():
            pins[pin] = {"pin": pin, "signal": d.get("Signal"), "mode": d.get("Mode"), "label": d.get("GPIO_Label")}
            sig = d.get("Signal") or ""
            if sig.startswith(("VP_", "GPIO")):
                continue
            if sig.startswith("SYS_"):
                if "SWD" in sig or "SWCLK" in sig or "SWO" in sig:
                    periph.add("SWD")
                continue
            m = PERIPHERAL_RE.match(sig)
            if m:
                periph.add(m.group(1))

    # ---- Keil / IAR
    build_names = set()
    if keil:
        for t in keil["targets"]:
            if t["device"]:
                add_mcu(t["device"], "keil:Device", "high", "%s（%s）" % (t["device"], t["pack"] or "无器件包"))
            for x in t["irom"] + t["iram"]:
                x["source"] = "keil:" + (t["name"] or "")
            irom_ev.extend(t["irom"])
            iram_ev.extend(t["iram"])
            lib = Counter(x for x in (classify_lib(os.path.basename(p.replace("\\", "/"))) for p in t["files"]) if x)
            compiled.update(lib)
            for fp in t["files"]:
                nb = os.path.basename(fp.replace("\\", "/")).lower()
                build_names.add(nb)
                if nb.startswith("startup_"):
                    startup_ref.append({"file": fp, "name": nb, "source": "keil:" + (t["name"] or ""), "device": t["device"]})
            for d in t["defines"]:
                defines.setdefault(d, "keil:" + (t["name"] or ""))
                dm, mm = DENSITY_MACRO_RE.search(d), DEVICE_MACRO_RE.fullmatch(d)
                if dm:
                    dens_ev.append({"value": dm.group(1), "source": "keil:Define", "confidence": "high"})
                if mm:
                    add_mcu(mm.group(0), "keil:Define", "medium")
            R["keil_targets"].append({k: t[k] for k in ("name", "device", "pack", "compiler", "defines", "irom", "iram")})
            R["keil_targets"][-1]["framework"] = ",".join(sorted(lib)) or None
    if ewp:
        if ewp["chip"]:
            add_mcu(ewp["chip"], "iar:OGChipSelectEditMenu", "high")
        for fp in ewp["files"]:
            nb = os.path.basename(fp.replace("\\", "/")).lower()
            build_names.add(nb)
            if nb.startswith("startup_"):
                startup_ref.append({"file": fp, "name": nb, "source": "iar"})
        for d in ewp["defines"]:
            defines.setdefault(d, "iar")
            dm, mm = DENSITY_MACRO_RE.fullmatch(d), DEVICE_MACRO_RE.fullmatch(d)
            if dm:
                dens_ev.append({"value": dm.group(1), "source": "iar:CCDefines", "confidence": "high"})
            if mm:
                add_mcu(mm.group(0), "iar:CCDefines", "medium")
        R["iar_chip"] = ewp["chip"]

    # ---- GCC：.ld / .icf / Define / 浮点
    for item, kind in [(x, "ld") for x in ld_list] + [(x, "icf") for x in icf_list]:
        tag = "%s:%s" % (kind, os.path.basename(item["file"]))
        for r in item["regions"]:
            start = int(r["start"], 0)
            if kind == "ld" and start < RAM_BASE and not (0x08000000 <= start < 0x1FFFF800 or 0x0C000000 <= start < 0x10000000):
                continue                                   # CCM 等杂项区不计
            is_rom = start < RAM_BASE
            (irom_ev if is_rom else iram_ev).append(dict(r, source=tag))
    gcc_text = "\n".join(t for _, t in gcc_texts) + "\n" + (pio_text or "")
    for m in re.finditer(r"-D([A-Za-z_][\w=]*)", gcc_text):
        defines.setdefault(m.group(1), "gcc:-D")
        dm, mm = DENSITY_MACRO_RE.fullmatch(m.group(1)), DEVICE_MACRO_RE.fullmatch(m.group(1))
        if dm:
            dens_ev.append({"value": dm.group(1), "source": "gcc:-D", "confidence": "high"})
        if mm:
            add_mcu(mm.group(0), "gcc:-D", "medium")
    for m in re.finditer(r"(?:LDSCRIPT|LINKER_SCRIPT)\s*[:=]+\s*(\S+)", gcc_text):
        if re.search(r"stm32", m.group(1), re.I):
            add_mcu(m.group(1).strip('"'), "gcc:LDSCRIPT", "medium", m.group(1).strip('"'))
    for m in re.finditer(r"startup_[a-z0-9_]+\.s", gcc_text, re.I):
        build_names.add(m.group(0).lower())
    for ld in ld_list:
        if re.search(r"stm32", os.path.basename(ld["file"]), re.I):
            add_mcu(os.path.basename(ld["file"]), "ld:文件名", "medium", os.path.basename(ld["file"]))
    mf = re.search(r"-mfloat-abi=(\w+)", gcc_text)
    fpu_abi = mf.group(1) if mf else None

    # ---- 第二遍：源码内容（只读用户文件 + system_* / *_hal_conf.h）
    for f in files:
        b, ext = os.path.basename(f).lower(), os.path.splitext(f)[1].lower()
        if ext not in SRC_EXT:
            continue
        vendor = is_vendor(f, base)
        if vendor and not CONF_FILE_RE.match(b) and not DEVICE_HEADER_RE.match(b):
            continue
        third = (not vendor) and is_third_party(f)
        text, enc = read_text(f)
        relf = rel(f, rootdir)
        if not (vendor or third):
            enc_counter[enc] += 1
            if enc == "gb18030":
                gbk_files.append(relf)
        if vendor:
            if b.endswith("_hal_conf.h") or b.startswith("system_stm32"):    # 器件头里的 HSE_VALUE 是 CL 条件分支，不作证据
                for hv in [int(x.group(1)) for x in HSE_DEFINE_RE.finditer(text)]:
                    (hal_conf_hse if b.endswith("_hal_conf.h") else system_hse).append((relf, hv))
            if b.startswith("system_stm32") and b.endswith(".c"):
                ms = re.findall(r"^\s*#\s*define\s+SYSCLK_FREQ_(\d+)MHz\s+(\d+)", text, re.M)
                if ms:
                    system_sysclk.append({"hz": int(ms[-1][1]),
                                          "source": "%s 的 SYSCLK_FREQ_%sMHz（ST 模板默认值%s）" % (
                                              relf, ms[-1][0], "；同文件另有评估板条件编译分支 %s，取 #else 分支" % ",".join(
                                                  x[0] + "MHz" for x in ms[:-1]) if len(ms) > 1 else "")})
                elif re.search(r"^\s*#\s*define\s+SYSCLK_FREQ_HSI\b", text, re.M):
                    system_sysclk.append({"hz": 8000000, "source": "%s 的 SYSCLK_FREQ_HSI（ST 模板默认值）" % relf})
            if DEVICE_HEADER_RE.match(b):                # F1 stm32f10x.h has it under STM32F10X_CL branches: not evidence
                for hv in [int(x.group(1)) for x in HSE_DEFINE_RE.finditer(text)]:
                    dev_hdr_hse.append((relf, hv))
            if b.startswith("system_stm32") and b.endswith(".c"):
                pm = re.search(r"^\s*#\s*define\s+PLL_M\s+\(?\s*(\d+)\s*\)?", text, re.M)
                pn = re.search(r"^\s*#\s*define\s+PLL_N\s+\(?\s*(\d+)\s*\)?", text, re.M)
                pp = re.search(r"^\s*#\s*define\s+PLL_P\s+\(?\s*(\d+)\s*\)?", text, re.M)
                ph = re.search(r"^\s*#\s*define\s+PLL_M\s+\(\s*HSE_VALUE\s*/\s*(\d+)\s*\)", text, re.M)
                if pn and pp and (pm or ph):             # ST F4/F7 template: SYSCLK = HSE / PLL_M * PLL_N / PLL_P
                    system_pll4.append((relf, int(pm.group(1)) if pm else int(ph.group(1)), not pm,
                                        int(pn.group(1)), int(pp.group(1))))
        else:
            if not third and b == "main.c":
                main_dirs.append(os.path.dirname(f))
            if HAL_INCLUDE_RE.search(text):
                included["hal"] += 1
            if SPL_INCLUDE_RE.search(text):
                included["spl"] += 1
            if LL_INCLUDE_RE.search(text):
                included["ll"] += 1
                ll_used = True
            fam_here = False
            for mi in DEVICE_INCLUDE_RE.finditer(text):
                fam = FAMILY_HEADERS.get(mi.group(1).lower())
                if fam:
                    fam_inc[fam] += 1
                    fam_here = True
            if fam_here:                  # 单文件/无工程文件工程的库框架兜底
                if HAL_API_RE.search(text):
                    api["hal"] += 1
                if LL_API_RE.search(text):
                    api["ll"] += 1
                if SPL_API_RE.search(text):
                    api["spl"] += 1
            for mi in re.finditer(r'#\s*include\s*[<"]\s*([\w/]+\.(?:h|hpp))\s*[>"]', text):
                key = RTOS_INCLUDES.get(mi.group(1).rsplit("/", 1)[-1].lower())
                if key:
                    rtos[key] += 1
            for md in DEVICE_MACRO_RE.finditer(text):
                if not third and is_uncommented_define(text, md, md.group(0)):
                    add_mcu(md.group(0), "source:%s" % relf, "medium")
            for md in DENSITY_MACRO_RE.finditer(text):
                if not third and is_uncommented_define(text, md, md.group(0)):
                    dens_ev.append({"value": md.group(1), "source": "source:%s" % relf, "confidence": "medium"})
            if not third:                                    # 第三方内核里的 HSE/时钟/Flash 地址常量不是本工程的配置
                for hv in [int(x.group(1)) for x in HSE_DEFINE_RE.finditer(text)]:
                    user_hse.append((relf, hv))
                mu = re.search(r"^\s*SystemCoreClock\s*=\s*(\d[\d_]*)\s*;", text, re.M)
                if mu:
                    sysclk_ev.append({"hz": int(mu.group(1).replace("_", "")), "source": "source:%s 的 SystemCoreClock=" % relf,
                                      "confidence": "medium"})
                for mc in FLASH_ADDR_RE.finditer(text):
                    if int(mc.group(1), 16) >= FLASH_BASE + 0x1000:
                        flash_consts.append({"address": "0x%08X" % int(mc.group(1), 16), "file": relf})
        # VTOR（任何读到的文件）
        symbols = {}
        for mv in re.finditer(r"^\s*#\s*define\s+(\w+)\s+((?:0[xX])?[0-9A-Fa-f]+)\s*(?:/\*.*)?$", text, re.M):
            try:
                symbols[mv.group(1)] = int(mv.group(2), 0)
            except ValueError:
                pass
        for ln, line in enumerate(text.splitlines(), 1):
            s = line.strip()
            if not s or s.startswith(("//", "/*", "*")):
                continue
            mv = re.search(r"SCB->VTOR\s*=\s*([^;]+);", s)
            if mv and "SRAM_BASE" not in mv.group(1):
                val = eval_addr(mv.group(1), symbols)
                if val is not None and FLASH_BASE <= val < FLASH_BASE + 0x100000:
                    vtor_ev.append({"address": "0x%08X" % val, "offset": val - FLASH_BASE, "file": relf,
                                    "line": ln, "expr": mv.group(1).strip()})
            mn = re.search(r"NVIC_SetVectorTable\s*\(\s*NVIC_VectTab_FLASH\s*,\s*([^)]+)\)", s)
            if mn:
                val = eval_addr(mn.group(1), symbols)
                if val is not None:
                    vtor_ev.append({"address": "0x%08X" % (val + FLASH_BASE), "offset": val, "file": relf,
                                    "line": ln, "expr": s[:80]})

    # ---- 家族与型号
    if ioc and (ioc["kv"].get("Mcu.Family") or "").upper().startswith("STM32"):
        mcu_ev.append({"value": ioc["kv"]["Mcu.Family"], "parsed": parse_mcu(ioc["kv"]["Mcu.Family"]),
                       "source": "ioc:Mcu.Family", "confidence": "high"})
    fam_votes = Counter()
    mcu_ev = [e for e in mcu_ev if e["parsed"]]              # 解析不出家族的型号串（非 STM32 写法）不参与投票
    for e in mcu_ev:
        if e["parsed"]["family"]:
            fam_votes[e["parsed"]["family"]] += 3 if e["confidence"] == "high" else 1
    if fam_inc:
        fam_votes[fam_inc.most_common(1)[0][0]] += 1
    family = fam_votes.most_common(1)[0][0] if fam_votes else None
    allm = [e for e in mcu_ev if e["confidence"] in ("high", "medium") and e["parsed"]["capacity"]]
    allm = allm or [e for e in mcu_ev if e["confidence"] in ("high", "medium")]
    mcu = max(allm, key=lambda e: ({"high": 2, "medium": 1}[e["confidence"]],
                                   e["parsed"]["capacity"] is not None, len(e["parsed"]["raw"]))) if allm else None
    seen_pairs, seen_cap = set(), set()
    if mcu and family and mcu["parsed"]["family"] != family:
        conflicts.append({"code": "FAMILY_MISMATCH", "severity": "error",
                          "message": "型号 %s（%s）属 %s 家族，但工程里的头文件/型号证据多数属 %s 家族：根目录下很可能混了多个工程" % (
                              mcu["value"], mcu["source"], mcu["parsed"]["family"], family)})
    for i in range(len(allm)):
        for j in range(i + 1, len(allm)):
            a, c = allm[i], allm[j]
            pair = tuple(sorted((a["value"], c["value"])))
            if pair in seen_pairs:
                continue
            if not series_compatible(a["parsed"]["series"], c["parsed"]["series"]):
                seen_pairs.add(pair)
                conflicts.append({"code": "MCU_CONFLICT", "severity": "error",
                                  "message": "型号证据矛盾：%s（%s）vs %s（%s）" % (a["value"], a["source"], c["value"], c["source"])})
                continue
            ca, cc = cap_set(a["parsed"]), cap_set(c["parsed"])
            if not (ca and cc) or (ca & cc):
                continue                        # 组宏覆盖了对方的容量档（C8 + STM32F103xB 是正确配置，不是矛盾）
            seen_pairs.add(pair)
            if a["parsed"]["group"] or c["parsed"]["group"]:
                g, s = (a, c) if a["parsed"]["group"] else (c, a)
                cpair = tuple(sorted((s["value"], g["value"])))
                if cpair in seen_cap:
                    continue
                seen_cap.add(cpair)
                warnings.append({"code": "MCU_GROUP_MISMATCH", "severity": "warning",
                                 "message": "器件 %s（%s）不在组宏 %s（%s）覆盖的容量档（%s KB）内：HAL 按组宏那一档编译，"
                                            "通常照样能跑，但属于配置不实——启动文件、链接上限、SPL 密度宏都应以真实型号为准" % (
                                                s["value"], s["source"], g["value"], g["source"],
                                                "/".join(str(CAPACITY_KB.get(x, "?")) for x in sorted(cap_set(g["parsed"]))))})
            else:
                cpair = tuple(sorted((a["parsed"]["capacity"], c["parsed"]["capacity"])))
                if cpair in seen_cap:
                    continue
                seen_cap.add(cpair)
                warnings.append({"code": "MCU_CAPACITY_MISMATCH", "severity": "warning",
                                 "message": "型号证据容量位不一致：%s（%s）vs %s（%s）——同一子系列，HAL 工程常这样共用模板，能编译运行；"
                                            "但 Flash/RAM 上限与 SPL 密度宏以真实型号为准" % (a["value"], a["source"], c["value"], c["source"])})

    # ---- 启动文件：以参与编译的为准，磁盘上未引用的只做备注
    ref_names = set(s["name"] for s in startup_ref)
    for s in startup_disk:
        if s["name"] not in ref_names and not any(s["file"].replace("\\", "/").lower().endswith(r["file"].replace("\\", "/").lower())
                                                   for r in startup_ref):
            if gcc_text and s["name"] in build_names:
                startup_ref.append(dict(s, source="gcc/make"))
    ref_names = set(s["name"] for s in startup_ref)
    idle = [s for s in startup_disk if s["name"] not in ref_names]
    if idle:
        infos.append({"code": "STARTUP_UNREFERENCED",
                      "message": "磁盘上另有未参与编译的启动文件（不生效）：%s" % ", ".join(sorted(set(s["name"] for s in idle)))})
    startup_ev = startup_ref or [s for s in startup_disk if STARTUP_DENSITY_RE.search(s["name"])] or startup_disk
    startup_name = None
    for s in startup_ev:
        startup_name = startup_name or s["name"]
        md = STARTUP_DENSITY_RE.search(s["name"])
        if md:
            dens_ev.append({"value": md.group(1).upper(), "source": "startup:%s:%s" % (s["source"], s["name"]),
                            "confidence": "high" if s["source"] != "disk" else "medium"})
        elif s["name"].startswith("startup_stm32") and "f10x_" not in s["name"]:
            add_mcu(s["name"], "startup:文件名", "medium", s["name"])
    dev_series = set((mcu or {}).get("parsed", {}).get("series") or ())
    for s in startup_ref:                         # 参与编译的启动文件必须属于同一子系列
        stem = os.path.splitext(s["name"])[0].lower()
        token = re.sub(r"_(?:ld|md|hd|xl|cl|vl)+$", "", stem[len("startup_stm32"):]) if stem.startswith("startup_stm32") else None
        own = parse_mcu(s["device"]) if s.get("device") else None
        want = set((own or {}).get("series") or ()) or dev_series    # 启动文件来自某个 Keil 目标：只与该目标的 Device 比（.ioc 与 Keil 不一致由 MCU_CONFLICT 另报）
        if not token or token.startswith("f10x") or not want:
            continue
        sp = parse_mcu("STM32" + token)
        if sp.get("series") and not series_compatible(sp["series"], want):
            conflicts.append({"code": "STARTUP_MCU_MISMATCH", "severity": "error",
                              "message": "参与编译的启动文件 %s 属于 %s，但%s器件是 %s：启动文件按另一子系列生成，"
                                         "该子系列独有的中断（USB/CAN/DMA2 等）落到默认死循环，SystemInit 里的时钟寄存器也可能不对" % (
                                             s["name"], "/".join(sorted(sp["series"])), ("Keil 目标 %s 的" % s["device"]) if own else "",
                                             "/".join(sorted(want)))})
            break

    # ---- 密度宏（F1）
    density, density_source = None, None
    dev_flash = (mcu or {}).get("parsed", {}).get("flash_kb")
    exp_dens = f1_density_from_flash(dev_flash) if family == "F1" else None
    if family == "F1" and any(s in ("F105", "F107") for e in allm for s in e["parsed"]["series"]):
        exp_dens = "CL"
    if family == "F1":
        explicit = [e for e in dens_ev if e["source"].startswith(("keil:", "iar:", "gcc:", "source:"))]
        startup_d = [e for e in dens_ev if e["source"].startswith("startup:")]
        if explicit:
            density, density_source = explicit[0]["value"], explicit[0]["source"]
            vals = sorted(set(e["value"] for e in explicit))
            if len(vals) > 1:
                conflicts.append({"code": "DENSITY_DEFINE_CONFLICT", "severity": "error",
                                  "message": "密度宏多处定义且不一致：%s" % ", ".join("%s@%s" % (e["value"], e["source"]) for e in explicit)})
        elif keil and any(t.get("device") for t in keil["targets"]):
            density, density_source = exp_dens, "keil:Device（密度宏由器件数据库/器件包隐式提供，Define 里看不到）"
        elif startup_d:
            density, density_source = startup_d[0]["value"], startup_d[0]["source"]
        if exp_dens and density != exp_dens:
            conflicts.append({"code": "DENSITY_DEFINE_MISMATCH" if explicit else "STARTUP_MISMATCH", "severity": "error",
                              "message": "密度宏 STM32F10X_%s（%s）与型号 %s 的容量（%s KB → %s）不符" % (
                                  density, density_source, (mcu or {}).get("value"), dev_flash, exp_dens)})
        bad = [e for e in startup_d if density and e["value"] != density]
        if bad:
            conflicts.append({"code": "STARTUP_MISMATCH", "severity": "error",
                              "message": "启动文件（%s）对应 STM32F10X_%s，与 STM32F10X_%s 不符：中断向量表长度/起始地址错位" % (
                                  ", ".join(e["source"] for e in bad), bad[0]["value"], density)})
        if density is None and exp_dens:
            density, density_source = exp_dens, "由型号容量推导"
            if not keil:
                conflicts.append({"code": "DENSITY_DEFINE_MISSING", "severity": "error",
                                  "message": "未见密度宏 STM32F10X_%s（型号 %s）：stm32f10x.h 会 #error「请先选择器件类型」" % (exp_dens, (mcu or {}).get("value"))})

    # ---- HSE：.ioc / 工程 Define > hal_conf.h > 用户 #define > system 模板 > 库默认值
    hse, hse_source, hse_conf, hse_note = None, None, None, None
    proj_def = [d.split("=", 1)[1] for d in defines if d.upper().startswith("HSE_VALUE=")]
    if proj_def and proj_def[0].strip("UuLl()").isdigit():
        hse, hse_source, hse_conf = int(proj_def[0].strip("UuLl()")), "工程 Define HSE_VALUE=", "high"
    lib_default_hse = 25000000 if family in ("F2", "F4", "F7") else 8000000       # ST 各家族 conf 模板的出厂默认值
    for lst, what in ((hal_conf_hse, "*_hal_conf.h"), (user_hse, "用户源文件"), (system_hse, "system_stm32*.c/h")):
        by_file = OrderedDict()                         # 同一文件里的多个取值 = 条件编译分支，取最后一个（#else 分支）
        for f, v in lst:
            by_file[f] = v
        last = list(by_file.items())
        vals = sorted(set(v for _, v in last))
        if not vals:
            continue
        multi = ["%s（%s）" % (f, "/".join("%d" % x for x in sorted(set(v for ff, v in lst if ff == f))))
                 for f in by_file if len(set(v for ff, v in lst if ff == f)) > 1]
        if multi:
            infos.append({"code": "HSE_CONDITIONAL", "message": "%s 里 HSE_VALUE 有条件编译分支，取最后一个（#else 分支）：%s" % (what, "; ".join(multi))})
        if len(vals) > 1:
            warnings.append({"code": "HSE_AMBIGUOUS", "severity": "warning",
                             "message": "%s 里 HSE_VALUE 取值不一（%s），生效值取决于包含顺序" % (
                                 what, ", ".join("%d@%s" % (v, f) for f, v in last))})
        if hse is None:
            hse, hse_source = vals[0], "source:%s" % next(f for f, v in last if v == vals[0])
            hse_conf = "low" if vals[0] == lib_default_hse else "medium"
            if hse_conf == "low":
                hse_note = "等于库模板默认值 %g MHz，未必等于板载晶振，需向用户核对" % (vals[0] / 1e6)
    if hse_ev and hse_ev[0]["hz"] and hse_ev[0]["confidence"] == "high":
        hse, hse_source, hse_conf, hse_note = hse_ev[0]["hz"], hse_ev[0]["source"], "high", None
    elif hse is None and hse_ev and hse_ev[0]["hz"]:
        hse, hse_source, hse_conf = hse_ev[0]["hz"], hse_ev[0]["source"], "low"
    if hse is None and family == "F1" and not (hse_ev and hse_ev[0].get("state") == "off"):
        hse, hse_source, hse_conf = (25000000 if exp_dens == "CL" else 8000000), "库默认值（工程内未见 HSE_VALUE 定义）", "low"
        hse_note = "库默认值，未必等于板载晶振，需向用户核对"
    if hse is None and dev_hdr_hse:                           # the device header's library default: used last
        hse, hse_source, hse_conf = sorted(set(v for _, v in dev_hdr_hse))[0], "器件头默认值（%s）" % dev_hdr_hse[0][0], "low"
        hse_note = "库默认值，未必等于板载晶振，需向用户核对"
    if hse_ev and hse_ev[0].get("state") == "off":
        hse_note = ".ioc 中 HSE 关闭（用 HSI）"
        hse = hse_ev[0]["hz"] or hse
    if hse_ev and hse_ev[0]["hz"] and hse_ev[0]["confidence"] == "high":
        for lst, what in ((hal_conf_hse, "*_hal_conf.h"), (user_hse, "用户源文件")):
            for f, v in lst:
                if v != hse:
                    conflicts.append({"code": "HSE_MISMATCH", "severity": "error",
                                      "message": ".ioc 的 HSE_VALUE=%d，但 %s（%s）里是 %d：CubeMX 重新生成会改回 .ioc 的值" % (hse, what, f, v)})

    # ---- 主频：.ioc / SystemCoreClock= / 工程时钟函数 > ST 模板默认值
    delay_mhz = []                                   # [(文件, delay_init 的入参 MHz)]
    hsi_hz = 16000000 if family in ("F4", "F7", "L4", "G0", "G4", "WB", "WL", "U5", "H5", "H7") else 4000000
    for f in files:                                   # 用户文件里的时钟函数（与上面第二遍分开，避免重复读）
        if not f.lower().endswith(".c") or is_vendor(f, base):
            continue
        text, _ = read_text(f)
        relf = rel(f, rootdir)
        md = re.search(r"\bdelay_init\s*\(\s*(\d+)\s*\)", text)
        if md:
            delay_mhz.append((relf, int(md.group(1))))
        pllm, plln, pllp, pllmul = hal_pll(text)
        on_hsi = "RCC_PLLSOURCE_HSI" in text
        base_hz = hsi_hz if on_hsi else (hse if hse else 8000000)
        base_name = "HSI" if on_hsi else "HSE"
        base_conf = "medium" if on_hsi else hse_conf
        if plln and pllm and pllp:
            sysclk_ev.append({"hz": base_hz // pllm * plln // pllp, "confidence": base_conf,
                              "source": "source:%s 的 PLLM=%d/PLLN=%d/PLLP=%d × %s" % (relf, pllm, plln, pllp, base_name),
                              "pllm": pllm, "plln": plln, "pllp": pllp, "base": base_hz})
        elif pllmul:
            sysclk_ev.append({"hz": base_hz * pllmul, "confidence": base_conf,
                              "source": "source:%s 的 PLLMUL=%d × %s%s" % (relf, pllmul, base_name, "/2" if on_hsi and hsi_hz == 4000000 else "")})
        m = re.search(r"RCC_PLLConfig\s*\([^;]*?RCC_PLLMul_(\d+)", text, re.S)
        if m:
            base_hz = 4000000 if "RCC_PLLSource_HSI_Div2" in text else (hse if hse else 8000000)
            sysclk_ev.append({"hz": base_hz * int(m.group(1)), "confidence": "medium" if hse_conf in ("high", "medium") and base_hz != 4000000 else "low",
                              "source": "source:%s 的 RCC_PLLConfig(RCC_PLLMul_%s) × %s" % (
                                  relf, m.group(1), "HSI/2" if base_hz == 4000000 else "HSE")})
        m4 = re.search(r"[A-Za-z_]*clock_init\s*\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*(\d+)\s*)?\)", text, re.I)      # 正点原子 HAL 模板（sys.c）
        if m4 and hse:
            sysclk_ev.append({"hz": hse // int(m4.group(2)) * int(m4.group(1)) // int(m4.group(3)), "confidence": hse_conf,
                              "source": "source:%s 的 clock_init(PLLN=%s, PLLM=%s, PLLP=%s) × HSE（模板约定：入参依次为 N/M/P）" % (
                                  relf, m4.group(1), m4.group(2), m4.group(3))})
        for mc in re.finditer(r"[A-Za-z_]*clock_init\(\s*(\d+)\s*\)", text, re.I):
            base_hz = hse if hse else 8000000
            sysclk_ev.append({"hz": base_hz * int(mc.group(1)), "confidence": "low",
                              "source": "source:%s 的 clock_init(%s) × HSE（模板约定：单参=倍频数）" % (relf, mc.group(1))})
        mm = re.search(r"[A-Za-z_]*clock_init\s*\(\s*RCC_PLL_MUL(\d+)\s*\)", text, re.I)   # sys_stm32_clock_init(RCC_PLL_MUL9)
        if mm and hse:
            sysclk_ev.append({"hz": hse * int(mm.group(1)), "confidence": hse_conf,
                              "source": "source:%s 的 clock_init(RCC_PLL_MUL%s) × HSE（模板约定）" % (relf, mm.group(1))})
    rank = {"high": 0, "medium": 1, "low": 2}
    for relf_d, dm in delay_mhz:                      # 正点原子 delay 约定：delay_init(N) 的 N 就是 SYSCLK 的 MHz 数
        if any(e["hz"] and abs(e["hz"] - dm * 1000000) <= 500000 for e in sysclk_ev):
            for e in sysclk_ev:                       # 与时钟函数算出的主频吻合 → HSE 得到佐证，升为 high
                if (e["hz"] and abs(e["hz"] - dm * 1000000) <= 500000 and "clock_init" in (e["source"] or "")
                        and e["confidence"] != "high"):
                    e["confidence"], e["source"] = "high", e["source"] + "，且与 delay_init(%d) 的入参吻合" % dm
        else:
            sysclk_ev.append({"hz": dm * 1000000, "confidence": "low",
                              "source": "source:%s 的 delay_init(%d)（正点原子 delay 约定：入参=SYSCLK MHz）" % (relf_d, dm)})
    sysclk_ev.sort(key=lambda e: rank.get(e["confidence"], 3))
    if sysclk_ev and sysclk_ev[0]["confidence"] != "low":     # 只对「确属本工程」的 PLL 参数做范围检查
        top = sysclk_ev[0]
        if top.get("pllm") and family in PLL_RANGES:
            fin, vco = top["base"] // top["pllm"], top["base"] // top["pllm"] * top["plln"]
            lo, hi, vlo, vhi = PLL_RANGES[family]
            if not lo <= fin <= hi or not vlo <= vco <= vhi:
                warnings.append({"code": "PLL_RANGE", "severity": "warning",
                                 "message": "PLL 输入 %g MHz / VCO %g MHz 超出 %s 的允许范围（输入 %g~%g、VCO %g~%g MHz）：芯片不会按算出来的主频运行，"
                                            "通常是 HSE_VALUE 与实际晶振不符或 PLLM/N/P 抄错了别的工程" % (
                                                fin / 1e6, vco / 1e6, family, lo / 1e6, hi / 1e6, vlo / 1e6, vhi / 1e6)})
        elif family == "F1" and top["hz"] > 72000000:
            warnings.append({"code": "PLL_RANGE", "severity": "warning",
                             "message": "F1 的 PLL 输出上限 72 MHz，这里算出 %g MHz：PLLMUL 与输入频率的组合不成立" % (top["hz"] / 1e6)})
    sysclk, sysclk_source, sysclk_note = None, None, None
    if sysclk_ev:
        sysclk, sysclk_source = sysclk_ev[0]["hz"], sysclk_ev[0]["source"]
        if sysclk_ev[0]["confidence"] == "low":
            sysclk_note = "由默认值/模板约定推算，须以工程时钟函数为准"
    elif system_sysclk and "hz" in system_sysclk[0]:
        sysclk, sysclk_source = system_sysclk[0]["hz"], system_sysclk[0]["source"]
        sysclk_note = "ST 模板默认值；工程若自写时钟函数（SystemInit 被改写 / SystemClock_Config / Stm32_Clock_Init）则以工程为准"
    if sysclk is None and system_pll4 and hse and family in ("F2", "F4", "F7"):
        relf4, m4, m4_hse, n4, p4 = system_pll4[0]
        if m4_hse:
            m4 = max(1, int(round(hse / float(m4))))
        sysclk = hse // m4 * n4 // p4
        sysclk_source = "source:%s 的 PLL_M=%d/PLL_N=%d/PLL_P=%d × HSE（ST 模板默认值）" % (relf4, m4, n4, p4)
        sysclk_note = "ST 模板默认值；工程若自写时钟函数则以工程为准"
        if abs(hse / 1e6 - m4) > 1e-6:
            warnings.append({"code": "PLL_M_HSE_MISMATCH", "severity": "error",
                             "message": "%s 的 PLL_M=%d 是按 %d MHz 晶振配的，但工程 HSE_VALUE=%d（%g MHz）：主频不是设计值而是 %d MHz，"
                                        "波特率/定时器全部跟着偏（坑 55 家族）" % (relf4, m4, m4, hse, hse / 1e6, sysclk // 1000000)})
    R["clock"].update({"hse_hz": hse, "hse_source": hse_source, "hse_confidence": hse_conf, "hse_note": hse_note,
                       "sysclk_hz": sysclk, "sysclk_source": sysclk_source, "sysclk_note": sysclk_note,
                       "sysclk_candidates": sysclk_ev[:4]})

    # ---- VTOR 与链接区
    vtor, vtor_src = 0, None
    if vtor_ev:
        ve = max(vtor_ev, key=lambda v: v["offset"])
        vtor, vtor_src = ve["offset"], "%s:%d %s" % (ve["file"], ve["line"], ve["expr"])
    starts = sorted(set(int(x["start"], 0) for x in irom_ev))
    off = [s for s in starts if s not in (0, FLASH_BASE)]        # 0x0 = 复位后向量表缺省位置（STM32 经 0x0 别名启动；其它厂商 M0+ 的 Flash 就在 0x0）
    if vtor == 0:
        if off and len(starts) == 1:
            conflicts.append({"code": "VTOR_IROM_MISMATCH", "severity": "error",
                              "message": "链接区起点 0x%08X 但代码未设置 VTOR（复位后 VTOR=0，向量表取自 0x00000000 / 0x08000000）："
                                         "一开中断就进 Bootloader 的中断函数或 HardFault（坑 64；仅当 Bootloader 跳转前代设 VTOR 时例外）" % off[0]})
        elif off:
            warnings.append({"code": "VTOR_UNVERIFIED", "severity": "warning",
                             "message": "存在偏移链接区（%s）但未检出 VTOR 设置，请按子工程核对（Boot/App 成对工程常见）" % ", ".join("0x%08X" % s for s in off)})
    elif starts and vtor + FLASH_BASE not in starts:
        conflicts.append({"code": "VTOR_IROM_MISMATCH", "severity": "error",
                          "message": "VTOR=0x%08X（%s）但链接区起点为 %s：二者必须一致（坑 64）" % (
                              vtor + FLASH_BASE, vtor_src, ", ".join("0x%08X" % s for s in starts))})
    elif not starts:
        infos.append({"code": "VTOR_NO_IROM", "message": "检出 VTOR 偏移 0x%X（%s），但未找到链接区配置，无法核对" % (vtor, vtor_src)})

    # ---- 参数页落在链接区内（坑 67）
    seen = set()
    for c in flash_consts:
        for r in irom_ev:
            rs, ca = int(r["start"], 0), int(c["address"], 16)
            if rs <= ca < rs + r["size_kb"] * 1024 and ca != vtor + FLASH_BASE and (c["address"], c["file"]) not in seen:
                seen.add((c["address"], c["file"]))
                warnings.append({"code": "PARAM_PAGE_INSIDE_IROM", "severity": "warning",
                                 "message": "源码引用 Flash 地址 %s（%s）落在链接区 %s（%s，%d KB）内部：代码长过该地址会覆盖这份数据，链接器不报错（坑 67）" % (
                                     c["address"], c["file"], r.get("name") or "FLASH", r["source"], r["size_kb"])})
    if dev_flash and irom_ev and all(int(r["start"], 0) == FLASH_BASE for r in irom_ev):
        mx = max(r["size_kb"] for r in irom_ev)
        if mx <= dev_flash // 2:
            infos.append({"code": "BOOT_CANDIDATE", "message": "链接区 %d KB 不足芯片 Flash %d KB 的一半，可能是 Bootloader 或预留了参数区" % (mx, dev_flash)})

    # ---- 框架 / RTOS / 工具链
    hal_ev = compiled["hal"] > 0 or included["hal"] > 0 or api["hal"] > 0 or "USE_HAL_DRIVER" in defines or bool(ioc)
    spl_ev = compiled["spl"] > 0 or included["spl"] > 0 or api["spl"] > 0 or "USE_STDPERIPH_DRIVER" in defines
    if hal_ev and spl_ev:
        fw = "mixed"
        if compiled["hal"] and compiled["spl"]:
            conflicts.append({"code": "FRAMEWORK_MIX", "severity": "error",
                              "message": "SPL 与 HAL 源文件同时参与编译，两套库的时钟/中断定义互相冲突"})
        else:
            warnings.append({"code": "FRAMEWORK_MIX", "severity": "warning",
                             "message": "SPL 与 HAL 证据同时存在（可能分属不同 Target 或磁盘残留），请按编译清单核对"})
    else:
        fw = "hal" if hal_ev else "spl" if spl_ev else None
    if fw is None:
        infos.append({"code": "FRAMEWORK_UNKNOWN", "message": "未识别出库框架（可能是寄存器级工程）"})
    R["framework"] = fw
    R["ll_used"] = ll_used or compiled["ll"] > 0 or api["ll"] > 0
    R["rtos"] = rtos.most_common(1)[0][0] if rtos else None
    if R["rtos"] == "cmsis-rtos" and not rtos.get("freertos"):
        R["rtos"] = "cmsis-rtos（实现未知：FreeRTOS / RTX5 / mbed）"
    R["rtos_evidence"] = [{"name": k, "weight": v} for k, v in rtos.most_common()]
    if "zephyr" in kinds and not (mcu or {}).get("value"):
        infos.append({"code": "ZEPHYR_BOARD", "message": "Zephyr 应用：芯片由所选板级决定（boards/<板>/<板>.yaml 的 identifier、"
                                                   "<板>_defconfig 的 CONFIG_SOC）；"
                                                   "请看同级板级目录的工程块；本工具不分析 Zephyr 构建"})
    R["toolchain"] = [k for k in ("keil", "iar", "cubeide", "cmake", "make", "platformio", "zephyr") if k in kinds] or None
    R["cube_ioc"] = bool(ioc)
    if gcc_text.strip() and family in FPU_FAMILIES and "zephyr" not in kinds:
        if fpu_abi is None:
            warnings.append({"code": "FPU_ABI_SOFT", "severity": "warning",
                             "message": "GCC 工程未见 -mfloat-abi=hard（%s 家族带 FPU）：按软浮点编译，浮点慢数倍且 RTOS 不保存 FPU 上下文（坑 70）" % family})
        elif fpu_abi == "softfp":
            warnings.append({"code": "FPU_ABI_SOFTFP", "severity": "warning",
                             "message": "-mfloat-abi=softfp：调用约定仍是软浮点，性能低于 hard（坑 70）"})

    # ---- validator 命令：应用源文件必须在同一次调用里传齐（分目录各跑一次会漏跨文件审计，坑 110）
    app_c = [f for f in files if f.lower().endswith(".c") and not is_vendor(f, base) and not is_third_party(f)]
    app_dirs = set(os.path.dirname(f) for f in app_c)
    out_c = [f for f in app_c if not f.startswith(rootdir.rstrip(os.sep) + os.sep)]   # compile-list files outside the root
    stray_vendor_c = [f for f in files if f.lower().endswith(".c") and os.path.dirname(f) in app_dirs
                      and (is_vendor(f, base) or VENDOR_FILE_RE.match(os.path.basename(f)))]
    # 只装厂商文件的目录（如 Start、FWlib）：validator --dir 的跳过名单比这里窄，需显式排除
    excl = sorted(set(os.path.dirname(f) for f in files
                      if f.lower().endswith((".c", ".h", ".s")) and os.path.dirname(f) not in app_dirs
                      and (VENDOR_FILE_RE.match(os.path.basename(f)) or is_vendor(f, base))
                      and not validator_skips(f)))
    excl = [d for d in excl if not any(d != o and d.startswith(o + os.sep) for o in excl)]   # 嵌套只留最外层
    vd, vnote = validator_density(family, density)
    dens_arg = (" --density " + vd) if vd else ""
    validator_cmd, validator_note = None, None
    if not app_c:
        validator_cmd, validator_note = None, "未找到应用 .c 文件，无物可查"
    elif out_c:
        validator_cmd = "python scripts/validate_generated.py%s %s" % (dens_arg, ",".join('"%s"' % f for f in sorted(app_c)))
        validator_note = "编译清单里有 %d 个应用源文件位于工程目录 %s 之外（共享 BSP/Drivers）：validator 必须用上面这条显式列全文件，" \
                         "不能只递归工程目录；且一次调用传齐（坑 110）" % (len(out_c), rel(rootdir, base) or ".")
    elif not excl and not stray_vendor_c:
        validator_cmd = 'python scripts/validate_generated.py --dir "%s"%s' % (rootdir, dens_arg)
    else:
        conds = ["$_.Name -notmatch '(?i)%s'" % VENDOR_FILE_RE.pattern.replace("'", "''")]
        if excl:
            conds.append("$_.FullName -notmatch '(?i:^(?:%s))'" % "|".join(
                re.escape(d + os.sep) for d in excl).replace("'", "''"))
        validator_cmd = ('python scripts/validate_generated.py%s (Get-ChildItem -Recurse -File -Filter *.c -Path "%s" | '
                         "Where-Object { %s }).FullName" % (dens_arg, rootdir, " -and ".join(conds)))
        validator_note = "应用 .c 与厂商库混在同一棵目录树下%s：必须像这样一次调用传齐全部应用文件（逐目录分开跑会漏掉跨文件 ISR/volatile 审计，坑 110），" \
                         "并按文件名/目录排除厂商文件（validator --dir 自己只跳过 %s）" % (
                             "（排除 %s）" % "、".join(rel(d, rootdir) or "." for d in excl) if excl else "", "、".join(VALIDATOR_SKIP_PARTS))

    # ---- 输出
    R["mcu"] = {"value": (mcu or {}).get("value"), "source": (mcu or {}).get("source"), "confidence": (mcu or {}).get("confidence")}
    if dev_flash:
        R["mcu"]["flash_kb"] = dev_flash
    R["family"] = family
    R["density"] = {"value": density, "source": density_source, "validator_density": vd}
    if vnote:
        R["density"]["validator_note"] = vnote
    R["encodings"] = {k: v for k, v in enc_counter.items() if v}
    if gbk_files:
        infos.append({"code": "GBK_SOURCE", "message": "GBK 编码源文件 %d 个（读写须保持 GBK，坑 17）：%s%s" % (
            len(gbk_files), "、".join(gbk_files[:4]), " 等" if len(gbk_files) > 4 else ""), "files": gbk_files})
    if R["encodings"].get("utf-8-bom"):
        infos.append({"code": "BOM_SOURCE", "message": "含 UTF-8 BOM 源文件 %d 个" % R["encodings"]["utf-8-bom"]})
    R["pins"] = list(pins.values()) or None
    R["peripherals"] = sorted(periph) or None
    R["defines"] = list(defines)
    R["startup"] = startup_name
    R["vtor"] = {"offset": "0x%X" % vtor, "address": "0x%08X" % (vtor + FLASH_BASE), "source": vtor_src}
    R["irom"] = irom_ev or None
    R["iram"] = iram_ev or None
    R["main_dir"] = rel(min(main_dirs, key=len), base) if main_dirs else None
    R["validator_cmd"] = validator_cmd
    R["validator_dirs"] = [rel(d, base) for d in sorted(app_dirs)]
    R["validator_excluded_dirs"] = [rel(d, rootdir) for d in excl] or None
    R["validator_note"] = validator_note
    R["warnings"] = warnings
    R["conflicts"] = conflicts
    R["info"] = infos
    return R


# ---------------------------------------------------------------- 多工程归并
_PARSE_CACHE = {}


def _project_list(path, kind):
    """同一份工程文件只解析一次（归属判断与分析都要用编译清单）。"""
    key = (path, kind)
    if key not in _PARSE_CACHE:
        _PARSE_CACHE[key] = parse_keil(path) if kind == "keil" else parse_ewp(path) if kind == "iar" else None
    return _PARSE_CACHE[key]


def _resolved_refs(path, kind):
    """工程编译清单里磁盘上确实存在的文件（绝对路径，含厂商库）——只用于判断文件归属。"""
    k = _project_list(path, kind)
    if not k:
        return set()
    d = os.path.dirname(path)
    out = set()
    refs = [x for t in k["targets"] for x in t["files"] + [t.get("scatter")]] if kind == "keil" else k["files"] + [k.get("icf")]
    for r in refs:
        if not r:
            continue
        p = os.path.normpath(os.path.join(d, re.sub(r"\$PROJ_DIR\$", lambda _m: d, r.replace("/", os.sep), flags=re.I)))
        if os.path.isfile(p):
            out.add(p)
    return out


def _app_refs(path, kind, base):
    """工程编译清单里磁盘上确实存在、且不是厂商库的 .c/.s（绝对路径）。"""
    k = _project_list(path, kind)
    if not k:
        return []
    refs = [f for t in k["targets"] for f in t["files"]] if kind == "keil" else k["files"]
    d = os.path.dirname(path)
    out = set()
    for r in refs:
        p = os.path.normpath(os.path.join(d, re.sub(r"\$PROJ_DIR\$", lambda _m: d, r.replace("/", os.sep), flags=re.I)))
        if (os.path.isfile(p) and p.lower().endswith((".c", ".s")) and not VENDOR_FILE_RE.match(os.path.basename(p))
                and not is_third_party(p) and not is_vendor(p, base)):
            out.add(p)
    return sorted(out)


def find_roots(files, base):
    """返回 ({工程目录: set(工程类型)}, {工程目录: set(编译清单里位于工程目录之外的应用文件)})。

    工程目录 = 工程文件所在目录与「编译清单里的应用源文件目录」的最近公共祖先（Keil 常把 .uvprojx 放在
    Projects/MDK-ARM、源码放在兄弟目录）。向上取公共祖先时，若上一级目录的子树里还有别的 Keil/IAR 工程文件
    （不在本工程文件所在目录），就不再往上——否则共用顶层 Drivers/ 的多板仓库会被并成一个工程；
    被截在外面的源文件（共享 BSP）记进第二个返回值，随本工程一起分析。
    只有 .ioc/.cproject 的目录不单独吸收子工程：它落在某个工程目录里就并给那个工程。
    """
    def kind_of(f):
        b, ext = os.path.basename(f).lower(), os.path.splitext(f)[1].lower()
        if ext in (".uvprojx", ".uvproj"):
            return "keil"
        if ext == ".ioc":
            return "cubemx"
        if ext == ".ewp":
            return "iar"
        if b == "platformio.ini":
            return "platformio"
        if b == ".cproject":
            return "cubeide"
        if b == "prj.conf" or b == "board.cmake":   # Zephyr 应用 / 板级目录：只认工程根（构建由 Zephyr 自己管），免得被并进前缀相近的相邻工程
            return "zephyr"
        if b == "cmakelists.txt":                  # 只有带 project() 的顶层 CMakeLists 才算工程；.cmake 工具链片段不算
            t = read_text(f)[0]
            if re.search(r"find_package\s*\(\s*Zephyr", t):
                return "zephyr"
            if re.search(r"^\s*project\s*\(", t, re.M | re.I) and re.search(r"arm-none-eabi|STM32|cortex-m", t, re.I):
                return "cmake"
        elif b == "makefile" or b.startswith("makefile.") or ext == ".mk":
            if re.search(r"arm-none-eabi|STM32|cortex-m", read_text(f)[0], re.I):
                return "make"
        return None

    proj = [(f, k) for f in files for k in (kind_of(f),) if k]

    def foreign(d, own):                           # d 的子树里有不位于 own 的 Keil/IAR 工程文件
        pre = d.rstrip(os.sep) + os.sep
        return any(k in ("keil", "iar") and os.path.dirname(pf) != own and os.path.dirname(pf).startswith(pre)
                   for pf, k in proj)

    raw, outside, raw_refs = OrderedDict(), {}, {}
    for f, kind in proj:
        P = os.path.dirname(f)
        if kind in ("keil", "iar"):
            raw_refs[f] = _resolved_refs(f, kind)
        own = _app_refs(f, kind, base) if kind in ("keil", "iar") else []
        cand = P
        if own:
            common = os.path.commonpath([P] + sorted(set(os.path.dirname(x) for x in own)))
            cur = P
            while cur != common:
                nxt = os.path.dirname(cur)
                if nxt == cur or foreign(nxt, P):
                    break
                cur = nxt
            cand = cur
            pre = cand.rstrip(os.sep) + os.sep
            far = [x for x in own if not x.startswith(pre)]
            if far:
                outside.setdefault(cand, set()).update(far)
        raw.setdefault(cand, set()).add(kind)

    build = OrderedDict((d, ks) for d, ks in raw.items() if ks - {"cubemx", "cubeide"})
    roots = OrderedDict()
    for d in sorted(build, key=lambda x: x.count(os.sep)):       # 嵌套的构建工程并入最近的上级构建工程
        parent = next((p for p in roots if d.startswith(p.rstrip(os.sep) + os.sep)), None)
        if parent:
            roots[parent] |= build[d]
            if d in outside:
                outside.setdefault(parent, set()).update(outside.pop(d))
        else:
            roots[d] = set(build[d])
    for d in raw:
        if d in build:
            continue
        inside = next((p for p in roots if d.startswith(p.rstrip(os.sep) + os.sep)), None)
        under = [p for p in roots if p.startswith(d.rstrip(os.sep) + os.sep)]
        if inside:
            roots[inside] |= raw[d]                # .ioc 在某工程目录里面：并给该工程
        elif len(under) == 1:
            roots[under[0]] |= raw[d]              # .ioc 在唯一构建工程上面（CubeMX 容器）：并给该工程
        elif not under:
            roots[d] = set(raw[d])                 # 只有 .ioc/.cproject：仍是一个工程根
            # .ioc 下面有多个构建工程根（Boot/App 共用容器）：不单独成根，.ioc 文件按目录归属
    refs = {}                                       # 被引用文件 -> 引用它的工程根集合（被并进上级的工程目录算作上级）
    for f, fs in raw_refs.items():
        P = os.path.dirname(f)
        top = next((p for p in roots if P.startswith(p.rstrip(os.sep) + os.sep)), P)
        for x in fs:
            refs.setdefault(x, set()).add(top)
    return OrderedDict((d, roots[d]) for d in sorted(roots)), outside, refs


def assign_files(roots, files, refs=None):
    """文件归到前缀最长的工程目录；返回 (归属结果, 未归属文件数)。

    不在任何工程目录下的文件按两条规则认领，认领不到就不分析。不能退而取「公共前缀最长」：兄弟目录常只差
    一个后缀（rtos/rocketpi_freertos/… 与 rtos/rocketpi_zephyr/…），未识别的工程树会被并进前缀相近的那个工程，
    污染它的 RTOS / 库 / 型号证据。
      1. 只被一个工程的编译清单引用 → 归它（共享 BSP、库文件）；
      2. 与某个工程同在一个容器目录里、该工程直接位于容器下，且文件所在的子树里没有别的工程（Keil 把 .uvprojx 放在
         MDK-ARM/，.ioc 与 Core/ 在上一级；IAR 的 app/、Libraries/ 与 EWARM/ 平级）。容器里有多个直接子工程时
         （EWARM/ 与 RVMDK/ 平级共用 app/）谁都不归，除非只有其中一个工程的编译清单引用它（规则 1）。
    只有一个工程时仍全归它。"""
    rl = list(roots)
    out = OrderedDict((d, []) for d in rl)
    if len(rl) == 1:
        out[rl[0]].extend(files)
        return out, 0
    pres = [(d.rstrip(os.sep) + os.sep, d) for d in rl]
    rest = 0
    for f in files:
        hit = max(((len(pre), d) for pre, d in pres if f.startswith(pre)), default=None)
        owners = (refs or {}).get(f)
        if not hit and owners and len(owners) == 1:
            hit = (0, next(iter(owners)))
        if not hit:
            d0 = os.path.dirname(f)
            cand = []
            for r in rl:
                try:
                    ca = os.path.commonpath([d0, r])
                except ValueError:
                    continue
                if ca == r or r.count(os.sep) != ca.count(os.sep) + 1:
                    continue
                ca_pre = ca.rstrip(os.sep) + os.sep
                crowded = False
                for p in rl:                             # 文件所在子树里还有别的工程 → 不认领
                    if p == r or not p.startswith(ca_pre):
                        continue
                    try:
                        cp = os.path.commonpath([d0, p])
                    except ValueError:
                        continue
                    if cp != ca and cp != d0:
                        crowded = True
                        break
                if not crowded:
                    cand.append((ca, r))
            if cand:
                deep = max(ca.count(os.sep) for ca, _ in cand)
                near = {r for ca, r in cand if ca.count(os.sep) == deep}
                if len(near) == 1:
                    hit = (0, near.pop())
        if hit:
            out[hit[1]].append(f)
        else:
            rest += 1
    return out, rest


def _clock_line(c):
    return "时钟: HSE %s [%s]   SYSCLK %s [%s]%s%s" % (
        ("%d Hz" % c["hse_hz"]) if c["hse_hz"] else "关闭/未知", c["hse_source"] or "-",
        ("%d Hz" % c["sysclk_hz"]) if c["sysclk_hz"] else "未知", c["sysclk_source"] or "-",
        "   ※ %s" % c["hse_note"] if c["hse_note"] else "",
        "   ※ %s" % c["sysclk_note"] if c["sysclk_note"] else "")


def format_summary(R):
    mc, c, d = R["mcu"], R["clock"], R["density"]
    L = ["工程: %s（%s）" % (R["dir"], " + ".join(R["toolchain"] or ["仅源码"]))]
    L.append("芯片: %s%s   家族: %s   Flash: %s   密度宏: %s" % (
        mc["value"] or "未识别", "  [%s]" % mc["source"] if mc["source"] else "", R["family"] or "未识别",
        ("%d KB" % mc["flash_kb"]) if mc.get("flash_kb") else "未知",
        ("STM32F10X_" + d["value"] + "  [%s]" % d["source"]) if d["value"] else "不适用/未知"))
    if "zephyr" in (R["toolchain"] or []) and not (c["hse_hz"] or c["sysclk_hz"]):
        L.append("时钟: Zephyr（时钟树由板级设备树的 clock 节点决定，未解析）")
    else:
        L.append(_clock_line(c))
    regions = "   ".join("%s %s +%d KB [%s]" % (r.get("name") or "FLASH", r["start"], r["size_kb"], r["source"])
                         for r in (R["irom"] or []) + (R["iram"] or []))
    if not regions and "zephyr" in (R["toolchain"] or []):
        regions = "Zephyr（链接区由所选板级与分区表决定，未解析）"
    L.append("链接区: %s   VTOR: %s%s" % (regions or "未找到工程链接区配置", R["vtor"]["address"],
                                         "" if R["vtor"]["offset"] == "0x0" else "（偏移 %s，%s）" % (R["vtor"]["offset"], R["vtor"]["source"])))
    L.append("库: %s%s   RTOS: %s   启动文件: %s" % (
        R["framework"] or "未识别", "（用到 LL）" if R["ll_used"] else "", R["rtos"] or "无（裸机）",
        R["startup"] or "未找到"))
    if R["defines"]:
        L.append("Define: %s" % ", ".join(R["defines"]))
    if R["pins"]:
        L.append("引脚(.ioc): %s" % ", ".join(
            "%s=%s%s" % (p["pin"], p["signal"] or p["mode"] or "?", "=" + p["label"] if p["label"] else "") for p in R["pins"]))
        L.append("外设: %s" % ", ".join(R["peripherals"] or []))
    if R["encodings"]:
        L.append("编码: %s" % ", ".join("%s×%d" % kv for kv in sorted(R["encodings"].items())))
    L.append("validator: %s" % (R["validator_cmd"] or "无应用源文件"))
    if R["validator_note"]:
        L.append("  ※ %s" % R["validator_note"])
    L.append("冲突: %s" % ("无" if not R["conflicts"] else ""))
    for x in R["conflicts"] + R["warnings"]:
        L.append("  %s[%s] %s" % ("冲突" if x["severity"] == "error" else "警告", x["code"], x["message"]))
    for x in R["info"]:
        L.append("  备注[%s] %s" % (x["code"], x["message"]))
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description="STM32 现成工程结构探测（只读）")
    ap.add_argument("paths", nargs="+", help="工程目录或工程文件")
    ap.add_argument("--json", action="store_true", help="输出 JSON（默认输出摘要文本）")
    args = ap.parse_args()
    results = []
    for p in args.paths:
        if not os.path.exists(p):
            print("路径不存在: %s" % p, file=sys.stderr)
            return 2
        base = os.path.dirname(os.path.abspath(p)) if os.path.isfile(p) else os.path.abspath(p)
        files = list(walk_files(base))
        roots, outside, refs = find_roots(files, base)
        if roots:
            grouped, rest = assign_files(roots, files, refs)
            for d, fs in grouped.items():
                results.append(analyze_root(d, sorted(set(fs) | outside.get(d, set())), base, set(roots[d])))
            if rest:
                results[0]["info"].append({"code": "UNOWNED_FILES",
                                          "message": "另有 %d 个文件不在任何工程目录下，未分析（未识别的工程树、文档或资源）" % rest})
        else:
            results.append(analyze_root(base, files, base, set()))
    n_conf = sum(1 for r in results for c in r["conflicts"] if c["severity"] == "error")
    if args.json:
        out = OrderedDict([("schema_version", 1), ("tool", "detect_mcu_project.py")])
        out.update(results[0] if len(results) == 1 else {"roots": results})
        out["conflict_count"] = n_conf
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        for r in results:
            print(format_summary(r))
            print()
    return 1 if n_conf else 0


if __name__ == "__main__":
    sys.exit(main())
