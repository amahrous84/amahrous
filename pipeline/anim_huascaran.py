#!/usr/bin/env python3
"""Code-rendered Short: the 1970 Huascaran avalanche, Peru, that buried Yungay.
New side-profile mountain view: the avalanche front races down from the peak along a km scale
to the town of Yungay, which is ringed in red from frame 0.

Facts (two sources each, see the spec description):
  31 May 1970, Ancash earthquake. Ice and rock fell from Huascaran Norte (Peru's highest
  mountain). The avalanche travelled at nearly 200 mph / ~320 km/h (American Alpine Journal),
  peaks up to 435 km/h (Wikipedia), and struck Yungay about 13 km from its origin (Wikipedia;
  AAJ gives 9 miles to Ranrahirca). About 18,000 of Yungay's people were buried (AAJ; Wikipedia
  15,000-18,000 in Yungay and nearby villages; USGS ~23,000). Survivors ran up the cemetery hill.

Usage: python3 pipeline/anim_huascaran.py out.mp4 [audio_dir]
       python3 pipeline/anim_huascaran.py prefix --still 0 0.5 1 2
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(ROOT, 'fonts', 'Anton-Regular.ttf')
TOP_KM = 13
S0 = 1.0
CLIMB = float(os.environ.get('CLIMB', '9'))
TOTAL = float(os.environ.get('TOTAL', '18.5'))
LINE_AT = [float(x) for x in os.environ.get('LINE_AT', '0.1,5,9,13').split(',')]
YELLOW, RED, WHITE = (255, 225, 90), (230, 40, 40), (255, 255, 255)
rng = np.random.default_rng(1970)


def font(size):
    return ImageFont.truetype(FONT, size)


# path of the avalanche: from the peak (upper left) down the valley to Yungay (lower right)
CTRL = [(150, 768), (260, 984), (330, 1212), (450, 1380), (600, 1512), (760, 1620), (840, 1700), (880, 1745)]


def bez(pts, n=400):
    pts = np.array(pts, float)
    out = []
    for i in range(n + 1):
        u = i / n
        p = pts.copy()
        while len(p) > 1:
            p = p[:-1] * (1 - u) + p[1:] * u
        out.append(p[0])
    return np.array(out)


PATH = bez(CTRL)
seg = np.hypot(*np.diff(PATH, axis=0).T)
CUM = np.concatenate([[0], np.cumsum(seg)])
LEN = CUM[-1]


def at_km(km):
    d = km / TOP_KM * LEN
    i = int(np.searchsorted(CUM, d).clip(1, len(CUM) - 1))
    f = (d - CUM[i - 1]) / max(seg[i - 1], 1e-6)
    return PATH[i - 1] + (PATH[i] - PATH[i - 1]) * f, i


def km_of(t):
    u = min(max(t / CLIMB, 0), 1)
    return S0 + (TOP_KM - S0) * (1 - (1 - u) ** 1.5)


def t_of(km):
    return (1 - (1 - (km - S0) / (TOP_KM - S0)) ** (1 / 1.5)) * CLIMB


def background():
    g = np.linspace(0, 1, H)[:, None]
    top, bot = np.array([60, 130, 215]), np.array([190, 225, 250])
    col = top * (1 - g) + bot * g
    img = Image.fromarray(np.repeat(col[:, None, :], W, 1).astype(np.uint8), 'RGB')
    d = ImageDraw.Draw(img)
    # far range
    d.polygon([(0, 1200), (180, 1032), (330, 1116), (520, 984), (700, 1080), (880, 1008), (W, 900), (W, H), (0, H)], fill=(150, 170, 195))
    # Huascaran massif, peak at upper left, slope down to the valley
    ridge = [(0, 840), (60, 720), (120, 648), (150, 624), (190, 672), (260, 840), (330, 1080), (430, 1296), (560, 1452),
             (720, 1572), (880, 1668), (W, 1440), (W, H), (0, H)]
    d.polygon(ridge, fill=(110, 105, 100))
    # snow and glacier on top
    d.polygon([(40, 768), (80, 702), (120, 654), (150, 626), (190, 674), (240, 792), (280, 912), (220, 864), (170, 828), (110, 840), (60, 828)],
              fill=(245, 248, 252))
    # valley floor and fields near Yungay
    d.polygon([(560, 1560), (720, 1656), (880, 1740), (W, 1490), (W, H), (0, H), (0, 1800)], fill=(120, 165, 90))
    for k in range(6):
        y = 1740 + k * 30
        d.line([(0, y), (W, y - 30)], fill=(105, 150, 80), width=4)
    return img


BG = background()
HOUSES = [(int(x), int(y)) for x, y in zip(rng.uniform(760, 1050, 22), rng.uniform(1700, 1800, 22))]
YUNG = (880, 1765)
HILL = (1000, 1745)
DUST = [(rng.uniform(0, 1), rng.uniform(-1, 1), rng.uniform(0.6, 1.4)) for _ in range(28)]


def text_c(d, y, s, f, fill=WHITE, stroke=7, cx=W / 2):
    w = d.textlength(s, font=f)
    d.text((cx - w / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))


def fit(d, s, size, maxw):
    f = font(size)
    while d.textlength(s, font=f) > maxw and size > 30:
        size -= 4
        f = font(size)
    return f


def frame(t):
    tt = min(t, CLIMB)
    km = km_of(tt)
    reached = t >= CLIMB
    img = BG.copy().convert('RGBA')
    d = ImageDraw.Draw(img, 'RGBA')
    o = (25, 25, 35)
    bury = min(1, max(0, (t - CLIMB + 0.4) / 1.2))
    # town houses
    for x, y in sorted(HOUSES, key=lambda p: p[1]):
        d.rectangle([x - 26, y - 28, x + 26, y + 10], fill=(240, 235, 225), outline=o)
        d.polygon([(x - 32, y - 28), (x + 32, y - 28), (x, y - 50)], fill=(185, 80, 60), outline=o)
    # cemetery hill with a statue
    d.ellipse([HILL[0] - 75, HILL[1] - 70, HILL[0] + 75, HILL[1] + 60], fill=(95, 145, 80), outline=o)
    d.rectangle([HILL[0] - 4, HILL[1] - 118, HILL[0] + 4, HILL[1] - 66], fill=(245, 245, 245), outline=o)
    d.line([(HILL[0] - 18, HILL[1] - 104), (HILL[0] + 18, HILL[1] - 104)], fill=(245, 245, 245), width=6)
    # km ticks along the path
    for k in range(0, TOP_KM + 1):
        (x, y), i = at_km(k)
        j = min(i, len(PATH) - 2)
        dx, dy = PATH[j + 1] - PATH[j]
        n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n, dx / n
        L = 26 if k % 5 == 0 else 14
        d.line([(x - nx * L, y - ny * L), (x + nx * L, y + ny * L)], fill=(255, 255, 255, 230), width=5)
        if k in (5, 10):
            hit = km >= k and abs(tt - t_of(k)) < 0.9
            d.text((x - nx * 115 - 40, y - ny * 115 - 30), f'{k} KM', font=font(46), fill=YELLOW if hit else WHITE,
                   stroke_width=4, stroke_fill=(0, 0, 0))
    # the avalanche: thick mass along the path behind the front, with a dust cloud at the front
    (fx, fy), fi = at_km(km)
    mass = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    dm = ImageDraw.Draw(mass)
    pts = [tuple(p) for p in PATH[:fi]] + [(fx, fy)]
    if len(pts) > 1:
        dm.line(pts, fill=(140, 120, 100, 255), width=110, joint='curve')
        dm.line(pts, fill=(175, 155, 130, 255), width=56, joint='curve')
    for a, b, s in DUST:
        back = a * 2.2
        (px, py), _ = at_km(max(0.2, km - back))
        r = (55 + 45 * s) * (1 - a * 0.4) * (1 + 0.15 * math.sin(t * 6 + s * 9))
        dm.ellipse([px + b * 40 - r, py - r * 1.2 - 30, px + b * 40 + r, py + r * 0.6 - 30], fill=(215, 205, 190, int(200 - 120 * a)))
    if bury > 0:  # debris spreads over the town, the cemetery hill stays above it
        rr = int(40 + 240 * bury)
        dm.ellipse([YUNG[0] - rr * 1.3, YUNG[1] - rr * 0.5, YUNG[0] + rr * 1.3, YUNG[1] + rr * 0.5], fill=(150, 130, 105, 255))
    img = Image.alpha_composite(img, mass)
    d = ImageDraw.Draw(img)
    if bury > 0.5:  # redraw the cemetery hill on top
        d.ellipse([HILL[0] - 60, HILL[1] - 70, HILL[0] + 60, HILL[1] - 10], fill=(95, 145, 80), outline=o)
        d.rectangle([HILL[0] - 4, HILL[1] - 118, HILL[0] + 4, HILL[1] - 66], fill=(245, 245, 245), outline=o)
        d.line([(HILL[0] - 18, HILL[1] - 104), (HILL[0] + 18, HILL[1] - 104)], fill=(245, 245, 245), width=6)
    # target ring on Yungay, visible from frame 0
    pulse = 1 + 0.06 * math.sin(t * 8)
    r = 190 * pulse
    for a in range(0, 360, 20):
        a0, a1 = math.radians(a), math.radians(a + 12)
        d.arc([YUNG[0] - r - 20, YUNG[1] - r * 0.7 - 20, YUNG[0] + r - 20, YUNG[1] + r * 0.7 - 20], a, a + 12, fill=RED, width=8)
    lab = 'YUNGAY' if not reached else 'YUNGAY: BURIED'
    f = font(68)
    d.text((W - 30 - d.textlength(lab, font=f), YUNG[1] - 250), lab, font=f, fill=RED if not reached else YELLOW, stroke_width=5, stroke_fill=(0, 0, 0))
    if not reached:
      d.text((300, 640), 'HUASCARAN', font=font(50), fill=WHITE, stroke_width=5, stroke_fill=(0, 0, 0))
      d.text((300, 700), "PERU'S HIGHEST MOUNTAIN", font=font(34), fill=WHITE, stroke_width=4, stroke_fill=(0, 0, 0))
    # ---- text
    text_c(d, 150, f'{km:.1f} KM' if not reached else f'{TOP_KM} KM', font(220), fill=YELLOW, stroke=10)
    d.rounded_rectangle([36, 40, 392, 112], 16, fill=RED)
    d.text((56, 48), 'UNREAL BUT TRUE', font=font(46), fill=WHITE)
    tag = 'PERU · 1970'
    d.text((W - 36 - d.textlength(tag, font=font(46)), 48), tag, font=font(46), fill=WHITE, stroke_width=4, stroke_fill=(0, 0, 0))
    if reached:
        s = 'ABOUT 18,000 PEOPLE DIED' if t >= LINE_AT[-1] - 0.1 else 'AT OVER 300 KM/H'
        text_c(d, 400, s, fit(d, s, 80, 1010), stroke=8)
        if t >= LINE_AT[-1] + 2.0:
            text_c(d, 500, 'SOME SURVIVED ON THE CEMETERY HILL', fit(d, 'SOME SURVIVED ON THE CEMETERY HILL', 52, 1010), fill=(130, 240, 150), stroke=6)
        if t >= TOTAL - 0.9:
            text_c(d, 580, 'WERE YOU RIGHT?', font(64), fill=YELLOW, stroke=7)
    elif tt < 2.3:
        s = 'GUESS: DOES IT REACH THE TOWN?'
        text_c(d, 400, s, fit(d, s, 70, 1010), stroke=8)
    else:
        caps = ['OVER 300 KM/H', 'ICE AND ROCK', 'STILL GOING']
        s = caps[int((tt - 2.3) / 1.6) % len(caps)]
        pop = min(1, ((tt - 2.3) % 1.6) / 0.12)
        text_c(d, 400, s, fit(d, s, int(60 + 16 * pop), 1010), fill=(130, 240, 150) if s.startswith('OVER') else WHITE, stroke=8)
    return img.convert('RGB')


def main():
    out = sys.argv[1]
    audio_dir = sys.argv[2] if len(sys.argv) > 2 else None
    tmp = out + '.frames'
    os.makedirs(tmp, exist_ok=True)
    for i in range(int(TOTAL * FPS)):
        frame(i / FPS).save(f'{tmp}/{i:04d}.png')
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', f'{tmp}/%04d.png']
    starts = LINE_AT
    clips = []
    if audio_dir:
        for j, s in enumerate(starts, 1):
            p = os.path.join(audio_dir, f'{j:02d}.mp3')
            if os.path.exists(p):
                clips.append((p, s))
    for p, _ in clips:
        cmd += ['-i', p]
    if clips:
        parts = ''.join(f'[{k + 1}:a]adelay={int(s * 1000)}|{int(s * 1000)}[a{k}];' for k, (_, s) in enumerate(clips))
        mix = ''.join(f'[a{k}]' for k in range(len(clips)))
        cmd += ['-filter_complex', parts + f'{mix}amix=inputs={len(clips)}:normalize=0[aout]',
                '-map', '0:v', '-map', '[aout]', '-c:a', 'aac', '-b:a', '160k', '-t', str(TOTAL)]
    cmd += ['-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', out]
    subprocess.run(cmd, check=True)
    print('wrote', out, 'beats', [round(t_of(k), 2) for k in (5, 10)], 'total', TOTAL)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == '--still':
        for s in map(float, sys.argv[3:]):
            frame(s).save(f'{sys.argv[1]}_{s:05.2f}.png')
    else:
        main()
