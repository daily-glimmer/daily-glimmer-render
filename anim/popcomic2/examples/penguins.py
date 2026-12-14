# Thema: Do penguins have knees?  (Pop-Comic, 6 Szenen = 6 Saetze)
MUSIC = "ukulele"; OUT = "out.mp4"
PSIDE = penguin_side(False); PX = penguin_side(True); HUM = {}

def STAMPS(tl):
    l = tl["lines"][1]; return (l["start"] + l["dur"] * .78,)

def side_at(frame, spr, cx, cy, sc, alpha=1.0):
    paste(frame, spr, cx, cy, sc, 0, alpha)
    return cx - spr.width * sc / 2, cy - spr.height * sc / 2

def tag(frame, txt, x, y, lt, at, box=C["white"], size=66, tilt=-4):
    if lt < at: return
    s = back((lt - at) / .3)
    paste(frame, caption([txt], size, box, tilt), x, y, max(.05, s))

def head(frame, rows, lt, y=300):
    s = back(lt / .35)
    paste(frame, caption(rows, 116), 540, y, max(.05, s))

def SCENES(tl):
    L = tl["lines"]
    def s0(t, lt, dur):
        f = bg_rays(C["blue"], C["sky"], t, dots=((255, 255, 255), 60))
        f = ice_floor(f).convert("RGBA")
        cx = 150 + 390 * ease(lt / 2.2)
        draw_penguin(f, cx, 1500, t, 1.0, waddle=1.0 if lt < 2.4 else .25)
        head(f, ["DO PENGUINS", "HAVE KNEES?"], lt)
        if lt > 1.9:
            d = ImageDraw.Draw(f); d.line([(830, 1250), (cx + 75, 1470)], fill=INK, width=12)
            paste(f, sfx("LEGS??", 110, C["yellow"], 10), 870, 1190, back((lt - 1.9) / .3))
        return f
    def s1(t, lt, dur):
        st = .12 + L[1]["dur"] * .78
        f = bg_rays(C["yellow"], C["orange"], t, spin=10, dots=(C["red"], 70))
        f = ice_floor(f).convert("RGBA")
        hop = abs(math.sin(lt * 7)) * 70 if lt > st else 0
        if lt > st: speedlines(f, t, 300, 1300, 8)
        draw_penguin(f, 540, 1500, t, 1.0, waddle=.3, hop=hop, flap=1.0 if lt > st else 0)
        if lt < st:
            paste(f, sfx("?!", 220, C["white"], -6), 540, 420 + 8 * math.sin(t * 9), back(lt / .3))
        else:
            p = back((lt - st) / .28); shake = 10 * math.sin(t * 60) * max(0, 1 - (lt - st) * 3)
            paste(f, burst(330, 220, 16, C["red"]), 540 + shake, 460, p)
            paste(f, sfx("TRUE!", 190, C["yellow"], -8), 540 + shake, 450, p)
        return f
    def s2(t, lt, dur):
        f = xray_bg(t).convert("RGBA")
        sc = 1.25; cx, cy = 470, 1080
        ox, oy = side_at(f, PX, cx, cy, sc)
        draw_bones(f, ox, oy, sc, t, knee_pulse=lt > 2.0, alpha=ease(lt / .8))
        q = lambda p: (ox + p[0] * sc, oy + p[1] * sc)
        hx, hy = q(((LEG["hip"][0] + LEG["knee"][0]) / 2, (LEG["hip"][1] + LEG["knee"][1]) / 2))
        tag(f, "THIGH", hx - 230, hy - 120, lt, 1.1)
        kx, ky = q(LEG["knee"]); tag(f, "KNEE!", kx + 210, ky - 40, lt, 2.0, C["red"], 80, 5)
        sx_, sy_ = q(((LEG["knee"][0] + LEG["ankle"][0]) / 2, (LEG["knee"][1] + LEG["ankle"][1]) / 2)); tag(f, "SHIN", sx_ + 230, sy_ + 120, lt, 2.8)
        head(f, ["SAME BONES", "AS YOURS!"], lt)
        return f
    def s3(t, lt, dur):
        f = xray_bg(t).convert("RGBA")
        sc = .95; ox, oy = side_at(f, PX, 300, 1100, sc)
        draw_bones(f, ox, oy, sc, t, knee_pulse=True)
        ph = round(min(1, max(0, (lt - .4) / 1.6)) * 40) / 40
        if ph not in HUM: HUM[ph] = human_side(ph)
        hm, knee = HUM[ph]
        paste(f, hm, 800, 1050, .9)
        tag(f, "PENGUIN", 300, 1530, lt, .3, C["cyan"], 60, -3)
        tag(f, "YOU", 800, 1530, lt, .6, C["yellow"], 60, 3)
        if lt > 2.2: paste(f, sfx("SQUAT!", 120, C["yellow"], 8), 760, 700, back((lt - 2.2) / .3))
        head(f, ["A PERMANENT", "SQUAT!"], lt)
        return f
    def s4(t, lt, dur):
        f = bg_rays(C["sky"], C["ice"], t, dots=(C["blue"], 50)).convert("RGBA")
        d = ImageDraw.Draw(f); d.rectangle([0, 1560, W, H], fill=C["white"]); d.line([0, 1560, W, 1560], fill=INK, width=9)
        sc = 1.25; cx, cy = 470, 1080
        a = ease((lt - .3) / .9)
        ox, oy = side_at(f, PX, cx, cy, sc, 1 - a)
        if a < 1: draw_bones(f, ox, oy, sc, t, False, 1 - a)
        side_at(f, PSIDE, cx, cy, sc, a)
        if lt > 1.3:
            d = ImageDraw.Draw(f); y0, y1 = oy + 520 * sc, oy + 700 * sc; xb = ox + 460 * sc
            d.line([(xb, y0), (xb + 40, y0), (xb + 40, y1), (xb, y1)], fill=INK, width=12)
            tag(f, "HIDDEN!", xb + 200, (y0 + y1) / 2, lt, 1.3, C["yellow"], 70, 4)
        if lt > 2.6:
            tag(f, "ALL YOU SEE", 760, 1700, lt, 2.6, C["white"], 58, -3)
            d = ImageDraw.Draw(f); d.line([(640, 1660), (ox + 330 * sc, oy + 750 * sc)], fill=INK, width=12)
        head(f, ["HIDDEN UNDER", "THE FEATHERS"], lt)
        return f
    def s5(t, lt, dur):
        f = bg_rays(C["blue"], C["sky"], t, spin=8, dots=((255, 255, 255), 60))
        f = ice_floor(f).convert("RGBA")
        speedlines(f, t, 500, 1400, 9, 1, 170)
        cx = -150 + (W + 300) * ((lt / dur) * .55 + .2)
        draw_penguin(f, cx, 1500, t * 1.4, .95, waddle=1.2)
        if int(lt * 2.5) % 2 == 0: paste(f, sfx("WADDLE!", 120, C["yellow"], -10), 300, 1180)
        else: paste(f, sfx("WADDLE!", 120, C["yellow"], 8), 790, 1120)
        head(f, ["SECRETLY", "SQUATTING!"], lt)
        if lt > dur * .55: paste(f, caption(["COULD YOU?"], 92, C["red"], 4, C["white"]), 540, 640, back((lt - dur * .55) / .3))
        return f
    return [s0, s1, s2, s3, s4, s5]
