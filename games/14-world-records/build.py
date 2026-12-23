#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
世界之最答题闯关 · 单文件打包脚本
=================================
源结构（开发时改这两个文件）：
    14-world-records/
    ├── index.html            # 页面逻辑 / 样式 / 视图
    └── data.questions.js     # 题库数据（唯一数据源）

产物：
    dist/世界之最答题闯关.html   # 数据内联进去的单文件版，用于「发一个文件就能玩」和发行

用法：
    python3 build.py            # 校验题库 + 打包 + 打印统计
    python3 build.py --check    # 只校验，不打包

校验内容：
    每题 4 个选项且互不重复、a 在 0-3、r 只能是 common/rare、e 非空、题干不重复。
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC_HTML = os.path.join(ROOT, "index.html")
SRC_DATA = os.path.join(ROOT, "data.questions.js")
DIST_DIR = os.path.join(ROOT, "dist")
DIST_FILE = os.path.join(DIST_DIR, "世界之最答题闯关.html")
TAG = '<script src="data.questions.js"></script>'


def load_data():
    """用 node 读出数据文件里的 window.WRZ_DATA（避免在 Python 里解析 JS）。"""
    js = (
        "global.window={};"
        "require(%s);"
        "const d=window.WRZ_DATA;"
        "process.stdout.write(JSON.stringify({cats:d.cats,bank:d.bank,version:d.version}));"
    ) % json.dumps(SRC_DATA)
    out = subprocess.run(
        ["node", "-e", js], capture_output=True, text=True, cwd=ROOT
    )
    if out.returncode != 0:
        raise SystemExit("❌ 读取 data.questions.js 失败：\n" + out.stderr.strip())
    return json.loads(out.stdout)


def check(data):
    cats, bank = data["cats"], data["bank"]
    errors = []
    seen = {}
    total = common = 0

    for c in cats:
        cid = c.get("id")
        if not cid:
            errors.append("CATS 里有分类缺 id")
            continue
        arr = bank.get(cid)
        if not arr:
            errors.append(f"{cid}: BANK 里没有对应题目数组")
            continue
        for i, q in enumerate(arr):
            total += 1
            if q.get("r") == "common":
                common += 1
            opts = q.get("o") or []
            where = f"{cid}[{i}] {q.get('q', '')[:18]}…"
            if len(opts) != 4:
                errors.append(f"{where}: 选项不是 4 个（{len(opts)}）")
            elif len(set(opts)) != 4:
                errors.append(f"{where}: 选项有重复")
            a = q.get("a")
            if not isinstance(a, int) or not (0 <= a <= 3):
                errors.append(f"{where}: a={a} 越界")
            if q.get("r") not in ("common", "rare"):
                errors.append(f"{where}: r={q.get('r')!r} 非法")
            if not (q.get("e") or "").strip():
                errors.append(f"{where}: 缺解析 e")
            stem = (q.get("q") or "").strip()
            if not stem:
                errors.append(f"{where}: 题干为空")
            elif stem in seen:
                errors.append(f"{where}: 题干与 {seen[stem]} 重复")
            else:
                seen[stem] = where

    extra = [k for k in bank if k not in [c.get("id") for c in cats]]
    if extra:
        errors.append(f"BANK 里有未登记在 CATS 的分类：{extra}")

    return errors, total, common


def build():
    html = open(SRC_HTML, encoding="utf-8").read()
    data_js = open(SRC_DATA, encoding="utf-8").read()
    if TAG not in html:
        raise SystemExit(f"❌ index.html 里找不到 {TAG}，无法内联（可能已被改回单文件）")
    if "</script>" in data_js:
        raise SystemExit("❌ data.questions.js 里出现了 </script>，不能直接内联")
    inlined = html.replace(
        TAG, "<script>\n/* 题库数据：由 build.py 从 data.questions.js 内联，勿手改 */\n" + data_js + "\n</script>", 1
    )
    os.makedirs(DIST_DIR, exist_ok=True)
    open(DIST_FILE, "w", encoding="utf-8").write(inlined)
    return inlined


def main():
    data = load_data()
    errors, total, common = check(data)
    if errors:
        print("❌ 题库校验未通过：")
        for e in errors[:30]:
            print("   -", e)
        print(f"   （共 {len(errors)} 处问题）")
        sys.exit(1)
    print(f"✅ 题库校验通过：{len(data['cats'])} 分类 / {total} 题（常见 {common} / 稀缺 {total - common}）")
    if "--check" in sys.argv:
        return
    out = build()
    kb = len(out.encode("utf-8")) / 1024
    print(f"✅ 单文件产物：dist/世界之最答题闯关.html（{kb:.1f} KB，数据已内联）")


if __name__ == "__main__":
    main()
