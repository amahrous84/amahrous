#!/usr/bin/env python3
"""Code-rendered Short: the April 2010 Eyjafjallajokull ash cloud that grounded Europe's flights.
New grid layout: 100 plane icons (each = 1,000 flights) fill the frame; the ash cloud spreads from
Iceland (top left) and every plane it reaches turns red and grounded, while the counter climbs
to 100,000 cancelled flights.

Facts (two sources each, see the spec description):
  Over 100,000 flights cancelled in about a week, 14-21 April 2010 (Guinness World Records;
  USGS "Over 100,000 flights were cancelled over that week"; Wikipedia 95,000-107,000).
  About 7 million passengers stranded (Guinness, USGS). 300+ airports closed (Guinness 313, USGS).

Usage: python3 pipeline/anim_eyjafjalla.py out.mp4 [audio_dir]
       python3 pipeline/anim_eyjafjalla.py prefix --still 0 0.5 1 2
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(ROOT, 'fonts', 'Anton-Regular.ttf')
TOP = 100000
CLIMB = float(os.environ.get('CLIMB', '9'))
TOTAL = float(os.environ.get('TOTAL', '19'))
LINE_AT = [float(x) for x in os.environ.get('LINE_AT', '0.1,9,13').split(',')]
YELLOW, RED, WHITE = (255, 225, 90), (230, 40, 40), (255, 255, 255)
COLS, ROWS = 10, 10
X0, Y0, DX, DY = 90, 680, 100, 118
rng = np.random.default_rng(2010)
# each icon is reached when the ash front passes it; the front moves from the top-left corner
CELLS = []
for r in range(ROWS):
    for c in range(COLS):
        x, y = X0 + c * DX, Y0 + r * DY
        dist = math.hypot(x - 0, (y - 560) * 0.85) + rng.uniform(-40, 40)
        CELLS.append((x, y, dist))
DMAX = max(c[2] for c in CELLS)
ORDER = sorted(range(len(CELLS)), key=lambda i: CELLS[i][2])
RANK = {i: k for k, i in enumerate(ORDER)}
F0 = 0.04


def font(size):
    return ImageFont.truetype(FONT, size)


def frac(t):
    u = min(max(t / CLIMB, 0), 1)
    return F0 + (1 - F0) * (u ** 1.15)


def sky():
    g = np.linspace(0, 1, H)[:, None]
    top, bot = np.array([70, 140, 220]), np.array([190, 225, 250])
    col = top * (1 - g) + bot * g
    return Image.fromarray(np.repeat(col[:, None, :], W, 1).astype(np.uint8), 'RGB')


SKY = sky()


def plane(d, x, y, s, fill, o):
    d.polygon([(x - 18 * s, y - 2 * s), (x + 16 * s, y - 3 * s), (x + 21 * s, y), (x + 16 * s, y + 3 * s), (x - 18 * s, y + 2 * s)], fill=fill, outline=o)
    d.polygon([(x - 2 * s, y - 2 * s), (x + 6 * s, y - 2 * s), (x - 8 * s, y - 16 * s)], fill=fill, outline=o)
    d.polygon([(x - 2 * s, y + 2 * s), (x + 6 * s, y + 2 * s), (x - 8 * s, y + 16 * s)], fill=fill, outline=o)
    d.polygon([(x - 18 * s, y - 2 * s), (x - 13 * s, y - 2 * s), (x - 19 * s, y - 9 * s)], fill=fill, outline=o)
    d.polygon([(x - 18 * s, y + 2 * s), (x - 13 * s, y + 2 * s), (x - 19 * s, y + 9 * s)], fill=fill, outline=o)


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
    fr = frac(tt)
    reached = t >= CLIMB
    n = int(round(fr * len(CELLS)))
    img = SKY.copy().convert('RGBA')
    d = ImageDraw.Draw(img, 'RGBA')
    o = (30, 35, 50)
    # Iceland and the volcano in the top-left corner
    d.polygon([(20, 560), (70, 520), (150, 515), (210, 540), (230, 580), (170, 610), (80, 612), (30, 595)], fill=(110, 140, 100), outline=o)
    d.polygon([(110, 560), (135, 530), (160, 560)], fill=(90, 80, 75), outline=o)
    d.text((240, 535), 'ICELAND', font=font(44), fill=WHITE, stroke_width=4, stroke_fill=(0, 0, 0))
    # planes
    for i, (x, y, dist) in enumerate(CELLS):
        down = RANK[i] < n
        bob = 0 if down else 3 * math.sin(t * 5 + i)
        plane(d, x, y + bob, 2.3, (225, 60, 55) if down else (255, 255, 255), o)
    # ash cloud over the grounded part: soft grey blobs along the front
    ash = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    da = ImageDraw.Draw(ash)
    front = CELLS[ORDER[max(0, n - 1)]][2]
    for k in range(60):
        a = k / 60 * math.pi / 2
        rr = front * (0.35 + 0.6 * ((k * 37) % 11) / 11)
        x = rr * math.cos(a) + 20 * math.sin(t * 2 + k)
        y = 560 + rr * math.sin(a) / 0.85
        r = 60 + 40 * math.sin(k * 1.7)
        da.ellipse([x - r, y - r, x + r, y + r], fill=(120, 115, 110, 70))
    d2 = ImageDraw.Draw(ash)
    d2.polygon([(110, 535), (135, 500), (160, 535)], fill=(100, 95, 90, 200))
    img = Image.alpha_composite(img, ash)
    d = ImageDraw.Draw(img)
    d.text((54, Y0 + ROWS * DY - 50), 'EACH PLANE = 1,000 FLIGHTS', font=font(40), fill=WHITE, stroke_width=4, stroke_fill=(0, 0, 0))
    # ---- text
    count = TOP if reached else n * 1000
    text_c(d, 120, f'{count:,}', font(200), fill=YELLOW, stroke=10)
    text_c(d, 340, 'FLIGHTS CANCELLED', font(56), stroke=6)
    d.rounded_rectangle([36, 30, 392, 102], 16, fill=RED)
    d.text((56, 38), 'UNREAL BUT TRUE', font=font(46), fill=WHITE)
    tag = 'EUROPE · 2010'
    d.text((W - 36 - d.textlength(tag, font=font(44)), 40), tag, font=font(44), fill=WHITE, stroke_width=4, stroke_fill=(0, 0, 0))
    cy = 420
    if reached:
        s = 'ABOUT 7 MILLION PEOPLE STRANDED' if t >= LINE_AT[-1] - 0.1 else 'IN ABOUT ONE WEEK'
        text_c(d, cy, s, fit(d, s, 70, 1010), fill=(130, 240, 150), stroke=8)
        if t >= TOTAL - 0.9:
            text_c(d, 1800, 'WERE YOU RIGHT?', font(72), fill=YELLOW, stroke=8)
    elif tt < 2.3:
        s = 'GUESS: HOW MANY FLIGHTS?'
        text_c(d, cy, s, fit(d, s, 70, 1010), stroke=8)
    else:
        caps = ['THE ASH CLOUD SPREADS', 'AIRPORTS CLOSE', 'OVER 300 AIRPORTS SHUT', 'STILL GROUNDED']
        s = caps[int((tt - 2.3) / 1.5) % len(caps)]
        pop = min(1, ((tt - 2.3) % 1.5) / 0.12)
        text_c(d, cy, s, fit(d, s, int(58 + 14 * pop), 1010), stroke=8)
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
    print('wrote', out, 'total', TOTAL)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == '--still':
        for s in map(float, sys.argv[3:]):
            frame(s).save(f'{sys.argv[1]}_{s:05.2f}.png')
    else:
        main()
