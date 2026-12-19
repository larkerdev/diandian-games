#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
点点的游戏和学习 · 集合门户构建脚本
=====================================
扫描 games/<子项目>/project.json，汇总生成根目录 projects.data.js。

设计原则：
- 每个子项目是独立、自包含的目录（index.html + project.json + README.md + docs/ + 资源）。
- 新增子项目：新建 games/xx/ 并放好 project.json，运行本脚本即可，无需改 index.html。
- 修改已有子项目：只改 games/xx/ 内文件；若改了 project.json 元信息，再运行本脚本刷新数据。
- 生成的 projects.data.js 是纯静态产物，随仓库一起提交，双击 index.html（file://）也能加载，
  无需启动服务器；部署到 GitHub Pages 等静态托管时同样直接可用。

用法：
    python3 build.py
"""
import json
import os
import sys
import glob

ROOT = os.path.dirname(os.path.abspath(__file__))
GAMES_DIR = os.path.join(ROOT, "games")
OUT_JS = os.path.join(ROOT, "projects.data.js")

REQUIRED_FIELDS = [
    "id", "no", "type", "icon", "gradient", "name", "short",
    "tags", "desc", "how", "features", "stats", "tech", "entry", "files", "source",
]
VALID_TYPES = {"game", "study", "quiz", "tool"}


def main():
    projects = []
    errors = []

    for pj in sorted(glob.glob(os.path.join(GAMES_DIR, "*", "project.json"))):
        dirname = os.path.basename(os.path.dirname(pj))
        try:
            with open(pj, encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            errors.append(f"{dirname}: project.json 解析失败：{e}")
            continue

        # 1) 必填字段
        for key in REQUIRED_FIELDS:
            if key not in data:
                errors.append(f"{dirname}: 缺少必填字段 `{key}`")

        # 2) 类型合法
        if data.get("type") not in VALID_TYPES:
            errors.append(f"{dirname}: type={data.get('type')!r} 非法，应为 game/study/quiz/tool")

        # 3) 入口文件存在
        entry = data.get("entry", "index.html")
        if not os.path.isfile(os.path.join(GAMES_DIR, dirname, entry)):
            errors.append(f"{dirname}: 入口文件不存在：{entry}")

        # 4) files 清单中的文件/目录/通配符存在
        for item in data.get("files", []):
            rel = item.get("p", "")
            target = os.path.join(GAMES_DIR, dirname, rel)
            if any(ch in rel for ch in "*?["):
                if not glob.glob(target):
                    errors.append(f"{dirname}: files 通配符无匹配：{rel}")
            elif rel.endswith("/"):
                if not os.path.isdir(target.rstrip("/")):
                    errors.append(f"{dirname}: files 目录不存在：{rel}")
            elif not os.path.isfile(target):
                errors.append(f"{dirname}: files 文件不存在：{rel}")

        # 5) 注入集合相对路径（不回写 project.json，保持子项目独立成仓时路径正确）
        data["dir"] = dirname
        data["url"] = f"games/{dirname}/{entry}"
        data["files"] = [
            {
                "p": f"games/{dirname}/{item.get('p', '')}",
                "s": item.get("s", ""),
                "n": item.get("n", ""),
            }
            for item in data.get("files", [])
        ]
        projects.append(data)

    # 按编号排序
    projects.sort(key=lambda x: str(x.get("no", "99")))

    if errors:
        print("❌ 构建失败，发现以下问题：")
        for e in errors:
            print("   -", e)
        sys.exit(1)

    header = (
        "/* ============================================================\n"
        " * 自动生成，请勿手动编辑。\n"
        " * 来源：build.py 扫描 games 目录下各子项目的 project.json 汇总。\n"
        " * 新增/修改子项目后运行：python3 build.py\n"
        " * ============================================================ */\n"
    )
    body = "window.PROJECTS = " + json.dumps(projects, ensure_ascii=False, indent=2) + ";\n"
    with open(OUT_JS, "w", encoding="utf-8") as f:
        f.write(header + body)

    print(f"✅ 构建成功：{os.path.relpath(OUT_JS, ROOT)}（{len(projects)} 个子项目）")
    for p in projects:
        print(f"   {p.get('no','?')}  {p['dir']:<22} {p['name']}  →  {p['url']}")


if __name__ == "__main__":
    main()
