#!/usr/bin/env python3
"""Code-rendered Short: the Halifax Explosion, 6 December 1917, and its 18 m harbour wave.

Lituya-style side view: the ship explosion (2.9 kilotons of TNT) rises at the left while the
harbour water surges up the shore to 18 m above high water, with buildings in floors as rulers.
The red 18 m line is on screen from frame 0.
Heights to scale vertically; not real time. Facts and sources: see the publish entry.

Usage: python3 pipeline/anim_halifax.py out.mp4 [audio_dir]
       python3 pipeline/anim_halifax.py prefix --still 0 0.5 1 2
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(ROOT, 'fonts', 'Anton-Regular.ttf')
TOP_M = 18.0
CLIMB = float(os.environ.get('CLIMB', '9.4'))
TOTAL = float(os.environ.get('TOTAL', '18.5'))
LINE_AT = [float(x) for x in os.environ.get('LINE_AT', '0.1,3.0,9.2,12.4').split(',')]
H0 = 3.0
SEA_Y = 1720
PXM = (SEA_Y - 830) / TOP_M
YELLOW, RED, WHITE = (255, 225, 90), (230, 40, 40), (255, 255, 255)
RULERS = [  # label, floors, x centre, half width
    ('HOUSE', 2, 330, 62),
    ('4 FLOORS', 4, 480, 66),
    ('6 FLOORS', 6, 640, 70),
]
FLOOR = 3.0
rng = np.random.default_rng(1917)


def font(size):
    return ImageFont.truetype(FONT, size)


def y_of(m):
    return SEA_Y - m * PXM


def height(t):
    u = min(max(t / CLIMB, 0), 1)
    return H0 + (TOP_M - H0) * (1 - (1 - u) ** 1.5)


def t_of(m):
    u = 1 - (1 - (m - H0) / (TOP_M - H0)) ** (1 / 1.5)
    return u * CLIMB


def slope_x(m):
    return 760 + (m / 20) * 170 + 6 * math.sin(m / 1.5)


TREES = []
for _ in range(160):
    m = rng.uniform(1, 21)
    TREES.append((m, slope_x(m) + rng.uniform(10, 300 - m * 4), rng.uniform(16, 28)))
TREES.sort()


def sky():
    g = np.linspace(0, 1, H)[:, None]
    top, bot = np.array([70, 130, 205]), np.array([175, 215, 240])
    col = top * (1 - g) + bot * g
    return Image.fromarray(np.repeat(col[:, None, :], W, 1).astype(np.uint8), 'RGB')


SKY = sky()


def building(d, label, floors, x, hw, under, hit):
    top = y_of(floors * FLOOR)
    c = (235, 232, 225)
    o = (40, 45, 60)
    if label == 'HOUSE':
        d.rectangle([x - hw, top + 40, x + hw, SEA_Y], fill=c, outline=o, width=3)
        d.polygon([(x - hw - 12, top + 42), (x + hw + 12, top + 42), (x, top - 10)], fill=(150, 60, 50), outline=o)
    else:
        d.rectangle([x - hw, top, x + hw, SEA_Y], fill=c, outline=o, width=3)
        fh = FLOOR * PXM
        for k in range(floors):
            yb = SEA_Y - k * fh
            d.line([(x - hw, yb), (x + hw, yb)], fill=o, width=2)
            for wx in (x - hw * 0.55, x, x + hw * 0.55):
                d.rectangle([wx - 9, yb - fh * 0.72, wx + 9, yb - fh * 0.3], fill=(120, 170, 220))
    f = font(34)
    w = d.textlength(label, font=f)
    d.text((x - w / 2, top - 52), label, font=f, fill=YELLOW if hit else WHITE, stroke_width=4, stroke_fill=(0, 0, 0))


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
    d.polygon([(0, 1260), (200, 1150), (420, 1230), (640, 1120), (760, 1200), (760, SEA_Y), (0, SEA_Y)],
              fill=(95, 125, 150, 255))
    # the explosion out in the harbour (left): flash, fireball, rising cloud
    bx, by = 150, 1240
    cloud = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cloud)
    rise = min(1.0, 0.25 + t / 8)
    for k in range(26):
        u = k / 25
        y = by - u * (by - 700) * rise
        r = (50 + 90 * u + 30 * math.sin(k * 1.7 + t)) * (0.6 + 0.4 * rise)
        g = int(225 - 60 * u)
        cd.ellipse([bx - r + 20 * math.sin(k + t), y - r, bx + r, y + r], fill=(g, g - 5, g - 15, 230))
    top_y = by - (by - 700) * rise
    for k in range(10):
        a = k / 10 * 2 * math.pi
        rr = 150 * rise
        cd.ellipse([bx + math.cos(a) * rr * 1.4 - 90, top_y + math.sin(a) * rr * 0.5 - 90,
                    bx + math.cos(a) * rr * 1.4 + 90, top_y + math.sin(a) * rr * 0.5 + 90], fill=(235, 230, 220, 235))
    glow = max(0.0, 1 - t / 3)
    cd.ellipse([bx - 120, by - 140, bx + 120, by + 40], fill=(255, 150, 40, int(60 + 180 * glow)))
    cloud = cloud.filter(ImageFilter.GaussianBlur(4))
    img = Image.alpha_composite(img.convert('RGBA'), cloud)
    d = ImageDraw.Draw(img, 'RGBA')
    ring = (t * 260) % 900
    d.ellipse([bx - ring, by - ring * 0.35, bx + ring, by + ring * 0.35], outline=(255, 255, 255, max(0, 200 - int(ring / 4.5))), width=6)
    d.text((24, 640 if False else 660), '2.9 KILOTONS OF TNT', font=font(44), fill=(255, 190, 90), stroke_width=5, stroke_fill=(0, 0, 0))
    pts = [(slope_x(m), y_of(m)) for m in np.arange(0, 26, 0.25)]
    d.polygon(pts + [(W, y_of(26)), (W, SEA_Y)], fill=(86, 110, 70, 255))
    for m, x, s in TREES:
        y = y_of(m)
        if m > hm + 0.3:
            d.polygon([(x, y - s * 1.7), (x - s * 0.6, y), (x + s * 0.6, y)], fill=(34, 88, 50, 255))
        else:
            d.line([(x - s * 0.5, y), (x + s * 0.5, y - 3)], fill=(140, 120, 95, 255), width=4)

    reached = t >= CLIMB
    for label, fl, x, hw in RULERS:
        hgt = fl * FLOOR if label != 'HOUSE' else 7.0
        building(d, label, fl if label != 'HOUSE' else 2, x, hw, hm >= hgt, hm >= hgt and tt - t_of(hgt) < 1.0)

    # water: sea and the surge over the town and up the slope (semi-transparent so buildings show)
    wob = 6 * math.sin(t * 9)
    water = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    wd = ImageDraw.Draw(water)
    front = slope_x(hm)
    poly = [(0, SEA_Y)]
    for x in np.arange(0, front + 1, 20):
        poly.append((x, wy + 10 * math.sin(x / 50 + t * 8) + (front - x) * 0.0))
    poly += [(front + 40, wy + 8), (W, wy + 40), (W, SEA_Y)]
    # the part on the slope follows the ground
    wd.polygon(poly, fill=(30, 110, 180, 175))
    wd.polygon([(slope_x(m) - 4, y_of(m)) for m in np.arange(0, hm, 0.5)] +
               [(slope_x(hm) + 30, wy + 6), (slope_x(0) + 60, SEA_Y)], fill=(30, 110, 180, 210))
    wd.rectangle([0, SEA_Y - 6 + wob / 3, W, H], fill=(22, 86, 150, 255))
    img = Image.alpha_composite(img.convert('RGBA'), water)
    d = ImageDraw.Draw(img, 'RGBA')
    for k in range(30):
        a = rng.uniform(-3.3, 0.2)
        r = rng.uniform(10, 30)
        ox, oy = front - 10 + math.cos(a) * rng.uniform(0, 90), wy + math.sin(a) * rng.uniform(0, 60)
        d.ellipse([ox - r, oy - r, ox + r, oy + r], fill=(240, 250, 255, 235))
    for x in range(0, int(front) - 60, 70):
        d.ellipse([x - 22, wy - 14 + 8 * math.sin(x + t * 10), x + 22, wy + 10], fill=(235, 248, 255, 200))
    d.line([(20, wy), (front - 30, wy)], fill=(255, 255, 255, 220), width=4)
    for k in range(6):
        yy = SEA_Y + 26 + k * 30
        ph = t * 5 + k
        d.line([(x, yy + 7 * math.sin(x / 60 + ph)) for x in range(0, W + 30, 30)], fill=(120, 190, 240, 170), width=4)
    ty = y_of(TOP_M)
    for x in range(20, W - 10, 44):
        d.line([(x, ty), (x + 24, ty)], fill=(RED if not reached else YELLOW) + (255,), width=7)
    d.text((W - 40 - d.textlength('IT STOPS HERE', font=font(46)), ty - 66), 'IT STOPS HERE' if not reached else '18 M',
           font=font(46), fill=RED if not reached else YELLOW, stroke_width=5, stroke_fill=(0, 0, 0))

    d.text((24, SEA_Y + 40), 'HALIFAX HARBOUR, CANADA', font=font(44), fill=WHITE, stroke_width=5, stroke_fill=(0, 0, 0))

    d = ImageDraw.Draw(img)
    s = f'{hm:,.0f} M'
    text_c(d, 150, s, font(230), fill=YELLOW, stroke=10)
    d.rounded_rectangle([36, 40, 392, 112], 16, fill=RED)
    d.text((56, 48), 'UNREAL BUT TRUE', font=font(46), fill=WHITE)
    d.text((W - 36 - d.textlength('CANADA · 1917', font=font(46)), 48), 'CANADA · 1917', font=font(46), fill=WHITE,
           stroke_width=4, stroke_fill=(0, 0, 0))
    y_cap = 440
    END_Q = TOTAL - 0.7
    if t >= END_Q:
        text_c(d, y_cap, 'WERE YOU RIGHT?', font(80), fill=YELLOW, stroke=8)
    elif t >= LINE_AT[3]:
        s = 'NEARLY 2,000 DIED · ABOUT 9,000 HURT'
        text_c(d, y_cap, s, fit(d, s, 72, 1010), fill=WHITE, stroke=8)
    elif reached:
        pop = min(1, (t - CLIMB) / 0.12)
        s = 'BIGGEST BLAST BEFORE THE A-BOMB'
        text_c(d, y_cap, s, fit(d, s, int(60 + 16 * pop), 1010), fill=YELLOW, stroke=8)
    elif tt < 2.3:
        s = 'GUESS: HOW HIGH DID THE SEA RISE?'
        text_c(d, y_cap, s, fit(d, s, 74, 1010), stroke=8)
    else:
        ms = [(t_of(5), 'PAST 5 M!'), (t_of(7.0), 'OVER THE HOUSE'), (t_of(10), 'PAST 10 M!'), (t_of(12), 'PAST 4 FLOORS'),
              (t_of(15), 'PAST 15 M!')]
        ms = [x for x in ms if x[0] <= tt]
        if ms:
            tp, s = max(ms)
            pop = min(1, (tt - tp) / 0.12)
            text_c(d, y_cap, s, fit(d, s, int(60 + 18 * pop), 1010), fill=(130, 240, 150), stroke=8)
    return img.convert('RGB')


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
    print('wrote', out, 'beats', [round(t_of(m), 2) for m in (5, 7, 10, 12, 15)], 'total', TOTAL)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == '--still':
        for s in map(float, sys.argv[3:]):
            frame(s).save(f'{sys.argv[1]}_{s:05.2f}.png')
    else:
        main()
