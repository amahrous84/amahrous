#!/usr/bin/env python3
"""Code-rendered Short: the Great Molasses Flood, Boston, 15 January 1919.

One event, one growing measurement: side view of a North End street. A brown wave about
7.6 m (25 ft) high rolls down the street while a speed counter climbs to 56 km/h (35 mph).
A speed bar at the top shows Usain Bolt's top speed (44.7 km/h) as the red target from frame 0.

Wave height to scale; the speed build-up is a dramatisation (the wave was fast from the start).
Facts and sources: see the publish entry.

Usage: python3 pipeline/anim_molasses.py out.mp4 [audio_dir]
       python3 pipeline/anim_molasses.py prefix --still 0 0.5 1 2
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(ROOT, 'fonts', 'Anton-Regular.ttf')
VMAX, BOLT = 56.0, 44.7
WAVE_M = 7.6
CLIMB = float(os.environ.get('CLIMB', '14.0'))
TOTAL = float(os.environ.get('TOTAL', '19.8'))
LINE_AT = [float(x) for x in os.environ.get('LINE_AT', '0.1,4.0,11.1,15.0').split(',')]
END_Q = TOTAL - 0.7
YELLOW, RED, WHITE, GREEN = (255, 225, 90), (235, 45, 45), (255, 255, 255), (130, 240, 150)
MOL, MOL_D, MOL_L = (92, 48, 18), (60, 30, 10), (150, 85, 35)
GROUND = 1790
PXM = 75.0
rng = np.random.default_rng(1919)


def font(size):
    return ImageFont.truetype(FONT, size)


def speed(t):
    u = min(max(t / CLIMB, 0), 1)
    return VMAX * (0.25 + 0.75 * u ** 1.3)


def t_of_speed(v):
    return ((v / VMAX - 0.25) / 0.75) ** (1 / 1.3) * CLIMB


def front_x(t):
    u = min(max(t / CLIMB, 0), 1)
    return 240 + 1000 * u


def y_of(m):
    return GROUND - m * PXM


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
    top, bot = np.array([80, 140, 210]), np.array([200, 225, 240])
    col = top * (1 - g) + bot * g
    return Image.fromarray(np.repeat(col[:, None, :], W, 1).astype(np.uint8), 'RGB')


SKY = sky()
# background buildings (x0, x1, height m, colour)
BLDG = [(0, 230, 14, (150, 70, 55)), (230, 470, 12, (170, 95, 70)), (470, 700, 15, (140, 75, 60)),
        (700, 900, 11, (175, 110, 80)), (900, 1080, 13, (150, 80, 62))]
# things in the street ahead, swallowed one by one: (x, kind)
PROPS = [(430, 'lamp'), (560, 'cart'), (700, 'lamp'), (840, 'house'), (1010, 'lamp')]


def draw_prop(d, x, kind, gone):
    if gone:
        return
    if kind == 'lamp':
        d.rectangle([x - 5, y_of(4.2), x + 5, GROUND], fill=(30, 30, 35))
        d.rectangle([x - 16, y_of(4.6), x + 16, y_of(4.1)], fill=(255, 230, 150), outline=(30, 30, 35), width=3)
    elif kind == 'cart':
        d.rectangle([x - 60, y_of(1.6), x + 60, y_of(0.7)], fill=(120, 80, 40), outline=(40, 25, 10), width=3)
        for wx in (x - 40, x + 40):
            d.ellipse([wx - 26, GROUND - 52, wx + 26, GROUND], outline=(40, 25, 10), width=6)
    else:  # two-storey house, about 7 m
        top = y_of(7.0)
        d.rectangle([x - 80, top + 70, x + 80, GROUND], fill=(235, 225, 205), outline=(60, 50, 40), width=3)
        d.polygon([(x - 92, top + 72), (x + 92, top + 72), (x, top)], fill=(90, 90, 100), outline=(40, 40, 50))
        for wx in (x - 40, x + 40):
            for wy in (top + 110, top + 250):
                d.rectangle([wx - 18, wy, wx + 18, wy + 50], fill=(120, 170, 220), outline=(60, 50, 40))
        d.rectangle([x - 18, GROUND - 90, x + 18, GROUND], fill=(110, 70, 40))
        d.text((x - 70, top - 54), 'HOUSE 7 M', font=font(40), fill=WHITE, stroke_width=5, stroke_fill=(0, 0, 0))


def frame(t):
    tt = min(t, CLIMB)
    v = speed(tt)
    fx = front_x(tt) if t < CLIMB else front_x(CLIMB) + 40 * (t - CLIMB)
    done = t >= CLIMB
    img = SKY.copy()
    d = ImageDraw.Draw(img, 'RGBA')
    for x0, x1, hm, c in BLDG:
        top = y_of(hm)
        d.rectangle([x0, top, x1, GROUND], fill=c + (255,), outline=(70, 35, 25, 255), width=3)
        for wy in np.arange(top + 40, GROUND - 120, 150):
            for wx in np.arange(x0 + 30, x1 - 40, 70):
                d.rectangle([wx, wy, wx + 34, wy + 70], fill=(60, 80, 110, 255))
        d.rectangle([x0, top - 16, x1, top], fill=(90, 50, 40, 255))
    # elevated railway across the street
    d.rectangle([0, y_of(6.2), W, y_of(5.6)], fill=(60, 70, 60, 255))
    for px in range(60, W, 220):
        d.rectangle([px - 10, y_of(5.6), px + 10, GROUND], fill=(60, 70, 60, 255))
    d.rectangle([0, GROUND, W, H], fill=(120, 115, 105, 255))
    for x in range(0, W, 80):
        d.rectangle([x + 4, GROUND + 10, x + 74, GROUND + 40], fill=(140, 135, 125, 255))

    for x, kind in PROPS:
        draw_prop(d, x, kind, fx > x + 60)

    # the molasses wave: tall front, long body behind
    pts = [(-20, GROUND)]
    for x in np.arange(-20, fx - 120, 20):
        hm = WAVE_M * (0.55 + 0.35 * (x / max(fx, 1))) + 0.25 * math.sin(x / 40 + t * 6)
        pts.append((x, y_of(hm)))
    crest = y_of(WAVE_M)
    pts += [(fx - 120, crest + 30), (fx - 60, crest - 10), (fx, crest + 20), (fx + 50, crest + 110),
            (fx + 30, crest + 200), (fx + 80, GROUND - 120), (fx + 140, GROUND)]
    d.polygon(pts, fill=MOL + (255,))
    d.line(pts[1:-1], fill=MOL_L + (255,), width=8)
    # curl and drips
    d.ellipse([fx - 80, crest - 30, fx + 50, crest + 90], fill=MOL_D + (255,))
    for k in range(18):
        a = (k * 37 + t * 140) % 360
        r = 10 + (k % 4) * 6
        px = fx + 30 + 60 * math.cos(math.radians(a)) + (k % 5) * 12
        py = crest + 40 + 60 * math.sin(math.radians(a)) + ((t * 300 + k * 50) % 300)
        if py < GROUND:
            d.ellipse([px - r, py - r, px + r, py + r], fill=MOL_D + (255,))
    # height marker on the wave
    hx = max(80, fx - 260)
    d.line([(hx, GROUND), (hx, crest)], fill=YELLOW + (255,), width=6)
    d.line([(hx - 18, crest), (hx + 18, crest)], fill=YELLOW + (255,), width=6)
    d.text((hx + 16, crest + 40), '7.6 M', font=font(54), fill=YELLOW, stroke_width=6, stroke_fill=(0, 0, 0))
    d.text((hx + 16, crest + 100), '(25 FT)', font=font(36), fill=WHITE, stroke_width=5, stroke_fill=(0, 0, 0))

    d.text((24, H - 76), 'BOSTON · 15 JAN 1919', font=font(44), fill=WHITE, stroke_width=5, stroke_fill=(0, 0, 0))

    # ---- top: counter, speed bar with Bolt target
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([36, 40, 392, 112], 16, fill=RED)
    d.text((56, 48), 'UNREAL BUT TRUE', font=font(46), fill=WHITE)
    tag = 'BOSTON · 1919'
    d.text((W - 36 - d.textlength(tag, font=font(46)), 48), tag, font=font(46), fill=WHITE, stroke_width=4,
           stroke_fill=(0, 0, 0))
    s = f'{v:.0f} KM/H'
    text_c(d, 130, s, font(220), fill=YELLOW, stroke=10)
    text_c(d, 380, 'A WAVE OF MOLASSES', fit(d, 'A WAVE OF MOLASSES', 58, 1010), stroke=6)
    bx0, bx1, by = 60, W - 60, 560
    d.rounded_rectangle([bx0, by, bx1, by + 46], 14, fill=(20, 20, 30))
    fill_x = bx0 + (bx1 - bx0) * v / 60
    d.rounded_rectangle([bx0, by, max(bx0 + 30, fill_x), by + 46], 14, fill=MOL_L)
    bxb = bx0 + (bx1 - bx0) * BOLT / 60
    d.line([(bxb, by - 18), (bxb, by + 64)], fill=RED if v < BOLT else GREEN, width=8)
    lab = 'USAIN BOLT 44.7'
    d.text((bxb - d.textlength(lab, font=font(38)) / 2, by + 66), lab, font=font(38), fill=RED if v < BOLT else GREEN,
           stroke_width=5, stroke_fill=(0, 0, 0))

    y_cap = 468
    if t >= END_Q:
        text_c(d, y_cap, 'WERE YOU RIGHT?', font(76), fill=YELLOW, stroke=8)
    elif t >= LINE_AT[3]:
        s = '21 PEOPLE DIED · ABOUT 150 HURT'
        text_c(d, y_cap, s, fit(d, s, 66, 1010), fill=WHITE, stroke=8)
    elif done:
        s = 'FASTER THAN USAIN BOLT!'
        pop = min(1, (t - CLIMB) / 0.12)
        text_c(d, y_cap, s, fit(d, s, int(60 + 14 * pop), 1010), fill=GREEN, stroke=8)
    elif tt < 2.3:
        s = 'GUESS: CAN YOU OUTRUN IT?'
        text_c(d, y_cap, s, fit(d, s, 72, 1010), stroke=8)
    else:
        ms = [(t_of_speed(x), f'PAST {x} KM/H') for x in (20, 25, 30, 35, 40)] + [(t_of_speed(BOLT), 'FASTER THAN USAIN BOLT!')]
        ms += [(0, '')]
        for px, kind in PROPS:
            if kind == 'house':
                tp = ((px + 60 - 240) / 1000) * CLIMB
                ms.append((tp, 'IT SWALLOWED A HOUSE'))
        ms = [x for x in ms if x[0] <= tt]
        tp, s = max(ms)
        if s:
            pop = min(1, (tt - tp) / 0.12)
            text_c(d, y_cap, s, fit(d, s, int(58 + 16 * pop), 1010), fill=GREEN, stroke=8)
    return img


def main():
    out = sys.argv[1]
    audio_dir = sys.argv[2] if len(sys.argv) > 2 else None
    tmp = out + '.frames'
    os.makedirs(tmp, exist_ok=True)
    for i in range(int(TOTAL * FPS)):
        frame(i / FPS).save(f'{tmp}/{i:04d}.png')
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', f'{tmp}/%04d.png']
    clips = []
    if audio_dir:
        for j, s in enumerate(LINE_AT, 1):
            p = os.path.join(audio_dir, f'{j:02d}.mp3')
            if os.path.exists(p):
                clips.append((p, s))
    for p, _ in clips:
        cmd += ['-i', p]
    if clips:
        parts = ''.join(f'[{k + 1}:a]adelay={int(s * 1000)}|{int(s * 1000)}[a{k}];' for k, (_, s) in enumerate(clips))
        mx = ''.join(f'[a{k}]' for k in range(len(clips)))
        cmd += ['-filter_complex', parts + f'{mx}amix=inputs={len(clips)}:normalize=0[aout]',
                '-map', '0:v', '-map', '[aout]', '-c:a', 'aac', '-b:a', '160k', '-t', str(TOTAL)]
    cmd += ['-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', out]
    subprocess.run(cmd, check=True)
    print('wrote', out, 'beats', [round(t_of_speed(x), 2) for x in (20, 30, 40, BOLT)], 'total', TOTAL)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == '--still':
        for s in map(float, sys.argv[3:]):
            frame(s).save(f'{sys.argv[1]}_{s:05.2f}.png')
    else:
        main()
