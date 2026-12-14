"""Pop-Comic-Engine fuer einfache Glim-Videos (0 Credits, reiner Code).
Look: flache kraeftige Farben, dicke Tusche-Konturen, Rasterpunkt-Schatten, Strahlen-Hintergruende,
Comic-Captions, Stempel-Explosionen, Speedlines. Bewegung flüssig mit 60 fps (Legetrick).
Aufruf im Themenordner (l0..l5.wav + tl.json von tts.py):  GLIM4=<anim/glim4> python3 popcomic.py <thema-plugin.py>
Das Themen-Plugin definiert SCENES (Liste mit 1 Eintrag pro Satz) aus den Bausteinen unten."""
import os, sys, json, math, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H, FPS = 1080, 1920, 60
HERE = os.path.dirname(os.path.abspath(__file__))
FONTD = os.path.join(HERE, "fonts")
F_HEAD = os.path.join(FONTD, "bangers-latin-400-normal.woff")
F_SFX = os.path.join(FONTD, "luckiest-guy-latin-400-normal.woff")
INK = (17, 17, 24, 255)
C = dict(navy=(27, 34, 51), blue=(46, 123, 255), sky=(120, 200, 255), cyan=(80, 230, 255), yellow=(255, 194, 51),
         red=(255, 91, 74), white=(255, 255, 255), cream=(246, 244, 238), orange=(255, 150, 30), pink=(255, 140, 170),
         ice=(215, 240, 255), xray=(10, 22, 52), green=(35, 193, 122))
rng = np.random.default_rng(5)

def font(p, s): return ImageFont.truetype(p, s)
def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def back(x):  # overshoot ease for pops
    x = min(max(x, 0.0), 1.0); c = 1.9; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

# ---------------------------------------------------------------- drawing helpers (2x supersampling)
SS = 2
def canvas(w, h): return Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
def P(pts): return [(x * SS, y * SS) for x, y in pts]
def finish(img, ink=9):
    """add thick ink outline around all opaque pixels, then downsample"""
    a = img.split()[3]
    k = ink * SS * 2 + 1
    grown = a.filter(ImageFilter.MaxFilter(k if k % 2 else k + 1))
    out = Image.new("RGBA", img.size, INK[:3] + (0,)); out.putalpha(grown)
    out.alpha_composite(img)
    return out.resize((img.width // SS, img.height // SS), Image.LANCZOS)

HALF = None
def halftone(size, spacing=14, r=4.2):
    """dot texture (alpha) for comic shading"""
    w, h = size; im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
    for yy in range(0, h + spacing, spacing):
        off = (yy // spacing % 2) * spacing / 2
        for xx in range(0, w + spacing, spacing):
            x = xx + off; d.ellipse([x - r, yy - r, x + r, yy + r], fill=255)
    return im

def shade(img, mask_fn, dx=-28, dy=-22, col=(0, 0, 0), alpha=110):
    """comic shadow: region of shape not covered by shape shifted toward light (upper left) -> halftone dots"""
    a = img.split()[3]
    sh = ImageChops.offset(a, dx * SS, dy * SS)
    region = ImageChops.subtract(a, sh)
    dots = halftone(img.size, 11 * SS, 3.4 * SS)
    m = ImageChops.multiply(region, dots).point(lambda v: v * alpha // 255)
    layer = Image.new("RGBA", img.size, col + (0,)); layer.putalpha(m)
    img.alpha_composite(layer)

# ---------------------------------------------------------------- penguin (front view) parts
def penguin_front():
    w, h = 520, 760
    body = canvas(w, h); d = ImageDraw.Draw(body)
    d.ellipse(P([(45, 200), (475, 740)]), fill=C["navy"])
    d.ellipse(P([(110, 40), (410, 340)]), fill=C["navy"])
    d.ellipse(P([(110, 250), (410, 720)]), fill=C["white"])               # belly
    shade(body, None)
    d = ImageDraw.Draw(body)
    for ex in (205, 315):
        d.ellipse(P([(ex - 38, 132), (ex + 38, 208)]), fill=C["white"])   # eye ring
        d.ellipse(P([(ex - 17, 152), (ex + 17, 190)]), fill=INK[:3])
        d.ellipse(P([(ex - 8, 157), (ex + 2, 167)]), fill=C["white"])
    d.ellipse(P([(160, 222), (200, 244)]), fill=C["pink"]); d.ellipse(P([(320, 222), (360, 244)]), fill=C["pink"])
    d.polygon(P([(222, 210), (298, 210), (260, 268)]), fill=C["orange"], outline=INK[:3], width=5 * SS)
    body = finish(body)
    fl = canvas(130, 320); d = ImageDraw.Draw(fl)
    d.ellipse(P([(25, 10), (105, 310)]), fill=C["navy"]); fl = finish(fl)
    ft = canvas(170, 80); d = ImageDraw.Draw(ft)
    d.polygon(P([(85, 8), (20, 60), (45, 72), (70, 58), (85, 74), (100, 58), (125, 72), (150, 60)]), fill=C["orange"])
    ft = finish(ft, 7)
    return dict(body=body, flip=fl, foot=ft, size=(w, h))

def penguin_side(xray=False):
    """side view (facing right). xray=True: translucent silhouette + leg skeleton"""
    w, h = 520, 780
    im = canvas(w, h); d = ImageDraw.Draw(im)
    bodycol = C["xray"] if xray else C["navy"]
    d.ellipse(P([(70, 180), (440, 730)]), fill=bodycol)
    d.ellipse(P([(170, 40), (410, 280)]), fill=bodycol)
    d.polygon(P([(395, 140), (500, 175), (395, 195)]), fill=(70, 90, 130) if xray else C["orange"])
    if not xray:
        d.ellipse(P([(250, 230), (440, 700)]), fill=C["white"])
        d.ellipse(P([(318, 120), (368, 170)]), fill=C["white"]); d.ellipse(P([(335, 132), (360, 160)]), fill=INK[:3])
        shade(im, None)
        d = ImageDraw.Draw(im)
        d.polygon(P([(255, 735), (385, 735), (400, 760), (250, 760)]), fill=C["orange"])  # foot
    else:
        d.polygon(P([(255, 735), (385, 735), (400, 760), (250, 760)]), fill=(70, 90, 130))
    out = finish(im, 8)
    if xray:  # cyan outline glow instead of ink
        a = np.array(out)[..., 3].astype(np.float32) / 255
        edge = cv2.morphologyEx((a > .5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((7, 7), np.uint8)).astype(np.float32)
        glow = cv2.GaussianBlur(edge, (0, 0), 6) * 1.6 + edge
        arr = np.array(out).astype(np.float32)
        arr[..., :3] = arr[..., :3] * (1 - np.clip(glow, 0, 1)[..., None]) + np.array(C["cyan"]) * np.clip(glow, 0, 1)[..., None]
        arr[..., 3] = np.clip(a * 200 + glow * 255, 0, 255)
        out = Image.fromarray(arr.astype(np.uint8))
    return out

LEG = dict(hip=(215, 545), knee=(345, 600), ankle=(250, 690), toe=(300, 740))
def draw_bones(img, ox, oy, sc, t, knee_pulse=True, alpha=1.0):
    """skeleton leg on top of an xray penguin placed at (ox, oy) with scale sc"""
    L = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    def q(p): return (ox + p[0] * sc, oy + p[1] * sc)
    segs = [("hip", "knee"), ("knee", "ankle"), ("ankle", "toe")]
    for a_, b_ in segs:
        d.line([q(LEG[a_]), q(LEG[b_])], fill=C["cyan"] + (int(140 * alpha),), width=int(34 * sc))
    L = L.filter(ImageFilter.GaussianBlur(10)); d = ImageDraw.Draw(L)
    for a_, b_ in segs:
        d.line([q(LEG[a_]), q(LEG[b_])], fill=(255, 255, 255, int(255 * alpha)), width=int(18 * sc))
    for j in ("hip", "knee", "ankle"):
        x, y = q(LEG[j]); r = 16 * sc
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, int(255 * alpha)))
    if knee_pulse:
        x, y = q(LEG["knee"]); r = (34 + 10 * math.sin(t * 6)) * sc
        d.ellipse([x - r, y - r, x + r, y + r], outline=C["red"] + (int(255 * alpha),), width=int(9 * sc))
    img.alpha_composite(L)

def human_side(phase):
    """comic stick-human in side view; phase 0 = standing, 1 = deep squat"""
    p = ease(phase)
    im = Image.new("RGBA", (420 * SS, 900 * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ground = 860
    shin = 210; thigh = 220
    knee_ang = math.radians(90 * p)            # thigh tilt from vertical
    ankle = (200, ground - 20)
    knee = (ankle[0] + 60 * p, ankle[1] - shin * (1 - .1 * p))
    hip = (knee[0] - thigh * math.sin(knee_ang), knee[1] - thigh * math.cos(knee_ang))
    neck = (hip[0] + 60 * p, hip[1] - 260)
    head = (neck[0] + 10, neck[1] - 75)
    col = C["yellow"]
    def limb(a, b, wdt): d.line(P([a, b]), fill=col, width=wdt * SS); [d.ellipse(P([(x - wdt / 2, y - wdt / 2), (x + wdt / 2, y + wdt / 2)]), fill=col) for x, y in (a, b)]
    limb(hip, neck, 70)
    limb(hip, knee, 52); limb(knee, ankle, 46)
    limb((ankle[0], ankle[1]), (ankle[0] + 70, ankle[1] + 8), 34)
    arm_end = (neck[0] + 150 * (0.3 + p), neck[1] + 120 - 60 * p)
    limb((neck[0], neck[1] + 20), arm_end, 36)
    d.ellipse(P([(head[0] - 62, head[1] - 62), (head[0] + 62, head[1] + 62)]), fill=col)
    d.ellipse(P([(head[0] + 22, head[1] - 18), (head[0] + 38, head[1] - 2)]), fill=INK[:3])
    out = finish(im, 8)
    return out, (knee[0], knee[1])

# ---------------------------------------------------------------- backgrounds
_BG = {}
def bg_rays(c1, c2, t, n=18, cx=540, cy=900, spin=4, dots=None):
    """rotating sunburst; prerendered once (with optional halftone dots=(col, alpha)), rotated per frame with cv2"""
    key = (c1, c2, n, dots)
    if key not in _BG:
        S_ = 2600; im = Image.new("RGB", (S_, S_), c1); d = ImageDraw.Draw(im); c = S_ / 2
        for i in range(n):
            a = 2 * math.pi * i / n; b = a + math.pi / n
            d.polygon([(c, c), (c + 3000 * math.cos(a), c + 3000 * math.sin(a)), (c + 3000 * math.cos(b), c + 3000 * math.sin(b))], fill=c2)
        arr = np.array(im)
        if dots:
            ht = np.array(halftone((S_, S_), 22, 6.5)).astype(np.float32) / 255
            yy, xx = np.mgrid[0:S_, 0:S_].astype(np.float32)
            g = np.clip(np.hypot((xx - c) / 700, (yy - c) / 1100), 0, 1)
            a_ = (ht * g * dots[1] / 255)[..., None]
            arr = (arr * (1 - a_) + np.array(dots[0], np.float32) * a_).astype(np.uint8)
        _BG[key] = arr
    arr = _BG[key]; S_ = arr.shape[0]
    M = cv2.getRotationMatrix2D((S_ / 2, S_ / 2), -t * spin, 1.0)
    M[0, 2] += cx - S_ / 2; M[1, 2] += cy - S_ / 2
    return Image.fromarray(cv2.warpAffine(arr, M, (W, H), flags=cv2.INTER_LINEAR))
_HT = None
def add_halftone_slow(im, col=(0, 0, 0), alpha=40, grad="radial"):
    global _HT
    if _HT is None:
        _HT = np.array(halftone((W, H), 22, 6.5)).astype(np.float32) / 255
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        _HT = (_HT, np.clip(np.hypot((xx - 540) / 700, (yy - 900) / 1100), 0, 1))
    dots, g = _HT
    a = dots * g * alpha / 255
    arr = np.array(im).astype(np.float32)
    arr = arr * (1 - a[..., None]) + np.array(col, np.float32) * a[..., None]
    return Image.fromarray(arr.astype(np.uint8))
def ice_floor(im, y=1480):
    d = ImageDraw.Draw(im)
    d.rectangle([0, y, W, H], fill=C["ice"]); d.line([0, y, W, y], fill=INK[:3], width=9)
    for x in range(-100, W, 260): d.line([x + 60, y + 90, x + 200, y + 90], fill=(170, 215, 245), width=7)
    return im
def xray_bg(t):
    im = Image.new("RGB", (W, H), C["xray"]); d = ImageDraw.Draw(im)
    for x in range(0, W, 90): d.line([x, 0, x, H], fill=(22, 44, 90), width=2)
    for y in range(int(t * 30) % 90 - 90, H, 90): d.line([0, y, W, y], fill=(22, 44, 90), width=2)
    return im

# ---------------------------------------------------------------- text
_cache = {}
def caption(text_rows, size=118, box=C["yellow"], tilt=-2.5, color=INK[:3]):
    key = ("cap", tuple(map(tuple, text_rows)) if False else str(text_rows), size, box, tilt)
    if key in _cache: return _cache[key]
    f = font(F_HEAD, size)
    rows = text_rows if isinstance(text_rows[0], list) else [[(r, color)] for r in text_rows]
    lh = int(size * 1.02); tw = max(sum(f.getlength(t) for t, _ in r) for r in rows)
    bw, bh = int(tw + 90), int(lh * len(rows) + 50)
    im = Image.new("RGBA", (bw + 40, bh + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([28, 28, bw + 28, bh + 28], fill=INK)                  # drop shadow
    d.rectangle([12, 12, bw + 12, bh + 12], fill=box + (255,), outline=INK, width=9)
    for i, r in enumerate(rows):
        x = 12 + (bw - sum(f.getlength(t) for t, _ in r)) / 2; y = 12 + 22 + i * lh
        for t, c in r: d.text((x, y), t, font=f, fill=c); x += f.getlength(t)
    im = im.rotate(tilt, resample=Image.BICUBIC, expand=True)
    _cache[key] = im; return im

def sfx(text, size=150, fill=C["yellow"], tilt=-8):
    key = ("sfx", text, size, fill, tilt)
    if key in _cache: return _cache[key]
    f = font(F_SFX, size); tw = int(f.getlength(text)) + 80
    im = Image.new("RGBA", (tw, int(size * 1.5)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((40, 20), text, font=f, fill=fill, stroke_width=12, stroke_fill=INK[:3])
    im = im.rotate(tilt, resample=Image.BICUBIC, expand=True); _cache[key] = im; return im

def burst(r_out, r_in, n=14, fill=C["red"], seed=1):
    key = ("burst", r_out, r_in, n, fill, seed)
    if key in _cache: return _cache[key]
    rr = np.random.default_rng(seed); s = r_out * 2 + 60
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = s / 2
    pts = []
    for i in range(n * 2):
        a = math.pi * i / n; r = (r_out * rr.uniform(.85, 1.05)) if i % 2 == 0 else r_in
        pts.append((c + r * math.cos(a), c + r * math.sin(a)))
    d.polygon([(x + 16, y + 16) for x, y in pts], fill=INK); d.polygon(pts, fill=fill + (255,), outline=INK, width=10)
    _cache[key] = im; return im

def paste(frame, sprite, cx, cy, scale=1.0, rot=0.0, alpha=1.0):
    if sprite is None or alpha <= 0.01: return
    s = sprite
    if scale != 1.0: s = s.resize((max(1, int(s.width * scale)), max(1, int(s.height * scale))), Image.BICUBIC)
    if rot: s = s.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 1: s = s.copy(); s.putalpha(s.split()[3].point(lambda v: int(v * alpha)))
    frame.alpha_composite(s, (int(cx - s.width / 2), int(cy - s.height / 2)))

def speedlines(frame, t, y0=300, y1=1500, n=10, dirx=1, alpha=200):
    d = ImageDraw.Draw(frame); rr = np.random.default_rng(int(t * 20))
    for _ in range(n):
        y = rr.uniform(y0, y1); L = rr.uniform(120, 320); x = rr.uniform(0, W)
        d.line([x, y, x - dirx * L, y], fill=(255, 255, 255, alpha), width=int(rr.uniform(5, 11)))

# ---------------------------------------------------------------- penguin rig
PF = None
def draw_penguin(frame, cx, base, t, scale=1.0, waddle=1.0, hop=0.0, flap=0.0):
    """front penguin, feet on y=base, center x=cx"""
    global PF
    if PF is None: PF = penguin_front()
    w, h = PF["size"]; s = scale
    ph = t * 2 * math.pi * 1.6
    ang = 7 * math.sin(ph) * waddle
    lift_l = max(0, math.sin(ph)) * 22 * waddle; lift_r = max(0, -math.sin(ph)) * 22 * waddle
    by = base - hop
    if ("foot", s) not in PF:
        PF[("foot", s)] = PF["foot"].resize((int(PF["foot"].width * s), int(PF["foot"].height * s)), Image.BICUBIC)
    paste(frame, PF[("foot", s)], cx - 70 * s, by - 18 * s - lift_l * s)
    paste(frame, PF[("foot", s)], cx + 70 * s, by - 18 * s - lift_r * s)
    # body rotated about feet
    if ("body", s) not in PF:
        PF[("body", s)] = PF["body"].resize((int(PF["body"].width * s), int(PF["body"].height * s)), Image.BICUBIC)
        PF[("flip", s)] = PF["flip"].resize((int(PF["flip"].width * s), int(PF["flip"].height * s)), Image.BICUBIC)
        PF[("foot", s)] = PF["foot"].resize((int(PF["foot"].width * s), int(PF["foot"].height * s)), Image.BICUBIC)
    body = PF[("body", s)]
    pad = Image.new("RGBA", (body.width, body.height * 2), (0, 0, 0, 0)); pad.alpha_composite(body, (0, 0))
    pad = pad.rotate(ang, center=(body.width / 2, body.height - 20 * s), resample=Image.BICUBIC)
    ox, oy = cx - body.width / 2, by - body.height + 10 * s
    # flippers (behind body edges, rotate with body)
    a = math.radians(-ang)
    for side in (-1, 1):
        sx, sy = side * 200, -400
        rx = sx * math.cos(a) - sy * math.sin(a); ry = sx * math.sin(a) + sy * math.cos(a)
        rot = ang + side * (18 + 14 * flap * math.sin(t * 22) + 4 * math.sin(ph))
        fl = PF[("flip", s)].rotate(rot, center=(65 * s, 15 * s), resample=Image.BICUBIC, expand=False)
        frame.alpha_composite(fl, (int(cx + rx * s - 65 * s), int(by - 10 * s + ry * s - 15 * s)))
    frame.alpha_composite(pad, (int(ox), int(oy)))

# ---------------------------------------------------------------- render loop
def render(scenes, tl, out="out.mp4", music="ukulele", stamps=()):
    lines = tl["lines"]; total = tl["total"]; N = int(total * FPS)
    starts = [0.0] + [l["start"] - 0.12 for l in lines[1:]]
    ends = starts[1:] + [total]
    fS = font(F_HEAD, 74)
    subs = []
    for ln in lines:
        ws = ln["text"].split(); ch = []; i = 0
        while i < len(ws):
            n = 3 if len(ws) - i != 4 else 2; ch.append(" ".join(ws[i:i + n]).upper()); i += n
        tot = sum(len(c) + 2 for c in ch); t0 = ln["start"]
        for c in ch: d_ = ln["dur"] * (len(c) + 2) / tot; subs.append((t0, t0 + d_, c)); t0 += d_
    nproc = int(os.environ.get("PC_PROCS", str(min(4, os.cpu_count() or 1))))
    part = os.environ.get("PC_PART")
    if part is None and nproc > 1:
        env = dict(os.environ); ps = []
        for i in range(nproc):
            env["PC_PART"] = f"{i}/{nproc}"; ps.append(subprocess.Popen([sys.executable] + sys.argv, env=dict(env)))
        for p_ in ps:
            if p_.wait() != 0: raise SystemExit("part failed")
        open("parts.txt", "w").write("".join(f"file 'part{i}.mp4'\n" for i in range(nproc)))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "parts.txt", "-c", "copy", "video.mp4"], check=True)
        frames = range(0)
    else:
        i_, n_ = (int(x) for x in (part or "0/1").split("/"))
        frames = range(N * i_ // n_, N * (i_ + 1) // n_)
        vid = f"part{i_}.mp4" if part is not None else "video.mp4"
        proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                             "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
    for f in frames:
        t = f / FPS
        k = max(i for i in range(len(starts)) if starts[i] <= t)
        lt = t - starts[k]; dur = ends[k] - starts[k]
        frame = scenes[k](t, lt, dur).convert("RGBA")
        # comic slash wipe into the scene
        if k > 0 and lt < .22:
            prev = scenes[k - 1](t, lt + (ends[k - 1] - starts[k - 1]), ends[k - 1] - starts[k - 1]).convert("RGBA")
            p = ease(lt / .22); m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
            x = -400 + p * (W + 900)
            d.polygon([(x, 0), (x - 400, H), (-500, H), (-500, 0)], fill=255)
            prev.paste(frame, (0, 0), m); d2 = ImageDraw.Draw(prev); d2.line([(x, 0), (x - 400, H)], fill=INK, width=14)
            frame = prev
        for s0, s1, txt in subs:
            if s0 <= t < s1:
                tw = fS.getlength(txt); bx = (W - tw) / 2 - 30; d = ImageDraw.Draw(frame)
                d.rounded_rectangle([bx + 10, 1608, bx + tw + 70, 1718], 18, fill=INK)
                d.rounded_rectangle([bx, 1598, bx + tw + 60, 1708], 18, fill=(255, 255, 255, 255), outline=INK, width=7)
                d.text((bx + 30, 1612), txt, font=fS, fill=INK); break
        proc.stdin.write(np.array(frame.convert("RGB")).tobytes())
    if len(frames):
        proc.stdin.close(); proc.wait()
    if part is not None: return
    # audio: voice + music + stamp/whoosh sfx
    sr = 44100; tot_n = int(total * sr) + sr
    fx = np.zeros(tot_n, np.float32)
    def add(sig, at):
        i = int(at * sr); fx[i:i + len(sig)] += sig[:max(0, tot_n - i)]
    tt = np.arange(int(.35 * sr)) / sr
    pop = (np.sin(2 * np.pi * (180 + 900 * np.exp(-tt * 18)) * tt) * np.exp(-tt * 9) * .55).astype(np.float32)
    nz = rng.normal(0, 1, int(.3 * sr)).astype(np.float32); env = np.sin(np.linspace(0, np.pi, len(nz))) ** 2
    whoosh = (cv2.GaussianBlur(nz.reshape(1, -1), (0, 0), 6).ravel() * env * .35).astype(np.float32)
    for s in stamps: add(pop, s)
    for s in starts[1:]: add(whoosh, max(0, s - .1))
    import wave
    wv = wave.open("fx.wav", "wb"); wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(sr)
    wv.writeframes((np.clip(fx, -1, 1) * 32000).astype(np.int16).tobytes()); wv.close()
    ins, flt = [], []
    for i, ln in enumerate(lines):
        ins += ["-i", f"l{i}.wav"]; ms = int(ln["start"] * 1000); flt.append(f"[{i+1}:a]adelay={ms}|{ms},apad[v{i}]")
    n = len(lines)
    ins += ["-i", os.path.join(os.environ.get("GLIM4", "."), "music", music + ".wav"), "-i", "fx.wav"]
    flt.append(f"{''.join(f'[v{i}]' for i in range(n))}amix=inputs={n}:normalize=0,atrim=0:{total}[vo]")
    flt.append(f"[{n+1}:a]atrim=0:{total},volume=0.15,afade=t=in:d=0.5,afade=t=out:st={total-1.5}:d=1.5[mu]")
    flt.append(f"[{n+2}:a]atrim=0:{total},volume=0.8[fx]")
    flt.append("[vo][mu][fx]amix=inputs=3:normalize=0,loudnorm=I=-15:TP=-1.5[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "video.mp4"] + ins + ["-filter_complex", ";".join(flt),
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    print("done", out, total)

if __name__ == "__main__":
    plugin = sys.argv[1]
    G = dict(globals()); G["__name__"] = "plugin"
    exec(open(plugin).read(), G)
    tl = json.load(open("tl.json"))
    G["render"](G["SCENES"](tl) if callable(G["SCENES"]) else G["SCENES"], tl, G.get("OUT", "out.mp4"), G.get("MUSIC", "ukulele"), G.get("STAMPS", lambda tl: ())(tl))
