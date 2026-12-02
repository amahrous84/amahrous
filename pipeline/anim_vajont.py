#!/usr/bin/env python3
"""Code-rendered Short: the Vajont landslide, Italy, 9 October 1963.

One event, one growing measurement: side view of the valley. A block of Monte Toc (outlined
in red from frame 0) slides into the reservoir while a counter climbs to 260 million cubic
metres and a stopwatch runs to 45 seconds. Then the wave goes over the 262 m dam, more than
100 m above its crest, and down onto the valley below. The dam stays standing.

Not to scale sideways; the time is sped up about 5x. Facts and sources: see the publish entry.

Usage: python3 pipeline/anim_vajont.py out.mp4 [audio_dir]
       python3 pipeline/anim_vajont.py prefix --still 0 0.5 1 2
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(ROOT, 'fonts', 'Anton-Regular.ttf')
VOL = 260.0
SECS = 45.0
CLIMB = float(os.environ.get('CLIMB', '9.4'))
TOTAL = float(os.environ.get('TOTAL', '20.0'))
LINE_AT = [float(x) for x in os.environ.get('LINE_AT', '0.1,3.8,10.4,15.0').split(',')]
WAVE = float(os.environ.get('WAVE', str(LINE_AT[2])))
END_Q = TOTAL - 0.7
YELLOW, RED, WHITE, ORANGE = (255, 225, 90), (235, 45, 45), (255, 255, 255), (255, 150, 50)
CREST = 1080          # dam crest y
BED = 1660            # valley floor behind the dam
PXM = (BED - CREST) / 262.0
DAM_X0, DAM_X1 = 760, 800
LAKE = 1170           # reservoir surface y before the slide
TOWN_Y = 1830
rng = np.random.default_rng(1963)


def font(size):
    return ImageFont.truetype(FONT, size)


def frac(t):
    u = min(max(t / CLIMB, 0), 1)
    return 0.04 + 0.96 * (1 - (1 - u) ** 1.6)


def t_of_frac(f):
    u = 1 - (1 - (f - 0.04) / 0.96) ** (1 / 1.6)
    return u * CLIMB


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
    top, bot = np.array([70, 130, 205]), np.array([185, 220, 240])
    col = top * (1 - g) + bot * g
    return Image.fromarray(np.repeat(col[:, None, :], W, 1).astype(np.uint8), 'RGB')


SKY = sky()
# the slide block on Monte Toc (left slope) at rest, before it moves
BLOCK0 = [(30, 760), (250, 900), (420, 1080), (520, 1180), (300, 1240), (60, 1120), (0, 1020)]
MOUNT = [(0, 640), (120, 700), (300, 860), (480, 1050), (600, 1200), (680, 1400), (700, BED), (0, BED)]
FAR = [(560, 1080), (700, 940), (840, 880), (980, 960), (1080, 900), (1080, H), (560, H)]
HOUSES = [(870 + k * 38, TOWN_Y - (k % 3) * 6) for k in range(6)]
FOAM = [(rng.uniform(-1, 1), rng.uniform(0, 1), rng.uniform(8, 22)) for _ in range(60)]


def block_at(f):
    """The slide block moved a fraction f of the way across the lake."""
    dx, dy = 360 * f, 330 * f
    squash = 1 - 0.25 * f
    cx = 260
    return [(cx + (x - cx) * squash + dx, y + dy * (0.6 + 0.4 * (x / 520))) for x, y in BLOCK0]


def frame(t):
    tt = min(t, CLIMB)
    f = frac(tt)
    done = t >= CLIMB
    img = SKY.copy().convert('RGBA')
    d = ImageDraw.Draw(img, 'RGBA')
    d.polygon(FAR, fill=(110, 140, 160, 255))
    # downstream valley and town (right, below the dam)
    d.polygon([(DAM_X1, BED - 40), (1080, TOWN_Y - 10), (1080, H), (DAM_X1, H)], fill=(96, 120, 80, 255))
    # lake: surface rises and sloshes as the block pushes in
    lake_y = LAKE - 60 * f + 10 * math.sin(t * 7)
    d.polygon([(560, lake_y), (DAM_X0, lake_y - 20 * f), (DAM_X0, BED), (560, BED)], fill=(30, 110, 185, 255))
    d.rectangle([200, lake_y, 600, BED], fill=(30, 110, 185, 255))
    # mountain (left) and the scar where the block was
    d.polygon(MOUNT, fill=(110, 100, 80, 255))
    d.rectangle([0, BED, DAM_X1 + 30, H], fill=(96, 120, 80, 255))
    d.polygon(BLOCK0, fill=(150, 125, 95, 255))
    # red outline of the whole slide, from frame 0 (the target)
    col = RED if not done else YELLOW
    pts = BLOCK0 + [BLOCK0[0]]
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b)
        s = 0
        while s < L:
            e = min(L, s + 22)
            d.line([(a[0] + (b[0] - a[0]) * s / L, a[1] + (b[1] - a[1]) * s / L),
                    (a[0] + (b[0] - a[0]) * e / L, a[1] + (b[1] - a[1]) * e / L)], fill=col + (255,), width=6)
            s += 36
    d.text((40, 640), 'THE WHOLE SLIDE', font=font(46), fill=col, stroke_width=5, stroke_fill=(0, 0, 0))
    # the moving block with trees on top
    blk = block_at(f)
    d.polygon(blk, fill=(132, 96, 64, 255), outline=(70, 50, 35, 255))
    for k in range(9):
        x = blk[0][0] + (blk[2][0] - blk[0][0]) * k / 8
        y = blk[0][1] + (blk[2][1] - blk[0][1]) * k / 8
        d.polygon([(x, y - 40), (x - 14, y), (x + 14, y)], fill=(40, 95, 55, 255))
    # spray where the block hits the water
    if f > 0.25:
        hx, hy = blk[3][0], lake_y
        for k, (dx, ph, r) in enumerate(FOAM[:30]):
            u = (ph + t * 1.4) % 1
            x = hx + dx * 120 * u
            y = hy - 260 * u * (1 - u) * 3 * min(1, f)
            d.ellipse([x - r, y - r, x + r, y + r], fill=(235, 245, 255, 220))

    # the dam (stays standing)
    d.polygon([(DAM_X0, CREST), (DAM_X1, CREST), (DAM_X1 + 30, BED), (DAM_X0 - 10, BED)], fill=(205, 205, 200, 255),
              outline=(80, 80, 80, 255))
    d.text((DAM_X0 - 70, BED + 10), 'DAM 262 M', font=font(40), fill=WHITE, stroke_width=5, stroke_fill=(0, 0, 0))
    # houses of the valley below
    flood = 0
    if t >= WAVE:
        flood = min(1, (t - WAVE) / 2.2)
    for k, (x, y) in enumerate(HOUSES):
        d.rectangle([x - 14, y - 26, x + 14, y], fill=(240, 230, 210, 255), outline=(60, 50, 40, 255))
        d.polygon([(x - 18, y - 26), (x + 18, y - 26), (x, y - 44)], fill=(170, 70, 50, 255))
    d.text((860, TOWN_Y + 20), 'LONGARONE', font=font(40), fill=WHITE, stroke_width=5, stroke_fill=(0, 0, 0))

    # wave over the dam
    if t >= WAVE - 0.6:
        w = min(1, max(0, (t - WAVE + 0.6) / 1.0))
        top = CREST - 100 * PXM * 1.15 * w
        wave = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        wd = ImageDraw.Draw(wave)
        wd.polygon([(620, lake_y), (DAM_X0 - 20, top + 30), (DAM_X1 + 20, top), (DAM_X1 + 80, CREST + 40),
                    (DAM_X1 + 40, lake_y + 40)], fill=(60, 150, 220, 235))
        if flood > 0:
            reach = DAM_X1 + 280 * flood
            wd.polygon([(DAM_X1 + 10, top + 20), (DAM_X1 + 90, CREST), (reach + 40, TOWN_Y - 60 * flood),
                        (1080, TOWN_Y - 60 * flood), (1080, H), (DAM_X1, H), (DAM_X1, BED)], fill=(60, 150, 220, 215))
        for dx, ph, r in FOAM:
            u = (ph + t * 0.8) % 1
            x = DAM_X1 + dx * 60 + 200 * u * flood
            y = top + 20 + (TOWN_Y - top) * u * flood
            wd.ellipse([x - r, y - r, x + r, y + r], fill=(240, 250, 255, 230))
        wave = wave.filter(ImageFilter.GaussianBlur(2))
        img = Image.alpha_composite(img, wave)
        d = ImageDraw.Draw(img, 'RGBA')
        # height marker above the crest
        if w > 0.3:
            yh = CREST - 100 * PXM
            d.line([(DAM_X1 + 110, CREST), (DAM_X1 + 110, yh)], fill=YELLOW + (255,), width=6)
            d.line([(DAM_X1 + 95, yh), (DAM_X1 + 125, yh)], fill=YELLOW + (255,), width=6)
            d.text((DAM_X1 + 130, yh - 10), '100+ M', font=font(48), fill=YELLOW, stroke_width=5, stroke_fill=(0, 0, 0))

    # ---- text
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([36, 40, 392, 112], 16, fill=RED)
    d.text((56, 48), 'UNREAL BUT TRUE', font=font(46), fill=WHITE)
    secs = SECS * min(1, tt / CLIMB) if not done else SECS
    sw = f'{secs:4.1f} S'
    d.rounded_rectangle([W - 290, 36, W - 36, 116], 16, fill=(15, 20, 35))
    d.text((W - 270, 40), sw, font=font(62), fill=YELLOW)
    s = f'{VOL * f:,.0f} MILLION M³'
    text_c(d, 140, s, fit(d, s, 170, 1030), fill=YELLOW, stroke=10)
    text_c(d, 350, 'OF MOUNTAIN IN THE LAKE', fit(d, 'OF MOUNTAIN IN THE LAKE', 56, 1010), stroke=6)
    y_cap = 440
    if t >= END_Q:
        text_c(d, y_cap, 'WERE YOU RIGHT?', font(80), fill=YELLOW, stroke=8)
    elif t >= LINE_AT[3]:
        s = 'THE DAM STILL STANDS · ABOUT 2,000 DIED'
        text_c(d, y_cap, s, fit(d, s, 68, 1010), fill=WHITE, stroke=8)
    elif t >= WAVE:
        s = 'A WAVE 100+ M OVER THE DAM!'
        pop = min(1, (t - WAVE) / 0.12)
        text_c(d, y_cap, s, fit(d, s, int(60 + 16 * pop), 1010), fill=ORANGE, stroke=8)
    elif done:
        pop = min(1, (t - CLIMB) / 0.12)
        s = 'ALL OF IT IN 45 SECONDS'
        text_c(d, y_cap, s, fit(d, s, int(60 + 18 * pop), 1010), fill=YELLOW, stroke=8)
    elif tt < 2.3:
        s = 'GUESS: HOW FAST DID IT FALL?'
        text_c(d, y_cap, s, fit(d, s, 76, 1010), stroke=8)
    else:
        ms = [(t_of_frac(v / VOL), f'PAST {v} MILLION!') for v in (50, 100, 150, 200, 250)]
        ms = [x for x in ms if x[0] <= tt]
        if ms:
            tp, s = max(ms)
            pop = min(1, (tt - tp) / 0.12)
            text_c(d, y_cap, s, fit(d, s, int(60 + 18 * pop), 1010), fill=(130, 240, 150), stroke=8)
    d.text((24, H - 70), 'VAJONT, ITALY · 9 OCT 1963', font=font(44), fill=WHITE, stroke_width=5, stroke_fill=(0, 0, 0))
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
    print('wrote', out, 'beats', [round(t_of_frac(v / VOL), 2) for v in (50, 100, 150, 200, 250)], 'total', TOTAL)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == '--still':
        for s in map(float, sys.argv[3:]):
            frame(s).save(f'{sys.argv[1]}_{s:05.2f}.png')
    else:
        main()
