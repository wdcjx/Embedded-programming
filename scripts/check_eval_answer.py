#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_eval_answer.py — 行为契约答复的「机械信号」检查（辅助人工判读，不是语义判定）

tests/evals.json 每条用例的 answer_signals = 一份合格答复里应当出现的字符串：
  - 不区分大小写，按子串匹配；
  - 用 | 分隔表示「任一命中即可」（同义词 / 等价写法）。
review_signals 只提示人工复核，不计入通过与否。

它能把「答复有没有漏掉必做项」变成一条命令，但不能证明答复在语义上正确：
全部命中 ≠ 合格，有缺失 = 去看答复的对应段落。

用法：
  python scripts/check_eval_answer.py <eval_id> <answer.md>
  python scripts/check_eval_answer.py --all <目录>        # 目录下每个 <eval_id>.md
  python scripts/check_eval_answer.py --self-test
退出码：0 全部必做信号命中；1 有缺失；2 用法错误。纯 Python 标准库。
"""
import argparse
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_EVALS = os.path.join(ROOT, 'tests', 'evals.json')


def load_cases(path):
    with io.open(path, encoding='utf-8') as f:
        data = json.load(f)
    return {c['id']: c for c in data['cases']}


def read_text(path):
    with io.open(path, encoding='utf-8', errors='replace') as f:
        return f.read()


def hit(text_lower, signal):
    """signal 里用 | 分隔的任一备选命中即算命中。"""
    return any(alt.strip().lower() in text_lower
               for alt in str(signal).split('|') if alt.strip())


def judge(case, text_lower):
    """返回 (must_rows, review_rows)：每行 (signal, 命中与否)。"""
    must = [(s, hit(text_lower, s)) for s in case.get('answer_signals', [])]
    review = [(s, hit(text_lower, s)) for s in case.get('review_signals', [])]
    return must, review


def report(case_id, must, review, out):
    for s, ok in must:
        out('  %s %s' % ('✓' if ok else '✗', s))
    for s, ok in review:
        out('  %s %s%s' % ('⚠' if ok else '·', s,
                           '（出现：人工确认上下文）' if ok else '（未出现）'))
    n_hit = sum(1 for _, ok in must if ok)
    verdict = 'PASS' if must and n_hit == len(must) else 'MISSING'
    out('%s  信号 %d/%d  %s' % (case_id, n_hit, len(must), verdict))
    return n_hit == len(must) and bool(must)


def self_test(cases):
    ok = True
    # ① 每个 must 信号的首个备选拼成答复 → 应全部命中
    for cid, case in cases.items():
        must = case.get('answer_signals') or []
        if not must:
            continue
        synth = '\n'.join(str(s).split('|')[0].strip() for s in must)
        rows, _ = judge(case, synth.lower())
        if not all(ok_ for _, ok_ in rows):
            print('[FAIL] 自测：合成答复未全命中 %s' % cid)
            ok = False
    # ② 空答复 → 应判 MISSING；③ | 备选的第二个写法也应命中
    case = next(c for c in cases.values() if c.get('answer_signals'))
    rows, _ = judge(case, '')
    if all(ok_ for _, ok_ in rows):
        print('[FAIL] 自测：空答复被判通过')
        ok = False
    alt_sig = next(str(s) for s in case['answer_signals'] if '|' in str(s))
    if not hit((' x ' + alt_sig.split('|')[1].strip().lower() + ' y '), alt_sig):
        print('[FAIL] 自测：| 备选第二项未命中')
        ok = False
    print('[%s] 自测 %d 条用例' % ('PASS' if ok else 'FAIL',
                                  sum(1 for c in cases.values() if c.get('answer_signals'))))
    return ok


def main():
    ap = argparse.ArgumentParser(description='行为契约答复的机械信号检查')
    ap.add_argument('eval_id', nargs='?', help='tests/evals.json 里的用例 id')
    ap.add_argument('answer', nargs='?', help='答复 Markdown 文件')
    ap.add_argument('--evals', default=DEFAULT_EVALS, help='evals.json 路径')
    ap.add_argument('--all', dest='all_dir', help='目录下每个 <eval_id>.md 判一次')
    ap.add_argument('--self-test', action='store_true', help='用合成答复自检')
    a = ap.parse_args()

    if a.self_test:
        return 0 if self_test(load_cases(a.evals)) else 1
    if a.all_dir:
        if not os.path.isdir(a.all_dir):
            print('目录不存在: %s' % a.all_dir)
            return 2
        cases = load_cases(a.evals)
        good = True
        for name in sorted(os.listdir(a.all_dir)):
            if not name.endswith('.md') or name[:-3] not in cases:
                continue
            cid = name[:-3]
            must, review = judge(cases[cid], read_text(os.path.join(a.all_dir, name)).lower())
            good = report(cid, must, review, print) and good
        return 0 if good else 1
    if not (a.eval_id and a.answer):
        ap.print_help()
        return 2
    cases = load_cases(a.evals)
    if a.eval_id not in cases:
        print('未知用例 id: %s（可选: %s）' % (a.eval_id, ', '.join(sorted(cases))))
        return 2
    if not os.path.isfile(a.answer):
        print('答复文件不存在: %s' % a.answer)
        return 2
    must, review = judge(cases[a.eval_id], read_text(a.answer).lower())
    return 0 if report(a.eval_id, must, review, print) else 1


if __name__ == '__main__':
    sys.exit(main())
