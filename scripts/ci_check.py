#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CI 回归：validator 判定基线 + 仓库一致性检查。

本地可跑：python scripts/ci_check.py（在仓库根目录执行）。
CI 中由 .github/workflows/ci.yml 调用，exit 0 = 全部通过。

检查项：
  1. validator 七样本基线（含 L0 密度样本）（三 bad_sample 必须 FAIL 且违规/警告数精确匹配，
     三 templates 必须 PASS 且违规=0）——防规则漂移（误报/漏报都会被抓住）
  2. references/ 目录与 SKILL.md 资源表双向一致（表里有的文件必须存在；
     目录里的文档必须都在表中）
  3. known-pitfalls.md 坑编号连续 1..N（无重号/跳号）
  4. README.md 中坑计数声明 == known-pitfalls.md 实际条数（防忘更新）
  5. README.md 文件树覆盖 references/ 全部文档（防新增文档忘加文件树行）
  6. validator EMBED MANIFEST 聚合基线（--dir 两样本目录：冲突组必须 FAIL 且
     报引脚冲突；干净组必须 PASS——防聚合规则漂移）
  7. CONTRIBUTING.md 坑计数若硬编码必须 == 实际（历史两次漂移 48->73->109）
  8. 坑域速查表零孤儿：每个坑号至少挂在一个域行上（症状定位不漏坑）
  9. tests/evals.json 契约：id 唯一 / 类别固定四类 / 引用文档全部存在 / answer_signals 非空
 10. 答复信号检查器自测（scripts/check_eval_answer.py --self-test）
 11. 工程结构检测器冒烟（scripts/detect_mcu_project.py 跑 examples/blink_uart_demo）
 12. DSH bundle 清单（package.json / cordis.patch.yml / dsh/index.js / locale / 相对链接 ↔ files 覆盖）
 13. 发布形态烟测（scripts/pack_smoke.py：npm pack 解包后检查必需文件、无图片、体积、零依赖，伪 ctx 加载 dsh/index.js）
 14. 防陈旧数字：SKILL.md 不硬编码 references 篇数；README「N 项静态回归」== 本次检查项总数
"""
import glob
import io
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VAL = os.path.join(ROOT, 'scripts', 'validate_generated.py')

# (相对路径, 预期判定, 预期 VIOLATION, 预期 WARNING[, density])
BASELINE = [
    ('tests/bad_sample.c',       'FAIL', 10, 1),
    ('tests/bad_sample_rtos.c',  'FAIL', 4, 1),
    ('tests/bad_sample_hal.c',   'FAIL', 3, 1),
    ('templates/main.c',         'PASS', 0, 1),
    ('templates/main_rtos_spl.c','PASS', 0, 1),
    ('templates/main_hal.c',     'PASS', 0, 0),
    ('tests/l0_it_sample.c',     'PASS', 0, 0, 'l0'),
    # lexer 顺序回归（V9）：字符字面量 '"' 必须先于字符串处理，否则假字符串吞掉违规
    ('tests/char_lit_trap.c',    'FAIL', 2, 1),
]

failures = []
checks_done = [0]


def check(name, ok, detail=''):
    checks_done[0] += 1
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ''))
    if not ok:
        failures.append(name)


# ---------- 1. validator 基线 ----------
for row in BASELINE:
    rel, verdict, exp_v, exp_w = row[:4]
    density = row[4] if len(row) > 4 else 'md'
    path = os.path.join(ROOT, rel)
    if not os.path.isfile(path):
        check(f"validator: {rel} 存在", False, '文件缺失')
        continue
    cmd = [sys.executable, VAL, path]
    if density != 'md':
        cmd += ['--density', density]
    r = subprocess.run(cmd,
                       capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    m = re.search(r'违规\(VIOLATION\):\s*(\d+)\s+警告\(WARNING\):\s*(\d+)', r.stdout)
    v = re.search(r'结果:\s*(PASS|FAIL)', r.stdout)
    got_verdict = v.group(1) if v else '?'
    got_v = int(m.group(1)) if m else -1
    got_w = int(m.group(2)) if m else -1
    ok = (got_verdict == verdict and got_v == exp_v and got_w == exp_w)
    check(f"validator: {rel} -> {verdict} V={exp_v} W={exp_w} density={density}",
          ok, f"实际 {got_verdict} V={got_v} W={got_w}" if not ok else '')

# ---------- 2. references <-> 资源索引（index.md，v0.15.0 迁出 SKILL.md）----------
skill_path = os.path.join(ROOT, 'SKILL.md')
skill = open(skill_path, encoding='utf-8').read()
index_path = os.path.join(ROOT, 'references', 'index.md')
index_doc = open(index_path, encoding='utf-8').read() if os.path.exists(index_path) else ''
check('references/index.md 存在且被 SKILL.md 引用',
      bool(index_doc) and 'references/index.md' in skill,
      'SKILL.md 未指向 index.md' if 'references/index.md' not in skill else '')
listed = set(re.findall(r'`(references/[A-Za-z0-9._-]+\.md)`', skill + '\n' + index_doc))
actual = {f'references/{f}' for f in os.listdir(os.path.join(ROOT, 'references'))
          if f.endswith('.md') and f != 'index.md'}  # index.md 是索引自身，不要求登记
missing_files = sorted(listed - actual)
unlisted = sorted(actual - listed)
check('资源索引 -> 文件存在', not missing_files,
      f'表中有但文件缺失: {missing_files}' if missing_files else '')
check('references/ 文件全部登记在资源索引', not unlisted,
      f'未登记: {unlisted}' if unlisted else '')

# ---------- 3. known-pitfalls 编号连续 ----------
kp_path = os.path.join(ROOT, 'references', 'known-pitfalls.md')
kp = open(kp_path, encoding='utf-8').read()
nums = [int(n) for n in re.findall(r'^(\d+)\. \*\*', kp, re.M)]
expected_seq = list(range(1, len(nums) + 1))
check(f'known-pitfalls 编号连续 1..{len(nums)}', nums == expected_seq,
      f'实际序列异常（重号/跳号）: {nums}' if nums != expected_seq else '')

# ---------- 4. README 坑计数一致 ----------
readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
declared = set(int(n) for n in re.findall(r'坑清单\s*(\d+)\s*条', readme))
declared |= set(int(n) for n in re.findall(r'（(\d+)\s*条实测坑）', readme))
check(f'README 坑计数声明 == 实际 {len(nums)} 条',
      declared == {len(nums)},
      f'声明值 {sorted(declared)} != 实际 {len(nums)}' if declared != {len(nums)} else '')

# ---------- 7. CONTRIBUTING 坑计数（防漂移） ----------
contrib_path = os.path.join(ROOT, 'CONTRIBUTING.md')
if os.path.exists(contrib_path):
    contrib = open(contrib_path, encoding='utf-8').read()
    m = re.search(r'(\d+)\s*条实测坑', contrib)
    check('CONTRIBUTING 坑计数（无硬编码或与实际一致）',
          (not m) or int(m.group(1)) == len(nums),
          f'声明 {m.group(1)} != 实际 {len(nums)}' if m and int(m.group(1)) != len(nums) else '')

# ---------- 8. 坑域速查表零孤儿 ----------
dom = set()
for line in kp.splitlines():
    if line.startswith('|') and re.match(r'^\| [^|]+ \| [\d, ]+ \|', line):
        dom |= set(int(x) for x in re.findall(r'\d+', line.split('|')[2]))
orphans = sorted(set(nums) - dom)
check(f'坑域速查表覆盖全部 {len(nums)} 条（零孤儿）', not orphans,
      f'孤儿坑（未挂任何域行）: {orphans}' if orphans else '')

# ---------- 5. README 文件树覆盖 references 全部文档 ----------
readme_md_names = set(re.findall(r'([a-z0-9][a-z0-9-]*\.md)', readme))
ref_names = {f for f in os.listdir(os.path.join(ROOT, 'references'))
             if f.endswith('.md')}
not_in_readme = sorted(ref_names - readme_md_names)
check('README 文件树覆盖 references 全部文档', not not_in_readme,
      f'README 未提及: {not_in_readme}' if not_in_readme else '')

# ---------- 6. validator EMBED MANIFEST 聚合基线 ----------
# (目录, 预期判定, 预期 VIOLATION, 预期 WARNING, 额外断言的输出关键词)
AGG_BASELINE = [
    ('tests/project_conflict', 'FAIL', 1, 0, '引脚冲突'),
    ('tests/manifest_ok',      'PASS', 0, 0, '聚合检查'),
]
for rel, verdict, exp_v, exp_w, keyword in AGG_BASELINE:
    d = os.path.join(ROOT, rel)
    if not os.path.isdir(d):
        check(f"validator 聚合: {rel} 存在", False, '目录缺失')
        continue
    r = subprocess.run([sys.executable, VAL, '--dir', d],
                       capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    m = re.search(r'违规\(VIOLATION\):\s*(\d+)\s+警告\(WARNING\):\s*(\d+)', r.stdout)
    v = re.search(r'结果:\s*(PASS|FAIL)', r.stdout)
    got_verdict = v.group(1) if v else '?'
    got_v = int(m.group(1)) if m else -1
    got_w = int(m.group(2)) if m else -1
    ok = (got_verdict == verdict and got_v == exp_v and got_w == exp_w
          and keyword in r.stdout)
    check(f"validator 聚合: {rel} -> {verdict} V={exp_v} W={exp_w} 含「{keyword}」",
          ok, f"实际 {got_verdict} V={got_v} W={got_w}" if not ok else '')

# ---- 版本一致性（v0.14.1 审计 S3 防再犯）：SKILL frontmatter == CHANGELOG 顶节 ----
skill_txt = open(os.path.join(ROOT, 'SKILL.md'), encoding='utf-8').read()
m_skill_ver = re.search(r'^version:\s*([0-9.]+)\s*$', skill_txt, re.M)
skill_ver = m_skill_ver.group(1) if m_skill_ver else '?'
cl_txt = open(os.path.join(ROOT, 'CHANGELOG.md'), encoding='utf-8').read()
m_cl_ver = re.search(r'^## (v[0-9.]+)', cl_txt, re.M)
cl_ver = (m_cl_ver.group(1)[1:] if m_cl_ver else '?')
check("版本一致: SKILL version == CHANGELOG 顶节", skill_ver == cl_ver,
      f"SKILL={skill_ver} CHANGELOG={cl_ver}（发版忘同步 CHANGELOG）" if skill_ver != cl_ver else '')

# ---- README references 篇数声明 == 实际（v0.14.1 审计 S3 防再犯）----
n_refs = len([f for f in glob.glob(os.path.join(ROOT, 'references', '*.md'))
               if not f.endswith('index.md')])  # index.md 是索引自身，不计篇数
rdme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
counts = set()
for m_cnt in re.finditer(r'(\d+)\s*(?:篇 references|on-demand reference docs?)', rdme):
    counts.add(int(m_cnt.group(1)))
ok_refs = counts == {n_refs} and counts
check(f"README 篇数声明 == references 实际 {n_refs} 篇", ok_refs,
      f"README 声明 {sorted(counts)} vs 实际 {n_refs}" if not ok_refs else '')

# ---- 规则级单测：每条用例必须触发自己的规则 ID（含多密度用例）----
r = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'run_rule_tests.py')],
                   capture_output=True, text=True,
                   encoding='utf-8', errors='replace')
n_pass = len(re.findall(r'^\[PASS\]', r.stdout, re.M))
detail = ''
if r.returncode != 0:
    lines = [ln for ln in (r.stdout + r.stderr).splitlines() if 'FAIL' in ln]
    detail = lines[-1] if lines else (r.stderr.strip() or '见输出')
m_total = re.search(r'规则级单测: (\d+)/(\d+) 通过', r.stdout)
total = int(m_total.group(2)) if m_total else 0
check(f"规则级单测: run_rule_tests {total} 条 ({n_pass}/{total})",
      r.returncode == 0 and n_pass == total, detail)

# ---- tests/evals.json 契约（v0.15.1）：id 唯一 / 类别固定 / 引用文档存在 ----
import json
evals_path = os.path.join(ROOT, 'tests', 'evals.json')
if os.path.exists(evals_path):
    try:
        ev = json.load(io.open(evals_path, encoding='utf-8'))
        cases = ev.get('cases', [])
        ids = [c.get('id') for c in cases]
        CATS = {'generation', 'discipline', 'symptom', 'danger'}
        bad_cat = sorted({c.get('category') for c in cases} - CATS)
        bad_mode = sorted({str(c.get('mode')) for c in cases} - {'quick', 'discipline', 'debug'})
        refs_dir = os.path.join(ROOT, 'references')
        missing_refs = sorted({r for c in cases for r in c.get('references', [])
                               if not os.path.exists(os.path.join(refs_dir, r))})
        empty_b = [c.get('id') for c in cases
                   if not c.get('required_behaviors') or not c.get('forbidden_behaviors')]
        check(f'evals.json: {len(cases)} 条用例，id 唯一', len(ids) == len(set(ids)) and len(ids) > 0)
        check('evals.json: 类别属固定四类（generation/discipline/symptom/danger）', not bad_cat,
              f'越界: {bad_cat}' if bad_cat else '')
        check('evals.json: mode 属 quick/discipline/debug', not bad_mode,
              f'越界: {bad_mode}' if bad_mode else '')
        check('evals.json: 引用的 references 文档全部存在', not missing_refs,
              f'缺失: {missing_refs}' if missing_refs else '')
        check('evals.json: 每条用例 required/forbidden 均非空', not empty_b,
              f'空行为: {empty_b}' if empty_b else '')
        bad_sig = [c.get('id') for c in cases
                   if not (isinstance(c.get('answer_signals'), list) and c['answer_signals']
                           and all(isinstance(s, str) and s.strip() for s in c['answer_signals']))]
        check('evals.json: 每条用例 answer_signals 非空（答复信号检查用）', not bad_sig,
              f'缺信号: {bad_sig}' if bad_sig else '')
    except (ValueError, KeyError, TypeError) as e:
        check('evals.json 可解析', False, repr(e))
else:
    check('evals.json 存在', False, 'tests/evals.json 缺失')


def run_out(args):
    return subprocess.run(args, capture_output=True, text=True, encoding='utf-8', errors='replace')


# ---- 10. 答复信号检查器自测 ----
r_sig = run_out([sys.executable, os.path.join(ROOT, 'scripts', 'check_eval_answer.py'), '--self-test'])
check('答复信号检查器: check_eval_answer.py --self-test', r_sig.returncode == 0,
      (r_sig.stdout.strip().splitlines() or [r_sig.stderr.strip()])[-1][:160] if r_sig.returncode else '')

# ---- 11. 工程结构检测器冒烟：仓库自带的单文件样例必须被认成 SPL / F1，并给出 validator 命令 ----
r_det = run_out([sys.executable, os.path.join(ROOT, 'scripts', 'detect_mcu_project.py'),
                 os.path.join(ROOT, 'examples', 'blink_uart_demo'), '--json'])
try:
    det = json.loads(r_det.stdout)
except ValueError:
    det = None
det_ok = (r_det.returncode == 0 and isinstance(det, dict) and det.get('framework') == 'spl'
          and det.get('family') == 'F1' and '--dir' in (det.get('validator_cmd') or ''))
check('检测器: examples/blink_uart_demo -> exit 0 / JSON / framework=spl / family=F1 / validator_cmd 含 --dir',
      det_ok, (r_det.stderr.strip().splitlines() or ['JSON 或字段不符'])[-1][:160] if not det_ok else '')

# ---- 12. DSH bundle 清单（DeepSeek Harness 插件包；装进 DSH 后技能来自包内 SKILL.md）----
import fnmatch

try:
    pkg = json.load(open(os.path.join(ROOT, 'package.json'), encoding='utf-8'))
except (OSError, ValueError) as e:
    pkg = None
check('bundle: package.json 可解析', isinstance(pkg, dict), repr(e) if pkg is None else '')


def covered(target):
    """target 是否落在 package.json files 的某个条目内（条目可为目录、文件或含 * 通配）。"""
    return any(target == ent or target.startswith(ent.rstrip('/') + '/')
               or fnmatch.fnmatch(target, ent) for ent in (pkg or {}).get('files', []))


if isinstance(pkg, dict):
    patch_rel = ((pkg.get('dsh') or {}).get('bundle') or {}).get('patch')
    check('bundle: package.json 声明 dsh.bundle.patch 且文件存在',
          isinstance(patch_rel, str) and os.path.isfile(os.path.join(ROOT, patch_rel)),
          f'dsh.bundle.patch={patch_rel!r}')
    main_rel = pkg.get('main') or ''
    idx_txt = (open(os.path.join(ROOT, main_rel), encoding='utf-8').read()
               if isinstance(main_rel, str) and os.path.isfile(os.path.join(ROOT, main_rel)) else '')
    rows = []
    if isinstance(patch_rel, str) and os.path.isfile(os.path.join(ROOT, patch_rel)):
        patch_txt = open(os.path.join(ROOT, patch_rel), encoding='utf-8').read()
        rows = re.findall(r'^\s*-?\s*id:\s*(\S+)\s*\n\s*name:\s*[\'"]?([^\'"\s]+)', patch_txt, re.M)
    m_exp = re.search(r'^export const name = [\'"]([^\'"]+)[\'"]', idx_txt, re.M)
    exp_name = m_exp.group(1) if m_exp else '?'
    check('bundle: patch 行 id == dsh/index.js 导出的 name（装载时按它定位插件）',
          len(rows) == 1 and rows[0][0] == exp_name, f'patch id={[r[0] for r in rows]} export name={exp_name}')
    check('bundle: patch 行 name == package.json name', len(rows) == 1 and rows[0][1] == pkg.get('name'),
          f'patch name={[r[1] for r in rows]} package name={pkg.get("name")}')
    check('bundle: dsh/index.js 导出 name / inject / apply',
          all(s in idx_txt for s in ('export const name =', 'export const inject', 'export function apply(')),
          'main=' + main_rel)
    check('bundle: package.json version == SKILL version', pkg.get('version') == skill_ver,
          f'package.json={pkg.get("version")} SKILL={skill_ver}')
    eng = (pkg.get('engines') or {}).get('dsh')
    check('bundle: engines.dsh 为非空字符串（声明最低 DSH 版本）', isinstance(eng, str) and eng.strip() != '',
          f'engines.dsh={eng!r}')
    entries = pkg.get('files')
    missing_files = [e for e in entries if not glob.glob(os.path.join(ROOT, e))] if isinstance(entries, list) else entries
    check('bundle: files 每个条目在磁盘上存在', isinstance(entries, list) and bool(entries) and not missing_files,
          f'缺: {missing_files}' if missing_files else '')
    targets = [t for t in sorted(set(re.findall(r'\]\(([^)#\s]+)(?:#[^)]*)?\)', skill_txt)))
               if not re.match(r'^(?:[a-z]+:|#|/)', t)]
    lost = [t for t in targets if not covered(t)]
    check(f'bundle: SKILL.md 全部相对链接目标（{len(targets)} 个）都在 files 覆盖范围内', not lost,
          f'装进 DSH 后会缺文件: {lost}' if lost else '')
    meta_bad = []
    for lang in ('en', 'zh'):
        try:
            meta = json.load(open(os.path.join(ROOT, 'locale', f'{lang}.json'), encoding='utf-8'))['meta']
            if not (isinstance(meta.get('title'), str) and meta['title'].strip()
                    and isinstance(meta.get('description'), str) and meta['description'].strip()):
                meta_bad.append(lang)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            meta_bad.append(lang)
    check('bundle: locale/en.json 与 zh.json 的 meta.title / meta.description 为非空字符串（展示元数据）',
          not meta_bad, f'缺或为空: {meta_bad}' if meta_bad else '')

# ---- 13. 发布形态烟测：npm pack 出的那份包必须完整、可加载、无图片、无运行时依赖 ----
# 背景：源码目录里测得到的 ≠ 用户装到的那份包没问题（参照 dsh-stm32 的 pack-smoke.mjs：
# npm 打包永远排除 .gitignore，曾导致必需文件永远进不了包、安装用户 100% 失败而源码开发测不出）。
r_pack = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'pack_smoke.py')],
                        capture_output=True, text=True, encoding='utf-8', errors='replace')
pack_ok = r_pack.returncode == 0
pack_detail = ''
if r_pack.returncode != 0:
    tail = [ln for ln in (r_pack.stdout or '').splitlines() if ln.startswith('[FAIL]')]
    pack_detail = (tail[-1] if tail else ((r_pack.stderr or '').strip() or (r_pack.stdout or '').strip()))[-300:]
elif 'SKIP' in (r_pack.stdout or ''):
    pack_detail = '本机无 npm/node，已跳过（CI 已配 actions/setup-node，真实执行）'
check('发布形态烟测: npm pack 解包后必需文件/链接覆盖/无图片/体积/零依赖 + 伪 ctx 加载通过', pack_ok, pack_detail)

# ---- 14. 防陈旧数字 ----
m_hard = re.search(r'references/` 的 \d+ 篇', skill_txt)
check('SKILL.md 不硬编码 references 篇数（篇数只在 README 声明并由 CI 校验）', m_hard is None,
      f'发现: {m_hard.group(0)}' if m_hard else '')
declared = {int(a or b) for a, b in re.findall(r'(\d+)\s*项静态回归|\((\d+) static checks\)', rdme)}
actual_items = checks_done[0] + 1          # 含本项自身
check(f'README 回归项数声明 == 本次检查项总数 {actual_items}', declared == {actual_items},
      f'README 声明 {sorted(declared)} vs 实际 {actual_items}' if declared != {actual_items} else '')

print()
if failures:
    print(f"CI 结果: FAIL（{len(failures)} 项未过）")
    sys.exit(1)
print('CI 结果: PASS（全部通过）')
