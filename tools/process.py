#!/usr/bin/env python3
"""Připraví fotky pro web z originálů: EXIF otočení, ořez (3:2 / 2:3), úprava světla a barev, zmenšení.
Použití: python3 tools/process.py <adresar_originalu> <vystupni_adresar_webu>"""
import sys, os, json
import numpy as np
from PIL import Image, ImageOps, ImageEnhance, ImageFilter

SRC, OUT = sys.argv[1], sys.argv[2]
BACKGROUND = "IMG_9474.JPG"                       # pozadí stránky (rozmazaná světýlka), v galerii není
EXCLUDE = {"IMG_9213.JPG", "IMG_9478.JPG", "IMG_9355.JPG"}   # téměř stejné záběry
# ořez: (tvar, střed x, střed y, velikost); P = 2:3 na výšku, L = 3:2 na šířku,
# velikost = podíl největšího možného výřezu daného tvaru
CROP = {
 "9328": ("P", 0.42, 0.5, 1.0), "9359": ("P", 0.50, 0.5, 1.0),
}
# zesvětlení (gama < 1 = světlejší)
BRIGHTEN = {"9496": 0.75}
# zesvětlení do teplé barvy: (gama, násobek R, G, B)
WARM_BRIGHTEN = {n: (0.65, 1.0, 0.86, 0.72) for n in ("9451", "9453", "9455")}
WARM_RATIO = 1.8      # fotky s poměrem červená/modrá nad touto mezí jsou „žluté“
WARM_MODE = "mild"    # "mild" = jemně zmírnit, "bw" = černobíle, "none" = beze změny
WARM_DATES = ("2026:12:04",)   # korekce žluté jen u fotek z těchto dnů
BW = set()            # čísla fotek, které mají být černobílé vždy
# celkový styl galerie (výchozí "tepla"): "puvodni" (jen úpravy výše), "tepla" (vše sjednotit do teplých tónů), "cb" (vše černobíle)
STYLE = os.environ.get("STYLE", "tepla")
FULL, MEDIUM, THUMB = 2000, 1280, 800

def box(w, h, spec):
    t, cx, cy, s = spec
    if t == "P":
        ch = h * s; cw = ch * 2 / 3
        if cw > w: cw = w * s; ch = cw * 3 / 2
    else:
        cw = w * s; ch = cw * 2 / 3
        if ch > h: ch = h * s; cw = ch * 3 / 2
    x = min(max(cx * w - cw / 2, 0), w - cw); y = min(max(cy * h - ch / 2, 0), h - ch)
    return tuple(int(round(v)) for v in (x, y, x + cw, y + ch))

def brighten(im, gamma):
    im = ImageOps.autocontrast(im, cutoff=0.3)
    lut = [min(255, round(255 * (i / 255) ** gamma)) for i in range(256)]
    return im.point(lut * 3)

def warm_brighten(im, gamma, r, g, b):
    a = np.asarray(im).astype(np.float32)
    hi = np.percentile(a.mean(2), 99.5)
    a = np.clip(a / max(hi, 1), 0, 1) ** gamma          # stejné zesvětlení všech kanálů
    a = a * np.array([r, g, b], np.float32)             # posun do teplé (červenější) barvy
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))

def mild_warm_fix(im, k=0.3, sat=0.85):
    small = np.asarray(im.resize((200, 200 * im.height // im.width))).reshape(-1, 3).mean(0)
    g = 1 + (small.mean() / small - 1) * k
    lut = sum(([min(255, round(i * gc)) for i in range(256)] for gc in g), [])
    im = ImageOps.autocontrast(im.point(lut), cutoff=0.2)
    return ImageEnhance.Color(im).enhance(sat)

def unify_warm(im, keep_color=0.35):
    """Sjednocení do teplých tónů: jas -> teplá škála (tmavě hnědá – jantar – krémová)
    a k tomu jen část původních barev, aby nezmizely úplně."""
    L = ImageOps.autocontrast(im.convert("L"), cutoff=0.3)
    stops = [(0, (10, 5, 2)), (128, (165, 105, 60)), (200, (230, 185, 135)), (255, (255, 244, 225))]
    lut = []
    for c in range(3):
        for i in range(256):
            for (x0, c0), (x1, c1) in zip(stops, stops[1:]):
                if x0 <= i <= x1:
                    lut.append(round(c0[c] + (c1[c] - c0[c]) * (i - x0) / (x1 - x0))); break
    toned = np.asarray(Image.merge("RGB", [L] * 3).point(lut)).astype(np.float32)
    a = np.asarray(im).astype(np.float32)
    chroma = a - a.mean(2, keepdims=True)
    return Image.fromarray(np.clip(toned + keep_color * chroma, 0, 255).astype(np.uint8))

def bw(im):
    return ImageOps.autocontrast(im.convert("L"), cutoff=0.5).convert("RGB")

for d in ("full", "medium", "thumb"): os.makedirs(f"{OUT}/img/{d}", exist_ok=True)
meta = []
for f in sorted(os.listdir(SRC)):
    if not f.lower().endswith(".jpg") or f in EXCLUDE or f == BACKGROUND: continue
    n = f[4:8]
    im = Image.open(os.path.join(SRC, f))
    taken = im.getexif().get(306, "")
    im = ImageOps.exif_transpose(im).convert("RGB")
    if n in CROP: im = im.crop(box(*im.size, CROP[n]))
    if n in BRIGHTEN: im = brighten(im, BRIGHTEN[n])
    if n in WARM_BRIGHTEN: im = warm_brighten(im, *WARM_BRIGHTEN[n])
    m = np.asarray(im.resize((100, 100))).reshape(-1, 3).mean(0)
    warm = m[0] / max(m[2], 1) > WARM_RATIO and n not in WARM_BRIGHTEN and str(taken).startswith(WARM_DATES)
    if STYLE == "cb": im = bw(im)
    elif STYLE == "tepla": im = unify_warm(im)
    elif n in BW or (warm and WARM_MODE == "bw"): im = bw(im)
    elif warm and WARM_MODE == "mild": im = mild_warm_fix(im)
    name = f.lower()
    for size, d, q in ((FULL, "full", 84), (MEDIUM, "medium", 82), (THUMB, "thumb", 78)):
        c = im.copy(); c.thumbnail((size, size), Image.LANCZOS)
        c.save(f"{OUT}/img/{d}/{name}", quality=q, optimize=True, progressive=True)
    t = Image.open(f"{OUT}/img/thumb/{name}")
    meta.append({"file": name, "w": t.size[0], "h": t.size[1], "taken": taken})
    print(f, im.size, "žlutá" if warm else "")

# pozadí: zmenšené, ztmavené a lehce rozmazané
bg = ImageOps.exif_transpose(Image.open(os.path.join(SRC, BACKGROUND))).convert("RGB")
bg.thumbnail((2400, 2400), Image.LANCZOS)
bg = bg.filter(ImageFilter.GaussianBlur(6))
bg = ImageEnhance.Brightness(bg).enhance(0.8)
bg.save(f"{OUT}/img/pozadi.jpg", quality=80, optimize=True, progressive=True)

with open(f"{OUT}/photos.js", "w") as fh:
    fh.write("window.PHOTOS = " + json.dumps(meta, indent=1) + ";\n")
