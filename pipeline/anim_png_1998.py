#!/usr/bin/env python3
"""Code-rendered Short: the 1998 Papua New Guinea (Aitape) tsunami, run-up about 15 m.
Front-on view of the Sissano sand spit at dusk: stilt houses and palms on a strip of sand,
the sea rising over them, with the lagoon glimpsed behind.

One event, one growing measurement: water surging up a mountainside, with landmark
silhouettes as rulers. Follows pipeline/FORMAT.md: action in frame 0, no title card,
target line visible from the start, guess prompt in the first 2 s, a beat about every
second, payoff number at the end, short enough to loop.

Facts (two sources each, see the spec description):
  17 July 1998, Mw 7.0 quake off Aitape. Waves up to about 15 m (NOAA NCEI 15 m at Arop,
  USGS Geist 2000 ~15 m, Gonzalez/PMEL 15 m) struck within about 15-20 minutes
  (Gonzalez 15, UPNG/PMEL 20). Villages sat on the sand spit between Sissano Lagoon and
  the sea (Gonzalez, UPNG). More than 2,200 died (UPNG, USGS, Gonzalez).

Usage: python3 pipeline/anim_png_1998.py out.mp4 [audio_dir]
       python3 pipeline/anim_png_1998.py prefix --still 0 0.5 1 2
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(ROOT, 'fonts', 'Anton-Regular.ttf')
TOP_M = 15
CLIMB = float(os.environ.get('CLIMB', '10.5'))
TOTAL = float(os.environ.get('TOTAL', '18.6'))
LINE_AT = [float(x) for x in os.environ.get('LINE_AT', '0.1,5.1,10.5,14.9').split(',')]
H0 = 1.5               # water height in frame 0 (already moving)
SEA_Y = 1820           # screen y of sea level
PXM = 72.0             # pixels per metre
YELLOW, RED, WHITE = (255, 225, 90), (230, 40, 40), (255, 255, 255)
RULERS = [  # name, height m, x centre, label
    ('HUT', 5, 200, 'A STILT HOUSE'),
    ('PALM', 10, 560, 'A PALM TREE'),
    ('BUILDING', 15, 880, 'A 5-FLOOR BUILDING'),
]
rng = np.random.default_rng(1998)


def font(size):
    return ImageFont.truetype(FONT, size)


def y_of(m):
    return SEA_Y - m * PXM


def height(t):
    u = min(max(t / CLIMB, 0), 1)
    return H0 + (TOP_M - H0) * (1 - (1 - u) ** 1.6)


def t_of(m):
    u = 1 - (1 - (m - H0) / (TOP_M - H0)) ** (1 / 1.6)
    return u * CLIMB


def sky():
    g = np.linspace(0, 1, H)[:, None]
    top, bot = np.array([95, 120, 190]), np.array([255, 185, 120])
    col = top * (1 - g) + bot * g
    return Image.fromarray(np.repeat(col[:, None, :], W, 1).astype(np.uint8), 'RGB')


SKY = sky()
BACK = [(x, rng.uniform(2.5, 4.5)) for x in range(-30, W + 80, 150)]
DEBRIS = [(rng.uniform(30, W - 30), rng.uniform(0, 6.28), rng.integers(0, 3), rng.uniform(0.8, 1.3)) for _ in range(9)]
_UNUSED = [(x, rng.uniform(4, 9), [(200, 70, 60), (90, 120, 160), (220, 200, 150)][int(rng.integers(0, 3))]) for x in range(-20, W + 60, 120)]


def draw_hut(d, x, hm, o):
    floor = y_of(hm * 0.42)
    for px in (x - 80, x - 25, x + 25, x + 80):
        d.rectangle([px - 7, floor, px + 7, SEA_Y], fill=(110, 80, 50), outline=o)
    eave = y_of(hm * 0.78)
    d.rectangle([x - 100, eave, x + 100, floor], fill=(205, 165, 105), outline=o, width=3)
    for k in range(6):
        xx = x - 90 + k * 36
        d.line([(xx, eave + 6), (xx, floor - 4)], fill=(170, 130, 80), width=3)
    d.rectangle([x - 22, eave + 30, x + 22, floor], fill=(80, 55, 35), outline=o)
    d.polygon([(x - 130, eave + 10), (x + 130, eave + 10), (x, y_of(hm))], fill=(150, 120, 60), outline=o)


def draw_palm(d, x, hm, o, lean=0.12):
    top = (x + lean * hm * PXM, y_of(hm * 0.93))
    for k in range(14):
        u0, u1 = k / 14, (k + 1) / 14
        p0 = (x + lean * hm * PXM * u0 ** 1.5, SEA_Y - hm * 0.93 * PXM * u0)
        p1 = (x + lean * hm * PXM * u1 ** 1.5, SEA_Y - hm * 0.93 * PXM * u1)
        d.line([p0, p1], fill=(115, 85, 55), width=int(26 - 10 * u0))
    cx, cy = top
    for ang in (-2.6, -2.1, -1.5, -0.9, -0.4, 0.0, 3.0):
        L = 210
        ex, ey = cx + L * math.cos(ang), cy + L * math.sin(ang) + 70
        mx, my = cx + L * 0.5 * math.cos(ang), cy + L * 0.5 * math.sin(ang) - 25
        d.line([(cx, cy), (mx, my), (ex, ey)], fill=(40, 120, 60), width=26, joint='curve')
    for dx in (-18, 4, 22):
        d.ellipse([cx + dx - 14, cy + 4, cx + dx + 14, cy + 32], fill=(120, 90, 40), outline=o)


def draw_block(d, x, hm, o, half):
    base, top = SEA_Y, y_of(hm)
    d.rectangle([x - half, top, x + half, base], fill=(235, 230, 220), outline=o, width=3)
    fh = 3 * PXM
    n = int(round(hm / 3))
    for k in range(n):
        yb = base - k * fh
        d.line([(x - half, yb), (x + half, yb)], fill=o, width=2)
        for j in (-1, 0, 1):
            wx = x + j * half * 0.55
            d.rectangle([wx - 22, yb - fh * 0.75, wx + 22, yb - fh * 0.3], fill=(120, 170, 220))
    d.rectangle([x - half - 8, top - 12, x + half + 8, top], fill=(150, 150, 160), outline=o)


def label(d, x, hm, lab, hit):
    f = font(44)
    w = d.textlength(lab, font=f)
    d.text((x - w / 2, y_of(hm) - 58), lab, font=f, fill=YELLOW if hit else WHITE, stroke_width=4, stroke_fill=(0, 0, 0))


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
    hm = height(tt)
    wy = y_of(hm)
    img = SKY.copy()
    d = ImageDraw.Draw(img, 'RGBA')
    o = (20, 25, 40)
    # distant green hills and the lagoon behind the spit
    d.polygon([(0, y_of(9)), (0, 1060), (260, 1000), (520, 1050), (760, 990), (W, 1030), (W, y_of(9))], fill=(85, 125, 95, 255))
    d.rectangle([0, y_of(9), W, y_of(5.6)], fill=(120, 170, 190, 255))
    d.text((40, y_of(8.6)), 'SISSANO LAGOON', font=font(34), fill=(230, 245, 250), stroke_width=3, stroke_fill=(30, 60, 80))
    # the sand spit
    d.rectangle([0, y_of(5.6), W, SEA_Y + 40], fill=(232, 205, 150, 255))
    # back row of small stilt huts
    for x, hh in BACK:
        fl = y_of(hh * 0.45)
        for px in (x - 30, x + 30):
            d.line([(px, fl), (px, y_of(5.6) + 30)], fill=(110, 80, 50), width=6)
        d.rectangle([x - 45, y_of(hh * 0.8), x + 45, fl], fill=(190, 150, 95), outline=o)
        d.polygon([(x - 58, y_of(hh * 0.8)), (x + 58, y_of(hh * 0.8)), (x, y_of(hh))], fill=(140, 110, 55), outline=o)
    # the rulers
    draw_hut(d, 200, 5, o)
    draw_palm(d, 560, 10, o)
    draw_block(d, 880, 15, o, 150)

    # target line from frame 0
    ty = y_of(TOP_M)
    for x in range(20, W - 10, 44):
        d.line([(x, ty), (x + 24, ty)], fill=RED + (255,), width=7)
    reached = t >= CLIMB

    # the sea: a translucent wall rising over the town, with a choppy top
    wl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    dw = ImageDraw.Draw(wl)
    surf = [(x, wy + 14 * math.sin(x / 70 + t * 7) + 8 * math.sin(x / 23 - t * 11)) for x in range(-20, W + 40, 20)]
    dw.polygon(surf + [(W + 40, H), (-20, H)], fill=(25, 110, 150, 205))
    for k in range(1, 12):
        yy = wy + k * 70
        if yy > H: break
        dw.line([(x, yy + 9 * math.sin(x / 55 + t * 5 + k)) for x in range(0, W + 30, 30)], fill=(140, 210, 240, 110), width=4)
    dw.line(surf, fill=(240, 250, 255, 255), width=10)
    for k in range(40):
        x = (k * 97 + t * 260) % (W + 80) - 40
        yy = wy + 14 * math.sin(x / 70 + t * 7) - 6
        r = 10 + 12 * abs(math.sin(k * 1.7 + t * 6))
        dw.ellipse([x - r, yy - r, x + r, yy + r * 0.6], fill=(245, 252, 255, 235))
    # debris riding on the surface
    for x0, ph, kind, s in DEBRIS:
        x = (x0 + t * 90 * s) % (W + 120) - 60
        yy = wy + 14 * math.sin(x / 70 + t * 7) - 4
        ang = 0.25 * math.sin(t * 3 + ph)
        if kind == 0:   # small boat
            dw.polygon([(x - 50, yy - 18 + 20 * ang), (x + 50, yy - 18 - 20 * ang), (x + 34, yy + 6), (x - 34, yy + 6)], fill=(240, 240, 240, 255), outline=o)
            dw.rectangle([x - 12, yy - 48, x + 14, yy - 18], fill=(200, 60, 50, 255), outline=o)
        elif kind == 1:  # roof piece
            dw.polygon([(x - 46, yy + 2), (x + 46, yy + 2 - 30 * ang), (x + 6, yy - 34)], fill=(70, 70, 85, 255), outline=o)
        else:  # log
            dw.line([(x - 50, yy - 4 + 30 * ang), (x + 50, yy - 4 - 30 * ang)], fill=(120, 85, 55, 255), width=14)
    img = Image.alpha_composite(img.convert('RGBA'), wl)
    d = ImageDraw.Draw(img)
    for name, rm, x, lab in RULERS:
        hit = hm >= rm and abs(tt - t_of(rm)) < 0.9
        label(d, x, rm, lab.replace('A ', '', 1), hit)
    d.text((30, ty - 80), 'IT STOPS HERE' if not reached else f'{TOP_M} M', font=font(50),
           fill=RED if not reached else YELLOW, stroke_width=5, stroke_fill=(0, 0, 0))
    # level arrow on the left edge
    d.polygon([(0, wy - 20), (0, wy + 20), (36, wy)], fill=WHITE)

    # ---- text
    text_c(d, 150, f'{hm:,.0f} M', font(230), fill=YELLOW, stroke=10)
    d.rounded_rectangle([36, 40, 392, 112], 16, fill=RED)
    d.text((56, 48), 'UNREAL BUT TRUE', font=font(46), fill=WHITE)
    tag = 'PAPUA NEW GUINEA · 1998'
    d.text((W - 36 - d.textlength(tag, font=font(40)), 48), tag, font=font(40), fill=WHITE, stroke_width=4, stroke_fill=(0, 0, 0))
    passed = [(t_of(rm), lab) for nm, rm, _, lab in RULERS if hm >= rm]
    if reached:
        s = 'MORE THAN 2,200 PEOPLE DIED' if t >= LINE_AT[3] - 0.1 else 'AS HIGH AS A 5-FLOOR BUILDING'
        text_c(d, 430, s, fit(d, s, 76, 1010), fill=WHITE, stroke=8)
        if t >= TOTAL - 0.8:
            text_c(d, 520, 'WERE YOU RIGHT?', font(64), fill=YELLOW, stroke=7)
    elif passed and tt - passed[-1][0] < 1.5:
        tp, lab = passed[-1]
        pop = min(1, (tt - tp) / 0.12)
        s = 'OVER ' + lab
        text_c(d, 440, s, fit(d, s, int(58 + 20 * pop), 1010), fill=(130, 240, 150), stroke=8)
    elif tt < 2.3:
        s = 'GUESS: HOW HIGH DID THE SEA RISE?'
        text_c(d, 430, s, fit(d, s, 70, 1010), stroke=8)
    else:
        s = 'VILLAGES ON A STRIP OF SAND'
        text_c(d, 440, s, fit(d, s, 64, 1010), stroke=8)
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
    print('wrote', out, 'beats', [round(t_of(r[1]), 2) for r in RULERS], 'total', TOTAL)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == '--still':
        for s in map(float, sys.argv[3:]):
            frame(s).save(f'{sys.argv[1]}_{s:05.2f}.png')
    else:
        main()
