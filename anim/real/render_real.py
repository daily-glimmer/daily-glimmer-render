"""Realistisches Glim-Video: KI-Standbilder -> 2.5D-Animation, Headlines, Untertitel, Stimme, Musik.
Aufruf im Themenordner (enthaelt l0..l5.wav + tl.json von tts.py und die Bilder):
  GLIM4=/pfad/zu/anim/glim4 python3 render_real.py scenes.json
scenes.json: {"out": "out.mp4", "music": "cosmic|bright|calm|ukulele",
  "scenes": [ {"img": "s1.jpg", "z": [1.0, 1.1], "cam": [[-18, 10], [18, -6]],
     "subj": [cx, cy, rx, ry]  (Hauptmotiv-Ellipse in 1080x1920-Koordinaten),
     Effekte optional: "swim": [von, bis] (Motiv gleitet), "water": true (Lichtnetz+Blasen),
     "ripple": [y0, y1] (Wasserflaeche bewegt), "sway": true (Blaetter oben wiegen), "fog": true,
     "spores": true, "motes": true (Staub), "glint": true (Lichtreflex), "haze": true,
     "head": [[["TEXT", "W"], ["WORT", "Y"]], [["ZWEITE ZEILE", "W"]]]  Farben W/Y/G/R, max ~18 Zeichen pro Zeile }, ... ] }
Genau eine Szene pro Sprechersatz. Renderzeit ~3 Min fuer 33 s @ 60 fps."""
import cv2, numpy as np, subprocess, math, json, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 60
TL = json.load(open("tl.json")); LINES = TL["lines"]; TOTAL = TL["total"]
N = int(TOTAL * FPS)
XF = 0.32  # crossfade seconds
rng = np.random.default_rng(3)
gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))

def load(p):
    im = cv2.imread(p); im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)
    return im.astype(np.float32) / 255

def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def gauss(cx, cy, rx, ry): return np.exp(-(((gx - cx) / rx) ** 2 + ((gy - cy) / ry) ** 2)).astype(np.float32)
def band(y0, y1, soft=60):
    return (np.clip((gy - y0) / soft, 0, 1) * np.clip((y1 - gy) / soft, 0, 1)).astype(np.float32)

YEL = (255, 194, 51, 255); WHT = (255, 255, 255, 255); GRN = (35, 193, 122, 255); RED = (255, 91, 74, 255)
BLU = (110, 185, 255, 255); PUR = (205, 120, 255, 255)
COL = {"W": WHT, "Y": YEL, "G": GRN, "R": RED, "B": BLU, "P": PUR}
# ---------- scenes from scenes.json (one scene per voice line; images may repeat)
CFG = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "scenes.json"))
OUT = CFG.get("out", "out.mp4"); MUSIC = CFG.get("music", "cosmic")
S = []
for sc in CFG["scenes"]:
    d = dict(sc); d["z"] = tuple(sc.get("z", (1.0, 1.08))); d["cam"] = tuple(tuple(c) for c in sc.get("cam", ((-15, 0), (15, 0))))
    d["subj"] = tuple(sc.get("subj", (540, 1000, 450, 350)))
    if "swim" in sc: d["swim"] = tuple(sc["swim"])
    if "ripple" in sc: d["ripple"] = tuple(sc["ripple"])
    d["head"] = [[(t, COL.get(c, WHT)) for t, c in row] for row in sc["head"]]
    S.append(d)
assert len(S) == len(LINES), "scenes.json needs exactly one scene per voice line"
for i, sc in enumerate(S):
    sc["t0"] = 0.0 if i == 0 else LINES[i]["start"] - 0.15
    sc["t1"] = TOTAL if i == len(S) - 1 else LINES[i + 1]["start"] - 0.15
for sc in S:
    sc["im"] = load(sc["img"])
    cx, cy, rx, ry = sc["subj"]
    sc["sm"] = gauss(cx, cy, rx, ry)
    ys = gy / H
    sc["depth"] = cv2.GaussianBlur(np.clip(ys ** 1.3 * 0.8 + sc["sm"] * 0.7, 0, 1.2), (0, 0), 15)

# ---------- text rendering
FA = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
FM = "/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf"
def font(path, size, var=None):
    f = ImageFont.truetype(path, size)
    if var:
        try: f.set_variation_by_name(var)
        except Exception: pass
    return f
fH = font(FA, 118); fS = font(FM, 60, "Black")

def render_block(rows, f, stroke=0, shadow=14, lh=1.02):
    asc, desc = f.getmetrics(); rh = int((asc + desc) * lh)
    L = Image.new("RGBA", (W, rh * len(rows) + 80), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    sh = Image.new("RGBA", L.size, (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    for r, parts in enumerate(rows):
        tw = sum(d.textlength(t, font=f) for t, _ in parts); x = (W - tw) / 2; y = 30 + r * rh
        xx = x
        for t, c in parts:
            ds.text((xx, y + 6), t, font=f, fill=(0, 0, 0, 200), stroke_width=stroke + 4, stroke_fill=(0, 0, 0, 200)); xx += d.textlength(t, font=f)
        for t, c in parts:
            d.text((x, y), t, font=f, fill=c, stroke_width=stroke, stroke_fill=(10, 14, 30, 255)); x += d.textlength(t, font=f)
    sh = sh.filter(ImageFilter.GaussianBlur(shadow))
    sh.alpha_composite(L)
    a = np.array(sh).astype(np.float32) / 255
    return np.dstack([a[..., 2], a[..., 1], a[..., 0], a[..., 3]])

for sc in S: sc["hl"] = render_block(sc["head"], fH)

# subtitles: ~3-word chunks timed by character share
SUBS = []
for ln in LINES:
    words = ln["text"].split(); chunks = []
    i = 0
    while i < len(words):
        n = 3 if len(words) - i != 4 else 2
        chunks.append(" ".join(words[i:i + n])); i += n
    tot = sum(len(c) + 2 for c in chunks); t = ln["start"]
    for c in chunks:
        d = ln["dur"] * (len(c) + 2) / tot; SUBS.append((t, t + d, c)); t += d
SUBCACHE = {}
def sub_img(txt):
    if txt not in SUBCACHE: SUBCACHE[txt] = render_block([[(txt, WHT)]], fS, stroke=5, shadow=8)
    return SUBCACHE[txt]

def put(frame, a, y, alpha=1.0, scale=1.0):
    if scale != 1.0:
        h0, w0 = a.shape[:2]
        a = cv2.resize(a, (int(w0 * scale), int(h0 * scale)), interpolation=cv2.INTER_LINEAR)
        pad = (a.shape[1] - W) // 2
        if pad > 0: a = a[:, pad:pad + W]
        elif pad < 0: a = cv2.copyMakeBorder(a, 0, 0, -pad, W - a.shape[1] + pad, cv2.BORDER_CONSTANT, value=0)
        y = int(y - (a.shape[0] - h0) / 2)
    h = a.shape[0]; y0, y1 = max(y, 0), min(y + h, H)
    seg = a[y0 - y:y1 - y]; al = seg[..., 3:4] * alpha
    frame[y0:y1] = frame[y0:y1] * (1 - al) + seg[..., :3] * al

# ---------- effects
P = 140
PX = rng.uniform(0, W, P); PY = rng.uniform(0, H, P); PZ = rng.uniform(.2, 1, P); PH = rng.uniform(0, 6.3, P)
fogbase = cv2.GaussianBlur(rng.uniform(0, 1, (120, 300)).astype(np.float32), (0, 0), 9)
fogbase = (fogbase - fogbase.min()) / (fogbase.max() - fogbase.min())
topdark = np.clip(1 - gy / 820, 0, 1)[..., None] ** 1.6 * 0.42
vy = (gy - H / 2) / (H / 2); vx = (gx - W / 2) / (W / 2)
vign = np.clip(1 - 0.30 * (vx ** 2 * 0.8 + vy ** 2) ** 1.2, 0, 1)[..., None]
grain = rng.normal(0, 1, (6, H // 2, W // 2)).astype(np.float32)

def particles(t, kind):
    ov = np.zeros((H // 2, W // 2, 3), np.float32)
    if kind == "bubbles": vx_, vy_, col, rs = 6, -38, (1.0, .95, .85), 3.0
    elif kind == "snow": vx_, vy_, col, rs = 10, 70, (1.0, 1.0, 1.0), 3.2
    elif kind == "spores": vx_, vy_, col, rs = 14, -8, (.55, .85, 1.0), 2.6
    else: vx_, vy_, col, rs = 8, -4, (.7, .8, .9), 2.0
    xx = (PX + vx_ * t * PZ + 12 * np.sin(t * .7 + PH)) % W
    yy = (PY + vy_ * t * PZ) % H
    fl = .5 + .5 * np.sin(t * 2.5 + PH * 4)
    for i in range(P):
        a = .55 * PZ[i] * fl[i]
        cv2.circle(ov, (int(xx[i] / 2), int(yy[i] / 2)), max(1, int(rs * PZ[i])), (col[0] * a, col[1] * a, col[2] * a), -1, cv2.LINE_AA)
    return cv2.resize(cv2.GaussianBlur(ov, (0, 0), .9), (W, H))

def caustic(t):
    sx_, sy_ = np.meshgrid(np.linspace(0, 1, W // 4, dtype=np.float32), np.linspace(0, 1, H // 4, dtype=np.float32))
    c = (np.sin(sx_ * 23 + t * 1.7 + np.sin(sy_ * 9 + t)) + np.sin(sy_ * 17 - t * 1.3 + np.sin(sx_ * 11 - t * .8))) * .25 + .5
    c = np.clip(c, 0, 1) ** 3
    c = cv2.resize(c, (W, H)) * np.clip(1 - gy / (H * .55), 0, 1)
    return c[..., None] * np.array([.10, .09, .05], np.float32)

def scene_frame(sc, lt):
    dur = sc["t1"] - sc["t0"]; u = ease(lt / dur) if dur > 0 else 0
    z = sc["z"][0] + (sc["z"][1] - sc["z"][0]) * u
    (ax, ay), (bx, by) = sc["cam"]; camx = ax + (bx - ax) * u; camy = ay + (by - ay) * u
    D = sc["depth"]; cx, cy = W / 2, H * .52
    sx = cx + (gx - cx) / z - camx * D
    sy = cy + (gy - cy) / z - camy * D
    if "swim" in sc:
        a, b = sc["swim"]; m = sc["sm"]
        sx -= (a + (b - a) * u) * m
        sy -= 6 * math.sin(lt * 1.6) * m
    if "ripple" in sc:
        y0, y1 = sc["ripple"]; m = band(y0, y1, 80) * np.clip((gx - 250) / 200, 0, 1)
        sx += 2.2 * np.sin(gy * .045 + lt * 3.2) * m; sy += 1.2 * np.sin(gx * .03 + lt * 2.1) * m
    if sc.get("sway"):
        m = np.clip(1 - gy / 900, 0, 1) ** 1.5
        sx += 5 * np.sin(lt * 1.1 + gy * .006 + gx * .002) * m
    fr = cv2.remap(sc["im"], sx.astype(np.float32), sy.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    if sc.get("water"): fr = fr + caustic(lt) + particles(lt, "bubbles")
    if sc.get("spores"): fr = fr + particles(lt, "spores") * .8
    if sc.get("snow"): fr = fr + particles(lt, "snow") * .9
    if sc.get("motes"): fr = fr + particles(lt, "motes") * .5
    if sc.get("glint"):
        p = (lt - .6) / 1.6
        if 0 < p < 1:
            d = (gx * .7 + gy * .3) - (-300 + p * 2100)
            fr = fr + (np.exp(-(d / 70) ** 2) * .18)[..., None] * np.array([.8, .95, 1.0], np.float32)
    if sc.get("fog"):
        off = int(lt * 9) % 300
        fg = np.roll(fogbase, -off, axis=1)
        fg = cv2.resize(fg, (W, H)) * band(500, 1400, 300)
        fr = fr * (1 - fg[..., None] * .22) + fg[..., None] * .22 * np.array([.92, .95, .97], np.float32)
    if sc.get("haze"):
        fr = fr + (band(0, 700, 300) * (.04 + .02 * math.sin(lt)))[..., None]
    return fr

proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
    "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "video.mp4"],
    stdin=subprocess.PIPE)

for f in range(N):
    t = f / FPS
    k = max(i for i, sc in enumerate(S) if sc["t0"] <= t)
    sc = S[k]; fr = scene_frame(sc, t - sc["t0"])
    # crossfade into next scene
    if k + 1 < len(S) and t > S[k + 1]["t0"] - XF:
        nx = S[k + 1]; a = ease((t - (nx["t0"] - XF)) / XF)
        fr = fr * (1 - a) + scene_frame(nx, t - nx["t0"] + XF) * a
    fr = fr * (1 - topdark) * vign
    fr = fr + cv2.resize(grain[f % 6], (W, H))[..., None] * .01
    # headline
    lt = t - sc["t0"]; dur = sc["t1"] - sc["t0"]
    a = ease(lt / .3) * (1 - ease((lt - (dur - .25)) / .25)) if k < len(S) - 1 else ease(lt / .3) * (1 - ease((t - (TOTAL - .5)) / .45))
    sc_ = .86 + .14 * ease(lt / .3)
    put(fr, sc["hl"], 150, a, sc_)
    # subtitle
    for s0, s1, txt in SUBS:
        if s0 <= t < s1:
            put(fr, sub_img(txt), 1390, 1.0); break
    proc.stdin.write((np.clip(fr, 0, 1) * 255).astype(np.uint8).tobytes())
proc.stdin.close(); proc.wait()

# ---------- audio
ins, flt = [], []
for i, ln in enumerate(LINES):
    ins += ["-i", f"l{i}.wav"]; ms = int(ln["start"] * 1000)
    flt.append(f"[{i+1}:a]adelay={ms}|{ms},apad[v{i}]")
n = len(LINES)
mus = os.path.join(os.environ.get("GLIM4", "."), "music", MUSIC + ".wav")
ins += ["-i", mus]
flt.append(f"{''.join(f'[v{i}]' for i in range(n))}amix=inputs={n}:normalize=0,atrim=0:{TOTAL}[vo]")
flt.append(f"[{n+1}:a]atrim=0:{TOTAL},volume=0.16,afade=t=in:d=0.8,afade=t=out:st={TOTAL-1.6}:d=1.6[mu]")
flt.append("[vo][mu]amix=inputs=2:normalize=0,loudnorm=I=-15:TP=-1.5[a]")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "video.mp4"] + ins +
    ["-filter_complex", ";".join(flt), "-map", "0:v", "-map", "[a]",
     "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT], check=True)
print("done", TOTAL)
