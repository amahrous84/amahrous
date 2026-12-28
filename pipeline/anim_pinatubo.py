#!/usr/bin/env python3
"""Code-rendered Short: the 15 June 1991 Mount Pinatubo eruption, Philippines.
Side view to scale: the ash column rises from the volcano past Everest, a cruising airliner
and Concorde to about 40 km, with the 40 km line visible from frame 0.

Facts (two sources each, see the spec description):
  Ash column about 40 km high (USGS Volcano Hazards ash page "more than 40 km"; USGS
  "Remembering Mount Pinatubo 25 years ago" 28 miles / 40 km; Wikipedia). Typhoon Yunya hit at
  the same time. 847 deaths, most from roofs collapsing under wet ash (USGS ash page; USGS 2016
  article "more than 840"). Everest 8.85 km, airliners cruise about 10-12 km, Concorde about 18 km.

Usage: python3 pipeline/anim_pinatubo.py out.mp4 [audio_dir]
       python3 pipeline/anim_pinatubo.py prefix --still 0 0.5 1 2
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(ROOT, 'fonts', 'Anton-Regular.ttf')
TOP_KM = 40
H0 = 6.0
CLIMB = float(os.environ.get('CLIMB', '9'))
TOTAL = float(os.environ.get('TOTAL', '19'))
LINE_AT = [float(x) for x in os.environ.get('LINE_AT', '0.1,9,13.5').split(',')]
GROUND = 1840
PXK = 30.0  # pixels per km
YELLOW, RED, WHITE = (255, 225, 90), (230, 40, 40), (255, 255, 255)
RULERS = [(8.8, 'MOUNT EVEREST'), (11, 'A PASSENGER JET'), (18, 'CONCORDE')]
rng = np.random.default_rng(1991)
PUFFS = [(rng.uniform(-1, 1), rng.uniform(0, 1), rng.uniform(0.7, 1.3), rng.uniform(0, 6.28)) for _ in range(70)]


def font(size):
    return ImageFont.truetype(FONT, size)


def y_of(km):
    return GROUND - km * PXK


def height(t):
    u = min(max(t / CLIMB, 0), 1)
    return H0 + (TOP_KM - H0) * u ** 1.3


def t_of(km):
    return ((km - H0) / (TOP_KM - H0)) ** (1 / 1.3) * CLIMB


def sky():
    g = np.linspace(0, 1, H)[:, None]
    top, bot = np.array([25, 60, 140]), np.array([150, 200, 240])
    col = top * (1 - g) + bot * g
    return Image.fromarray(np.repeat(col[:, None, :], W, 1).astype(np.uint8), 'RGB')


SKY = sky()
VX = 330  # volcano vent x


def text_c(d, y, s, f, fill=WHITE, stroke=7, cx=W / 2):
    w = d.textlength(s, font=f)
    d.text((cx - w / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))


def fit(d, s, size, maxw):
    f = font(size)
    while d.textlength(s, font=f) > maxw and size > 30:
        size -= 4
        f = font(size)
    return f


def jet(d, x, y, s, o):
    d.polygon([(x - 60 * s, y), (x + 60 * s, y - 4 * s), (x + 70 * s, y + 4 * s), (x - 55 * s, y + 10 * s)], fill=(245, 245, 250), outline=o)
    d.polygon([(x - 5 * s, y + 2 * s), (x + 20 * s, y + 2 * s), (x - 20 * s, y + 28 * s)], fill=(210, 215, 225), outline=o)
    d.polygon([(x - 55 * s, y + 2 * s), (x - 42 * s, y + 2 * s), (x - 62 * s, y - 22 * s)], fill=(210, 60, 60), outline=o)


def concorde(d, x, y, s, o):
    d.polygon([(x - 80 * s, y + 2 * s), (x + 80 * s, y - 2 * s), (x + 95 * s, y + 3 * s), (x - 70 * s, y + 9 * s)], fill=(245, 245, 250), outline=o)
    d.polygon([(x - 50 * s, y + 6 * s), (x + 30 * s, y + 4 * s), (x - 60 * s, y + 26 * s)], fill=(215, 220, 230), outline=o)
    d.polygon([(x - 70 * s, y + 2 * s), (x - 58 * s, y + 2 * s), (x - 74 * s, y - 22 * s)], fill=(215, 220, 230), outline=o)


def frame(t):
    tt = min(t, CLIMB)
    km = height(tt)
    reached = t >= CLIMB
    img = SKY.copy().convert('RGBA')
    d = ImageDraw.Draw(img, 'RGBA')
    o = (20, 25, 40)
    # Everest silhouette on the right, to scale
    ex = 860
    d.polygon([(560, GROUND), (720, y_of(5.5)), (790, y_of(7.2)), (ex, y_of(8.85)), (930, y_of(7.0)), (1000, y_of(6.2)), (W + 40, y_of(3)), (W + 40, GROUND)],
              fill=(120, 130, 150))
    d.polygon([(790, y_of(7.2)), (ex, y_of(8.85)), (930, y_of(7.0)), (890, y_of(7.4)), (850, y_of(7.0))], fill=(245, 248, 252))
    # Pinatubo (about 1.7 km before 1991) on the left
    d.polygon([(-40, GROUND), (180, y_of(1.2)), (VX - 40, y_of(1.6)), (VX + 40, y_of(1.6)), (480, y_of(1.2)), (700, GROUND)], fill=(90, 80, 70))
    d.rectangle([0, GROUND, W, H], fill=(70, 110, 70))
    # aircraft at their heights
    jet(d, 700, y_of(11) - 14, 1.8, o)
    concorde(d, 700, y_of(18) - 10, 1.8, o)
    # km scale on the left edge
    for k in range(0, TOP_KM + 1, 5):
        y = y_of(k)
        d.line([(0, y), (28 if k % 10 else 44, y)], fill=WHITE, width=4)
        if k % 10 == 0 and k:
            d.text((52, y - 22), f'{k} KM', font=font(34), fill=WHITE, stroke_width=3, stroke_fill=(0, 0, 0))
    # target line from frame 0
    ty = y_of(TOP_KM)
    for x in range(20, W - 10, 44):
        d.line([(x, ty), (x + 24, ty)], fill=RED, width=7)
    # the ash column: a widening stem of puffs with an umbrella cap at the top
    col = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    dc = ImageDraw.Draw(col)
    top = y_of(km)
    base = y_of(1.6)
    for a, b, s, ph in PUFFS:
        y = base + (top - base) * b
        wid = 40 + 180 * b + 30 * math.sin(t * 2 + ph)
        x = VX + a * wid * 0.6 + 12 * math.sin(t * 3 + ph)
        r = (60 + 80 * b) * s
        g = int(95 + 70 * b + 20 * math.sin(ph))
        dc.ellipse([x - r, y - r, x + r, y + r], fill=(g, g - 6, g - 14, 240))
    capw = 120 + 380 * (km / TOP_KM)
    for k in range(12):
        x = VX + (k - 5.5) / 5.5 * capw + 15 * math.sin(t * 2 + k)
        r = 70 + 25 * math.sin(k * 1.3 + t * 3)
        dc.ellipse([x - r, top - r * 0.9, x + r, top + r * 0.7], fill=(175, 168, 158, 250))
    # glowing vent
    dc.ellipse([VX - 50, base - 30, VX + 50, base + 20], fill=(255, 120, 40, 255))
    img = Image.alpha_composite(img, col)
    d = ImageDraw.Draw(img)
    for rk, lab in RULERS:
        hit = km >= rk and abs(tt - t_of(rk)) < 0.9
        x = 1050 - d.textlength(lab, font=font(48))
        d.text((x, y_of(rk) - 80 if rk != 8.8 else y_of(rk) + 10), lab, font=font(48), fill=YELLOW if hit else WHITE,
               stroke_width=4, stroke_fill=(0, 0, 0))
    d.text((W - 30 - d.textlength('40 KM', font=font(50)), ty - 70) if reached else (W - 30 - d.textlength('IT STOPS HERE', font=font(50)), ty - 70),
           '40 KM' if reached else 'IT STOPS HERE', font=font(50), fill=YELLOW if reached else RED, stroke_width=5, stroke_fill=(0, 0, 0))
    d.text((VX - 150, GROUND + 14), 'MOUNT PINATUBO', font=font(40), fill=WHITE, stroke_width=4, stroke_fill=(0, 0, 0))
    # ---- text
    text_c(d, 120, f'{km:,.0f} KM', font(210), fill=YELLOW, stroke=10)
    d.rounded_rectangle([36, 30, 392, 102], 16, fill=RED)
    d.text((56, 38), 'UNREAL BUT TRUE', font=font(46), fill=WHITE)
    tag = 'PHILIPPINES · 1991'
    d.text((W - 36 - d.textlength(tag, font=font(42)), 40), tag, font=font(42), fill=WHITE, stroke_width=4, stroke_fill=(0, 0, 0))
    passed = [(t_of(rk), lab) for rk, lab in RULERS if km >= rk]
    cy = 350
    if reached:
        s = 'MORE THAN 840 PEOPLE DIED' if t >= LINE_AT[-1] - 0.1 else 'ABOUT 4 TIMES HIGHER THAN JETS FLY'
        text_c(d, cy, s, fit(d, s, 72, 1010), stroke=8)
        if t >= LINE_AT[-1] + 2.2:
            s2 = 'MOSTLY FROM ROOFS COLLAPSING UNDER WET ASH'
            text_c(d, cy + 90, s2, fit(d, s2, 50, 1010), fill=(220, 220, 220), stroke=6)
        if t >= TOTAL - 0.9:
            text_c(d, cy + 160, 'WERE YOU RIGHT?', font(64), fill=YELLOW, stroke=7)
    elif tt < 2.2:
        s = 'GUESS: HOW HIGH DID THE ASH GO?'
        text_c(d, cy, s, fit(d, s, 70, 1010), stroke=8)
    elif passed and tt - passed[-1][0] < 1.5:
        tp, lab = passed[-1]
        pop = min(1, (tt - tp) / 0.12)
        s = 'HIGHER THAN ' + lab
        text_c(d, cy, s, fit(d, s, int(58 + 18 * pop), 1010), fill=(130, 240, 150), stroke=8)
    elif tt < 2.3:
        s = 'GUESS: HOW HIGH DID THE ASH GO?'
        text_c(d, cy, s, fit(d, s, 70, 1010), stroke=8)
    else:
        caps = ['INTO THE STRATOSPHERE', 'A TYPHOON HIT AT THE SAME TIME', 'STILL RISING']
        s = caps[int((tt - 5.3) / 1.2) % 3] if tt > 5.3 else 'STILL RISING'
        text_c(d, cy, s, fit(d, s, 64, 1010), stroke=8)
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
    print('wrote', out, 'beats', [round(t_of(r[0]), 2) for r in RULERS], 'total', TOTAL)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == '--still':
        for s in map(float, sys.argv[3:]):
            frame(s).save(f'{sys.argv[1]}_{s:05.2f}.png')
    else:
        main()
