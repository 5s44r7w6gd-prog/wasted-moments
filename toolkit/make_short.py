"""Wasted Moments Shorts template. 1080x1920 @30fps. Scenes come from a JSON spec."""
import subprocess, sys, os, math, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SPEC = json.load(open(sys.argv[1]))

W, H, FPS = 1080, 1920, 30
ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
ARCH = "/usr/share/fonts/truetype/google-fonts/ofl/archivoblack/ArchivoBlack-Regular.ttf"
WHITE, DARK = (255, 255, 255), (10, 4, 24)
# Series themes. PINK = accent (grid, glow, subtitle borders); TEAL = headline colour (#N, heading pills, tag, CTA, horizon).
THEMES = {
    "news":    dict(TOP=(20, 8, 48), MID=(120, 20, 110), LOW=(255, 90, 80), PINK=(255, 46, 136), TEAL=(0, 229, 255),
                    SUN_T=(255, 214, 90), SUN_B=(255, 60, 140), GROUND=(30, 6, 50), GLOW=(190, 40, 120)),
    "secrets": dict(TOP=(4, 10, 36), MID=(20, 40, 120), LOW=(0, 170, 200), PINK=(0, 229, 255), TEAL=(255, 70, 160),
                    SUN_T=(170, 255, 240), SUN_B=(60, 110, 255), GROUND=(6, 14, 48), GLOW=(30, 120, 200)),
    "tips":    dict(TOP=(30, 10, 6), MID=(150, 50, 10), LOW=(255, 170, 40), PINK=(255, 196, 30), TEAL=(0, 229, 255),
                    SUN_T=(255, 250, 200), SUN_B=(255, 110, 30), GROUND=(40, 14, 6), GLOW=(220, 120, 20)),
    "reply":   dict(TOP=(6, 24, 16), MID=(20, 100, 70), LOW=(90, 230, 140), PINK=(60, 255, 140), TEAL=(255, 214, 60),
                    SUN_T=(240, 255, 190), SUN_B=(30, 200, 120), GROUND=(6, 30, 20), GLOW=(40, 180, 110)),
}
TH = THEMES[SPEC.get("theme", "news")]
TOP, MID, LOW, PINK, TEAL, SUN_T, SUN_B = TH["TOP"], TH["MID"], TH["LOW"], TH["PINK"], TH["TEAL"], TH["SUN_T"], TH["SUN_B"]
SERIES = SPEC.get("series", "")  # e.g. "GTA 6 SECRETS #4" - shown next to the brand pill in every scene
HZ = 1250  # horizon


def lerp(a, b, t):
    t = max(0, min(1, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(len(a)))


def ease(t):
    t = max(0, min(1, t)); return 1 - (1 - t) ** 3


def back(t):
    t = max(0, min(1, t)); c = 1.70158
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


# ---------- static background ----------
def make_bg():
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(HZ):
        t = y / HZ
        d.line([(0, y), (W, y)], fill=lerp(TOP, MID, t / 0.6) if t < 0.6 else lerp(MID, LOW, (t - 0.6) / 0.4))
    for y in range(HZ, H):
        d.line([(0, y), (W, y)], fill=lerp(TH["GROUND"], (8, 2, 20), (y - HZ) / (H - HZ)))
    # sun
    r, cx, cy = 360, W // 2, HZ - 170
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse([cx - r * 1.4, cy - r * 1.4, cx + r * 1.4, cy + r * 1.4], fill=150)
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    img = Image.composite(Image.new("RGB", (W, H), TH["GLOW"]), img, glow)
    sun = Image.new("RGB", (2 * r, 2 * r)); sd = ImageDraw.Draw(sun)
    for y in range(2 * r):
        sd.line([(0, y), (2 * r, y)], fill=lerp(SUN_T, SUN_B, y / (2 * r)))
    m = Image.new("L", (2 * r, 2 * r), 0); md = ImageDraw.Draw(m)
    md.ellipse([0, 0, 2 * r - 1, 2 * r - 1], fill=255)
    for i in range(6):
        y0 = int(2 * r * (0.55 + i * 0.075)); md.rectangle([0, y0, 2 * r, y0 + 8 + i * 4], fill=0)
    md.rectangle([0, HZ - (cy - r), 2 * r, 2 * r], fill=0)
    img.paste(sun, (cx - r, cy - r), m)
    # darken top area a bit so text reads
    shade = Image.new("L", (W, H), 0)
    sdr = ImageDraw.Draw(shade)
    for y in range(H):
        sdr.line([(0, y), (W, y)], fill=int(90 * (1 - min(1, y / 1100))))
    img = Image.composite(Image.new("RGB", (W, H), DARK), img, shade)
    return img


# vertical grid lines (static) as RGBA
def make_vlines():
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    for j in range(-20, 21):
        d.line([(W // 2 + j * 9, HZ), (W // 2 + j * 150, H)], fill=PINK + (200,), width=3)
    d.line([(0, HZ), (W, HZ)], fill=TEAL + (255,), width=6)
    g = L.filter(ImageFilter.GaussianBlur(5)); g.alpha_composite(L)
    return g


def hlines(d, phase):
    # moving horizontal lines toward the viewer
    n = 14
    for i in range(n):
        u = ((i + phase) / n)
        y = HZ + int((H - HZ) * u ** 2.2)
        if y > HZ + 2:
            d.line([(0, y), (W, y)], fill=PINK + (int(120 + 120 * u),), width=3)


# ---------- text helpers ----------
def text_layer(lines, font_path, size, fill=WHITE, glow=PINK, stroke=6, spacing=1.05, maxw=960):
    """Render centered multi-line text with glow + offset shadow onto a transparent layer sized to content."""
    f = ImageFont.truetype(font_path, size)
    # shrink to fit
    tmp = ImageDraw.Draw(Image.new("L", (1, 1)))
    while max(tmp.textbbox((0, 0), l, font=f, stroke_width=stroke)[2] for l in lines) > maxw and size > 20:
        size -= 4; f = ImageFont.truetype(font_path, size)
    lh = int(size * spacing)
    pad = max(60, size // 2)
    widths = [tmp.textbbox((0, 0), l, font=f, stroke_width=stroke)[2] for l in lines]
    lw, lhh = max(widths) + pad * 2, lh * len(lines) + pad * 2
    L = Image.new("RGBA", (lw, lhh), (0, 0, 0, 0))
    off = max(4, size // 16)
    if glow:
        G = Image.new("RGBA", (lw, lhh), (0, 0, 0, 0)); gd = ImageDraw.Draw(G)
        for k, l in enumerate(lines):
            x = (lw - widths[k]) // 2
            gd.text((x, pad + k * lh), l, font=f, fill=glow + (255,), stroke_width=stroke + off, stroke_fill=glow + (255,))
        G = G.filter(ImageFilter.GaussianBlur(off * 2)); L.alpha_composite(G)
    d = ImageDraw.Draw(L)
    for k, l in enumerate(lines):
        x = (lw - widths[k]) // 2
        if glow:
            d.text((x + off, pad + k * lh + off), l, font=f, fill=glow, stroke_width=stroke, stroke_fill=glow)
        d.text((x, pad + k * lh), l, font=f, fill=fill, stroke_width=stroke, stroke_fill=DARK)
    return L


def pill(text, size=54, fg=TEAL, bg=DARK, border=TEAL):
    f = ImageFont.truetype(ARCH, size)
    bb = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), text, font=f)
    w, h = bb[2] - bb[0] + 80, bb[3] - bb[1] + 50
    L = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 2, fill=bg + (235,), outline=border, width=5)
    d.text((40 - bb[0], 25 - bb[1]), text, font=f, fill=fg)
    return L


def place(frame, layer, cy, scale=1.0, alpha=1.0, dx=0):
    if alpha <= 0 or scale <= 0.01:
        return
    l = layer
    if abs(scale - 1) > 0.01:
        l = layer.resize((max(1, int(layer.width * scale)), max(1, int(layer.height * scale))), Image.BILINEAR)
    if alpha < 1:
        a = l.getchannel("A").point(lambda v: int(v * alpha)); l = l.copy(); l.putalpha(a)
    frame.alpha_composite(l, (W // 2 - l.width // 2 + int(dx), int(cy - l.height // 2)))


# ---------- scenes ----------
BG = make_bg().convert("RGBA")
VL = make_vlines()
BRAND0 = pill("WASTED MOMENTS", 40, fg=WHITE, border=PINK)
if SERIES:
    SER = pill(SERIES, 40, fg=DARK, bg=TEAL, border=TEAL)
    BRAND = Image.new("RGBA", (BRAND0.width + 20 + SER.width, max(BRAND0.height, SER.height)), (0, 0, 0, 0))
    BRAND.alpha_composite(BRAND0, (0, 0)); BRAND.alpha_composite(SER, (BRAND0.width + 20, 0))
else:
    BRAND = BRAND0


def base(t_global):
    fr = BG.copy()
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hlines(ImageDraw.Draw(lay), (t_global * 1.2) % 1.0)
    fr.alpha_composite(lay); fr.alpha_composite(VL)
    fr.alpha_composite(BRAND, (W // 2 - BRAND.width // 2, 150))
    return fr


def fact_scene(num, head, big, sub):
    NUM = text_layer([f"#{num}"], ANTON, 200, fill=TEAL, glow=PINK)
    HEAD = pill(head, 56)
    BIG = text_layer(big, ANTON, 170, spacing=1.12)
    SUBS = [pill(x, 46, fg=WHITE, border=PINK) for x in sub]

    def draw(fr, t, dur):
        out = max(0, (t - (dur - 0.25)) / 0.25)  # exit fade
        a = 1 - out
        place(fr, NUM, 400, scale=back(t / 0.35), alpha=a)
        place(fr, HEAD, 590, alpha=a * ease((t - 0.15) / 0.3), dx=(1 - ease((t - 0.15) / 0.3)) * -300)
        k = (t - 0.35) / 0.35
        bc = 860 if len(big) > 1 else 800
        place(fr, BIG, bc, scale=0.6 + 0.4 * back(k), alpha=a * ease(k))
        y0 = 1135 if len(big) > 1 else 1000
        for j, S in enumerate(SUBS):
            k2 = (t - 0.7 - 0.12 * j) / 0.3
            place(fr, S, y0 + j * 100, alpha=a * ease(k2), dx=(1 - ease(k2)) * 300)
    return draw


def hook_scene(big1, big2, tag):
    L1 = text_layer(big1, ANTON, 330, fill=WHITE)
    L2 = text_layer(big2, ANTON, 180, fill=WHITE, spacing=1.12)
    L3 = pill(tag, 50)

    # Everything is fully visible from frame 0 (viewers decide in the first second).
    # Motion comes from a punch-in zoom + shake, never from text appearing late.
    def draw(fr, t, dur):
        a = 1 - max(0, (t - (dur - 0.25)) / 0.25)
        punch = 1.12 - 0.12 * ease(t / 0.35)
        shake = math.sin(t * 60) * 12 * max(0, 1 - t / 0.6)
        place(fr, L1, 420, scale=punch * (1 + 0.02 * math.sin(t * 6)), alpha=a, dx=shake)
        place(fr, L2, 860, scale=punch * (1 + 0.015 * math.sin(t * 6 + 1)), alpha=a, dx=-shake * 0.6)
        place(fr, L3, 1170, scale=1 + 0.04 * math.sin(t * 9), alpha=a)
    return draw


def outro_scene(lines, cta, follow="FOLLOW FOR DAILY GTA 6 SHORTS"):
    FOLLOW = pill(follow, 42)
    L1 = text_layer(lines, ANTON, 140)
    L2 = text_layer([cta], ANTON, 120, fill=TEAL)

    def draw(fr, t, dur):
        place(fr, L1, 540, scale=back(t / 0.35))
        pulse = 1 + 0.06 * math.sin(t * 8)
        place(fr, L2, 820, scale=back((t - 0.3) / 0.3) * pulse)
        place(fr, FOLLOW, 1010, alpha=ease((t - 0.6) / 0.3), scale=1 + 0.03 * math.sin(t * 8))
    return draw


OUT = SPEC.get("out_dir", ".")
SCENES = []
for k, sc in enumerate(SPEC["scenes"]):
    if sc["type"] == "hook":
        SCENES.append((f"s{k}", sc.get("dur", 2.4), hook_scene(sc["big1"], sc["big2"], sc["tag"])))
    elif sc["type"] == "fact":
        SCENES.append((f"s{k}", sc.get("dur", 3.4), fact_scene(sc["num"], sc["head"], sc["big"], sc.get("subs", []))))
    else:
        SCENES.append((f"s{k}", sc.get("dur", 3.5), outro_scene(sc["lines"], sc.get("cta", "COMMENT"), sc.get("follow", "FOLLOW FOR DAILY GTA 6 SHORTS"))))


def render(idx, name, dur, draw, preview_at=None):
    t0 = sum(s[1] for s in SCENES[:idx])
    n = int(round(dur * FPS))
    if preview_at is not None:
        fr = base(t0 + preview_at); draw(fr, preview_at, dur)
        fr.convert("RGB").save(f"{OUT}/prev_{name}.png"); return
    tmp = f"{OUT}/{name}.tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18",
                          "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for i in range(n):
        t = i / FPS
        fr = base(t0 + t); draw(fr, t, dur)
        # fade in from dark at scene start for hard cuts
        p.stdin.write(fr.convert("RGB").tobytes())
    p.stdin.close()
    if p.wait() == 0:
        os.replace(tmp, f"{OUT}/{name}.mp4")


if __name__ == "__main__":
    # usage: python3 make_short.py spec.json preview|full|thumb
    mode = sys.argv[2]
    if mode == "preview":
        for i, (nm, dur, dr) in enumerate(SCENES):
            render(i, nm, dur, dr, preview_at=1.6)
    elif mode == "thumb":
        fr = base(2.0); SCENES[0][2](fr, 2.0, SCENES[0][1])
        fr.convert("RGB").save(f"{OUT}/thumbnail.jpg", quality=92)
    else:
        for i in range(len(SCENES)):
            render(i, *SCENES[i])
        with open(f"{OUT}/list.txt", "w") as f:
            for nm, _, _ in SCENES:
                f.write(f"file '{nm}.mp4'\n")
        cuts, acc = [], 0.0
        for _, d, _ in SCENES:
            cuts.append(round(acc, 3)); acc += d
        json.dump({"cuts": cuts, "duration": round(acc, 3)}, open(f"{OUT}/timing.json", "w"))
