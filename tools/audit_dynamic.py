# -*- coding: utf-8 -*-
import asyncio, json, os, glob
from playwright.async_api import async_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "games"))
import shutil
CHROME = shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome") or "/usr/local/bin/chromium"

PAGES = [
    ("01-math-mixed", "index.html"),
    ("02-cat-house", "index.html"),
    ("03-poetry", "index.html"),
    ("04-pinyin", "index.html"),
    ("05-words", "index.html"),
    ("06-aoshu", "index.html"),
    ("06-aoshu", "calc.html"),
    ("06-aoshu", "number-theory.html"),
    ("06-aoshu", "geometry.html"),
    ("06-aoshu", "travel.html"),
    ("06-aoshu", "application.html"),
    ("06-aoshu", "counting.html"),
    ("07-eye", "index.html"),
    ("08-self-portrait", "index.html"),
]

async def audit_page(browser, d, fn):
    path = os.path.join(ROOT, d, fn)
    url = "file://" + path
    ctx = await browser.new_context()
    page = await ctx.new_page()
    errors, console_err, failed, ext_hosts, all_reqs = [], [], [], {}, []
    page.on("pageerror", lambda e: errors.append(str(e)[:300]))
    page.on("console", lambda m: console_err.append(m.text[:200]) if m.type == "error" else None)
    async def on_resp(resp):
        u = resp.url
        if u.startswith("file://"): return
        all_reqs.append((resp.status, u[:160]))
        if resp.status >= 400:
            failed.append((resp.status, u[:160]))
        host = u.split("/")[2] if "://" in u else "?"
        ext_hosts[host] = ext_hosts.get(host, 0) + 1
    page.on("response", lambda r: asyncio.create_task(on_resp(r)))
    page.on("requestfailed", lambda r: failed.append(("FAIL", (r.failure or "")[:60] + " " + r.url[:120])))

    await page.goto(url, wait_until="load", timeout=30000)
    await page.wait_for_timeout(3500)  # 等待字体/图片/异步初始化
    # 尝试一次核心交互：点击页面上第一个可见的主按钮（开始/进入/开始游戏等）
    clicked = None
    try:
        btns = await page.query_selector_all("button, a.btn, .btn, [onclick]")
        for b in btns[:12]:
            try:
                if await b.is_visible():
                    txt = (await b.inner_text()).strip()[:16]
                    if any(k in txt for k in ["开始", "进入", "闯关", "测试", "游戏", "挑战", "启动", "Play", "开始游戏", "开始测试"]):
                        await b.click(timeout=2000)
                        clicked = txt
                        await page.wait_for_timeout(1200)
                        break
            except Exception:
                pass
    except Exception:
        pass
    # localStorage 键
    ls = {}
    try:
        ls = await page.evaluate("() => { const o={}; for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i); o[k]=(localStorage.getItem(k)||'').length;} return o; }")
    except Exception as e:
        ls = {"_err": str(e)[:80]}
    title = await page.title()
    await ctx.close()
    return dict(page=f"{d}/{fn}", title=title[:40], clicked=clicked,
                pageerrors=errors, console_errors=console_err[:6],
                failed=failed, ext_hosts=ext_hosts, ls_keys=ls,
                ext_req_count=len(all_reqs))

async def main():
    out = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        for d, fn in PAGES:
            r = await audit_page(browser, d, fn)
            out.append(r)
            flag = "✓" if not r["pageerrors"] and not r["failed"] else "⚠"
            print(f"\n{flag} {r['page']}  title={r['title']!r} 点击={r['clicked']!r}")
            print(f"   外部请求 {r['ext_req_count']} 次, 域名={r['ext_hosts']}")
            print(f"   localStorage={r['ls_keys']}")
            if r["pageerrors"]: print("   PAGEERROR:", r["pageerrors"])
            if r["console_errors"]: print("   CONSOLE.ERR:", r["console_errors"])
            if r["failed"]: print("   FAILED:", r["failed"])
        await browser.close()
    import tempfile
    _out = os.path.join(tempfile.gettempdir(), "audit_dynamic.json")
    json.dump(out, open(_out, "w"), ensure_ascii=False, indent=2)
    print("\n\n已保存", _out)

asyncio.run(main())
