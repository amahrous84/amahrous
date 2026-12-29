#!/usr/bin/env python3
"""Code-rendered Short: the 1952 Kamchatka tsunami at Severo-Kurilsk (Kuril Islands, USSR).
Front-on town view in late autumn: the second wave rises over the wooden town to at least 12 m,
while people who fled watch from the hill behind.

One event, one growing measurement: water surging up a mountainside, with landmark
silhouettes as rulers. Follows pipeline/FORMAT.md: action in frame 0, no title card,
target line visible from the start, guess prompt in the first 2 s, a beat about every
second, payoff number at the end, short enough to loop.

Facts (two sources each, see the spec description):
  5 November 1952, about 05:00 local, Mw 8.8-9.0 quake off Kamchatka. Residents fled to the
  hills; about 45 minutes later a wave came; many went home and were killed by the second, larger
  wave, "some 12 metres high" (The Conversation / PreventionWeb), 15-18 m (Wikipedia). 2,336 died
  of about 6,000 (both); the Soviet press never reported it (The Conversation).

Usage: python3 pipeline/anim_kamchatka.py out.mp4 [audio_dir]
       python3 pipeline/anim_kamchatka.py prefix --still 0 0.5 1 2
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(ROOT, 'fonts', 'Anton-Regular.ttf')
TOP_M = 12
CLIMB = float(os.environ.get('CLIMB', '10.5'))
TOTAL = float(os.environ.get('TOTAL', '18.6'))
LINE_AT = [float(x) for x in os.environ.get('LINE_AT', '0.1,5.1,10.5,14.9').split(',')]
H0 = 1.5               # water height in frame 0 (already moving)
SEA_Y = 1800           # screen y of sea level
PXM = 88.0             # pixels per metre
YELLOW, RED, WHITE = (255, 225, 90), (230, 40, 40), (255, 255, 255)
RULERS = [  # name, height m, x centre, label
    ('HOUSE', 4, 175, 'A 1-FLOOR HOUSE'),
    ('HOUSE', 7, 520, 'A 2-FLOOR HOUSE'),
    ('BUILDING', 9, 865, 'A 3-FLOOR BUILDING'),
]
rng = np.random.default_rng(1952)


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
    top, bot = np.array([110, 140, 185]), np.array([225, 225, 230])
    col = top * (1 - g) + bot * g
    return Image.fromarray(np.repeat(col[:, None, :], W, 1).astype(np.uint8), 'RGB')


SKY = sky()
DEBRIS = [(rng.uniform(30, W - 30), rng.uniform(0, 6.28), rng.integers(0, 3), rng.uniform(0.8, 1.3)) for _ in range(9)]
SMALL = [(x, rng.uniform(3, 5.5), [(200, 70, 60), (90, 120, 160), (220, 200, 150)][int(rng.integers(0, 3))]) for x in range(-20, W + 60, 120)]


def draw_house(d, x, hm, o):
    base, top = SEA_Y, y_of(hm)
    eave = y_of(hm * 0.72)
    d.rectangle([x - 130, eave, x + 130, base], fill=(170, 120, 80), outline=o, width=3)
    d.polygon([(x - 150, eave), (x + 150, eave), (x, top)], fill=(90, 70, 60), outline=o)
    for k in range(max(1, int(hm / 3.5))):
        yb = base - k * 3 * PXM
        for wx in (x - 50, x + 50):
            d.rectangle([wx - 20, yb - 3 * PXM * 0.75, wx + 20, yb - 3 * PXM * 0.3], fill=(250, 230, 150), outline=o)


def draw_block(d, x, hm, o, half):
    base, top = SEA_Y, y_of(hm)
    d.rectangle([x - half, top, x + half, base], fill=(235, 235, 240), outline=o, width=3)
    fh = 3 * PXM
    n = int(round(hm / 3))
    for k in range(n):
        yb = base - k * fh
        d.line([(x - half, yb), (x + half, yb)], fill=o, width=2)
        for j in range(-2, 3):
            wx = x + j * half * 0.38
            d.rectangle([wx - 14, yb - fh * 0.75, wx + 14, yb - fh * 0.3], fill=(120, 170, 220))
    d.rectangle([x - half - 8, top - 10, x + half + 8, top], fill=(150, 150, 160), outline=o)


def label(d, x, hm, lab, hit):
    f = font(34)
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
    # hills behind the harbour town
    d.polygon([(0, SEA_Y), (0, 780), (200, 700), (420, 760), (640, 650), (860, 720), (W, 680), (W, SEA_Y)],
              fill=(95, 110, 95, 255))
    d.polygon([(560, 690), (640, 650), (720, 690), (680, 700), (640, 680), (600, 700)], fill=(245, 248, 252, 255))
    for k in range(9):
        px = 600 + k * 18
        py = 700 + 6 * math.sin(k)
        d.ellipse([px - 5, py - 22, px + 5, py - 12], fill=(30, 30, 40, 255))
        d.rectangle([px - 4, py - 12, px + 4, py + 6], fill=(30, 30, 40, 255))
    d.text((400, 600), 'PEOPLE WHO STAYED ON THE HILL', font=font(40), fill=WHITE, stroke_width=3, stroke_fill=(0, 0, 0))
    # small houses in the back row
    for x, hh, c in SMALL:
        d.rectangle([x - 46, y_of(hh), x + 46, SEA_Y], fill=c + (255,), outline=o)
        d.polygon([(x - 54, y_of(hh)), (x + 54, y_of(hh)), (x, y_of(hh + 2.5))], fill=(60, 60, 70, 255))
    # the rulers
    draw_house(d, 175, 4, o)
    draw_house(d, 520, 7, o)
    draw_block(d, 865, 9, o, 150)
    # power pole
    d.rectangle([345, y_of(8), 355, SEA_Y], fill=(70, 55, 45, 255))
    d.line([(318, y_of(7.5)), (382, y_of(7.5))], fill=(70, 55, 45, 255), width=6)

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
    d.text((30, ty - 80), 'IT STOPS HERE' if not reached else f'{TOP_M}+ M', font=font(50),
           fill=RED if not reached else YELLOW, stroke_width=5, stroke_fill=(0, 0, 0))
    # level arrow on the left edge
    d.polygon([(0, wy - 20), (0, wy + 20), (36, wy)], fill=WHITE)

    # ---- text
    text_c(d, 150, f'{hm:,.0f} M' if not reached else f'{TOP_M}+ M', font(230), fill=YELLOW, stroke=10)
    d.rounded_rectangle([36, 40, 392, 112], 16, fill=RED)
    d.text((56, 48), 'UNREAL BUT TRUE', font=font(46), fill=WHITE)
    tag = 'USSR · 1952'
    d.text((W - 36 - d.textlength(tag, font=font(46)), 48), tag, font=font(46), fill=WHITE, stroke_width=4, stroke_fill=(0, 0, 0))
    passed = [(t_of(rm), lab) for nm, rm, _, lab in RULERS if hm >= rm]
    if reached:
        s = '2,336 PEOPLE DIED' if t >= LINE_AT[-1] - 0.1 else 'THE SECOND WAVE: AT LEAST 12 M'
        text_c(d, 430, s, fit(d, s, 76, 1010), fill=WHITE, stroke=8)
        if t >= LINE_AT[-1] + 2.4:
            s2 = 'THE SOVIET PRESS NEVER REPORTED IT'
            text_c(d, 520, s2, fit(d, s2, 52, 1010), fill=(220, 220, 220), stroke=6)
        if t >= TOTAL - 0.8:
            text_c(d, 600, 'WERE YOU RIGHT?', font(64), fill=YELLOW, stroke=7)
    elif tt < 2.3:
        s = 'GUESS: HOW HIGH DID THE WAVE GET?'
        text_c(d, 430, s, fit(d, s, 70, 1010), stroke=8)
    elif passed and tt - passed[-1][0] < 1.5:
        tp, lab = passed[-1]
        pop = min(1, (tt - tp) / 0.12)
        s = 'OVER ' + lab
        text_c(d, 440, s, fit(d, s, int(58 + 20 * pop), 1010), fill=(130, 240, 150), stroke=8)
    else:
        s = 'PEOPLE HAD COME BACK HOME'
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
