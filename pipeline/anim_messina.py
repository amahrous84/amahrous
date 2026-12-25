#!/usr/bin/env python3
"""Code-rendered Short: the 1908 Messina earthquake, Sicily, about 90% of the city's buildings destroyed.

One event, one growing measurement: a front-on skyline of Messina shaking, buildings falling
one by one, and a "% destroyed" counter with a bar whose red stop line (90%) shows from frame 0.
After the climb a tsunami rises at the harbour.

Facts (two sources each, see the spec description):
  28 December 1908, 5:20 am (Wikipedia, EBSCO). At least 91% of Messina's structures
  destroyed or irreparably damaged (Wikipedia); 90% of buildings damaged (SciAm blog); 95% in
  the area (EBSCO). Tsunami about 10 minutes later (Wikipedia, SciAm 8-10, EBSCO), up to 12 m
  (Wikipedia, SRL 2009; SciAm says 8 m). Deaths: 60,000 to more than 100,000 (SRL 2009);
  about 120,000 (Wikipedia); 100,000 to 200,000 (EBSCO).

Usage: python3 pipeline/anim_messina.py out.mp4 [audio_dir]
       python3 pipeline/anim_messina.py prefix --still 0 0.5 1 2
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(ROOT, 'fonts', 'Anton-Regular.ttf')
TOP = 90
CLIMB = float(os.environ.get('CLIMB', '9'))
TOTAL = float(os.environ.get('TOTAL', '19'))
LINE_AT = [float(x) for x in os.environ.get('LINE_AT', '0.1,4.5,9,13').split(',')]
P0 = 3
YELLOW, RED, WHITE = (255, 225, 90), (230, 40, 40), (255, 255, 255)
GROUND = 1560
rng = np.random.default_rng(1908)

BUILD = []   # (row, x, w, h, colour, order)
for row, (y0, scale, n) in enumerate([(GROUND - 150, 0.62, 12), (GROUND - 70, 0.8, 10), (GROUND, 1.0, 8)]):
    xs = np.linspace(-20, W + 20, n + 1)
    for k in range(n):
        w = (xs[k + 1] - xs[k]) * rng.uniform(0.78, 0.95)
        x = (xs[k] + xs[k + 1]) / 2 + rng.uniform(-10, 10)
        h = rng.uniform(430, 830) * scale
        base = [(232, 214, 178), (222, 190, 150), (240, 228, 200), (214, 170, 130), (236, 205, 165)][int(rng.integers(0, 5))]
        shade = 1 - 0.18 * (2 - row)
        col = tuple(int(c * shade + 60 * (1 - shade)) for c in base)
        BUILD.append([row, y0, x, w, h, col, 0.0])
N = len(BUILD)
order = rng.permutation(N)
SURVIVE = set(order[:int(round(N * 0.10))])  # about 10% left standing
FALL = [i for i in order if i not in SURVIVE]
# when each building starts to fall: spread through the climb, first one at t=0
for j, i in enumerate(FALL):
    BUILD[i][6] = -0.2 + (CLIMB - 0.2) * (1 - (1 - j / (len(FALL) - 1)) ** 0.75)


def font(size):
    return ImageFont.truetype(FONT, size)


def pct(t):
    fallen = sum(1 for b in BUILD if b[6] < 1e8 and t >= b[6] + 0.3 and BUILD.index(b) not in SURVIVE)
    return fallen


def text_c(d, y, s, f, fill=WHITE, stroke=7, cx=W / 2):
    w = d.textlength(s, font=f)
    d.text((cx - w / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))


def fit(d, s, size, maxw):
    f = font(size)
    while d.textlength(s, font=f) > maxw and size > 30:
        size -= 4
        f = font(size)
    return f


def sky():
    g = np.linspace(0, 1, H)[:, None]
    col = np.array([95, 120, 185]) * (1 - g) + np.array([250, 190, 140]) * g   # dawn
    return Image.fromarray(np.repeat(col[:, None, :], W, 1).astype(np.uint8), 'RGB')


SKY = sky()


def frame(t):
    img = SKY.copy()
    d = ImageDraw.Draw(img, 'RGBA')
    shaking = t < CLIMB + 0.3
    sx = (9 * math.sin(t * 43) + 5 * math.sin(t * 71)) if shaking else 0
    sy = (4 * math.sin(t * 57)) if shaking else 0
    # hills of Messina behind
    d.polygon([(0, GROUND - 560), (180, GROUND - 760), (420, GROUND - 660), (650, GROUND - 820), (880, GROUND - 700), (W, GROUND - 780), (W, GROUND), (0, GROUND)], fill=(120, 130, 95, 255))
    dust = []
    for i, (row, y0, x, w, h, col, tf) in enumerate(BUILD):
        x += sx * (0.5 + 0.25 * row); y0 += sy
        if i in SURVIVE or t < tf:
            lean = 0
            hh = h
        else:
            u = min((t - tf) / 0.55, 1)
            hh = h * (1 - 0.8 * u ** 1.5)
            lean = 0.25 * u * (1 if i % 2 else -1)
            if u < 1 or t - tf < 1.6:
                dust.append((x, y0 - hh * 0.4, w, min((t - tf) / 1.6, 1)))
        top = y0 - hh
        if hh < h * 0.95 and not (i in SURVIVE):
            # rubble pile
            pts = [(x - w / 2, y0), (x - w * 0.4 + lean * 80, top + 20), (x - w * 0.1 + lean * 120, top), (x + w * 0.2 + lean * 90, top + 30), (x + w / 2, y0)]
            d.polygon(pts, fill=tuple(int(c * 0.8) for c in col) + (255,), outline=(70, 55, 45, 255))
            for k in range(5):
                bx = x + (k - 2) * w * 0.18
                d.rectangle([bx - 8, y0 - 14 - (k % 3) * 9, bx + 10, y0 - 2 - (k % 3) * 9], fill=(150, 110, 80, 255))
        else:
            d.rectangle([x - w / 2, top, x + w / 2, y0], fill=col + (255,), outline=(70, 55, 45, 255), width=3)
            d.polygon([(x - w / 2 - 6, top), (x + w / 2 + 6, top), (x + w / 2, top - 14), (x - w / 2, top - 14)], fill=(170, 80, 60, 255))
            fl = max(2, int(hh / 60))
            for f_ in range(fl):
                yy = y0 - 30 - f_ * (hh - 40) / fl
                for c_ in range(max(2, int(w / 46))):
                    wx = x - w / 2 + 18 + c_ * (w - 36) / max(1, int(w / 46) - 1)
                    d.rectangle([wx - 7, yy - 20, wx + 7, yy], fill=(70, 80, 110, 255))
    for x, y, w, u in dust:
        r = w * (0.4 + 0.8 * u)
        d.ellipse([x - r, y - r * 0.7, x + r, y + r * 0.7], fill=(200, 185, 160, int(170 * (1 - u))))
    # harbour and the tsunami after the climb
    wl = 0
    if t > CLIMB + 0.6:
        wl = min((t - CLIMB - 0.6) / 2.5, 1) * 150
    sea_y = GROUND + 10 - wl
    surf = [(x, sea_y + 10 * math.sin(x / 60 + t * 6)) for x in range(-20, W + 40, 20)]
    d.polygon(surf + [(W + 40, H), (-20, H)], fill=(40, 120, 170, 235))
    d.line(surf, fill=(235, 245, 255, 255), width=8)

    # bar with the stop line
    p = pct(t) / N * 100 * (90 / (len(FALL) / N * 100))
    p = min(max(p, P0 if t < 0.5 else p), TOP)
    if t >= CLIMB:
        p = TOP
    bx0, bx1, by = 70, 1010, 1660 if wl < 60 else 1660 - wl
    by = 1680
    d.rounded_rectangle([bx0, by, bx1, by + 56], 18, fill=(20, 25, 35, 220), outline=WHITE + (255,), width=4)
    d.rounded_rectangle([bx0 + 6, by + 6, bx0 + 6 + (bx1 - bx0 - 12) * p / 100, by + 50], 14, fill=(240, 110, 50, 255))
    mx = bx0 + 6 + (bx1 - bx0 - 12) * TOP / 100
    d.line([(mx, by - 30), (mx, by + 86)], fill=RED + (255,), width=8)
    reached = t >= CLIMB
    d = ImageDraw.Draw(img)
    lab = 'IT STOPS HERE' if not reached else '90%'
    f = font(42)
    d.text((mx - d.textlength(lab, font=f) + 30, by - 84), lab, font=f, fill=RED if not reached else YELLOW, stroke_width=5, stroke_fill=(0, 0, 0))
    d.text((bx0, by + 66), 'BUILDINGS DESTROYED', font=font(40), fill=WHITE, stroke_width=4, stroke_fill=(0, 0, 0))

    # ---- text
    text_c(d, 150, f'{int(round(p))}%', font(240), fill=YELLOW, stroke=10)
    d.rounded_rectangle([36, 40, 392, 112], 16, fill=RED)
    d.text((56, 48), 'UNREAL BUT TRUE', font=font(46), fill=WHITE)
    tag = 'ITALY · 1908'
    d.text((W - 36 - d.textlength(tag, font=font(46)), 48), tag, font=font(46), fill=WHITE, stroke_width=4, stroke_fill=(0, 0, 0))
    if reached:
        if t >= LINE_AT[3] - 0.1:
            cap = '60,000 TO 120,000 PEOPLE DIED'
        elif t >= LINE_AT[2] + 1.9:
            cap = 'THEN A TSUNAMI UP TO 12 M HIT'
        else:
            cap = 'OF MESSINA\'S BUILDINGS'
        text_c(d, 440, cap, fit(d, cap, 76, 1010), stroke=8)
        if t >= TOTAL - 0.8:
            text_c(d, 525, 'WERE YOU RIGHT?', font(64), fill=YELLOW, stroke=7)
    elif t < 2.3:
        cap = 'GUESS: HOW MUCH OF THE CITY FELL?'
        text_c(d, 440, cap, fit(d, cap, 70, 1010), stroke=8)
    elif 50 <= p < 62:
        cap = 'HALF THE CITY IS DOWN'
        text_c(d, 450, cap, fit(d, cap, 72, 1010), fill=(130, 240, 150), stroke=8)
    elif p < 50:
        cap = 'THE SHAKING LASTED ABOUT 37 SECONDS'
        text_c(d, 450, cap, fit(d, cap, 64, 1010), stroke=8)
    else:
        cap = 'MESSINA, SICILY, 5:20 AM'
        text_c(d, 450, cap, fit(d, cap, 64, 1010), stroke=8)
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
    print('wrote', out, 'total', TOTAL)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == '--still':
        for s in map(float, sys.argv[3:]):
            frame(s).save(f'{sys.argv[1]}_{s:05.2f}.png')
    else:
        main()
