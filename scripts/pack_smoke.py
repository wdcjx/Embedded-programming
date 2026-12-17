#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发布形态烟测：真的 npm pack 一次，检查用户装到的那份包。

为什么要有它（参照 dsh-stm32 仓库的 pack-smoke.mjs 记录的真实事故）：
源码目录里测得到的，不等于用户装到的那份包没问题。
- npm 打包永远排除 .gitignore（它同时是 npm 的忽略过滤器）：曾有必需文件
  因此永远进不了包，源码开发时一切正常、npm 安装的用户 100% 失败；
- 打包清单（files）与运行时路径对不上时，单测全绿而安装形态必炸。

本脚本做四件事：
  1. `npm pack --ignore-scripts --json` 打到临时目录，记录 tarball 体积；
  2. 用 tarfile 解包（能读 pax 扩展头，比 Windows 自带 bsdtar 可靠），检查：
     必需文件齐全、SKILL.md 全部相对链接目标都在包内、包内无图片/压缩包/
     可执行/固件文件、tarball ≤ MAX_TARBALL、package.json 无运行时依赖；
  3. 若本机有 node：跑 tests/bundle_smoke.mjs <解包根>，用伪 ctx 执行
     dsh/index.js，回放技能注册表的候选/定义校验（含 resourceBase 下的资源）；
  4. 任何一项失败 exit 1；npm/node 缺失时：CI 环境算失败（工作流已配
     actions/setup-node），本机打印 SKIP 并 exit 0。

本地：python scripts/pack_smoke.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, 'SKILL.md')
MAX_TARBALL = 2 * 1024 * 1024  # 当前约 0.58 MB；上限给 2 MB 余量，也挡住塞大文件

REQUIRED = [
    'SKILL.md', 'README.md', 'CHANGELOG.md', 'ROADMAP.md', 'CONTRIBUTING.md', 'LICENSE',
    'package.json', 'cordis.patch.yml', 'dsh/index.js',
    'locale/en.json', 'locale/zh.json',
    'references/index.md', 'references/known-pitfalls.md', 'references/symptom-quickref.md',
    'scripts/validate_generated.py', 'scripts/detect_mcu_project.py', 'scripts/ci_check.py',
    'scripts/pack_smoke.py',
    'templates/main.c', 'templates/main_hal.c', 'templates/main_rtos_spl.c', 'templates/FreeRTOSConfig.h',
    'examples/blink_uart_demo/main.c',
    'tests/evals.json', 'tests/run_rule_tests.py', 'tests/bundle_smoke.mjs',
    'assets/spl-project-template.md',
]
FORBIDDEN_EXT = ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp', '.pdf', '.zip', '.7z',
                 '.rar', '.exe', '.dll', '.so', '.bin', '.hex', '.elf')

failures = []


def check(name, ok, detail=''):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ''))
    if not ok:
        failures.append(name)


def find_exe(names):
    for n in names:
        p = shutil.which(n)
        if p:
            return p
    return None


def main():
    npm = find_exe(['npm', 'npm.cmd'])
    node = find_exe(['node', 'node.exe'])
    strict = bool(os.environ.get('CI'))
    if not npm or not node:
        msg = '未找到 npm/node（发布形态烟测需要 Node.js；CI 已配置 actions/setup-node）'
        if strict:
            check('npm 与 node 可用（CI 环境）', False, msg)
            return 1
        print('SKIP: ' + msg)
        return 0

    pkg = json.load(open(os.path.join(ROOT, 'package.json'), encoding='utf-8'))
    deps = pkg.get('dependencies') or {}
    check('package.json 无运行时依赖（dependencies 为空）', not deps,
          f'dependencies={deps}' if deps else '')

    tmp = tempfile.mkdtemp(prefix='embed_pack_')
    try:
        r = subprocess.run(
            [npm, 'pack', '--ignore-scripts', '--pack-destination', tmp, '--json'],
            cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
        if r.returncode != 0:
            check('npm pack 成功', False, ((r.stderr or '') + (r.stdout or '')).strip()[-400:])
            return 1
        try:
            data = json.loads(r.stdout)
            info = data[0]
            tgz = os.path.join(tmp, info['filename'])
        except (ValueError, IndexError, KeyError, TypeError):
            check('npm pack --json 可解析', False, (r.stdout or '').strip()[-300:])
            return 1
        size = os.path.getsize(tgz)
        check(f'tarball 体积 ≤ {MAX_TARBALL // 1024} KB', size <= MAX_TARBALL, f'{size / 1024:.1f} KB')

        pkgdir = os.path.join(tmp, 'pkg')
        names = []
        with tarfile.open(tgz, 'r:gz') as tf:
            for m in tf.getmembers():
                if not m.isfile():
                    continue
                parts = m.name.replace('\\', '/').split('/')
                rel = '/'.join(parts[1:]) if parts and parts[0] == 'package' else '/'.join(parts)
                names.append(rel)
            if hasattr(tarfile, 'data_filter'):
                tf.extractall(pkgdir, filter='data')
            else:
                tf.extractall(pkgdir)
        nameset = set(names)
        # npm tarballs store everything under a single "package/" directory
        extracted_root = os.path.join(pkgdir, 'package')
        if not os.path.isdir(extracted_root):
            extracted_root = pkgdir

        missing = [x for x in REQUIRED if x not in nameset]
        check(f'打包: {len(REQUIRED)} 个必需文件齐全', not missing,
              ('缺: ' + ', '.join(missing)) if missing else f'共 {len(nameset)} 个文件')

        bad_ext = [n for n in names if n.lower().endswith(FORBIDDEN_EXT)]
        check('打包: 无图片/压缩包/可执行/固件文件', not bad_ext,
              f'发现: {bad_ext[:6]}' if bad_ext else '')

        skill_txt = open(SKILL, encoding='utf-8').read()
        targets = [t for t in sorted(set(
            re.findall(r'\]\(([^)#\s]+)(?:#[^)]*)?\)', skill_txt)))
            if not re.match(r'^(?:[a-z]+:|#|/)', t)]
        lost = [t for t in targets if t not in nameset]
        check(f'打包: SKILL.md 全部相对链接目标（{len(targets)} 个）都在包内', not lost,
              f'装进 DSH 后会缺: {lost}' if lost else '')

        smoke = os.path.join(ROOT, 'tests', 'bundle_smoke.mjs')
        r2 = subprocess.run([node, smoke, extracted_root], capture_output=True, text=True,
                            encoding='utf-8', errors='replace')
        ok2 = r2.returncode == 0 and 'BUNDLE SMOKE OK' in r2.stdout
        detail = ''
        if not ok2:
            detail = ((r2.stderr or '').strip() or (r2.stdout or '').strip())[-400:]
        check('打包: 解包后 tests/bundle_smoke.mjs 伪 ctx 加载通过（dsh/index.js + 资源根目录）', ok2, detail)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print()
    if failures:
        print(f'发布形态烟测: FAIL（{len(failures)} 项未过）')
        return 1
    print('发布形态烟测: PASS')
    return 0


if __name__ == '__main__':
    sys.exit(main())
