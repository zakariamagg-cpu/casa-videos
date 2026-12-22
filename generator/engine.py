"""Moteur dyal videos Casa Shoes: tsawer + prix -> MP4 1080x1920."""
import os, random, subprocess, tempfile, wave
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
W, H, FPS, SR = 1080, 1920, 30, 44100
BAR = 2.5; BEAT = BAR / 4
LIGHT, INK, RED, HOT = (247,)*3, (12,)*3, (226, 38, 54), (255, 66, 82)
TEMPLATES = ["prix", "couleurs", "pack", "avis"]

BUILTIN_PRODUCTS = [("p_trio.jpg", ""), ("p_k7el.jpg", "k7el"), ("p_gris.jpg", "gris"),
                    ("p_byed.jpg", "byed"), ("p_marron.jpg", "marron")]
BUILTIN_REVIEWS = [("r1.png", "“Qualité zwina tbrklah”"), ("r2.png", "Tswira mn 3nd l’client"),
                   ("r3.png", "“Dakchi zwin chokran bzaf”"), ("r4.png", "“7ta dak l’cadeau”")]

def builtin():
    f = lambda l: [{"path": os.path.join(A, p), "label": t} for p, t in l]
    return f(BUILTIN_PRODUCTS), f(BUILTIN_REVIEWS)

ease = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 4
font = lambda s, w=800: ImageFont.truetype(os.path.join(A, f"a{w}.ttf"), int(s))
# l'font ma fihach l3erbiya w emoji: n7iydohom bach ma ybanouch morabba3at
clean = lambda s: " ".join("".join(c for c in str(s) if ord(c) < 0x180 or c in "’‘“”×–").split())

def put(fr, im, y): fr[y:y + im.shape[0]] = im

def warp(im, s, dy, bg):
    h = im.shape[0]
    return cv2.warpAffine(im, np.float32([[s, 0, W / 2 * (1 - s)], [0, s, h / 2 * (1 - s) + dy]]), (W, h), borderValue=bg)

def text(lines, h, bg, size=104, col=INK, accent=None, w=800, hot=RED):
    im = Image.new("RGB", (W, h), bg); d = ImageDraw.Draw(im)
    lines = [clean(l) for l in lines]
    widest = max(d.textlength(l, font=font(size, w)) for l in lines) or 1
    size = int(min(size, size * 900 / widest, h / len(lines) / 1.08)); lh = size * 1.08
    for i, l in enumerate(lines):
        d.text((W / 2, (h - lh * len(lines)) / 2 + lh * (i + .5)), l, font=font(size, w), fill=hot if i == accent else col, anchor="mm")
    return np.array(im)

def wrap(s, n=15):
    out = [""]
    for word in clean(s).split()[:12]:
        if out[-1] and len(out[-1]) + 1 + len(word) > n: out.append(word)
        else: out[-1] = (out[-1] + " " + word).strip()
    return out[:3]

def load(path): return ImageOps.exif_transpose(Image.open(path)).convert("RGB")

# ---------- scenes: (duration, frame(u, first)) ----------
def s_photo(item, cap, acc=None, bars=1.0):
    p = np.array(ImageOps.fit(load(item["path"]), (W, 1210), Image.LANCZOS))
    t = text(cap, 270, INK, 120, LIGHT, acc, hot=HOT)
    def f(u, first):
        fr = np.full((H, W, 3), 12, "uint8"); z = 1 + .035 * u + (0 if first else .1 * (1 - ease(u / .4)))
        put(fr, warp(p, z, 0, INK), 430); put(fr, warp(t, 1 if first else .85 + .15 * ease((u + .2) / .4), 0, INK), 140)
        return fr
    return bars * BAR, f

def s_big(lines, acc, sub, bars=1.0):
    ls = [text([l], 190, LIGHT, 120, accent=0 if i == acc else None) for i, l in enumerate(lines)]
    sb = text([sub], 110, LIGHT, 54, w=500); y = 620 + (3 - len(lines)) * 90
    def f(u, first):
        fr = np.full((H, W, 3), 247, "uint8")
        for i, l in enumerate(ls):
            k = 1 if first else ease((u + .25 - i * BEAT / 2) / .35)
            if k > 0: put(fr, warp(l, .7 + .3 * k, 0, LIGHT), y + i * 180)
        k = ease((u - 1.5 * BEAT) / .4)
        if k > 0: put(fr, warp(sb, 1, (1 - k) * 110, LIGHT), y + len(ls) * 180 + 40)
        return fr
    return bars * BAR, f

def s_review(item, deg, bars=1.0):
    im = load(item["path"]); k = min(900 / im.width, 900 / im.height)
    c = cv2.resize(np.array(im), (round(im.width * k), round(im.height * k)), interpolation=cv2.INTER_LANCZOS4 if k > 1 else cv2.INTER_AREA)
    if k > 1: c = cv2.addWeighted(c, 1.5, cv2.GaussianBlur(c, (0, 0), 2.5), -.5, 0)
    h0, w0 = c.shape[:2]; ch = 1100
    m = Image.new("L", (w0 * 2, h0 * 2), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w0 * 2 - 1, h0 * 2 - 1), 88, fill=255)
    lay = Image.new("RGBA", (W, ch), (0, 0, 0, 0)); lay.paste(Image.fromarray(c), ((W - w0) // 2, (ch - h0) // 2), m.resize((w0, h0), Image.LANCZOS))
    lay = lay.rotate(deg, Image.BICUBIC)
    sh = cv2.GaussianBlur(cv2.warpAffine(np.array(lay.split()[3]), np.float32([[1, 0, 0], [0, 1, 26]]), (W, ch)), (0, 0), 28)
    base = Image.new("RGB", (W, ch), LIGHT); base.paste((20, 20, 20), (0, 0), Image.fromarray((sh * .28).astype("uint8"))); base.paste(lay, (0, 0), lay)
    card = np.array(base); a = text(wrap(item.get("label") or "Client satisfait"), 300, LIGHT, 112)
    tag = text(["AVIS DYAL L’CLIENTS"], 70, LIGHT, 38, (95,) * 3)
    def f(u, first):
        fr = np.full((H, W, 3), 247, "uint8"); put(fr, tag, 210)
        put(fr, warp(a, .85 + .15 * ease(u / .35), 0, LIGHT), 290)
        put(fr, warp(card, .96 + .018 * u, (1 - ease(u / .45)) * 900, LIGHT), 600)
        return fr
    return bars * BAR, f

def s_table(title, data, foot, bars=1.5):
    hd = text([title], 150, INK, 64, (170,) * 3); ft = text([foot], 130, INK, 66, LIGHT); rs = []
    for a, b, hot in data:
        im = Image.new("RGB", (W, 230), INK); d = ImageDraw.Draw(im); c = INK if hot else LIGHT
        d.rounded_rectangle((90, 10, 990, 220), 40, fill=LIGHT if hot else (34,) * 3)
        d.text((140, 115), a, font=font(62, 500), fill=c, anchor="lm"); d.text((940, 115), b, font=font(112), fill=RED if hot else c, anchor="rm")
        rs.append(np.array(im))
    def f(u, first):
        fr = np.full((H, W, 3), 12, "uint8"); put(fr, hd, 380)
        for i, r in enumerate(rs):
            k = ease((u + .12 - i * BEAT) / .35)
            if k > 0: put(fr, warp(r, .8 + .2 * k, 0, INK), 550 + i * 250)
        v = u - len(rs) * BEAT
        if v > 0: put(fr, warp(ft, 1, (1 - ease(v / .35)) * 130, INK), 580 + len(rs) * 250)
        return fr
    return bars * BAR, f

def s_end(handle, bars=1.0):
    lg = cv2.imread(os.path.join(A, "logo.png")); lg = cv2.resize(lg, None, fx=1.65, fy=1.65, interpolation=cv2.INTER_CUBIC).astype(np.float32)
    lg = np.clip((lg - 60) * (247 / 183), 12, 247).astype("uint8"); logo = np.full((300, W, 3), 247, "uint8")
    y, x = (300 - lg.shape[0]) // 2, (W - lg.shape[1]) // 2; logo[y:y + lg.shape[0], x:x + lg.shape[1]] = lg
    hd = text([handle], 120, LIGHT, 72); ct = text(["Sift lina message", "bach tcommandi"], 200, LIGHT, 64, w=500)
    def f(u, first):
        fr = np.full((H, W, 3), 247, "uint8"); put(fr, warp(logo, .9 + .1 * ease(u / .5), 0, LIGHT), 640)
        if u > BEAT / 2: put(fr, warp(hd, 1, (1 - ease((u - BEAT / 2) / .35)) * 120, LIGHT), 950)
        if u > BEAT: put(fr, warp(ct, 1, (1 - ease((u - BEAT) / .35)) * 200, LIGHT), 1100)
        return fr
    return bars * BAR, f

# ---------- musique asliya (bla droits d'auteur) ----------
def music(T, rnd):
    r = 2 ** (rnd.randint(-3, 4) / 12); n = int(T * SR); a = np.zeros(n + 2 * SR); g = np.random.default_rng(rnd.randint(0, 9999))
    tt = lambda d: np.arange(int(d * SR)) / SR
    def tone(f, d, dec, harm):
        x = tt(d); return sum(np.sin(2 * np.pi * f * j * x) * v for j, v in harm) * np.exp(-x * dec) * np.minimum(1, x * 200)
    def ad(s, t, v): i = int(t * SR); a[i:i + len(s)] += s * v
    k = tt(.35); kick = np.sin(2 * np.pi * (45 * k + 9 * (1 - np.exp(-k * 28)))) * np.exp(-k * 9)
    c = tt(.2); clap = np.diff(g.standard_normal(len(c)), prepend=0) * np.exp(-c * 24)
    h = tt(.05); hat = np.diff(np.diff(g.standard_normal(len(h)), prepend=0), prepend=0) * np.exp(-h * 90)
    prog = [(110, (440, 523.25, 659.25)), (87.31, (349.23, 440, 523.25)), (130.81, (392, 523.25, 659.25)), (98, (392, 493.88, 587.33))]
    rot = rnd.randint(0, 3); pat = rnd.choice([(0, 3, 6, 8, 11, 14), (0, 2, 5, 8, 10, 13), (0, 4, 7, 10, 12, 15)])
    for b in range(int(np.ceil(T / BAR))):
        root, ch = prog[(b + rot) % 4]
        for q in range(16):
            t = b * BAR + q * BEAT / 4
            if t >= T - .05: break
            if q in (0, 6, 10) and (b or q == 0): ad(kick, t, .75)
            if q in (4, 12): ad(clap, t, .13)
            if q % 2 == 0 and b: ad(hat, t, .045 if q % 4 else .025)
            if q in (0, 6, 10): ad(tone(root * r, .5, 5, ((1, 1), (2, .35), (3, .12))), t, .3)
            if q in pat: ad(tone(ch[(q * 5 + b) % 3] * r, .6, 7, ((1, 1), (2, .3), (4, .08))), t, .12)
    a = np.tanh(a[:n] * 1.1); a[-int(.4 * SR):] *= np.linspace(1, 0, int(.4 * SR))
    return a * .8 / np.abs(a).max()

# ---------- les modèles ----------
def build(template, seed, products, reviews, cfg):
    """-> (scenes, caption, title)"""
    rnd = random.Random(seed); p1, p2, p3 = (int(cfg[k]) for k in ("p1", "p2", "p3")); dh = lambda n: f"{n}dh"
    pr = products[:]; rnd.shuffle(pr); rv = reviews[:]; rnd.shuffle(rv)
    P = lambda i: pr[i % len(pr)]
    cols = {}                                    # tswira whda l kol couleur
    for x in pr:
        if clean(x.get("label", "")): cols.setdefault(clean(x["label"]).lower(), x)
    if template == "couleurs" and len(cols) < 2: template = "prix"
    if template == "avis" and len(rv) < 2: template = "pack"
    end = s_end(cfg["handle"]); COD = "Khlas 3nd l’istilam"
    table = lambda: s_table("L’PRIX", [("1 sebbat", dh(p1), 0), ("2 sbabet", dh(p2), 0), ("3 sbabet", dh(p3), 1)], COD)
    if template == "prix":
        hook = rnd.choice([["3 SBABET", f"B {p3}DH"], ["SEBBAT", f"B {p1}DH"], ["2 SBABET", f"B {p2}DH"]])
        sc = [s_photo(P(0), hook, 1), s_photo(P(1), rnd.choice([["CHOUF", "L’MODÈLE"], ["KHTAR LI", "3JBATEK"]]), bars=.5), s_photo(P(2), ["KHLAS 3ND", "L’ISTILAM"], bars=.5)]
        sc += [s_review(x, d) for x, d in zip(rv[:2], (-2, 2))] + [table(), end]
        cap = f"{hook[0].capitalize()} {hook[1].lower()} 🔥 Khlas 3nd l'istilam. Sift lina message bach tcommandi"
    elif template == "couleurs":
        items = list(cols.items())[:4]
        sc = [s_photo(P(0), rnd.choice([["INA COULEUR", "TKHTAR?"], ["CHNO", "LOUNEK?"]]), 1)]
        sc += [s_photo(x, [f"{i + 1}. {c.upper()}"], bars=.75) for i, (c, x) in enumerate(items)]
        ns = [str(i + 1) for i in range(len(items))]; q = ", ".join(ns[:-1]) + " wla " + ns[-1] + "?"
        sc += [s_big(["KTEB LINA", "RA9MEK", "LTE7T"], 1, q), table(), end]; cap = f"{q} Kteb lina ra9mek f commentaire 👇"
    elif template == "pack":
        save = 3 * p1 - p3
        rows = [(f"3 × {dh(p1)}", dh(3 * p1), 0), ("Pack 3", dh(p3), 1)] + ([("Rba7ti", dh(save), 0)] if save > 0 else [])
        sc = [s_big(["3 SBABET", f"B {p3}DH?"], 1, "7seb m3ana"), s_photo(P(0), ["KHTAR 3", "KIMA BGHITI"]), s_table("7SEB M3ANA", rows, f"{dh(round(p3 / 3))} l’sebbat"),
              s_photo(P(1), rnd.choice([["LIK W L", "S7ABEK"], ["LIK W L", "KHOUTEK"]]), bars=.75), s_photo(P(2), ["KHLAS 3ND", "L’ISTILAM"], bars=.75), end]
        cap = f"7seb m3ana: 3 sbabet b {p3}dh f blast {3 * p1}dh. Tagi s7abek 👟"
    else:
        hook = rnd.choice([["WACH N9DER", "NTI9 F", "CASA SHOES?"], ["CHNO GALO", "3LINA", "L’CLIENTS?"]])
        sc = [s_big(hook, 2, "Chouf b 3inik")] + [s_review(x, d) for x, d in zip(rv[:4], (-2, 2, 2, -2))] + [s_photo(P(0), ["DABA", "NOBTEK"], 1), end]
        cap = "Chokran l'clients dyalna ❤️ Nta li jay?"
    title = cap.split(". ")[0][:80] + " | Casa Shoes"
    return template, sc, f"{cap}\n\n{cfg.get('hashtags', '')}".strip(), title[:100]

def render(sc, seed, out):
    try:
        import imageio_ffmpeg; ff = imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError: ff = "ffmpeg"
    T = sum(d for d, _ in sc)
    with tempfile.TemporaryDirectory() as td:
        wav = os.path.join(td, "m.wav")
        with wave.open(wav, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((music(T, random.Random(seed)) * 32767).astype("<i2").tobytes())
        cmd = [ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
               "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
               "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-shortest", out]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE); t0 = 0; i = 0
        for si, (d, f) in enumerate(sc):
            while i / FPS < t0 + d - 1e-6:
                p.stdin.write(f(i / FPS - t0, si == 0).tobytes()); i += 1
            t0 += d
        p.stdin.close()
        if p.wait(): raise RuntimeError("ffmpeg ma khdemch")
    return T
