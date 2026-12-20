#!/usr/bin/env python3
"""Code-rendered Short: the 1755 Lisbon tsunami on the downtown riverfront, up to about 6 m.
Adapted from anim_taan_fiord.py / anim_lituya.py.

One event, one growing measurement: water surging up a mountainside, with landmark
silhouettes as rulers. Follows pipeline/FORMAT.md: action in frame 0, no title card,
target line visible from the start, guess prompt in the first 2 s, a beat about every
second, payoff number at the end, short enough to loop.

Facts (two sources each, see the spec description):
  July 9, 1958, magnitude 7.8 earthquake; about 30 million cubic metres of rock fell
  into the bay; the water stripped trees to 524 m (1,720 ft) up the opposite slope.
Ruler heights: Statue of Liberty 93 m, Great Pyramid 139 m, Golden Gate Bridge tower
227 m, Eiffel Tower 330 m, Empire State Building 443 m (to tip).

Usage: python3 pipeline/anim_lituya.py out.mp4 [audio_dir]
       python3 pipeline/anim_lituya.py prefix --still 0 0.5 1 2
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(ROOT, 'fonts', 'Anton-Regular.ttf')
TOP_M = 6
CLIMB = float(os.environ.get('CLIMB', '10.5'))
TOTAL = float(os.environ.get('TOTAL', '18.6'))
LINE_AT = [float(x) for x in os.environ.get('LINE_AT', '0.1,5.1,10.5,14.9').split(',')]
H0 = 0.4                # water height in frame 0 (already moving)
SEA_Y = 1700           # screen y of sea level
PXM = 140.0             # pixels per metre
YELLOW, RED, WHITE = (255, 225, 90), (230, 40, 40), (255, 255, 255)
RULERS = [  # name, height m, x centre, label
    ('PERSON', 1.8, 620, 'A PERSON'),
    ('BUILDING', 3, 150, 'A 1-FLOOR HOUSE'),
    ('BUILDING', 6, 420, 'A 2-FLOOR HOUSE'),
]
rng = np.random.default_rng(1755)


def font(size):
    return ImageFont.truetype(FONT, size)


def y_of(m):
    return SEA_Y - m * PXM


def height(t):
    """Water run-up height in metres at time t (fast start, eases into the top)."""
    u = min(max(t / CLIMB, 0), 1)
    return H0 + (TOP_M - H0) * (1 - (1 - u) ** 1.6)


def t_of(m):
    u = 1 - (1 - (m - H0) / (TOP_M - H0)) ** (1 / 1.6)
    return u * CLIMB


def slope_x(m):
    """Left edge of the mountainside at height m (the slope leans right going up)."""
    return 740 + (m / 6) * 230 + 14 * math.sin(m * 1.3)


TREES = []
for _ in range(230):
    m = rng.uniform(0.3, 8.4)
    TREES.append((m, slope_x(m) + rng.uniform(6, 270 - m * 0.12), rng.uniform(16, 30)))
TREES.sort()
SNOW = [(rng.uniform(0, W), rng.uniform(0, 1), rng.uniform(1, 3)) for _ in range(40)]


def sky():
    g = np.linspace(0, 1, H)[:, None]
    top, bot = np.array([60, 140, 220]), np.array([190, 230, 250])
    col = top * (1 - g) + bot * g
    return Image.fromarray(np.repeat(col[:, None, :], W, 1).astype(np.uint8), 'RGB')


SKY = sky()


def draw_ruler(d, name, hm, x, sunk, hit):
    base, top = SEA_Y, y_of(hm)
    c = (70, 120, 170) if sunk else (245, 245, 250)
    o = (10, 20, 40)
    if name == 'LIBERTY':
        # pedestal about 47 m, statue to the torch tip at 93 m
        py = y_of(47)
        d.rectangle([x - 58, y_of(14), x + 58, base], fill=c, outline=o, width=3)
        d.polygon([(x - 44, y_of(14)), (x + 44, y_of(14)), (x + 34, py), (x - 34, py)], fill=c, outline=o)
        d.rectangle([x - 40, py - 14, x + 40, py], fill=c, outline=o, width=2)
        d.polygon([(x - 30, py - 14), (x + 30, py - 14), (x + 16, y_of(79)), (x - 16, y_of(79))], fill=(150, 200, 180), outline=o)
        d.ellipse([x - 13, y_of(85), x + 13, y_of(78)], fill=(150, 200, 180), outline=o)
        d.polygon([(x - 12, y_of(86)), (x - 6, y_of(89)), (x, y_of(86.5)), (x + 6, y_of(89)), (x + 12, y_of(86))], fill=(150, 200, 180))
        d.line([(x + 12, y_of(76)), (x + 22, y_of(90))], fill=(150, 200, 180), width=12)
        d.ellipse([x + 14, y_of(93.5), x + 32, y_of(90)], fill=YELLOW)
    elif name == 'PERSON':
        hp = base - top
        d.ellipse([x - hp * 0.08, top, x + hp * 0.08, top + hp * 0.16], fill=(240, 200, 160), outline=o, width=3)
        d.rectangle([x - hp * 0.11, top + hp * 0.16, x + hp * 0.11, top + hp * 0.55], fill=(60, 90, 160), outline=o, width=3)
        d.rectangle([x - hp * 0.09, top + hp * 0.55, x + hp * 0.09, base], fill=(50, 50, 60), outline=o, width=3)
    elif name == 'HOUSE':
        d.rectangle([x - 50, y_of(5.5), x + 50, base], fill=(200, 60, 50), outline=o, width=3)
        d.polygon([(x - 62, y_of(5.5)), (x + 62, y_of(5.5)), (x, top)], fill=(60, 60, 70), outline=o)
        d.rectangle([x - 12, base - 46, x + 12, base], fill=(90, 60, 40))
        d.rectangle([x - 40, y_of(4.5), x - 20, y_of(2.5)], fill=(250, 230, 150))
    elif name == 'PYRAMID':
        d.polygon([(x - 80, base), (x + 80, base), (x, top)], fill=c, outline=o)
    elif name == 'GOLDEN GATE':
        d.rectangle([x - 34, top, x - 20, base], fill=c, outline=o, width=2)
        d.rectangle([x + 20, top, x + 34, base], fill=c, outline=o, width=2)
        for k in range(5):
            yy = top + 30 + k * (base - top - 60) / 4
            d.rectangle([x - 34, yy, x + 34, yy + 14], fill=c, outline=o, width=2)
    elif name == 'BUILDING':
        d.rectangle([x - 105, top, x + 105, base], fill=c, outline=o, width=3)
        fh = 3 * PXM
        for k in range(int(round(hm / 3))):
            yb = base - k * fh
            d.line([(x - 105, yb), (x + 105, yb)], fill=o, width=2)
            for wx in (x - 60, x, x + 60):
                d.rectangle([wx - 20, yb - fh * 0.72, wx + 20, yb - fh * 0.3], fill=(120, 170, 220))
    elif name == 'PISA':
        lean = 0.09
        hpx = base - top
        pts = [(x - 46, base), (x + 46, base), (x + 46 + lean * hpx, top), (x - 46 + lean * hpx, top)]
        d.polygon(pts, fill=c, outline=o)
        for k in range(1, 8):
            yy = base - k * hpx / 8
            dx = lean * k * hpx / 8
            d.line([(x - 46 + dx, yy), (x + 46 + dx, yy)], fill=o, width=2)
            for j in range(-2, 3):
                d.line([(x + dx + j * 18, yy + 6), (x + dx + j * 18, yy + hpx / 8 - 6)], fill=(180, 175, 165), width=4)
    elif name == 'WASHINGTON':
        d.polygon([(x - 28, base), (x + 28, base), (x + 20, top + 40), (x - 20, top + 40)], fill=c, outline=o)
        d.polygon([(x - 20, top + 40), (x + 20, top + 40), (x, top)], fill=c, outline=o)
    elif name == 'EIFFEL':
        d.polygon([(x - 62, base), (x - 36, base), (x - 8, top + 60), (x - 5, top), (x + 5, top), (x + 8, top + 60),
                   (x + 36, base), (x + 62, base), (x + 14, top + 330), (x - 14, top + 330)], fill=c, outline=o)
        d.rectangle([x - 44, base - 150, x + 44, base - 132], fill=c, outline=o, width=2)
        d.rectangle([x - 24, top + 300, x + 24, top + 316], fill=c, outline=o, width=2)
    else:  # EMPIRE STATE
        d.rectangle([x - 52, top + 420, x + 52, base], fill=c, outline=o, width=3)
        d.rectangle([x - 40, top + 250, x + 40, top + 420], fill=c, outline=o, width=3)
        d.rectangle([x - 28, top + 140, x + 28, top + 250], fill=c, outline=o, width=3)
        d.rectangle([x - 14, top + 80, x + 14, top + 140], fill=c, outline=o, width=3)
        d.rectangle([x - 4, top, x + 4, top + 80], fill=c, outline=o)
    f = font(30)
    lab = f'{int(round(hm / 3))}-FLOOR HOUSE' if name == 'BUILDING' else name
    w = d.textlength(lab, font=f)
    col = YELLOW if hit else WHITE
    d.text((x - w / 2, top - 46 - (22 if name == 'LIBERTY' else 0)), lab, font=f, fill=col,
           stroke_width=3, stroke_fill=(0, 0, 0))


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
    wy = y_of(hm)                       # screen y of the water front
    img = SKY.copy()
    d = ImageDraw.Draw(img, 'RGBA')

    # far ridge
    # mountains and the glacier behind
    d.polygon([(0, SEA_Y), (0, 1000), (140, 880), (300, 1040), (470, 940), (640, 1180), (780, 1300), (780, SEA_Y)],
              fill=(70, 140, 80, 255))
    d.polygon([(0, SEA_Y), (0, 1560), (300, 1600), (560, 1660), (700, SEA_Y)], fill=(232, 220, 170, 255))
    # the mountainside on the right
    pts = [(slope_x(m), y_of(m)) for m in np.arange(0, 14, 0.2)]
    d.polygon(pts + [(W, y_of(14)), (W, SEA_Y)], fill=(74, 82, 70, 255))

    # trees: standing above the water front, stripped (bare rock streak) below it
    for m, x, s in TREES:
        y = y_of(m)
        if m > hm + 0.6:
            if m < 20:
                d.polygon([(x, y - s * 1.7), (x - s * 0.6, y), (x + s * 0.6, y)], fill=(28, 74, 44, 255))
        else:
            d.line([(x - s * 0.5, y), (x + s * 0.5, y - 3)], fill=(150, 132, 104, 255), width=4)

    # target line: visible from frame 0
    ty = y_of(TOP_M)
    for x in range(20, W - 10, 44):
        d.line([(x, ty), (x + 24, ty)], fill=RED + (255,), width=7)
    reached = t >= CLIMB
    f_t = font(46)
    d.text((34, ty - 64), 'IT STOPS HERE' if not reached else 'ABOUT 6 M', font=f_t, fill=RED if not reached else YELLOW,
           stroke_width=5, stroke_fill=(0, 0, 0))

    # rulers
    for name, rm, x, _ in RULERS:
        draw_ruler(d, name, rm, x, False, abs(tt - t_of(rm)) < 0.9 and hm >= rm)

    # water: the bay, and the surge climbing the slope
    wob = 6 * math.sin(t * 9)
    d.rectangle([0, SEA_Y - 6 + wob / 3, W, H], fill=(20, 140, 170, 255))
    surge = [(slope_x(0) - 150, SEA_Y)]
    for m in np.arange(0, hm + 0.1, 0.1):
        thick = 120 * (1 - m / (hm + 0.2)) ** 0.7 + 26
        surge.append((slope_x(m) - thick + 8 * math.sin(m / 19 + t * 14), y_of(m)))
    surge += [(slope_x(m) + 70 + 3 * m, y_of(m)) for m in np.arange(hm, -0.1, -0.1)]
    surge.append((W, SEA_Y))
    d.polygon(surge, fill=(40, 170, 210, 255))
    # foam at the front
    fx = slope_x(hm)
    for k in range(26):
        a = rng.uniform(-3.4, 0.3)
        r = rng.uniform(10, 34)
        ox, oy = fx - 20 + math.cos(a) * rng.uniform(0, 110), wy + math.sin(a) * rng.uniform(0, 70)
        d.ellipse([ox - r, oy - r, ox + r, oy + r], fill=(240, 250, 255, 230))
    # level line from the water front across the rulers
    d.line([(20, wy), (fx - 30, wy)], fill=(255, 255, 255, 230), width=5)
    d.polygon([(fx - 30, wy - 16), (fx - 30, wy + 16), (fx + 4, wy)], fill=(255, 255, 255, 255))
    # bay waves
    for k in range(7):
        yy = SEA_Y + 26 + k * 30
        ph = t * 5 + k
        d.line([(x, yy + 7 * math.sin(x / 60 + ph)) for x in range(0, W + 30, 30)], fill=(120, 190, 240, 170), width=4)

    # ---- text
    d = ImageDraw.Draw(img)
    text_c(d, 150, f'{hm:.1f} M', font(230), fill=YELLOW, stroke=10)
    d.rounded_rectangle([36, 40, 392, 112], 16, fill=RED)
    d.text((56, 48), 'UNREAL BUT TRUE', font=font(46), fill=WHITE)
    d.text((W - 36 - d.textlength('PORTUGAL · 1755', font=font(46)), 48), 'PORTUGAL · 1755', font=font(46), fill=WHITE,
           stroke_width=4, stroke_fill=(0, 0, 0))
    passed = [(t_of(rm), lab) for nm, rm, _, lab in RULERS if hm >= rm and nm != 'PERSON']
    if reached:
        s = 'TENS OF THOUSANDS DIED IN LISBON' if t >= LINE_AT[3] - 0.1 else 'AS HIGH AS A 2-FLOOR HOUSE'
        text_c(d, 430, s, fit(d, s, 76, 1010), fill=WHITE, stroke=8)
        if t >= TOTAL - 0.8:
            text_c(d, 520, 'WERE YOU RIGHT?', font(64), fill=YELLOW, stroke=7)
    elif passed and tt - passed[-1][0] < 1.5:
        tp, lab = passed[-1]
        pop = min(1, (tt - tp) / 0.12)
        s = 'PAST ' + lab
        f = fit(d, s, int(58 + 20 * pop), 1010)
        text_c(d, 440, s, f, fill=(130, 240, 150), stroke=8)
    elif tt < 2.3:
        text_c(d, 430, 'GUESS: HOW HIGH DID THE SEA CLIMB?', fit(d, 'GUESS: HOW HIGH DID THE SEA CLIMB?', 70, 1010),
               stroke=8)
    else:
        text_c(d, 440, 'A REAL WAVE. LISBON.', font(64), stroke=8)
    return img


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
    print('wrote', out, 'beats', [round(t_of(r[1]), 2) for r in RULERS if 2 <= r[1] <= TOP_M], 'total', TOTAL)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == '--still':
        for s in map(float, sys.argv[3:]):
            frame(s).save(f'{sys.argv[1]}_{s:05.2f}.png')
    else:
        main()
