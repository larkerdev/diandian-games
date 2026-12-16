# -*- coding: utf-8 -*-
"""8 个子项目静态合规/功能扫描。"""
import os, re, json, glob, collections

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "games"))
DIRS = sorted(d for d in os.listdir(ROOT) if os.path.isdir(os.path.join(ROOT, d)))

URL_RE = re.compile(r'https?://[^\s"\'<>\\)\]]+')
# 第三方追踪/统计/广告/埋点特征
TRACK_PATTERNS = {
    "Google Analytics/gtag": r"googletagmanager|google-analytics|gtag\(|ga\(|G-[A-Z0-9]{6,}",
    "百度统计": r"hm\.baidu\.com|baidu\.com/hm\.js|_hmt",
    "友盟Umeng": r"umeng|ums\.|uc\.cn",
    "CNZZ/站长统计": r"cnzz|v1\.cnzz",
    "Sentry": r"sentry\.io|sentry-cdn",
    "广告联盟": r"adsbygoogle|doubleclick|googlesyndication|adsterra|propellerads|google_ad",
    "Facebook像素": r"connect\.facebook|fbq\(|facebook\.net",
    "埋点/上报": r"sendBeacon|/collect|/track|/report|analytics|tracker|pixel",
    "微信/抖音SDK": r"res\.wx\.qq|open\.weixin|aweme|douyin\.com/.*sdk|jssdk",
}
# 数据外发/网络能力
NET_API = {
    "fetch(": r"\bfetch\s*\(",
    "XMLHttpRequest": r"XMLHttpRequest",
    "WebSocket": r"WebSocket",
    "navigator.sendBeacon": r"sendBeacon",
    "new Image 上报": r"new\s+Image\s*\(\s*\)",
    "form 提交": r"<form[^>]*action",
    "window.open": r"window\.open",
    "location 跳转": r"location\.(href|assign|replace)\s*=",
}
STORAGE = {
    "localStorage": r"localStorage",
    "sessionStorage": r"sessionStorage",
    "document.cookie": r"document\.cookie",
    "indexedDB": r"indexedDB",
}
COPYRIGHT_KW = ["版权", "侵权", "免责", "仅供", "学习使用", "Copyright", "©", "来源", "声明", "不构成", "请家长", "监护"]
RISK_KW = ["付费", "充值", "支付", "购买", "广告", "分享到", "邀请好友", "加群", "微信", "QQ", "手机号", "身份证", "密码", "登录", "注册", "抽奖", "打赏", "内购"]

def scan_file(path):
    try:
        txt = open(path, encoding="utf-8", errors="ignore").read()
    except Exception as e:
        return None
    return txt

report = {}
for d in DIRS:
    dd = os.path.join(ROOT, d)
    htmls = sorted(glob.glob(os.path.join(dd, "**", "*.html"), recursive=True))
    jsons = sorted(glob.glob(os.path.join(dd, "**", "*.json"), recursive=True))
    alltext = ""
    per_file = {}
    for h in htmls:
        t = scan_file(h) or ""
        alltext += "\n" + t
        per_file[os.path.relpath(h, dd)] = t
    # 域名统计
    hosts = collections.Counter()
    url_examples = {}
    for u in URL_RE.findall(alltext):
        u = u.rstrip('.,;，。；')
        m = re.match(r'https?://([^/]+)', u)
        if not m: continue
        host = m.group(1).lower().replace("www.", "")
        hosts[host] += 1
        url_examples.setdefault(host, u)
    # 特征命中
    def hit(patterns, text):
        out = {}
        for name, pat in patterns.items():
            n = len(re.findall(pat, text, re.I))
            if n: out[name] = n
        return out
    tracks = hit(TRACK_PATTERNS, alltext)
    netapi = hit(NET_API, alltext)
    storage = hit(STORAGE, alltext)
    # 版权/免责
    copy_hits = [k for k in COPYRIGHT_KW if k in alltext]
    risk_hits = [k for k in RISK_KW if k in alltext]
    # 本地引用完整性（仅 html 内的相对 src/href，排除 http、#、data:、javascript:）
    missing = []
    local_refs = []
    for rel, t in per_file.items():
        base = os.path.dirname(os.path.join(dd, rel))
        for m in re.finditer(r'(?:src|href)\s*=\s*["\']([^"\']+)["\']', t, re.I):
            ref = m.group(1).strip()
            if ref.startswith(("http://", "https://", "#", "data:", "javascript:", "mailto:", "tel:")):
                continue
            # 去掉 query/hash
            ref_path = ref.split("?")[0].split("#")[0]
            if not ref_path: continue
            target = os.path.normpath(os.path.join(base, ref_path))
            local_refs.append((rel, ref))
            if not os.path.exists(target):
                missing.append((rel, ref))
    # 外部链接（a href http）
    ext_links = sorted(set(u for u in URL_RE.findall(alltext) if "doubao.link" in u or "doubao.com" in u or "http" in u))
    report[d] = dict(
        html_count=len(htmls), json_count=len(jsons),
        size_kb=round(sum(os.path.getsize(h) for h in htmls)/1024,1),
        hosts=dict(hosts.most_common()),
        url_examples=url_examples,
        tracks=tracks, netapi=netapi, storage=storage,
        copy_hits=copy_hits, risk_hits=risk_hits,
        missing=missing, local_ref_count=len(local_refs),
    )

print("="*90)
for d, r in report.items():
    print(f"\n### {d}  (HTML {r['html_count']} 个, {r['size_kb']} KB, 本地引用 {r['local_ref_count']} 处)")
    print("  外部域名:", r["hosts"] if r["hosts"] else "无（完全离线/无外链）")
    if r["url_examples"]:
        for h, u in list(r["url_examples"].items())[:12]:
            print(f"      - {h}: {u[:110]}")
    print("  追踪/SDK:", r["tracks"] if r["tracks"] else "无")
    print("  网络API :", r["netapi"] if r["netapi"] else "无")
    print("  存储    :", r["storage"] if r["storage"] else "无")
    print("  版权/免责关键词:", r["copy_hits"] if r["copy_hits"] else "【缺失】")
    print("  风险词命中:", r["risk_hits"] if r["risk_hits"] else "无")
    print("  缺失本地引用:", r["missing"] if r["missing"] else "无")

# 保存 JSON 供报告使用
import tempfile
_out = os.path.join(tempfile.gettempdir(), "audit_static.json")
with open(_out, "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print("\n结果已保存:", _out)
print("\n\n已保存 /tmp/audit_static.json")
