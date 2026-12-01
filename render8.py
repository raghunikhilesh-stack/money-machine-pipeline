import json, math, sys, subprocess, bisect
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 24
GOLD, GREEN, MINT = (242, 184, 75), (20, 199, 123), (124, 255, 184)
WHITE, MUTED, RED, BLUE = (255, 255, 255), (143, 163, 184), (255, 107, 107), (70, 140, 200)
PANEL, PANEL2, NAVY = (15, 39, 66), (22, 54, 88), (7, 17, 31)
TRACK = (30, 60, 95, 255)
D = "/home/claude/video8/"
TL = json.load(open(D + "timeline8.json"))
TOTAL = TL[-1]["end"] + 3.0
AVATAR = Image.open("/home/claude/channel/avatar.png").convert("RGBA")
_m = Image.new("L", AVATAR.size, 0); ImageDraw.Draw(_m).ellipse([0, 0, AVATAR.size[0] - 1, AVATAR.size[1] - 1], fill=255); AVATAR.putalpha(_m)

_f = {}
def font(w, s):
    if (w, s) not in _f: _f[(w, s)] = ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{w}.otf", s)
    return _f[(w, s)]
def ease(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3
def back(x):
    x = max(0.0, min(1.0, x)); c1 = 1.9; return 1 + (c1 + 1) * (x - 1) ** 3 + c1 * (x - 1) ** 2
def col(c, a=1.0): return (c[0], c[1], c[2], int(255 * max(0.0, min(1.0, a))))

class C:
    def __init__(s, im, lt, dur, i):
        s.im, s.d, s.lt, s.dur, s.i = im, ImageDraw.Draw(im, "RGBA"), lt, dur, i
    def r(s, delay=0.0, dur=0.5): return ease((s.lt - delay) / dur)
    def b(s, delay=0.0, dur=0.5): return back((s.lt - delay) / dur)

def text(c, xy, s, f, fill, anchor="mm", a=1.0):
    if a <= 0.01: return
    if a >= 0.99: c.d.text(xy, s, font=f, fill=tuple(fill) + (255,), anchor=anchor); return
    l, t, r, b = c.d.textbbox(xy, s, font=f, anchor=anchor)
    x0, y0 = max(0, int(l) - 6), max(0, int(t) - 6); x1, y1 = min(W, int(r) + 6), min(H, int(b) + 6)
    if x1 <= x0 or y1 <= y0: return
    patch = c.im.crop((x0, y0, x1, y1)); orig = patch.copy()
    ImageDraw.Draw(patch).text((xy[0] - x0, xy[1] - y0), s, font=f, fill=tuple(fill), anchor=anchor)
    c.im.paste(Image.blend(orig, patch, a), (x0, y0))
def rrect(c, box, r, fill, a=1.0, outline=None, width=0):
    c.d.rounded_rectangle(box, r, fill=col(fill, a), outline=col(outline, a) if outline else None, width=width)
_dots = {}
def dot(c, cx, cy, r, color, a=1.0):
    k = (color, r)
    if k not in _dots:
        S = 4; sz = r * 2 + 4; t = Image.new("RGBA", (sz * S, sz * S), (0, 0, 0, 0))
        ImageDraw.Draw(t).ellipse([2 * S, 2 * S, (2 + 2 * r) * S, (2 + 2 * r) * S], fill=color + (255,))
        _dots[k] = t.resize((sz, sz), Image.LANCZOS)
    sp = _dots[k]
    if a < 1: sp = sp.copy(); sp.putalpha(sp.getchannel("A").point(lambda v: int(v * a)))
    c.im.paste(sp, (int(cx - sp.width / 2), int(cy - sp.height / 2)), sp)
def ring(c, cx, cy, R, wd, frac, color, a=1.0):
    S = 3; size = int((R + wd) * 2 + 8)
    tile = Image.new("RGBA", (size * S, size * S), (0, 0, 0, 0)); td = ImageDraw.Draw(tile); m = size * S / 2
    box = [m - R * S, m - R * S, m + R * S, m + R * S]
    td.arc(box, 0, 360, fill=TRACK, width=wd * S)
    if frac > 0: td.arc(box, -90, -90 + 360 * min(frac, 1.0), fill=col(color), width=wd * S)
    tile = tile.resize((size, size), Image.LANCZOS)
    if a < 1: tile.putalpha(tile.getchannel("A").point(lambda v: int(v * a)))
    c.im.paste(tile, (int(cx - size / 2), int(cy - size / 2)), tile)
def donut2(c, cx, cy, R, wd, frac, c1, c2, a=1.0):
    S = 3; size = int((R + wd) * 2 + 8)
    tile = Image.new("RGBA", (size * S, size * S), (0, 0, 0, 0)); td = ImageDraw.Draw(tile); m = size * S / 2
    box = [m - R * S, m - R * S, m + R * S, m + R * S]
    td.arc(box, 0, 360, fill=col(c2), width=wd * S); td.arc(box, -90, -90 + 360 * frac, fill=col(c1), width=wd * S)
    c.im.paste(tile.resize((size, size), Image.LANCZOS), (int(cx - size / 2), int(cy - size / 2)), tile.resize((size, size), Image.LANCZOS))
def pill(c, cx, cy, s, f, fill=PANEL2, fg=WHITE, a=1.0, pad=36, h=80):
    w = c.d.textlength(s, font=f) + pad * 2
    rrect(c, [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], h // 2, fill, a); text(c, (cx, cy), s, f, fg, "mm", a)
def money(v):
    if v >= 1_000_000: return f"${v/1e6:.2f}M".replace(".00M", "M")
    if v >= 1000: return f"${v/1000:,.1f}K".replace(".0K", "K") if v < 100000 else f"${v/1000:,.0f}K"
    return f"${v:,.0f}"

# ------------------------------------------------------------------ backdrops
BG = {k: Image.open(D + f"bg_{k}.jpg").convert("RGB") for k in ("coins", "sky", "bars")}
PH = {k: Image.open(D + f"p{k}.jpg").convert("RGB") for k in (4, 5, 8)}
SCENE_BG = {"hook": "sky", "define": "coins", "typical": "bars", "byage": "sky", "top": "coins", "where": "bars", "moving": "sky", "close": "coins"}
def _kb(img, p, k):
    z = 1.0 + 0.08 * p; cw, ch = 2240 / z, 1260 / z; dx = [(-1, 0), (1, 0), (0, -1), (0, 1)][k % 4]
    cx = 1120 + dx[0] * (2240 - cw) / 2 * (p - 0.5) * 1.6; cy = 630 + dx[1] * (1260 - ch) / 2 * (p - 0.5) * 1.6
    return img.resize((W, H), Image.BILINEAR, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))
SC_SPANS = {}
for e in TL: s = SC_SPANS.setdefault(e["scene"], [e["start"], e["end"]]); s[1] = e["end"]
SC_ORDER = list(SC_SPANS)
_BGR = {"p": None, "n": -1}
def backdrop(t):
    n = int(round(t * FPS))
    if _BGR["p"] is None or n != _BGR["n"] + 1:
        if _BGR["p"]: _BGR["p"].kill()
        _BGR["p"] = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-ss", f"{max(0, n / FPS - 1e-3):.4f}", "-i", D + "bg_full.mp4", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    raw = _BGR["p"].stdout.read(W * H * 3); _BGR["n"] = n
    if len(raw) < W * H * 3: return Image.new("RGB", (W, H), NAVY)
    return Image.frombytes("RGB", (W, H), raw)

# ------------------------------------------------------------------ templates
def slam(txt, sub=None, color=GOLD, size=250, tag=None):
    def f(c):
        k = c.b(0, 0.45); sz = max(20, int(size * (0.6 + 0.4 * k)))
        if tag: text(c, (960, 250), tag, font("Bold", 40), MUTED, a=c.r(0.2))
        text(c, (960, 470), txt, font("ExtraBold", sz), color, a=min(1, c.r(0, 0.2) * 1.2))
        if sub: text(c, (960, 650), sub, font("SemiBold", 50), WHITE, a=c.r(0.5))
    return f
def counter(a_, b_, sub, color=WHITE, tag=None, dur=2.4):
    def f(c):
        k = ease(c.lt / dur); v = a_ + (b_ - a_) * k
        if tag: text(c, (960, 250), tag, font("Bold", 40), MUTED)
        text(c, (960, 470), f"${v:,.0f}", font("ExtraBold", 220), color)
        text(c, (960, 650), sub, font("SemiBold", 50), GOLD)
    return f
def chip(txt, sub=None):
    def f(c):
        k = c.b(0, 0.5)
        pill(c, 960 + (1 - k) * 900, 480, txt, font("ExtraBold", 110), fill=PANEL2, fg=GOLD, pad=90, h=190)
        if sub: text(c, (960, 640), sub, font("Medium", 44), MUTED, a=c.r(0.4))
    return f
def bars(items, maxv, title=None, hl=None, ref=None, w=260, gap=170, ybase=800, hmax=400):
    # items: (label, value, color, valtext, delay)
    maxv = max(it[1] for it in items) * 1.08
    def f(c):
        n = len(items); x0 = 960 - (n * w + (n - 1) * gap) / 2
        if title: text(c, (960, 210), title, font("Bold", 40), GOLD, a=c.r(0, 0.3))
        for j, (lab, v, colr, vt, dl) in enumerate(items):
            k = ease((c.lt - dl) / 0.9)
            x = x0 + j * (w + gap); h = hmax * v / maxv * k
            if k > 0.01:
                rrect(c, [x, ybase - h, x + w, ybase], 18, colr)
                text(c, (x + w / 2, ybase - h - 42), vt, font("ExtraBold", 58), WHITE, a=min(1, k * 1.5))
            text(c, (x + w / 2, ybase + 50), lab, font("SemiBold", 34), MUTED, a=c.r(dl, 0.4))
        if ref is not None:
            y = ybase - hmax * ref[0] / maxv; c.d.line([x0 - 40, y, x0 + n * w + (n - 1) * gap + 40, y], fill=col(RED, 0.9), width=4)
            text(c, (x0 + n * w + (n - 1) * gap + 50, y), ref[1], font("SemiBold", 30), RED, "lm")
        if hl:
            tx, ty, col_ = hl; text(c, (960, ty + 70), tx, font("ExtraBold", 74), col_, a=c.r(0.8, 0.4))
    return f
def stacked(parts, tag=None, note=None, w=320, ybase=850, hmax=640, maxv=620):
    def f(c):
        x = 960 - w / 2; y = ybase
        if tag: text(c, (960, 205), tag, font("Bold", 40), GOLD)
        for lab, v, colr, dl in parts:
            k = ease((c.lt - dl) / 0.8); h = hmax * v / maxv * k
            if k > 0.01:
                rrect(c, [x, y - h, x + w, y], 12, colr)
                if h > 50: text(c, (x + w / 2, y - h / 2), f"{lab}", font("Bold", 40), (7, 17, 31) if colr in (GOLD, MINT) else WHITE, a=min(1, k * 1.4))
            y -= h
        if note:
            for q, ln in enumerate(note[0].split('|')): text(c, (1200, 500 + q * 90), ln, font("ExtraBold", 72), note[1], 'lm', a=c.r(note[2], 0.4))
    return f
def donut(frac, big, lab, c1=GOLD, c2=BLUE):
    def f(c):
        k = ease(c.lt / 1.1); donut2(c, 960, 470, 230, 62, frac * k, c1, c2)
        text(c, (960, 470), big, font("ExtraBold", 118), WHITE, a=c.r(0.4)); text(c, (960, 800), lab, font("SemiBold", 50), GOLD, a=c.r(0.5))
    return f
def ringf(a_, b_, lab, sub=None):
    def f(c):
        k = c.r(0, 0.7); fr = a_ + (b_ - a_) * ease((c.lt - 1.0) / 0.8); v = fr * 100
        ring(c, 960, 460, 210, 52, min(1, fr * 5) * k, GOLD)
        text(c, (960, 460), f"{v:.0f}%" if abs(v - round(v)) < 0.05 else f"{v:.1f}%", font("ExtraBold", 140), WHITE)
        text(c, (960, 780), lab, font("SemiBold", 48), WHITE, a=c.r(0.3))
        if sub: text(c, (960, 850), sub, font("Regular", 34), MUTED, a=c.r(0.6))
    return f

def _jag(n, seed, drift):
    import random; r = random.Random(seed); y = 0; pts = []
    for i in range(n): y += drift + r.uniform(-0.55, 0.55); pts.append(y)
    return pts
def jagged(labels=True, smooth=False, red=False, both=False):
    pts = _jag(60, 4, 0.06); sm = [i * 0.06 for i in range(60)]
    def f(c):
        x0, x1, yb, hh = 330, 1590, 760, 420; k = c.r(0, min(2.0, c.dur * 0.9))
        c.d.line([x0, yb, x1, yb], fill=col(MUTED, 0.5), width=2)
        def line(ps, colr, wdt):
            lo, hi = min(ps), max(ps); n = int(len(ps) * k)
            xy = [(x0 + (x1 - x0) * i / (len(ps) - 1), yb - hh * (ps[i] - lo) / (hi - lo + 1e-9)) for i in range(max(2, n))]
            c.d.line(xy, fill=col(colr), width=wdt, joint="curve")
        if both or smooth: line(sm, GOLD, 10)
        if not smooth or both: line(pts, RED if red else GREEN, 7)
        if labels:
            text(c, (1500, 300), "+20%", font("ExtraBold", 80), GREEN, a=c.r(0.4)); text(c, (440, 700), "-30%", font("ExtraBold", 80), RED, a=c.r(0.9))
        if both:
            text(c, (700, 330), "AVERAGE: 7%", font("Bold", 46), GOLD, a=c.r(0.3)); text(c, (700, 390), "REAL LIFE", font("Bold", 46), GREEN, a=c.r(0.7))
    return f
def growth(last10=False, tag=None, caption=None):
    def f(c):
        x0, x1, yb, hh = 300, 1620, 700, 400; k = ease(c.lt / min(2.4, max(1.2, c.dur * 0.9)))
        ys = lambda yr: ((1 + 0.07 / 12) ** (yr * 12) - 1) / (0.07 / 12) * 500
        n = int(120 * k) + 1; ymax = ys(30)
        pts = [(x0 + (x1 - x0) * i / 120, yb - hh * ys(30 * i / 120) / ymax) for i in range(n + 1)]
        c.d.line([x0, yb, x1, yb], fill=col(MUTED, 0.5), width=2)
        if len(pts) > 1: c.d.line(pts, fill=col(GOLD), width=10, joint="curve")
        if last10:
            xa = x0 + (x1 - x0) * 20 / 30; ya = yb - hh * ys(20) / ymax; hk = c.r(0.3, 0.6)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
            od.rectangle([xa, ya - 40, x1, yb], fill=(242, 184, 75, int(70 * hk))); c.im.paste(ov, (0, 0), ov)
            text(c, ((xa + x1) / 2, yb - 40), "LAST 10 YEARS", font("ExtraBold", 54), GOLD, a=hk)
        for yr in (0, 10, 20, 30): text(c, (x0 + (x1 - x0) * yr / 30, yb + 42), f"{yr}", font("SemiBold", 32), MUTED)
        if tag: text(c, (960, 220), tag, font("Bold", 42), MUTED)
        if caption: text(c, (960, 800), caption, font("ExtraBold", 60), WHITE, a=c.r(0.6))
    return f
def timeline(ranges, lab_left, lab_right, title=None, big=None, hlcol=GOLD):
    # ranges: [(start,end,color)] on 0..30 scale
    def f(c):
        x0, x1, y = 260, 1660, 540
        if title: text(c, (960, 300), title, font("Bold", 44), WHITE)
        rrect(c, [x0, y - 28, x1, y + 28], 28, TRACK[:3])
        for (a, b, colr) in ranges:
            k = c.r(0.15, 0.8); xa = x0 + (x1 - x0) * a / 30; xb = xa + (x1 - x0) * (b - a) / 30 * k
            rrect(c, [xa, y - 28, xb, y + 28], 28, colr)
        for yr in range(0, 31, 5): text(c, (x0 + (x1 - x0) * yr / 30, y + 80), f"{yr}", font("SemiBold", 34), MUTED)
        text(c, (x0, y + 140), lab_left, font("Medium", 36), MUTED, "lm"); text(c, (x1, y + 140), lab_right, font("Medium", 36), MUTED, "rm")
        if big: text(c, (960, 800), big[0], font("ExtraBold", 80), big[1], a=c.r(0.6))
    return f
def stamp(txt, sub=None, color=RED, angle=-8, size=190):
    def f(c):
        k = c.b(0, 0.45); sz = max(30, int(size * (1.5 - 0.5 * k)))
        tile = Image.new("RGBA", (1700, 500), (0, 0, 0, 0)); td = ImageDraw.Draw(tile)
        fnt = font("ExtraBold", sz); tw = td.textlength(txt, font=fnt)
        td.rounded_rectangle([850 - tw / 2 - 60, 250 - sz * 0.75, 850 + tw / 2 + 60, 250 + sz * 0.75], 30, outline=col(color, min(1, k)), width=14)
        td.text((850, 250), txt, font=fnt, fill=col(color, min(1, k)), anchor="mm")
        tile = tile.rotate(angle, resample=Image.BICUBIC, expand=False)
        c.im.paste(tile, (110, 300), tile)
        if sub: text(c, (960, 740), sub, font("SemiBold", 56), WHITE, a=c.r(0.5))
    return f
def jar(label, sub=None):
    def f(c):
        cx, cy = 960, 470
        rrect(c, [cx - 170, cy - 220, cx + 170, cy + 210], 60, PANEL2, outline=WHITE, width=6)
        rrect(c, [cx - 130, cy - 275, cx + 130, cy - 215], 20, PANEL2, outline=WHITE, width=6)
        n = min(14, int(c.lt * 6))
        for i in range(n):
            dot(c, cx - 70 + (i % 3) * 70, cy + 160 - (i // 3) * 36, 30, GOLD)
        for i in range(3):
            ph = (c.lt * 1.8 + i * 0.33) % 1; dot(c, cx + (i - 1) * 55, cy - 520 * (1 - ph) - 270 + 480 * ph * 0 + (1 - ph) * -60, 30, GOLD, a=1 - ph * 0.3)
        text(c, (cx, 790), label, font("ExtraBold", 80), GOLD)
        if sub: text(c, (cx, 850), sub, font("Medium", 38), MUTED)
    return f
def snowball(big=False, txt="GROWTH EARNS GROWTH"):
    def f(c):
        k = ease(c.lt / min(2.0, c.dur)); base = 70 + (240 if big else 150) * k
        for j, (dx, rr, colr) in enumerate([(-260, 0.45, PANEL2), (-80, 0.7, (40, 90, 140)), (180, 1.0, GOLD)]):
            R = int(base * rr); dot(c, 960 + dx * (0.8 + 0.2 * k), 560 - R * 0.1, R, colr)
        text(c, (960 + 180 * (0.8 + 0.2 * k), 560 - base * 0.1), "$", font("ExtraBold", int(base * 1.1)), (110, 70, 10))
        text(c, (960, 900 - 80), txt, font("ExtraBold", 64), WHITE)
    return f
def person(name, colr):
    def f(c, x, y, a=1.0):
        dot(c, x, y - 80, 70, colr, a); rrect(c, [x - 95, y, x + 95, y + 190], 60, colr, a)
        text(c, (x, y + 250), name, font("ExtraBold", 64), WHITE, "mm", a)
    return f
AVA, BEN = person("AVA", GOLD), person("BEN", BLUE)
def duo(lab_a, lab_b, tag=None):
    def f(c):
        a = c.r(0, 0.6); AVA(c, 560 - (1 - a) * 400, 330, a); BEN(c, 1360 + (1 - a) * 400, 330, a)
        text(c, (560, 680), lab_a, font("SemiBold", 44), GOLD, a=c.r(0.5)); text(c, (1360, 680), lab_b, font("SemiBold", 44), BLUE, a=c.r(0.8))
        if tag: text(c, (960, 220), tag, font("Bold", 42), MUTED)
    return f
def qmark():
    def f(c):
        k = c.b(0, 0.5); text(c, (960, 470), "?", font("ExtraBold", int(420 * k) + 30), GOLD)
        text(c, (960, 780), "AT AGE 55, WHO HAS MORE?", font("ExtraBold", 66), WHITE, a=c.r(0.4))
    return f
def versus(l, r_, gap=None, gapc=RED):
    return bars([l, r_], 650, hl=(gap, 215, gapc) if gap else None, w=300, gap=230)
def pinf():
    def f(c):
        k = c.b(0, 0.5); cx, cy = 960, 470 - (1 - k) * 80
        dot(c, cx, cy, 130, RED); c.d.polygon([(cx - 90, cy + 80), (cx + 90, cy + 80), (cx, cy + 260)], fill=col(RED)); dot(c, cx, cy, 55, WHITE)
        text(c, (960, 840), "A MAP, NOT A FORECAST", font("ExtraBold", 80), WHITE, a=c.r(0.4))
    return f
def shrink():
    def f(c):
        k = ease(c.lt / min(2.2, c.dur)); R = int(200 - 90 * k)
        dot(c, 700, 480, 200, (60, 90, 120), 0.4); dot(c, 700, 480, R, GOLD); text(c, (700, 480), "$", font("ExtraBold", int(R * 1.1)), (110, 70, 10))
        text(c, (1200, 420), "INFLATION", font("ExtraBold", 66), RED, a=c.r(0.3)); text(c, (1200, 510), "+ TAXES", font("ExtraBold", 66), RED, a=c.r(0.7))
        text(c, (960, 840), "$610K will buy less than today", font("SemiBold", 52), WHITE, a=c.r(0.9))
    return f
def raise_f():
    def f(c):
        vals = [500, 515, 530, 546, 563]; text(c, (960, 260), "RAISE 3% EVERY YEAR", font("Bold", 46), GOLD)
        for j, v in enumerate(vals):
            k = c.b(0.25 + j * 0.45, 0.4); x = 330 + j * 315; h = 110 + j * 34
            rrect(c, [x, 780 - h * k, x + 230, 780], 16, GREEN if j else BLUE); text(c, (x + 115, 780 - h * k - 40), f"${v}", font("ExtraBold", 50), WHITE, a=min(1, k))
            text(c, (x + 115, 835), f"YEAR {j+1}", font("SemiBold", 30), MUTED, a=min(1, k))
    return f
def target():
    def f(c):
        k = c.b(0, 0.5); text(c, (960, 260), "THE TARGET", font("Bold", 44), MUTED)
        text(c, (960, 470), "$1,000,000", font("ExtraBold", int(210 * k) + 20), GOLD); text(c, (960, 680), "≈ $820 a month for 30 years", font("SemiBold", 58), WHITE, a=c.r(0.6))
    return f
def recap():
    def f(c):
        text(c, (580, 450), "$180K", font("ExtraBold", 150), BLUE, a=c.r(0, 0.4)); text(c, (580, 580), "deposits", font("Medium", 46), MUTED, a=c.r(0.2))
        text(c, (960, 450), "→", font("ExtraBold", 150), WHITE, a=c.r(0.5)); text(c, (1340, 450), "$610K", font("ExtraBold", 170), GOLD, a=c.r(0.9)); text(c, (1340, 590), "if the market cooperates", font("Medium", 42), MUTED, a=c.r(1.1))
    return f
def end_card():
    def f(c):
        rrect(c, [250, 230, 1670, 700], 50, PANEL, 0.96, outline=GOLD, width=5)
        text(c, (960, 330), "NEXT VIDEO", font("Bold", 40), GOLD, a=c.r(0, 0.4))
        text(c, (960, 450), "What if the market drops 30%?", font("ExtraBold", 84), WHITE, a=c.r(0.2, 0.5))
        text(c, (960, 560), "Same $500/month. Worst-case math.", font("Medium", 46), MUTED, a=c.r(0.5, 0.5))
        pill(c, 960, 790, "SUBSCRIBE  ·  THE MONEY MACHINE", font("Bold", 46), fill=GREEN, fg=NAVY, a=c.r(0.9, 0.4), pad=60, h=100)
        text(c, (960, 900), "Illustrative example. Not financial advice. Returns are not guaranteed.", font("Regular", 30), MUTED, a=c.r(0.3, 0.4))
    return f
def disclaimer():
    def f(c):
        rrect(c, [330, 360, 1590, 640], 40, PANEL, 0.95, outline=GOLD, width=5)
        text(c, (960, 450), "EDUCATION, NOT FINANCIAL ADVICE", font("ExtraBold", 66), WHITE); text(c, (960, 545), "Illustrative example. Returns are not guaranteed.", font("Medium", 42), MUTED)
    return f
def mtag(top, big, colr=GOLD):
    def f(c):
        text(c, (960, 300), top, font("Bold", 44), MUTED, a=c.r(0, 0.3)); text(c, (960, 520), big, font("ExtraBold", int(150 * (0.7 + 0.3 * c.b(0.1, 0.5)))), colr, a=c.r(0.1, 0.3))
    return f

import math
def solo(name, colr, big=None, bigc=WHITE, sub=None):
    def f(c):
        a = c.r(0, 0.6); person(name, colr)(c, 960, 300 - (1 - a) * 100, a)
        if big: text(c, (960, 700), big, font("ExtraBold", 110), bigc, a=c.r(0.5, 0.4))
        if sub: text(c, (960, 810), sub, font("Medium", 44), MUTED, a=c.r(0.8))
    return f
def qm(txt):
    def f(c):
        k = c.b(0, 0.5); text(c, (960, 470), "?", font("ExtraBold", int(420 * k) + 30), GOLD)
        text(c, (960, 780), txt, font("ExtraBold", 66), WHITE, a=c.r(0.4))
    return f
def sellx():
    def f(c):
        k = c.b(0, 0.5); pill(c, 960, 450, "SELL", font("ExtraBold", 150), fill=(150, 40, 50), fg=WHITE, pad=110, h=240)
        a = c.r(0.5, 0.3)
        if a > 0.02:
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
            od.line([640, 280, 1280, 620], fill=(255, 107, 107, int(255 * a)), width=34); od.line([1280, 280, 640, 620], fill=(255, 107, 107, int(255 * a)), width=34)
            c.im.paste(ov, (0, 0), ov)
        text(c, (960, 780), "THE COSTLIEST MOVE", font("ExtraBold", 64), WHITE, a=c.r(0.8, 0.4))
    return f
def crash(drop, tag, lab):
    def f(c):
        x0, x1, yb, hh = 330, 1590, 780, 400; k = c.r(0, min(2.0, c.dur * 0.9)); n = 60; pts = []
        for i in range(n):
            u = i / (n - 1)
            if u < 0.35: v = 0.75 + 0.25 * (u / 0.35)
            elif u < 0.75: v = 1 - drop * ease((u - 0.35) / 0.4)
            else: v = (1 - drop) + 0.05 * ((u - 0.75) / 0.25)
            pts.append((x0 + (x1 - x0) * u, yb - hh * (v - 0.3) / 0.7))
        c.d.line([x0, yb, x1, yb], fill=col(MUTED, 0.5), width=2)
        m = max(2, int(n * k)); c.d.line(pts[:m], fill=col(RED), width=10, joint="curve")
        text(c, (960, 215), tag, font("Bold", 40), MUTED)
        text(c, (1370, 330), lab, font("ExtraBold", 150), RED, a=c.r(0.9, 0.4))
    return f
def bounce():
    def f(c):
        x0, x1, yb, hh = 330, 1590, 740, 400; k = c.r(0, min(2.2, c.dur * 0.9)); n = 60; pts = []
        for i in range(n):
            u = i / (n - 1)
            if u < 0.3: v = 1 - 0.3 * ease(u / 0.3)
            elif u < 0.45: v = 0.7
            else: v = 0.7 + 0.35 * ease((u - 0.45) / 0.55)
            pts.append((x0 + (x1 - x0) * u, yb - hh * (v - 0.55) / 0.55))
        c.d.line([x0, yb, x1, yb], fill=col(MUTED, 0.5), width=2)
        m = max(2, int(n * k)); c.d.line(pts[:m], fill=col(GREEN), width=10, joint="curve")
        text(c, (560, 300), "CRASH", font("ExtraBold", 80), RED, a=c.r(0.3, 0.3)); text(c, (1400, 280), "REBOUND", font("ExtraBold", 80), GREEN, a=c.r(1.1, 0.3))
        text(c, (960, 830), "BEFORE THE NEWS FEELS BETTER", font("SemiBold", 46), WHITE, a=c.r(1.4, 0.4))
    return f
def twodips():
    r = 0.07 / 12; b = 0; ser = []
    for m in range(1, 361):
        b = b * (1 + r) + 500
        if m in (120, 240): b *= 0.7
        ser.append(b)
    def f(c):
        x0, x1, yb, hh = 300, 1620, 760, 420; k = ease(c.lt / min(2.6, max(1.2, c.dur * 0.9))); n = min(360, int(360 * k) + 1); mx = max(ser)
        c.d.line([x0, yb, x1, yb], fill=col(MUTED, 0.5), width=2)
        pts = [(x0 + (x1 - x0) * i / 359, yb - hh * ser[i] / mx) for i in range(max(2, n))]
        c.d.line(pts, fill=col(GOLD), width=10, joint="curve")
        for yr in (0, 10, 20, 30): text(c, (x0 + (x1 - x0) * yr / 30, yb + 42), f"{yr}", font("SemiBold", 32), MUTED)
        for mth in (120, 240):
            if n > mth:
                x = x0 + (x1 - x0) * mth / 359; y = yb - hh * ser[mth] / mx; dot(c, x, y, 18, RED); text(c, (x, y + 75), "-30%", font("ExtraBold", 54), RED)
        if n >= 359: text(c, (1250, 330), "$380K", font("ExtraBold", 110), GOLD, a=c.r(2.4, 0.3))
    return f
def months():
    def f(c):
        k = c.r(0, 0.6); fr = 29 / 60 * ease((c.lt - 0.3) / 1.2)
        ring(c, 960, 460, 210, 52, fr * k, GOLD)
        text(c, (960, 430), f"{int(round(fr * 60))}", font("ExtraBold", 170), WHITE); text(c, (960, 540), "MONTHS", font("Bold", 48), MUTED)
        text(c, (960, 780), "TO WIN BACK THE LOSS", font("SemiBold", 52), WHITE, a=c.r(0.4))
    return f
def cartjar():
    def f(c):
        a = c.r(0, 0.5); b2 = c.r(0.6, 0.5)
        rrect(c, [500, 380, 820, 540], 24, PANEL2, a, outline=WHITE, width=6); c.d.line([460, 330, 520, 330, 540, 380], fill=col(WHITE, a), width=8)
        dot(c, 570, 590, 30, GOLD, a); dot(c, 760, 590, 30, GOLD, a)
        for i in range(3): dot(c, 580 + i * 90, 450, 28, GREEN, a)
        text(c, (660, 720), "EARLY", font("ExtraBold", 60), GREEN, a=a); text(c, (660, 785), "still buying", font("Medium", 40), MUTED, a=a)
        rrect(c, [1090, 250, 1430, 640], 60, PANEL2, b2, outline=WHITE, width=6)
        for i in range(12): dot(c, 1160 + (i % 3) * 100, 580 - (i // 3) * 75, 34, GOLD, b2)
        text(c, (1260, 720), "LATE", font("ExtraBold", 60), RED, a=b2); text(c, (1260, 785), "most to lose", font("Medium", 40), MUTED, a=b2)
    return f
def dial():
    def f(c):
        cx, cy, R = 960, 620, 300
        for j, colr in enumerate([GREEN, (160, 200, 90), GOLD, BLUE]):
            c.d.arc([cx - R, cy - R, cx + R, cy + R], 180 + j * 45, 180 + (j + 1) * 45, fill=col(colr), width=56)
        a = math.pi * (1.12 + 0.76 * ease((c.lt - 0.3) / 1.2)); ex, ey = cx + 250 * math.cos(a), cy + 250 * math.sin(a)
        c.d.line([cx, cy, ex, ey], fill=col(WHITE), width=14); dot(c, cx, cy, 30, WHITE)
        text(c, (cx - R, cy + 70), "STOCKS", font("ExtraBold", 50), GREEN); text(c, (cx + R, cy + 70), "SAFER", font("ExtraBold", 50), BLUE)
        text(c, (960, 800), "NEARING RETIREMENT", font("SemiBold", 52), WHITE, a=c.r(0.8, 0.4))
    return f
def shield():
    def f(c):
        k = c.b(0, 0.5); cx, cy = 960, 450
        pts = [(cx - 150, cy - 190), (cx + 150, cy - 190), (cx + 150, cy + 20), (cx, cy + 210), (cx - 150, cy + 20)]
        c.d.polygon(pts, fill=col(PANEL2), outline=col(GOLD), width=8)
        text(c, (cx, cy - 30), "6", font("ExtraBold", int(190 * k) + 10), GOLD); text(c, (cx, cy + 90), "MONTHS", font("Bold", 40), WHITE)
        text(c, (960, 790), "EMERGENCY FUND", font("ExtraBold", 70), WHITE, a=c.r(0.4)); text(c, (960, 855), "so you never sell in a crash", font("Medium", 40), MUTED, a=c.r(0.6))
    return f
def calendar():
    def f(c):
        rrect(c, [600, 230, 1320, 700], 36, PANEL, 0.97, outline=GOLD, width=5)
        rrect(c, [600, 230, 1320, 330], 36, GOLD); text(c, (960, 280), "AUTO-INVEST  ·  EVERY MONTH", font("ExtraBold", 36), NAVY)
        for q in range(12):
            x = 700 + (q % 4) * 170; y = 400 + (q // 4) * 100; on = c.lt > 0.3 + q * 0.12
            rrect(c, [x, y, x + 120, y + 70], 14, GREEN if on else PANEL2)
            if on: text(c, (x + 60, y + 35), "$500", font("Bold", 34), NAVY)
        text(c, (960, 800), "FEAR CAN'T SKIP A MONTH", font("ExtraBold", 64), WHITE, a=c.r(0.5))
    return f
def phone():
    def f(c):
        rrect(c, [780, 210, 1140, 700], 50, PANEL, 1, outline=WHITE, width=6)
        xs = [830 + i * 30 for i in range(11)]; ys = [300 + (i % 3) * 20 + i * 18 + (40 if i % 2 else 0) for i in range(11)]
        c.d.line(list(zip(xs, ys)), fill=col(RED), width=8, joint="curve")
        a = c.r(0.5, 0.3)
        if a > 0.02:
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov); od.ellipse([700, 190, 1220, 710], outline=(255, 107, 107, int(255 * a)), width=24)
            od.line([770, 240, 1150, 660], fill=(255, 107, 107, int(255 * a)), width=24); c.im.paste(ov, (0, 0), ov)
        text(c, (960, 800), "STOP CHECKING EVERY DAY", font("ExtraBold", 64), WHITE, a=c.r(0.8, 0.4))
    return f
def end3():
    def f(c):
        rrect(c, [250, 230, 1670, 700], 50, PANEL, 0.96, outline=GOLD, width=5)
        text(c, (960, 330), "NEXT VIDEO", font("Bold", 40), GOLD, a=c.r(0, 0.4))
        text(c, (960, 450), "The silent wealth drain", font("ExtraBold", 90), WHITE, a=c.r(0.2, 0.5))
        text(c, (960, 560), "A small daily habit. Real numbers.", font("Medium", 46), MUTED, a=c.r(0.5, 0.5))
        pill(c, 960, 790, "SUBSCRIBE  ·  THE MONEY MACHINE", font("Bold", 46), fill=GREEN, fg=NAVY, a=c.r(0.9, 0.4), pad=60, h=100)
        text(c, (960, 900), "Illustrative example. Not financial advice. Returns are not guaranteed.", font("Regular", 30), MUTED, a=c.r(0.3, 0.4))
    return f

def eq():
    def f(c):
        items = [("OWN", GOLD, 330), ("–", WHITE, 590), ("OWE", RED, 830), ("=", WHITE, 1070), ("NET WORTH", GREEN, 1420)]
        for j, (t, colr, x) in enumerate(items):
            a = c.r(0.15 + j * 0.3, 0.35)
            if t in ("–", "="): text(c, (x, 460), t, font("ExtraBold", 150), colr, a=a)
            else: pill(c, x, 460, t, font("ExtraBold", 80 if t != "NET WORTH" else 64), fill=PANEL2, fg=colr, a=a, pad=50, h=150)
        text(c, (960, 700), "EVERYTHING YOU OWN, MINUS EVERYTHING YOU OWE", font("SemiBold", 46), WHITE, a=c.r(1.2, 0.4))
    return f
def lists():
    def f(c):
        a = c.r(0, 0.4); b = c.r(0.5, 0.4)
        rrect(c, [260, 220, 930, 760], 40, PANEL, 0.95 * a, outline=GOLD, width=5); text(c, (595, 290), "YOU OWN", font("ExtraBold", 60), GOLD, a=a)
        for j, t in enumerate(["Your home", "Retirement accounts", "Savings", "Investments"]): text(c, (595, 380 + j * 80), t, font("SemiBold", 46), WHITE, a=c.r(0.3 + j * 0.2, 0.3))
        rrect(c, [990, 220, 1660, 760], 40, PANEL, 0.95 * b, outline=RED, width=5); text(c, (1325, 290), "YOU OWE", font("ExtraBold", 60), RED, a=b)
        for j, t in enumerate(["Mortgage", "Loans", "Credit cards"]): text(c, (1325, 380 + j * 80), t, font("SemiBold", 46), WHITE, a=c.r(0.8 + j * 0.2, 0.3))
    return f
def split5050():
    def f(c):
        k = c.r(0, 0.6); x0, x1, y = 300, 1620, 470
        rrect(c, [x0, y - 90, 960 - 6, y + 90], 24, BLUE, k); rrect(c, [960 + 6, y - 90, x1, y + 90], 24, GOLD, k)
        text(c, (630, y), "HALF HAVE LESS", font("ExtraBold", 54), WHITE, a=c.r(0.4)); text(c, (1290, y), "HALF HAVE MORE", font("ExtraBold", 54), NAVY, a=c.r(0.6))
        text(c, (960, y - 150), "THE MEDIAN", font("Bold", 46), MUTED, a=c.r(0.8)); c.d.line([960, y - 120, 960, y + 120], fill=col(WHITE), width=6)
    return f
def skew():
    hs = [8, 10, 12, 14, 17, 20, 24, 30, 40, 60, 100, 280]
    def f(c):
        yb = 800; w = 90; gap = 34; x0 = 960 - (len(hs) * (w + gap) - gap) / 2
        for j, h in enumerate(hs):
            k = ease((c.lt - j * 0.08) / 0.5); hh = h * 1.6 * k
            rrect(c, [x0 + j * (w + gap), yb - hh, x0 + j * (w + gap) + w, yb], 10, GOLD if j == len(hs) - 1 else BLUE)
        text(c, (960, 250), "A FEW AT THE TOP PULL THE AVERAGE UP", font("ExtraBold", 58), WHITE, a=c.r(0.9, 0.4))
    return f
AGES = [("Under 35", 33.0), ("35-44", 155.6), ("45-54", 253.7), ("55-64", 411.9), ("65-74", 431.3), ("75+", 504.9)]
def agebars(n, last_gold=False, line=False, tag="MEDIAN NET WORTH BY AGE"):
    def f(c):
        w, gap, yb, hmax = 170, 60, 800, 430; x0 = 960 - (6 * w + 5 * gap) / 2; mx = 560.0
        text(c, (960, 220), tag, font("Bold", 42), GOLD)
        c.d.line([x0 - 30, yb, x0 + 6 * w + 5 * gap + 30, yb], fill=col(MUTED, 0.5), width=2)
        for j in range(6):
            text(c, (x0 + j * (w + gap) + w / 2, yb + 45), AGES[j][0], font("SemiBold", 32), MUTED)
            if j < n:
                k = 1.0 if j < n - 1 else ease(c.lt / 0.7); h = hmax * AGES[j][1] / mx * k
                colr = GOLD if (last_gold and j == 5) else BLUE
                rrect(c, [x0 + j * (w + gap), yb - h, x0 + j * (w + gap) + w, yb], 14, colr)
                text(c, (x0 + j * (w + gap) + w / 2, yb - h - 36), f"${AGES[j][1]:,.0f}K", font("ExtraBold", 44), WHITE, a=min(1, k * 1.5))
        if line:
            y = yb - hmax * 500 / mx; c.d.line([x0 - 30, y, x0 + 6 * w + 5 * gap + 30, y], fill=col(RED, 0.95), width=5)
            text(c, (x0 - 20, y - 36), "HALF A MILLION", font("Bold", 34), RED, "lm", a=c.r(0.3, 0.4))
    return f
def housejar():
    def f(c):
        a = c.r(0, 0.5); b = c.r(0.6, 0.5)
        c.d.polygon([(560, 360), (760, 220), (960, 360)], fill=col(GOLD, a)); rrect(c, [600, 360, 920, 600], 14, PANEL2, a, outline=WHITE, width=6); rrect(c, [720, 450, 800, 600], 8, GOLD, a)
        text(c, (760, 700), "YOUR HOME", font("ExtraBold", 56), GOLD, a=a)
        rrect(c, [1180, 270, 1500, 620], 60, PANEL2, b, outline=WHITE, width=6)
        for i in range(9): dot(c, 1250 + (i % 3) * 90, 560 - (i // 3) * 80, 32, GOLD, b)
        text(c, (1340, 700), "RETIREMENT ACCOUNT", font("ExtraBold", 48), GOLD, a=b)
    return f
def shrinkbar():
    def f(c):
        k = ease(c.lt / min(2.2, c.dur)); h = 380 * (1 - 0.7 * k); yb = 780
        rrect(c, [760, yb - h, 1160, yb], 18, RED); text(c, (960, yb - h - 50), "DEBT", font("ExtraBold", 60), RED)
        text(c, (960, 220), "DEBT IS SUBTRACTED FROM NET WORTH", font("Bold", 44), WHITE, a=c.r(0.2, 0.4))
    return f
def agecard():
    rows = [("Under 35", "$33K", "~$351K"), ("35-44", "$156K", "~$1.23M"), ("45-54", "$254K", "~$2.56M"), ("55-64", "$412K", "~$3.46M"), ("65-74", "$431K", "~$3.66M"), ("75+", "$505K", "~$4.19M")]
    def f(c):
        rrect(c, [330, 150, 1590, 840], 40, PANEL, 0.96, outline=GOLD, width=5)
        for x, t, colr in ((520, "AGE", MUTED), (960, "MEDIAN", BLUE), (1360, "TOP 10% STARTS", GOLD)): text(c, (x, 215), t, font("Bold", 38), colr)
        for j, (a_, m, t) in enumerate(rows):
            al = c.r(0.2 + j * 0.2, 0.3); y = 300 + j * 88
            text(c, (520, y), a_, font("SemiBold", 44), WHITE, a=al); text(c, (960, y), m, font("ExtraBold", 48), BLUE, a=al); text(c, (1360, y), t, font("ExtraBold", 48), GOLD, a=al)
    return f
def end5():
    def f(c):
        rrect(c, [250, 230, 1670, 700], 50, PANEL, 0.96, outline=GOLD, width=5)
        text(c, (960, 330), "NEXT VIDEO", font("Bold", 40), GOLD, a=c.r(0, 0.4))
        text(c, (960, 450), "Buffett's simple investing rule", font("ExtraBold", 70), WHITE, a=c.r(0.2, 0.5))
        text(c, (960, 560), "What the legend recommends.", font("Medium", 46), MUTED, a=c.r(0.5, 0.5))
        pill(c, 960, 790, "SUBSCRIBE  ·  THE MONEY MACHINE", font("Bold", 46), fill=GREEN, fg=NAVY, a=c.r(0.9, 0.4), pad=60, h=100)
        text(c, (960, 900), "Illustrative example. Not financial advice. Source: Federal Reserve SCF 2025.", font("Regular", 30), MUTED, a=c.r(0.3, 0.4))
    return f


def strikes():
    items=["STOCK PICKING","HEDGE FUNDS","HIGH-FEE MANAGERS"]
    def f(c):
        for j,s in enumerate(items):
            a=c.r(0.1+j*0.5,0.4); y=330+j*150
            rrect(c,[460,y-62,1460,y+62],30,PANEL,0.95*a,outline=MUTED,width=3)
            text(c,(960,y),s,font("ExtraBold",64),WHITE,a=a)
            k=ease((c.lt-(0.6+j*0.5))/0.35)
            if k>0: c.d.line([500,y,500+920*k,y],fill=col(RED),width=12)
    return f
def four(items,head=None):
    def f(c):
        if head: text(c,(960,200),head,font("Bold",40),GOLD,a=c.r(0,0.3))
        for j,s in enumerate(items):
            a=c.b(0.2+j*0.7,0.45); x=960+(1-min(1,a))*700; y=330+j*140
            pill(c,x,y,s,font("ExtraBold",62),fill=PANEL2,fg=GOLD if j%2==0 else WHITE,pad=70,h=110)
    return f
def steps(items,head="HOW TO TRY IT"):
    def f(c):
        text(c,(960,190),head,font("Bold",40),GOLD)
        for j,s in enumerate(items):
            a=c.r(0.3+j*1.6,0.4); y=330+j*150
            rrect(c,[330,y-60,1590,y+60],28,PANEL,0.95*a,outline=GOLD,width=3)
            dot(c,420,y,38,GOLD,a); text(c,(420,y),str(j+1),font("ExtraBold",44),NAVY,a=a)
            text(c,(500,y),s,font("Bold",52),WHITE,"lm",a=a)
    return f
def end7():
    def f(c):
        rrect(c,[250,230,1670,700],50,PANEL,0.96,outline=GOLD,width=5)
        text(c,(960,330),"NEXT VIDEO",font("Bold",40),GOLD,a=c.r(0,0.4))
        text(c,(960,450),"How Costco really makes money",font("ExtraBold",76),WHITE,a=c.r(0.2,0.5))
        text(c,(960,560),"It is not the groceries.",font("Medium",46),MUTED,a=c.r(0.5,0.5))
        pill(c,960,790,"SUBSCRIBE  ·  THE MONEY MACHINE",font("Bold",46),fill=GREEN,fg=NAVY,a=c.r(0.9,0.4),pad=60,h=100)
        text(c,(960,900),"Education only. Not financial advice.",font("Regular",30),MUTED,a=c.r(0.3,0.4))
    return f

def basket(red=False, big="HUNDREDS OF COMPANIES", sub="phones · groceries · software · more"):
    cols=[GOLD,GREEN,BLUE,MINT,(200,140,255),(255,160,90)]
    def f(c):
        cx,cy=960,420
        rrect(c,[cx-420,cy-60,cx+420,cy+250],60,PANEL2,0.96,outline=WHITE,width=6)
        c.d.arc([cx-300,cy-260,cx+300,cy+140],180,360,fill=col(WHITE),width=10)
        n=int(min(1,c.lt/2.2)*40)
        for i in range(n):
            r_,q=divmod(i,10); x=cx-342+q*76; y=cy+10+r_*58
            colr=RED if (red and i==23) else cols[i%6]
            dot(c,x,y+30,22,colr)
        text(c,(cx,730),big,font("ExtraBold",70),WHITE,a=c.r(0.3,0.4))
        text(c,(cx,795),sub,font("Medium",40),MUTED,a=c.r(0.6,0.4))
    return f
def checklist(k):
    items=["Open a brokerage account","Pick one broad, low-cost ETF","Set an automatic monthly buy","Leave it alone. Check quarterly"]
    def f(c):
        text(c,(960,190),"YOUR FIRST-BUY CHECKLIST",font("Bold",42),GOLD)
        for j,s in enumerate(items):
            on=j<k; cur=(j==k-1); a=1.0 if on else 0.35; y=330+j*150
            if cur: a=c.r(0,0.4)*0.65+0.35
            rrect(c,[330,y-60,1590,y+60],28,PANEL,0.95*(1 if on else 0.5),outline=GOLD if on else MUTED,width=3)
            dot(c,420,y,38,GOLD if on else PANEL2,1 if on else 0.8); text(c,(420,y),str(j+1),font("ExtraBold",44),NAVY if on else MUTED)
            text(c,(500,y),s,font("Bold",52),WHITE if on else MUTED,"lm",a=a if on else 0.7)
    return f
def cal8():
    def f(c):
        rrect(c,[600,230,1320,700],36,PANEL,0.97,outline=GOLD,width=5)
        rrect(c,[600,230,1320,330],36,GOLD); text(c,(960,280),"AUTO-BUY  ·  EVERY MONTH",font("ExtraBold",36),NAVY)
        for q in range(12):
            x=700+(q%4)*170; y=400+(q//4)*100; on=c.lt>0.3+q*0.12
            rrect(c,[x,y,x+120,y+70],14,GREEN if on else PANEL2)
            if on: text(c,(x+60,y+35),"$100",font("Bold",34),NAVY)
        text(c,(960,800),"MARKET DOWN = MORE SHARES",font("ExtraBold",64),WHITE,a=c.r(0.5))
    return f
def disc8():
    def f(c):
        rrect(c,[330,360,1590,640],40,PANEL,0.95,outline=GOLD,width=5)
        text(c,(960,450),"EDUCATION, NOT FINANCIAL ADVICE",font("ExtraBold",66),WHITE); text(c,(960,545),"Your debts, income and timeline matter.",font("Medium",42),MUTED)
    return f
def end8():
    def f(c):
        rrect(c,[250,230,1670,700],50,PANEL,0.96,outline=GOLD,width=5)
        text(c,(960,330),"NEXT VIDEO",font("Bold",40),GOLD,a=c.r(0,0.4))
        text(c,(960,450),"Peter Lynch's beginner rule",font("ExtraBold",80),WHITE,a=c.r(0.2,0.5))
        text(c,(960,560),"Invest in what you already know.",font("Medium",46),MUTED,a=c.r(0.5,0.5))
        pill(c,960,790,"SUBSCRIBE  ·  THE MONEY MACHINE",font("Bold",46),fill=GREEN,fg=NAVY,a=c.r(0.9,0.4),pad=60,h=100)
        text(c,(960,900),"Education only. Not financial advice.",font("Regular",30),MUTED,a=c.r(0.3,0.4))
    return f
N8=39
V=[None]*N8
V[0]=qm("HOW MANY COMPANIES DO YOU OWN?")
V[1]=slam("HUNDREDS","in a single purchase",GOLD,230)
V[2]=slam("$100","buy a basket, not a stock",GOLD,300)
V[3]=four(["1  DEBT FIRST","2  STARTER BUFFER","3  BROAD BASKET"],"THE 3 STEPS BEFORE YOU BUY")
V[4]=slam("STEP 1","kill high-interest debt first",RED,260)
V[5]=slam("20-30%","guaranteed cost of card debt, every year",RED,250)
V[6]=stamp("NO GUARANTEE","what the market offers",RED,-6,150)
V[7]=chip("PAY IT DOWN","saves interest, zero market risk")
V[8]=steps(["Extra dollars to high-interest debt","Minimums on low-interest debt"],"STEP 1 PLAN")
V[9]=slam("STEP 2","build a starter buffer",GOLD,260)
V[10]=slam("$500-$1,000","in a separate savings account",GOLD,190)
V[11]=chip("STARTER BUFFER","not your full emergency fund yet")
V[12]=four(["CAR REPAIR","SURPRISE BILL","NO CARD. NO FORCED SELLING."],"WHEN LIFE HAPPENS")
V[13]=jar("STARTER BUFFER","kept separate from spending money")
V[14]=slam("STEP 3","buy a broad basket",GOLD,260)
V[15]=slam("ETF","a basket that trades like one stock",GOLD,300)
V[16]=basket()
V[17]=basket(red=True,big="DIVERSIFICATION",sub="one struggling company does not sink the basket")
V[18]=four(["BROAD","LOW-COST"],"THE WORDS THAT MATTER")
V[19]=chip("EXPENSE RATIO","the fund's yearly fee")
V[20]=slam("1%","sounds small. Over decades, it is not.",RED,300)
V[21]=counter(0,36000,"YOUR OWN MONEY",WHITE,"$100 a month for 30 years",2.6)
V[22]=slam("$122K","at 7% a year (hypothetical)",GOLD,260)
V[23]=slam("$100K","at 6% a year",RED,260)
V[24]=versus(("7% A YEAR",122,GOLD,"$122K",0.2),("6% A YEAR",100,RED,"$100K",0.7),"~$22K COST OF FEES")
V[25]=jagged(labels=False,both=True)
V[26]=checklist(1)
V[27]=checklist(2)
V[28]=checklist(3)
V[29]=checklist(4)
V[30]=cal8()
V[31]=chip("STOPPING COSTS YOU","fewer shares at the cheapest price")
V[32]=crash(0.3,"ONE HONEST WARNING","-30%")
V[33]=counter(100,70,"ON SCREEN IN A BAD YEAR",RED,"your first $100",2.0)
V[34]=chip("NEED IT SOON?","then it does not belong in stocks")
V[35]=disc8()
V[36]=four(["1  DEBT FIRST","2  STARTER BUFFER","3  BROAD BASKET"],"REMEMBER THE ORDER")
V[37]=slam("A HABIT","not a gamble",MINT,230)
V[38]=end8()

CAPS = [(e["start"], e["end"] + 0.3, e["text"]) for e in TL]
def wrap2(s, f, maxw=1680):
    d = ImageDraw.Draw(Image.new("RGB", (4, 4))); ws = s.split(); lines = [""]
    for w_ in ws:
        t = (lines[-1] + " " + w_).strip()
        if d.textlength(t, font=f) > maxw and lines[-1]: lines.append(w_)
        else: lines[-1] = t
    return lines[:3]
STARTS = [e["start"] for e in TL]

def frame(t):
    im = backdrop(t); d = ImageDraw.Draw(im, "RGBA")
    i = max(0, bisect.bisect_right(STARTS, t) - 1)
    lt = t - TL[i]["start"]; dur = TL[i]["end"] - TL[i]["start"]
    # beat transition: quick fade/slide-in of the new graphic
    st = im.copy(); V[i](C(st, max(0, lt), dur, i)); k = ease(lt / 0.22)
    if i > 0 and k < 1:
        prev = im.copy(); V[i - 1](C(prev, TL[i - 1]["end"] - TL[i - 1]["start"] + lt, TL[i - 1]["end"] - TL[i - 1]["start"], i - 1))
        st = Image.blend(prev, st, k)
    im = st
    wm = AVATAR.resize((64, 64), Image.LANCZOS); im.paste(wm, (54, 36), wm)
    d = ImageDraw.Draw(im, "RGBA")
    d.text((132, 68), "THE MONEY MACHINE", font=font("Bold", 28), fill=(143, 163, 184, 230), anchor="lm")
    if lt < dur + 0.3 and i != 38:
        f = font("SemiBold", 46); lines = wrap2(TL[i]["text"], f); lh = 64; bh = lh * len(lines) + 26; y0 = 1035 - bh
        wmax = max(d.textlength(x, font=f) for x in lines) + 70
        d.rounded_rectangle([960 - wmax / 2, y0, 960 + wmax / 2, y0 + bh], 24, fill=(2, 10, 20, 205))
        for j, ln in enumerate(lines): d.text((960, y0 + 13 + lh * (j + 0.5)), ln, font=f, fill=(255, 255, 255, 255), anchor="mm")
    SRC={**{k:'Illustrative: $100/month, hypothetical returns, monthly compounding' for k in (21,22,23,24)},25:'Illustrative: markets do not move in a straight line'}
    if i in SRC: d.text((W - 54, 68), SRC[i], font=font("Medium", 26), fill=(143, 163, 184, 230), anchor="rm")

    d.rectangle([0, H - 7, W * t / TOTAL, H], fill=GOLD + (255,))
    return im

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "still":
        for tt in sys.argv[2:]: frame(float(tt)).save(f"{D}still_{float(tt):.1f}.png")
        print("ok")
    elif mode == "beat":
        for b in sys.argv[2:]:
            b = int(b); frame(TL[b]["start"] + min(2.4, (TL[b]["end"] - TL[b]["start"]) * 0.75)).save(f"{D}beat_{b}.png")
        print("ok")
    elif mode == "seg":
        a, b, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        for n in range(a, b): p.stdin.write(frame(n / FPS).tobytes())
        p.stdin.close(); p.wait(); print("seg done", a, b)
    elif mode == "info":
        print("TOTAL", TOTAL, "frames", int(TOTAL * FPS))
