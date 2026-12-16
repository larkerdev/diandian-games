#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
点点自制 · 眼力挑战配图生成器
================================
为「眼力挑战」的【点点自制图库】程序化绘制全部题目配图（100% 原创、无第三方版权）。

设计语言：暖色纸底 + 粗黑描边 + 平涂卡通（与游戏 neo-brutalism 界面一致）。
- find  找不同：同一竖版画布内上下两格，第二格在预设位置精确改动 N 处；
- hide  找隐藏：场景中用与背景相近的简化形状藏入目标，位置由代码确定（供提示文案）；
- text  文字陷阱：满屏字符中精确放置一个异类。

每张图底部统一署名条：左侧「点点自制 · 原创绘制 · 仅供家庭学习」，右侧「点点自制」印章。
生成结果写入 ../assets/diy/，并把每题答案/目标坐标写入 meta.json 供文案与校验使用。

重新运行：python3 make_eye_art.py            # 生成全部
         python3 make_eye_art.py picnic owl  # 只生成指定 key（调试用）

依赖：Pillow（pip install pillow）。中文字体自动探测 Noto CJK / 文泉驿 / Droid。
"""
import os, sys, json, math, random

from PIL import Image, ImageDraw, ImageFont

# ----------------------------------------------------------------------------
# 路径与常量
# ----------------------------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "assets", "diy"))
os.makedirs(OUT, exist_ok=True)

W = 1000
MARGIN = 24
FOOTER_H = 80
GAP = 22

# 调色板（暖色系，与页面 CSS 变量呼应）
INK = (20, 17, 15)
PAPER = (251, 246, 236)
FOOTER_BG = (244, 236, 222)
RED = (255, 46, 77)
GREEN = (34, 160, 107)
BLUE = (47, 107, 255)
YELLOW = (255, 210, 63)
ORANGE = (255, 150, 40)
SKY = (196, 228, 255)
GRASS = (150, 205, 110)
GRASS_D = (104, 168, 74)
SAND = (245, 222, 170)
BROWN = (150, 100, 60)
BROWN_D = (110, 72, 42)
WHITE = (255, 255, 255)
GRAY = (150, 140, 130)
PINK = (255, 190, 200)
PURPLE = (150, 110, 220)
TEAL = (47, 190, 170)

FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc",
    "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
    "/usr/share/fonts/truetype/arphic/uming.ttc",
]
def font(size):
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()

F_TAG = font(30)
F_WM = font(26)
F_FOOT = font(24)
F_CHAR = font(56)

META = {}  # key -> {title, kind, answer, targets:[{x,y,note}]}

# ----------------------------------------------------------------------------
# 基础绘制工具（统一粗描边）
# ----------------------------------------------------------------------------
def new_canvas(h, bg=PAPER):
    img = Image.new("RGB", (W, h), bg)
    return img, ImageDraw.Draw(img)

def rrect(d, box, fill, outline=INK, width=6, radius=22):
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)

def circle(d, cx, cy, r, fill, outline=INK, width=6):
    d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=fill, outline=outline, width=width)

def ellipse(d, box, fill, outline=INK, width=6):
    d.ellipse(box, fill=fill, outline=outline, width=width)

def poly(d, pts, fill, outline=INK, width=6):
    d.polygon(pts, fill=fill)
    if outline and width:
        d.line(pts + [pts[0]], fill=outline, width=width, joint="curve")

def line(d, pts, fill=INK, width=6):
    d.line(pts, fill=fill, width=width, joint="curve")

def text_center(d, cx, cy, s, fnt, fill=INK):
    bb = d.textbbox((0, 0), s, font=fnt)
    w = bb[2]-bb[0]; h = bb[3]-bb[1]
    d.text((cx-w/2-bb[0], cy-h/2-bb[1]), s, font=fnt, fill=fill)

def panel(d, y0, h, label=None, label_color=YELLOW, fill=WHITE):
    """画一个圆角场景框 + 左上角小标签，返回场景内部区域 (x0,y0,x1,y1)。"""
    x0, x1 = MARGIN, W-MARGIN
    y1 = y0 + h
    rrect(d, [x0, y0, x1, y1], fill=fill, outline=INK, width=6, radius=26)
    if label:
        tw = d.textbbox((0, 0), label, font=F_TAG)[2]
        rrect(d, [x0+18, y0+16, x0+18+tw+34, y0+16+46], fill=label_color, outline=INK, width=5, radius=16)
        d.text((x0+35, y0+22), label, font=F_TAG, fill=INK)
        return (x0+16, y0+66, x1-16, y1-16)
    return (x0+16, y0+16, x1-16, y1-16)

def footer(img, d, left_text):
    """底部独立署名条：左侧说明 + 右侧「点点自制」印章，不压场景。"""
    y0 = img.height - FOOTER_H
    d.rectangle([0, y0, W, img.height], fill=FOOTER_BG)
    d.line([(0, y0), (W, y0)], fill=INK, width=4)
    d.text((MARGIN+4, y0+FOOTER_H/2-15), left_text, font=F_FOOT, fill=(110, 100, 90))
    s = "点点自制"
    bb = d.textbbox((0, 0), s, font=F_WM)
    tw, th = bb[2]-bb[0], bb[3]-bb[1]
    bw, bh = tw + 58, th + 18
    x1, y1 = W-MARGIN, y0 + FOOTER_H/2 + bh/2
    x0, yy0 = x1-bw, y1-bh
    rrect(d, [x0, yy0, x1, y1], fill=WHITE, outline=INK, width=4, radius=16)
    circle(d, x0+24, yy0+bh/2, 9, RED, width=3)
    d.text((x0+40, yy0+9), s, font=F_WM, fill=INK)

def finish(img, key, left_text, meta):
    d = ImageDraw.Draw(img)
    footer(img, d, left_text)
    p = os.path.join(OUT, key + ".png")
    img.save(p, "PNG", optimize=True)
    META[key] = meta
    print("  saved", os.path.basename(p), f"{os.path.getsize(p)//1024}KB")
    return p

def canvas_double():
    """双格找不同画布。"""
    h = 20 + (W - 2*MARGIN)  # placeholder, 实际用固定高度
    H = 1280
    return new_canvas(H)

def canvas_single(H=1040):
    return new_canvas(H)

# ----------------------------------------------------------------------------
# 通用小元素（卡通）
# ----------------------------------------------------------------------------
def cloud(d, cx, cy, s=1.0, fill=WHITE):
    r = 26*s
    circle(d, cx-34*s, cy, r, fill, width=5)
    circle(d, cx, cy-12*s, r*1.15, fill, width=5)
    circle(d, cx+36*s, cy, r, fill, width=5)
    rrect(d, [cx-52*s, cy-6*s, cx+54*s, cy+26*s], fill, outline=INK, width=5, radius=18)

def sun(d, cx, cy, r=46, rays=8, fill=YELLOW):
    for i in range(rays):
        a = math.radians(i*360/rays)
        x1 = cx+math.cos(a)*(r+12); y1 = cy+math.sin(a)*(r+12)
        x2 = cx+math.cos(a)*(r+30); y2 = cy+math.sin(a)*(r+30)
        line(d, [(x1,y1),(x2,y2)], fill=ORANGE, width=8)
    circle(d, cx, cy, r, fill, width=6)

def tree(d, cx, base_y, s=1.0, fruit=None, leaf=GREEN, trunk=BROWN):
    rrect(d, [cx-22*s, base_y-150*s, cx+22*s, base_y], fill=trunk, width=6, radius=12)
    circle(d, cx, base_y-200*s, 78*s, leaf, width=6)
    circle(d, cx-58*s, base_y-160*s, 58*s, leaf, width=6)
    circle(d, cx+58*s, base_y-160*s, 58*s, leaf, width=6)
    if fruit:
        for (fx, fy, c) in fruit:
            circle(d, cx+fx*s, base_y+fy*s, 12*s, c, width=4)

def flower(d, cx, cy, s=1.0, petal=PINK, center=YELLOW):
    for i in range(6):
        a = math.radians(i*60)
        circle(d, cx+math.cos(a)*16*s, cy+math.sin(a)*16*s, 12*s, petal, width=4)
    circle(d, cx, cy, 11*s, center, width=4)

def ball(d, cx, cy, r=34, c1=RED, c2=WHITE):
    circle(d, cx, cy, r, c1, width=6)
    d.arc([cx-r, cy-r, cx+r, cy+r], 200, 340, fill=c2, width=10)
    d.arc([cx-r, cy-r, cx+r, cy+r], 20, 160, fill=c2, width=10)

# ----------------------------------------------------------------------------
# 找不同 · 草地野餐（上下两格，5 处差异）
# ----------------------------------------------------------------------------
def draw_picnic_scene(d, x0, y0, x1, y1, variant=0):
    pw, ph = x1-x0, y1-y0
    # 天空 / 草地
    d.rectangle([x0, y0, x1, y0+int(ph*0.50)], fill=SKY)
    d.rectangle([x0, y0+int(ph*0.50), x1, y1], fill=GRASS)
    sun(d, x0+80, y0+70, r=38)
    # 云：基准 3 朵，差异图 2 朵（差异4）
    cloud(d, x0+int(pw*0.30), y0+70, 0.85)
    cloud(d, x0+int(pw*0.52), y0+52, 0.7)
    if variant == 0:
        cloud(d, x0+int(pw*0.74), y0+96, 0.8)
    # 远处栅栏：基准有，差异图消失（差异5）
    if variant == 0:
        fy = y0+int(ph*0.48)
        for fx in range(x0+30, x1-30, 64):
            rrect(d, [fx, fy-42, fx+15, fy+16], fill=WHITE, width=4, radius=6)
        line(d, [(x0+24, fy-28),(x1-24, fy-28)], fill=WHITE, width=8)
        line(d, [(x0+24, fy-6),(x1-24, fy-6)], fill=WHITE, width=8)
    # 大树（左侧），苹果：基准有，差异图无（差异1）
    tree(d, x0+int(pw*0.17), y1-58, s=0.95,
         fruit=[(-40,-210,RED),(30,-230,RED),(55,-180,RED),(-10,-175,RED)] if variant==0 else None)
    # 野餐垫
    cxm, cym = x0+int(pw*0.58), y1-104
    d.polygon([(cxm-220,cym+64),(cxm+220,cym+64),(cxm+172,cym-36),(cxm-172,cym-36)], fill=RED)
    for i in range(-3,4):
        line(d, [(cxm+i*58-28,cym+64),(cxm+i*46-18,cym-36)], fill=WHITE, width=6)
    # 水壶：基准绿，差异红（差异2）
    kx, ky = cxm-118, cym-64
    kettle = GREEN if variant == 0 else RED
    rrect(d, [kx-32, ky-66, kx+32, ky+28], fill=kettle, width=6, radius=16)
    rrect(d, [kx-15, ky-88, kx+15, ky-66], fill=kettle, width=6, radius=8)
    d.arc([kx-56, ky-58, kx-18, ky+8], 90, 270, fill=INK, width=8)
    # 皮球：基准红白，差异蓝白（差异3）
    ball(d, cxm+118, cym-26, r=34, c1=RED if variant==0 else BLUE)
    # 饮料杯 + 水果盘（不变）
    rrect(d, [cxm+18, cym-92, cxm+62, cym-28], fill=YELLOW, width=5, radius=10)
    line(d, [(cxm+40,cym-92),(cxm+54,cym-122)], fill=INK, width=5)
    circle(d, cxm-22, cym-54, 19, ORANGE, width=5)
    circle(d, cxm+6, cym-48, 17, GREEN, width=5)
    # 小花
    for fx, fy in [(x0+int(pw*0.34),y1-46),(x0+int(pw*0.84),y1-66),(x0+int(pw*0.78),y1-34)]:
        flower(d, fx, fy, 0.75)

def make_picnic():
    H = 1280
    img, d = new_canvas(H)
    top = 20
    avail = H - FOOTER_H - top - 18
    ph = (avail - GAP) / 2
    # 上格
    r0 = panel(d, top, ph, "上图 · 原图", SKY)
    draw_picnic_scene(d, *r0, variant=0)
    # 下格
    y1 = top + ph + GAP
    r1 = panel(d, y1, ph, "下图 · 找不同", PINK)
    draw_picnic_scene(d, *r1, variant=1)
    meta = {
        "title": "草地野餐的五处不同", "kind": "find", "target": 5,
        "answer": "①树上的红苹果没了 ②水壶由绿变红 ③皮球由红变白蓝 ④白云从三朵变两朵 ⑤远处白色栅栏消失",
        "targets": [
            {"x": 0.17, "y": 0.30, "note": "树上苹果"},
            {"x": 0.47, "y": 0.62, "note": "水壶颜色"},
            {"x": 0.70, "y": 0.70, "note": "皮球颜色"},
            {"x": 0.74, "y": 0.18, "note": "云朵数量"},
            {"x": 0.50, "y": 0.46, "note": "栅栏"},
        ],
    }
    return finish(img, "diy-picnic", "点点自制 · 找不同 · 共 5 处差异", meta)

# ----------------------------------------------------------------------------
# 找隐藏 · 树皮里的猫头鹰（1 个，同色系低对比伪装）
# ----------------------------------------------------------------------------
def make_owl():
    H = 1040
    img, d = new_canvas(H)
    r = panel(d, 20, H-FOOTER_H-38, "找隐藏 · 它和树皮一个颜色", YELLOW)
    x0, y0, x1, y1 = r
    pw, ph = x1-x0, y1-y0
    # 树皮背景：收窄的相近棕色 + 竖向纹理
    d.rectangle([x0, y0, x1, y1], fill=(172, 136, 96))
    random.seed(7)
    for i in range(30):
        bx = random.randint(x0+8, x1-8)
        col = random.choice([(158,122,84),(186,150,110),(146,110,74),(178,142,102),(196,162,122)])
        d.line([(bx, y0),(bx+random.randint(-26,26), y1)], fill=col, width=random.randint(10,26))
    for i in range(46):
        bx = random.randint(x0+20, x1-20); by = random.randint(y0+20, y1-20)
        d.arc([bx-18,by-10,bx+18,by+10], 0, 300, fill=(120,88,58), width=4)
    # 干扰树结（类似脸的圆形疤）
    for kx, ky, kr in [(x0+pw*0.16,y0+ph*0.30,34),(x0+pw*0.82,y0+ph*0.62,40),(x0+pw*0.70,y0+ph*0.20,26)]:
        circle(d, kx, ky, kr, (150,114,78), outline=(120,88,58), width=5)
        circle(d, kx, ky, kr*0.45, (132,98,66), outline=(120,88,58), width=4)
    # 猫头鹰（正中偏左，同色系、细深棕描边、低对比）
    ox, oy = x0+int(pw*0.40), y0+int(ph*0.50)
    body = (166, 129, 92); edge = (116, 84, 54)
    ellipse(d, [ox-78, oy-104, ox+78, oy+128], body, outline=edge, width=5)
    poly(d, [(ox-58,oy-86),(ox-34,oy-146),(ox-14,oy-88)], body, outline=edge, width=5)
    poly(d, [(ox+58,oy-86),(ox+34,oy-146),(ox+14,oy-88)], body, outline=edge, width=5)
    ellipse(d, [ox-66, oy-34, ox-8, oy+104], (150,114,78), outline=edge, width=5)
    ellipse(d, [ox+8, oy-34, ox+66, oy+104], (150,114,78), outline=edge, width=5)
    # 眼睛（米白而非纯白，缩小）
    circle(d, ox-28, oy-44, 22, (232,224,208), outline=edge, width=5)
    circle(d, ox+28, oy-44, 22, (232,224,208), outline=edge, width=5)
    circle(d, ox-28, oy-44, 9, (42,29,16), width=2)
    circle(d, ox+28, oy-44, 9, (42,29,16), width=2)
    # 喙
    poly(d, [(ox-10,oy-16),(ox+10,oy-16),(ox,oy+8)], (201,122,46), outline=edge, width=4)
    # 前景横枝（遮挡下半身，增强伪装）
    line(d, [(x0-10, oy+120),(x1+10, oy+86)], fill=(110,78,48), width=26)
    line(d, [(x0-10, oy+120),(x1+10, oy+86)], fill=(138,100,64), width=14)
    meta = {
        "title": "树皮里的猫头鹰", "kind": "hide", "target": 1,
        "answer": "猫头鹰在画面正中偏左，两个圆眼睛和耳羽是线索。",
        "targets": [{"x": 0.40, "y": 0.50, "note": "猫头鹰"}],
    }
    return finish(img, "diy-owl", "点点自制 · 找隐藏 · 伪装大师", meta)

# ----------------------------------------------------------------------------
# 找不同 · 沙滩小熊（5 处）
# ----------------------------------------------------------------------------
def draw_bear(d, cx, cy, s=1.0):
    # 身体
    ellipse(d, [cx-58*s, cy+10*s, cx+58*s, cy+118*s], (196,138,84), width=6)
    # 脚
    ellipse(d, [cx-52*s, cy+96*s, cx-8*s, cy+132*s], (176,118,66), width=6)
    ellipse(d, [cx+8*s, cy+96*s, cx+52*s, cy+132*s], (176,118,66), width=6)
    # 手臂
    ellipse(d, [cx-86*s, cy+24*s, cx-44*s, cy+92*s], (196,138,84), width=6)
    ellipse(d, [cx+44*s, cy+24*s, cx+86*s, cy+92*s], (196,138,84), width=6)
    # 耳朵
    circle(d, cx-44*s, cy-96*s, 24*s, (196,138,84), width=6)
    circle(d, cx+44*s, cy-96*s, 24*s, (196,138,84), width=6)
    circle(d, cx-44*s, cy-96*s, 12*s, (232,190,150), width=3)
    circle(d, cx+44*s, cy-96*s, 12*s, (232,190,150), width=3)
    # 头
    circle(d, cx, cy-48*s, 62*s, (196,138,84), width=6)
    # 口鼻
    ellipse(d, [cx-30*s, cy-40*s, cx+30*s, cy+14*s], (238,206,170), width=5)
    circle(d, cx, cy-28*s, 9*s, INK, width=2)
    d.arc([cx-16*s, cy-20*s, cx+16*s, cy+6*s], 20, 160, fill=INK, width=4)
    # 眼睛
    circle(d, cx-22*s, cy-58*s, 7*s, INK, width=2)
    circle(d, cx+22*s, cy-58*s, 7*s, INK, width=2)
    # 领结
    poly(d, [(cx-16*s,cy+18*s),(cx,cy+30*s),(cx-16*s,cy+42*s)], RED, width=4)
    poly(d, [(cx+16*s,cy+18*s),(cx,cy+30*s),(cx+16*s,cy+42*s)], RED, width=4)

def draw_bear_scene(d, x0, y0, x1, y1, variant=0):
    pw, ph = x1-x0, y1-y0
    d.rectangle([x0, y0, x1, y0+int(ph*0.40)], fill=SKY)
    d.rectangle([x0, y0+int(ph*0.40), x1, y0+int(ph*0.54)], fill=(120,190,230))
    d.rectangle([x0, y0+int(ph*0.54), x1, y1], fill=SAND)
    sun(d, x0+int(pw*0.12), y0+int(ph*0.15), r=34)
    cloud(d, x0+int(pw*0.46), y0+int(ph*0.13), 0.8)
    if variant == 0:  # 差异5：第二朵云
        cloud(d, x0+int(pw*0.74), y0+int(ph*0.22), 0.7)
    # 圆冠树（右侧，与其它图风格统一）
    tree(d, x0+int(pw*0.90), y1-int(ph*0.05), s=0.85)
    # 小熊
    draw_bear(d, x0+int(pw*0.42), y1-int(ph*0.30), s=0.95)
    # 沙滩球（差异1：红→蓝）
    ball(d, x0+int(pw*0.15), y1-int(ph*0.10), r=30, c1=RED if variant==0 else BLUE)
    # 铲子（差异2：黄→绿）
    sx, sy = x0+int(pw*0.64), y1-int(ph*0.10)
    line(d, [(sx,sy-70),(sx,sy-10)], fill=BROWN_D, width=10)
    poly(d, [(sx-22,sy-10),(sx+22,sy-10),(sx+16,sy+26),(sx-16,sy+26)],
         YELLOW if variant==0 else GREEN, width=5)
    # 饮料杯（差异3：橙→粉）
    cx, cy = x0+int(pw*0.74), y1-int(ph*0.14)
    rrect(d, [cx-22, cy-44, cx+22, cy+18], ORANGE if variant==0 else PINK, width=5, radius=10)
    line(d, [(cx,cy-44),(cx+12,cy-72)], fill=INK, width=5)
    # 贝壳（差异4：两个→一个）
    def shell(sx, sy):
        d.pieslice([sx-20,sy-16,sx+20,sy+20], 180, 360, fill=(255,225,235), outline=INK, width=4)
        line(d, [(sx,sy-14),(sx,sy+16)], fill=INK, width=3)
    shell(x0+int(pw*0.25), y1-int(ph*0.05))
    if variant == 0:
        shell(x0+int(pw*0.31), y1-int(ph*0.03))
    # 海星（不变）
    sx, sy = x0+int(pw*0.55), y1-int(ph*0.05)
    pts=[]
    for i in range(10):
        rr = 22 if i%2==0 else 10
        a = math.radians(-90+i*36)
        pts.append((sx+math.cos(a)*rr, sy+math.sin(a)*rr))
    poly(d, pts, ORANGE, width=4)

def make_bear():
    H = 1280
    img, d = new_canvas(H)
    top = 20; avail = H-FOOTER_H-top-18; ph=(avail-GAP)/2
    r0 = panel(d, top, ph, "上图 · 原图", SKY)
    draw_bear_scene(d, *r0, 0)
    y1 = top+ph+GAP
    r1 = panel(d, y1, ph, "下图 · 找不同", PINK)
    draw_bear_scene(d, *r1, 1)
    meta = {"title":"沙滩上度假的小熊","kind":"find","target":5,
            "answer":"①沙滩球由红变白蓝 ②铲子由黄变绿 ③饮料杯由橙变粉 ④贝壳少了一个 ⑤天上少了一朵云",
            "targets":[{"x":0.18,"y":0.86,"note":"沙滩球"},{"x":0.60,"y":0.86,"note":"铲子"},
                       {"x":0.70,"y":0.82,"note":"饮料杯"},{"x":0.34,"y":0.94,"note":"贝壳"},
                       {"x":0.74,"y":0.22,"note":"云"}]}
    return finish(img, "diy-bear", "点点自制 · 找不同 · 共 5 处差异", meta)

# ----------------------------------------------------------------------------
# 找不同 · 蛋壳里的小鸡（6 处）
# ----------------------------------------------------------------------------
def draw_chick_scene(d, x0, y0, x1, y1, variant=0):
    pw, ph = x1-x0, y1-y0
    d.rectangle([x0,y0,x1,y0+int(ph*0.50)], fill=(255,244,214))
    d.rectangle([x0,y0+int(ph*0.50),x1,y1], fill=GRASS)
    # 太阳（差异6：有光芒→无光芒）
    sun(d, x0+int(pw*0.12), y0+int(ph*0.15), r=34, rays=8 if variant==0 else 0)
    # 右侧大叶子（差异4：有→无）
    if variant == 0:
        lx, ly = x0+int(pw*0.87), y0+int(ph*0.28)
        ellipse(d, [lx-44,ly-86,lx+44,ly+86], GREEN, width=6)
        line(d, [(lx,ly-76),(lx,ly+76)], fill=GRASS_D, width=5)
    # 蛋壳碗（下半圆 + 锯齿破口）
    cx = x0+int(pw*0.50)
    bowl_y = y0+int(ph*0.70)
    ew, depth = 215, 110
    d.pieslice([cx-ew, bowl_y-depth, cx+ew, bowl_y+depth], 0, 180, fill=(255,250,238))
    d.arc([cx-ew, bowl_y-depth, cx+ew, bowl_y+depth], 0, 180, fill=INK, width=6)
    # 锯齿碗口（小鸡身体会盖住中间，两侧露出破壳边）
    pts=[(cx-ew,bowl_y)]
    n=10
    for i in range(n):
        xa=cx-ew+(2*ew)*i/n; xb=cx-ew+(2*ew)*(i+1)/n; xm=(xa+xb)/2
        pts.append((xm, bowl_y + (-13 if i%2==0 else 13)))
        pts.append((xb, bowl_y))
    line(d, pts, fill=INK, width=6)
    # 蛋壳正面裂纹（差异1：有→无）
    if variant == 0:
        line(d, [(cx-104,bowl_y+26),(cx-82,bowl_y+52),(cx-102,bowl_y+78),(cx-72,bowl_y+96)], fill=INK, width=5)
    # 小鸡（坐在碗里，身体底部没入碗口）
    cy = bowl_y-72
    circle(d, cx, cy, 74, YELLOW, width=6)
    # 左翅膀（差异2：张开→收起）
    if variant == 0:
        ellipse(d, [cx-122, cy-34, cx-56, cy+30], (255,200,60), width=6)
        line(d, [(cx-108,cy-12),(cx-72,cy+12)], fill=(220,160,40), width=4)
    else:
        ellipse(d, [cx-92, cy+8, cx-56, cy+46], (245,185,50), width=5)
    # 右翅膀（不变）
    ellipse(d, [cx+56, cy-12, cx+122, cy+44], (255,200,60), width=6)
    line(d, [(cx+72,cy+8),(cx+108,cy+28)], fill=(220,160,40), width=4)
    # 眼睛
    circle(d, cx-26, cy-18, 9, INK, width=2)
    circle(d, cx+26, cy-18, 9, INK, width=2)
    # 喙（差异3：橙→红）
    beak = ORANGE if variant==0 else RED
    poly(d, [(cx-14,cy+6),(cx+14,cy+6),(cx,cy+30)], beak, width=5)
    # 头顶呆毛
    line(d, [(cx,cy-74),(cx-6,cy-100)], fill=INK, width=6)
    line(d, [(cx,cy-74),(cx+8,cy-98)], fill=INK, width=6)
    # 小虫（差异5：有→无）
    if variant == 0:
        bx, by = x0+int(pw*0.83), y1-int(ph*0.08)
        ellipse(d, [bx-20,by-12,bx+20,by+12], (120,80,160), width=4)
        circle(d, bx+22, by-4, 10, (120,80,160), width=4)
        for i in (-1,0,1):
            line(d, [(bx+i*12,by+10),(bx+i*12-6,by+24)], fill=INK, width=3)
    # 草与花
    for fx in (x0+int(pw*0.16), x0+int(pw*0.28), x0+int(pw*0.70)):
        line(d, [(fx,y1-14),(fx-8,y1-40)], fill=GRASS_D, width=5)
        line(d, [(fx,y1-14),(fx+8,y1-40)], fill=GRASS_D, width=5)
    flower(d, x0+int(pw*0.11), y1-int(ph*0.07), 0.8)

def make_chick():
    H = 1280
    img, d = new_canvas(H)
    top=20; avail=H-FOOTER_H-top-18; ph=(avail-GAP)/2
    r0=panel(d,top,ph,"上图 · 原图",SKY); draw_chick_scene(d,*r0,0)
    y1=top+ph+GAP
    r1=panel(d,y1,ph,"下图 · 找不同",PINK); draw_chick_scene(d,*r1,1)
    meta={"title":"蛋壳里的小鸡","kind":"find","target":6,
          "answer":"①蛋壳左侧裂纹消失 ②小鸡左翅膀收起 ③喙由橙变红 ④右侧大叶子消失 ⑤右下角小虫消失 ⑥太阳光芒消失",
          "targets":[{"x":0.34,"y":0.72,"note":"蛋壳裂纹"},{"x":0.40,"y":0.55,"note":"左翅膀"},
                     {"x":0.50,"y":0.52,"note":"喙颜色"},{"x":0.86,"y":0.30,"note":"大叶子"},
                     {"x":0.80,"y":0.90,"note":"小虫"},{"x":0.12,"y":0.16,"note":"太阳光芒"}]}
    return finish(img,"diy-chick","点点自制 · 找不同 · 共 6 处差异",meta)

# ----------------------------------------------------------------------------
# 找不同 · 晴天小白房（5 处）
# ----------------------------------------------------------------------------
def draw_house_scene(d, x0, y0, x1, y1, variant=0):
    pw, ph = x1-x0, y1-y0
    d.rectangle([x0,y0,x1,y0+int(ph*0.55)], fill=SKY)
    d.rectangle([x0,y0+int(ph*0.55),x1,y1], fill=GRASS)
    sun(d, x0+int(pw*0.13), y0+int(ph*0.15), r=36, rays=8 if variant==0 else 4)  # 差异5
    cloud(d, x0+int(pw*0.72), y0+int(ph*0.14), 0.8)
    cx = x0+int(pw*0.50); base = y1-int(ph*0.12)
    # 烟囱
    rrect(d, [cx+96, base-330, cx+136, base-250], BROWN_D, width=6, radius=8)
    # 屋顶
    poly(d, [(cx-185,base-220),(cx+185,base-220),(cx,base-350)], RED, width=6)
    # 墙
    rrect(d, [cx-150, base-220, cx+150, base], (255,238,190), width=6, radius=10)
    # 山墙小圆窗（差异1：有→无）
    if variant == 0:
        circle(d, cx, base-278, 24, SKY, width=5)
        line(d, [(cx-24,base-278),(cx+24,base-278)], fill=INK, width=4)
        line(d, [(cx,base-302),(cx,base-254)], fill=INK, width=4)
    # 门（差异3：红→蓝）
    rrect(d, [cx-36, base-120, cx+36, base], BLUE if variant==0 else RED, width=6, radius=12)
    circle(d, cx+20, base-62, 6, YELLOW, width=3)
    # 左窗（差异2：四格→单块）
    wx, wy = cx-105, base-170
    rrect(d, [wx-34, wy-34, wx+34, wy+34], SKY, width=6, radius=10)
    if variant == 0:
        line(d, [(wx,wy-34),(wx,wy+34)], fill=INK, width=5)
        line(d, [(wx-34,wy),(wx+34,wy)], fill=INK, width=5)
    # 右窗（不变，四格）
    wx2 = cx+105
    rrect(d, [wx2-34, wy-34, wx2+34, wy+34], SKY, width=6, radius=10)
    line(d, [(wx2,wy-34),(wx2,wy+34)], fill=INK, width=5)
    line(d, [(wx2-34,wy),(wx2+34,wy)], fill=INK, width=5)
    # 栅栏（差异4：有→无；分两段，避开房子与树，不挡门）
    if variant == 0:
        fy = base-36
        def fence_seg(xa, xb):
            for fx in range(xa, xb, 56):
                rrect(d, [fx, fy-42, fx+14, fy+12], WHITE, width=4, radius=6)
            line(d, [(xa,fy-26),(xb,fy-26)], fill=WHITE, width=8)
            line(d, [(xa,fy-6),(xb,fy-6)], fill=WHITE, width=8)
        fence_seg(x0+int(pw*0.24), cx-178)
        fence_seg(cx+178, x1-24)
    # 树与花
    tree(d, x0+int(pw*0.16), base, s=0.8, leaf=GREEN)
    flower(d, x0+int(pw*0.86), y1-int(ph*0.08), 0.8)
    flower(d, x0+int(pw*0.30), y1-int(ph*0.06), 0.7)

def make_house():
    H=1280
    img,d=new_canvas(H)
    top=20; avail=H-FOOTER_H-top-18; ph=(avail-GAP)/2
    r0=panel(d,top,ph,"上图 · 原图",SKY); draw_house_scene(d,*r0,0)
    y1=top+ph+GAP
    r1=panel(d,y1,ph,"下图 · 找不同",PINK); draw_house_scene(d,*r1,1)
    meta={"title":"晴天的小白房","kind":"find","target":5,
          "answer":"①山墙小圆窗消失 ②左窗由四格变单块 ③门由蓝变红 ④房前栅栏消失 ⑤太阳光芒由八道变四道",
          "targets":[{"x":0.50,"y":0.30,"note":"山墙圆窗"},{"x":0.39,"y":0.55,"note":"左窗格"},
                     {"x":0.50,"y":0.72,"note":"门颜色"},{"x":0.50,"y":0.90,"note":"栅栏"},
                     {"x":0.13,"y":0.15,"note":"太阳光芒"}]}
    return finish(img,"diy-house","点点自制 · 找不同 · 共 5 处差异",meta)

# ----------------------------------------------------------------------------
# 文字陷阱 · 满屏字符里找一个异类（PIL 精确排版，同色同字号）
# ----------------------------------------------------------------------------
def make_char_grid(key, title, label, normal, odd, cols, rows, fsize, bg, fg, odd_rc, footer_left):
    H = 1040
    img, d = new_canvas(H)
    r = panel(d, 20, H-FOOTER_H-38, label, YELLOW, fill=bg)
    x0, y0, x1, y1 = r
    fnt = font(fsize)
    cw = (x1-x0)/cols; ch = (y1-y0)/rows
    or_, oc = odd_rc
    for rr in range(rows):
        for cc in range(cols):
            chh = odd if (rr == or_ and cc == oc) else normal
            text_center(d, x0+cw*(cc+0.5), y0+ch*(rr+0.5), chh, fnt, fg)
    meta = {"title": title, "kind": "text", "target": 1,
            "answer": f"满屏的「{normal}」里只有一个「{odd}」，在第 {or_+1} 行、第 {oc+1} 列附近。",
            "targets": [{"x": round((oc+0.5)/cols, 3), "y": round((or_+0.5)/rows, 3), "note": odd}]}
    return finish(img, key, footer_left, meta)

def make_eight():
    return make_char_grid("diy-eight", "满屏 8 里找 6", "找隐藏 · 满屏的 8 里藏着一个 6",
                          "8", "6", 9, 11, 64, (255, 252, 244), INK, (6, 4),
                          "点点自制 · 文字陷阱 · 找不同的数字")

def make_letter8():
    return make_char_grid("diy-letter8", "满屏 B 里找 8", "找隐藏 · 满屏的 B 里藏着一个 8",
                          "B", "8", 10, 12, 58, (38, 34, 46), (246, 240, 228), (7, 5),
                          "点点自制 · 文字陷阱 · 找不同的字母")

# ----------------------------------------------------------------------------
# 找隐藏 · 松鼠群里的小老鼠（1 只，灰圆耳细尾，混在橘色松鼠中）
# ----------------------------------------------------------------------------
def draw_squirrel(d, cx, cy, s=1.0, flip=False, col=(214, 142, 74)):
    f = -1 if flip else 1
    # 大蓬松尾巴（身后，竖长椭圆 + 圆鼓尾尖）
    tx = cx - f*58*s
    ellipse(d, [tx-40*s, cy-88*s, tx+40*s, cy+46*s], col, width=6)
    circle(d, tx, cy-92*s, 30*s, col, width=6)
    ellipse(d, [tx-20*s, cy-66*s, tx+20*s, cy+26*s], (238, 196, 140), width=4)
    # 身体 + 肚皮
    ellipse(d, [cx-42*s, cy-30*s, cx+42*s, cy+58*s], col, width=6)
    ellipse(d, [cx-24*s, cy-6*s, cx+24*s, cy+50*s], (245, 220, 180), width=4)
    # 头
    hx, hy = cx+f*30*s, cy-48*s
    circle(d, hx, hy, 34*s, col, width=6)
    poly(d, [(hx-20*s,hy-24*s),(hx-14*s,hy-48*s),(hx-4*s,hy-26*s)], col, width=5)
    poly(d, [(hx+4*s,hy-26*s),(hx+14*s,hy-48*s),(hx+20*s,hy-24*s)], col, width=5)
    circle(d, hx+f*10*s, hy-6*s, 5*s, INK, width=2)
    circle(d, hx+f*26*s, hy+6*s, 5*s, INK, width=2)
    # 脚
    ellipse(d, [cx-30*s, cy+48*s, cx-6*s, cy+66*s], col, width=5)
    ellipse(d, [cx+6*s, cy+48*s, cx+30*s, cy+66*s], col, width=5)

def draw_mouse(d, cx, cy, s=1.0, flip=False):
    f = -1 if flip else 1
    col = (168, 158, 148)
    # 细长尾巴
    line(d, [(cx-f*30*s, cy+30*s),(cx-f*72*s, cy+52*s),(cx-f*94*s, cy+30*s)],
         fill=(196, 158, 158), width=6)
    # 身体
    ellipse(d, [cx-34*s, cy-18*s, cx+34*s, cy+44*s], col, width=6)
    # 头 + 大圆耳（老鼠标志）
    hx, hy = cx+f*30*s, cy-16*s
    circle(d, hx-f*14*s, hy-24*s, 13*s, col, width=5)
    circle(d, hx+f*12*s, hy-26*s, 13*s, col, width=5)
    circle(d, hx-f*14*s, hy-24*s, 6*s, (232, 192, 192), width=2)
    circle(d, hx+f*12*s, hy-26*s, 6*s, (232, 192, 192), width=2)
    circle(d, hx, hy, 26*s, col, width=6)
    # 尖嘴
    poly(d, [(hx+f*18*s,hy+2*s),(hx+f*42*s,hy+8*s),(hx+f*18*s,hy+14*s)], col, width=4)
    circle(d, hx+f*8*s, hy-6*s, 4.5*s, INK, width=2)
    # 脚
    ellipse(d, [cx-24*s, cy+38*s, cx-6*s, cy+52*s], col, width=4)
    ellipse(d, [cx+6*s, cy+38*s, cx+24*s, cy+52*s], col, width=4)

def make_mice():
    H = 1040
    img, d = new_canvas(H)
    r = panel(d, 20, H-FOOTER_H-38, "找隐藏 · 松鼠群里的小老鼠", YELLOW)
    x0, y0, x1, y1 = r
    pw, ph = x1-x0, y1-y0
    d.rectangle([x0, y0, x1, y0+int(ph*0.55)], fill=(255, 238, 214))
    d.rectangle([x0, y0+int(ph*0.55), x1, y1], fill=(224, 196, 140))
    # 背景秋树（橙黄树冠，远景）
    tree(d, x0+pw*0.08, y0+ph*0.66, s=0.80, leaf=(224, 150, 70))
    tree(d, x0+pw*0.93, y0+ph*0.64, s=0.85, leaf=(214, 138, 64))
    tree(d, x0+pw*0.72, y0+ph*0.60, s=0.58, leaf=(232, 172, 92))
    # 落叶
    random.seed(11)
    for _ in range(42):
        lx = random.randint(x0+20, x1-20); ly = random.randint(y0+int(ph*0.55), y1-10)
        c = random.choice([(224,140,60),(210,110,50),(235,180,80),(190,120,60)])
        ellipse(d, [lx-8, ly-5, lx+8, ly+5], c, outline=None)
    # 8 只松鼠
    squirrels = [(0.17,0.74,0.95,False),(0.31,0.82,0.80,True),(0.43,0.70,1.00,False),
                 (0.66,0.82,0.85,True),(0.78,0.70,0.95,False),(0.90,0.82,0.78,True),
                 (0.25,0.58,0.70,False),(0.60,0.56,0.72,True)]
    for (cx, cy, s, fl) in squirrels:
        draw_squirrel(d, x0+pw*cx, y0+ph*cy, s, fl,
                      random.choice([(214,142,74),(202,128,64),(226,160,92)]))
    # 1 只老鼠（混在中间）
    draw_mouse(d, x0+pw*0.53, y0+ph*0.78, 0.85, False)
    meta = {"title": "松鼠群里的小老鼠", "kind": "hide", "target": 1,
            "answer": "小老鼠在画面中间偏下，灰灰色、圆耳朵、细尾巴，和橘色大尾巴松鼠不一样。",
            "targets": [{"x": 0.53, "y": 0.78, "note": "小老鼠"}]}
    return finish(img, "diy-mice", "点点自制 · 找隐藏 · 谁是小老鼠", meta)

# ----------------------------------------------------------------------------
# 找隐藏 · 麋鹿群里的知更鸟（1 只，橙胸小鸟站在鹿背上）
# ----------------------------------------------------------------------------
def draw_deer(d, cx, base_y, s=1.0, flip=False, col=(172, 120, 80)):
    f = -1 if flip else 1
    # 四条腿
    for lx in (-48, -18, 18, 48):
        rrect(d, [cx+lx*s-9*s, base_y-92*s, cx+lx*s+9*s, base_y], col, width=5, radius=6)
    # 身体
    ellipse(d, [cx-78*s, base_y-140*s, cx+78*s, base_y-58*s], col, width=6)
    # 尾巴
    ellipse(d, [cx-f*78*s-12*s, base_y-128*s, cx-f*78*s+12*s, base_y-104*s], (235,220,200), width=4)
    # 脖子
    nx = cx+f*58*s
    poly(d, [(nx-16*s,base_y-128*s),(nx+16*s,base_y-128*s),
             (nx+f*22*s,base_y-182*s),(nx-f*6*s,base_y-182*s)], col, width=6)
    # 头
    hx, hy = cx+f*86*s, base_y-190*s
    ellipse(d, [hx-26*s, hy-20*s, hx+26*s, hy+20*s], col, width=6)
    ellipse(d, [hx+f*10*s-14*s, hy+2*s, hx+f*10*s+18*s, hy+20*s], (235,210,180), width=4)
    # 耳朵
    poly(d, [(hx-f*10*s,hy-16*s),(hx-f*24*s,hy-38*s),(hx-f*2*s,hy-24*s)], col, width=5)
    poly(d, [(hx+f*10*s,hy-16*s),(hx+f*24*s,hy-38*s),(hx+f*2*s,hy-24*s)], col, width=5)
    # 鹿角
    ax = hx-f*4*s
    line(d, [(ax,hy-20*s),(ax-f*6*s,hy-52*s)], fill=BROWN_D, width=7)
    line(d, [(ax-f*6*s,hy-40*s),(ax-f*22*s,hy-52*s)], fill=BROWN_D, width=6)
    line(d, [(ax+f*2*s,hy-20*s),(ax+f*8*s,hy-50*s)], fill=BROWN_D, width=7)
    line(d, [(ax+f*8*s,hy-38*s),(ax+f*24*s,hy-48*s)], fill=BROWN_D, width=6)
    # 眼鼻
    circle(d, hx+f*8*s, hy-4*s, 5*s, INK, width=2)
    circle(d, hx+f*24*s, hy+10*s, 4*s, INK, width=2)
    return (cx, base_y-140*s)  # 背部中心

def draw_robin(d, cx, cy, s=1.0, flip=False):
    f = -1 if flip else 1
    line(d, [(cx-6*s,cy+20*s),(cx-6*s,cy+38*s)], fill=BROWN_D, width=4)
    line(d, [(cx+6*s,cy+20*s),(cx+6*s,cy+38*s)], fill=BROWN_D, width=4)
    ellipse(d, [cx-26*s, cy-18*s, cx+26*s, cy+24*s], (150,118,92), width=5)
    ellipse(d, [cx-16*s, cy-6*s, cx+16*s, cy+22*s], (232,110,48), width=4)  # 橙胸
    ellipse(d, [cx-f*20*s-12*s, cy-10*s, cx-f*20*s+12*s, cy+14*s], (120,92,70), width=4)
    hx, hy = cx+f*16*s, cy-22*s
    circle(d, hx, hy, 16*s, (150,118,92), width=5)
    circle(d, hx+f*5*s, hy-3*s, 3.5*s, INK, width=1)
    poly(d, [(hx+f*14*s,hy-2*s),(hx+f*26*s,hy+2*s),(hx+f*14*s,hy+6*s)], ORANGE, width=3)

def make_deer():
    H = 1040
    img, d = new_canvas(H)
    r = panel(d, 20, H-FOOTER_H-38, "找隐藏 · 麋鹿群里的知更鸟", YELLOW)
    x0, y0, x1, y1 = r
    pw, ph = x1-x0, y1-y0
    d.rectangle([x0, y0, x1, y0+int(ph*0.42)], fill=SKY)
    d.rectangle([x0, y0+int(ph*0.42), x1, y1], fill=GRASS)
    # 远景树
    tree(d, x0+pw*0.10, y0+ph*0.50, s=0.5, leaf=(120,180,110))
    tree(d, x0+pw*0.91, y0+ph*0.48, s=0.55, leaf=(120,180,110))
    tree(d, x0+pw*0.30, y0+ph*0.46, s=0.4, leaf=(130,190,120))
    # 灌木（鹿群身后的中景）
    for bx, bs in [(0.27,0.8),(0.50,0.7),(0.75,0.85)]:
        ellipse(d, [x0+pw*bx-42*bs, y0+ph*0.85-26*bs, x0+pw*bx+42*bs, y0+ph*0.85+22*bs],
                (120,182,102), width=5)
    # 4 只麋鹿（同一排、间距拉开，避免重叠）
    draw_deer(d, x0+pw*0.15, y0+ph*0.93, 0.95, False)
    draw_deer(d, x0+pw*0.38, y0+ph*0.95, 0.82, True)
    back = draw_deer(d, x0+pw*0.62, y0+ph*0.92, 1.05, False)  # 中间大鹿（鸟站背上）
    draw_deer(d, x0+pw*0.86, y0+ph*0.94, 0.88, True)
    # 知更鸟站在中间大鹿背上
    bx, by = back
    draw_robin(d, bx, by-30, 0.85, False)
    meta = {"title": "麋鹿群里的知更鸟", "kind": "hide", "target": 1,
            "answer": "知更鸟在画面中间那只大麋鹿的背上，橙色胸脯是线索。",
            "targets": [{"x": 0.62, "y": 0.71, "note": "知更鸟"}]}
    return finish(img, "diy-deer", "点点自制 · 找隐藏 · 谁在鹿背上", meta)

# ----------------------------------------------------------------------------
# 找隐藏 · 侧脸剪影里的人（6 个，藏在树冠/灌木/山丘轮廓中）
# ----------------------------------------------------------------------------
def face_profile(d, cx, cy, s=1.0, flip=False, fill=(128,90,60), outline=(74,48,30)):
    """朝右的人脸侧脸剪影：额头-眉-鼻-唇-下巴-颈-后脑。flip=True 朝左。"""
    f = -1 if flip else 1
    pts = [(0,-56),(16,-54),(26,-46),(30,-32),(45,-24),(32,-17),(35,-10),
           (28,-5),(33,1),(27,11),(20,19),(10,25),(7,38),(12,50),
           (-12,50),(-22,40),(-32,22),(-36,2),(-34,-22),(-26,-42),(-14,-52)]
    pts = [(cx+f*x*s, cy+y*s) for (x, y) in pts]
    d.polygon(pts, fill=fill)
    d.line(pts+[pts[0]], fill=outline, width=max(3,int(5*s)), joint="curve")
    # 眼睛（侧脸一个点）+ 耳朵（后侧小圆）
    circle(d, cx+f*17*s, cy-30*s, 4.5*s, outline, width=1)
    circle(d, cx-f*15*s, cy-8*s, 7*s, fill, outline, width=max(3,int(4*s)))

def make_silhouette():
    H = 1040
    img, d = new_canvas(H)
    r = panel(d, 20, H-FOOTER_H-38, "找隐藏 · 树林里藏着几张侧脸", YELLOW)
    x0, y0, x1, y1 = r
    pw, ph = x1-x0, y1-y0
    # 暖色天空
    d.rectangle([x0, y0, x1, y1], fill=(250, 232, 206))
    # 远山
    d.polygon([(x0,y0+ph*0.58),(x0+pw*0.28,y0+ph*0.40),(x0+pw*0.55,y0+ph*0.56),
               (x0+pw*0.78,y0+ph*0.40),(x1,y0+ph*0.56),(x1,y1),(x0,y1)], fill=(232,202,166))
    # 树干（先画，下部随后被近山遮挡）
    rrect(d, [x0+pw*0.26-22, y0+ph*0.36, x0+pw*0.26+22, y1], fill=(110,76,48), width=5, radius=10)
    rrect(d, [x0+pw*0.74-24, y0+ph*0.34, x0+pw*0.74+24, y1], fill=(104,70,44), width=5, radius=10)
    # 近山（遮住树干下部）
    d.polygon([(x0,y0+ph*0.70),(x0+pw*0.22,y0+ph*0.56),(x0+pw*0.48,y0+ph*0.68),
               (x0+pw*0.72,y0+ph*0.55),(x1,y0+ph*0.68),(x1,y1),(x0,y1)], fill=(214,176,132))
    # 树冠（放大、饱满）
    def canopy(cx, cy, s, col):
        for (dx,dy,rr) in [(-78,14,66),(0,-24,84),(80,12,64),(-34,46,62),(44,48,60),(0,34,72)]:
            circle(d, cx+dx*s, cy+dy*s, rr*s, col, width=5)
    canopy(x0+pw*0.26, y0+ph*0.32, 1.05, (150,110,74))
    canopy(x0+pw*0.74, y0+ph*0.30, 1.10, (142,102,68))
    # 6 张侧脸：树冠上深棕、山坡上更深棕，轮廓清晰
    crown_faces = [(0.17,0.28,0.95,False),(0.35,0.38,0.90,True),
                   (0.65,0.26,0.95,True),(0.83,0.38,0.90,False)]
    hill_faces  = [(0.45,0.72,1.00,False),(0.58,0.80,0.92,True)]
    for (fx,fy,s,fl) in crown_faces:
        face_profile(d, x0+pw*fx, y0+ph*fy, s, fl, fill=(126,88,58), outline=(72,46,28))
    for (fx,fy,s,fl) in hill_faces:
        face_profile(d, x0+pw*fx, y0+ph*fy, s, fl, fill=(150,106,70), outline=(92,60,38))
    faces = crown_faces + hill_faces
    meta = {"title": "树林里的侧脸", "kind": "hide", "target": 6,
            "answer": "一共有 6 张人脸侧脸：左右两棵树的树冠里各藏 2 张，中间山坡上藏 2 张。注意突出的鼻子、嘴唇和下巴轮廓。",
            "targets": [{"x":fx,"y":fy,"note":f"侧脸{i+1}"} for i,(fx,fy,s,fl) in enumerate(faces)]}
    return finish(img, "diy-silhouette", "点点自制 · 找隐藏 · 数侧脸（共 6 张）", meta)

# ----------------------------------------------------------------------------
# 找隐藏 · 玉兰花枝上的脸（5 张，藏在花朵/花苞里）
# ----------------------------------------------------------------------------
def face_front(d, cx, cy, s=1.0, skin=(255,224,206), line=(120,70,70)):
    circle(d, cx, cy, 26*s, skin, outline=line, width=4)
    circle(d, cx-9*s, cy-4*s, 3.4*s, line, width=1)
    circle(d, cx+9*s, cy-4*s, 3.4*s, line, width=1)
    d.arc([cx-10*s, cy+2*s, cx+10*s, cy+16*s], 20, 160, fill=line, width=3)

def make_flower():
    H = 1040
    img, d = new_canvas(H)
    r = panel(d, 20, H-FOOTER_H-38, "找隐藏 · 玉兰花里藏着几张脸", YELLOW)
    x0, y0, x1, y1 = r
    pw, ph = x1-x0, y1-y0
    d.rectangle([x0, y0, x1, y1], fill=(255, 244, 248))
    # 主枝干（从左下到右上的曲线，用粗线）
    branch = [(x0-20, y1+20),(x0+pw*0.25,y0+ph*0.78),(x0+pw*0.5,y0+ph*0.55),
              (x0+pw*0.72,y0+ph*0.34),(x1+20,y0+ph*0.16)]
    line(d, branch, fill=(120,80,56), width=26)
    line(d, branch, fill=(150,104,72), width=14)
    # 分枝
    for (bx,by,ex,ey) in [(0.30,0.74,0.20,0.55),(0.52,0.53,0.44,0.32),(0.70,0.36,0.86,0.24)]:
        line(d, [(x0+pw*bx,y0+ph*by),(x0+pw*ex,y0+ph*ey)], fill=(120,80,56), width=14)
    # 玉兰花（5 瓣），其中 5 朵花心藏脸
    def magnolia(cx, cy, s, petal, with_face=True):
        for i in range(5):
            a = math.radians(-90+i*72)
            px = cx+math.cos(a)*34*s; py = cy+math.sin(a)*34*s
            ellipse(d, [px-26*s,py-34*s,px+26*s,py+34*s], petal, outline=(190,120,140), width=4)
        circle(d, cx, cy, 20*s, (255,236,200), outline=(190,120,140), width=4)
        if with_face:
            face_front(d, cx, cy, 0.8*s)
    flowers = [
        (0.20,0.52,1.0,(255,205,220)),(0.42,0.30,1.05,(255,222,232)),
        (0.62,0.40,0.95,(255,196,214)),(0.86,0.22,1.0,(255,214,226)),
        (0.34,0.74,0.9,(255,224,234)),
    ]
    for (fx,fy,s,c) in flowers:
        magnolia(x0+pw*fx, y0+ph*fy, s, c, True)
    # 花苞（不含脸，增加层次）
    for (fx,fy) in [(0.55,0.62),(0.74,0.60),(0.14,0.70)]:
        ellipse(d, [x0+pw*fx-16,y0+ph*fy-26,x0+pw*fx+16,y0+ph*fy+26],
                (240,170,190), outline=(190,120,140), width=4)
    meta = {"title": "玉兰花里的脸", "kind": "hide", "target": 5,
            "answer": "5 朵盛开的玉兰花花心各藏着一张小脸，圆圆的眼睛和微笑的嘴。",
            "targets": [{"x":fx,"y":fy,"note":f"花脸{i+1}"} for i,(fx,fy,s,c) in enumerate(flowers)]}
    return finish(img, "diy-flower", "点点自制 · 找隐藏 · 花心里的脸（共 5 张）", meta)

# ----------------------------------------------------------------------------
# 找隐藏 · 大树里的人脸（8 张，藏在叶团与树干中）
# ----------------------------------------------------------------------------
def make_face12():
    H = 1040
    img, d = new_canvas(H)
    r = panel(d, 20, H-FOOTER_H-38, "找隐藏 · 大树里藏着几张脸", YELLOW)
    x0, y0, x1, y1 = r
    pw, ph = x1-x0, y1-y0
    d.rectangle([x0, y0, x1, y1], fill=(236, 246, 224))
    # 树干
    rrect(d, [x0+pw*0.46, y0+ph*0.40, x0+pw*0.54, y1], fill=(120,82,50), width=6, radius=16)
    # 树冠：多个绿色圆团
    leaf_cols = [(120,180,100),(134,192,112),(108,168,92),(146,200,120)]
    clusters = [
        (0.50,0.26,150),(0.32,0.34,120),(0.68,0.34,120),
        (0.22,0.48,100),(0.78,0.48,100),(0.40,0.46,110),(0.60,0.46,110),
    ]
    for i,(cx,cy,rr) in enumerate(clusters):
        circle(d, x0+pw*cx, y0+ph*cy, rr, leaf_cols[i%4], width=6)
    # 8 张脸（叶团/树干中，肤色与绿色形成柔和对比）
    faces = [
        (0.50,0.24,1.0),(0.33,0.33,0.85),(0.67,0.33,0.85),
        (0.22,0.47,0.8),(0.78,0.47,0.8),(0.41,0.45,0.8),
        (0.59,0.45,0.8),(0.50,0.66,0.9),
    ]
    for (fx,fy,s) in faces:
        face_front(d, x0+pw*fx, y0+ph*fy, s, skin=(255,226,200), line=(96,120,70))
    meta = {"title": "大树里的脸", "kind": "hide", "target": 8,
            "answer": "一共有 8 张脸：树冠的叶团里有 7 张，树干中间还有 1 张。",
            "targets": [{"x":fx,"y":fy,"note":f"树脸{i+1}"} for i,(fx,fy,s) in enumerate(faces)]}
    return finish(img, "diy-face12", "点点自制 · 找隐藏 · 大树里的脸（共 8 张）", meta)

# ----------------------------------------------------------------------------
BUILDERS = {
    "picnic": make_picnic,
    "owl": make_owl,
    "bear": make_bear,
    "chick": make_chick,
    "house": make_house,
    "eight": make_eight,
    "letter8": make_letter8,
    "mice": make_mice,
    "deer": make_deer,
    "silhouette": make_silhouette,
    "flower": make_flower,
    "face12": make_face12,
}

if __name__ == "__main__":
    args = sys.argv[1:]
    if args:
        for k in args:
            if k in BUILDERS:
                BUILDERS[k]()
            else:
                print("未知 key:", k, "可选:", list(BUILDERS))
    else:
        for fn in BUILDERS.values():
            fn()
    # 写 meta.json
    with open(os.path.join(OUT, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(META, f, ensure_ascii=False, indent=2)
    print("完成，输出目录：", OUT)
