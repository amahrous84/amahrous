#!/usr/bin/env python3
"""Code-rendered Short: Vesuvius buries Pompeii, 24-25 August 79 AD.

One event, one growing measurement: side view of a Pompeii street. Pumice stones rain down
and the layer rises in metres while a clock runs from 1 PM to about 7:30 AM. A dashed
1.7 m person outline and the red "2.4 M BY MORNING" line are on screen from frame 0.
At the end a hot ash cloud (pyroclastic surge) sweeps across the street.

Depth is to scale vertically. Not real time (18.5 hours shown in about 11 seconds).
Facts and sources: see the publish entry.

Usage: python3 pipeline/anim_vesuvius.py out.mp4 [audio_dir]
       python3 pipeline/anim_vesuvius.py prefix --still 0 0.5 1 2
"""
import math, os, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(ROOT, 'fonts', 'Anton-Regular.ttf')
DEPTH = 2.4                                  # metres of pumice by about 7:30 AM
HOURS = 18.5                                 # 1:00 PM to 7:30 AM
CLIMB = float(os.environ.get('CLIMB', '11.0'))
TOTAL = float(os.environ.get('TOTAL', '19.0'))
LINE_AT = [float(x) for x in os.environ.get('LINE_AT', '0.1,2.6,9.6,12.6').split(',')]
AFTER = float(os.environ.get('AFTER', str(LINE_AT[-1] + 2.2)))
SURGE = float(os.environ.get('SURGE', str(LINE_AT[-1])))
END_Q = TOTAL - 0.7
YELLOW, RED, WHITE, ORANGE = (255, 225, 90), (235, 45, 45), (255, 255, 255), (255, 150, 50)
GROUND = 1800
PX_M = (GROUND - 1060) / DEPTH               # 2.4 m line at y = 1060
TOP = 598

random.seed(7)
STONES = [(random.uniform(0, W), random.uniform(0, 1), random.uniform(0.7, 1.5), random.uniform(4, 11))
          for _ in range(160)]
GRAIN = [(random.uniform(0, W), random.uniform(0, 1), random.uniform(2, 5)) for _ in range(700)]
PLUME = [(random.uniform(-1, 1), random.uniform(0, 1), random.uniform(0.6, 1.4)) for _ in range(70)]


def depth(t):
    u = min(max(t / CLIMB, 0), 1)
    return DEPTH * (0.03 + 0.97 * u)


def t_of_depth(m):
    return (m / DEPTH - 0.03) / 0.97 * CLIMB


def ym(m):
    return GROUND - m * PX_M


def font(size):
    return ImageFont.truetype(FONT, size)


def text_c(d, y, s, f, fill=WHITE, stroke=7, cx=W / 2):
    w = d.textlength(s, font=f)
    d.text((cx - w / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))


def fit(d, s, size, maxw):
    f = font(size)
    while d.textlength(s, font=f) > maxw and size > 30:
        size -= 4
        f = font(size)
    return f


def clock(t):
    u = min(max(t / CLIMB, 0), 1)
    mins = int(13 * 60 + u * HOURS * 60)
    if t > CLIMB:
        mins = int(13 * 60 + HOURS * 60 + min(30, (t - CLIMB) * 12))
    mins %= 24 * 60
    h, m = divmod(mins, 60)
    ap = 'AM' if h < 12 else 'PM'
    h12 = h % 12 or 12
    return f'{h12}:{(m // 15) * 15:02d} {ap}', h


def dashed(d, p0, p1, col, width=5, dash=22, gap=14):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    s = 0
    while s < L:
        e = min(L, s + dash)
        d.line([(x0 + (x1 - x0) * s / L, y0 + (y1 - y0) * s / L), (x0 + (x1 - x0) * e / L, y0 + (y1 - y0) * e / L)],
               fill=col, width=width)
        s += dash + gap


def person(d, x, col):
    """Dashed outline of a 1.7 m standing person, feet on the street."""
    hp = 1.7 * PX_M
    yb = GROUND
    head_r = hp * 0.065
    hy = yb - hp + head_r
    d.ellipse([x - head_r, hy - head_r, x + head_r, hy + head_r], outline=col, width=5)
    sh = yb - hp * 0.82
    hip = yb - hp * 0.48
    dashed(d, (x - hp * 0.13, sh), (x + hp * 0.13, sh), col)
    dashed(d, (x - hp * 0.13, sh), (x - hp * 0.10, hip), col)
    dashed(d, (x + hp * 0.13, sh), (x + hp * 0.10, hip), col)
    dashed(d, (x - hp * 0.10, hip), (x - hp * 0.08, yb), col)
    dashed(d, (x + hp * 0.10, hip), (x + hp * 0.08, yb), col)
    dashed(d, (x - hp * 0.13, sh), (x - hp * 0.17, hip + 20), col)
    dashed(d, (x + hp * 0.13, sh), (x + hp * 0.17, hip + 20), col)


def frame(t):
    tt = min(t, CLIMB)
    m = depth(tt)
    done = t >= CLIMB
    img = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(img, 'RGBA')
    # sky: bright afternoon at frame 0, turning ash-grey as the hours pass
    dark = 0.10 + 0.45 * min(1, t / CLIMB)
    for y in range(TOP, GROUND, 6):
        f = (y - TOP) / (GROUND - TOP)
        base = (110 + 120 * f, 160 + 70 * f, 225 + 20 * f)
        ashc = (120, 110, 100)
        c = tuple(int(b * (1 - dark) + a * dark * 0.8) for b, a in zip(base, ashc))
        d.rectangle([0, y, W, y + 6], fill=c + (255,))

    # Vesuvius in the distance, with the eruption column (blurred layer)
    vx, vtop = 820, 900
    d.polygon([(470, 1180), (vx - 60, vtop), (vx + 60, vtop), (1180, 1180)], fill=(110, 95, 85, 255))
    plume = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    a = ImageDraw.Draw(plume)
    for k, (dx, ph, sz) in enumerate(PLUME):
        u = (ph + t * 0.35 * sz) % 1.0
        y = vtop - u * (vtop - TOP + 60)
        x = vx + dx * (25 + 200 * u * u) + 18 * math.sin(t * 2 + k)
        r = (28 + 90 * u) * sz
        g = int(70 + 70 * (1 - u))
        a.ellipse([x - r, y - r, x + r, y + r], fill=(g + 25, g + 10, g, int(235 * (1 - u * 0.3))))
    a.ellipse([vx - 55, vtop - 40, vx + 55, vtop + 30], fill=(255, 140, 40, 220))
    plume = plume.filter(ImageFilter.GaussianBlur(5))
    img = Image.alpha_composite(img, plume)
    d = ImageDraw.Draw(img, 'RGBA')
    d.text((vx - 120, 1110), 'VESUVIUS', font=font(40), fill=WHITE, stroke_width=5, stroke_fill=(0, 0, 0))

    # house wall with an arched doorway (left), street behind
    d.rectangle([0, 1180, W, GROUND], fill=(170, 120, 90, 255))       # far wall line
    d.rectangle([0, 980, 470, GROUND], fill=(205, 140, 100, 255))     # house front
    d.rectangle([0, 960, 490, 990], fill=(160, 70, 50, 255))          # roof edge (tiles)
    dx0, dx1 = 120, 360
    door_top = ym(2.2)
    d.rectangle([dx0, door_top + 60, dx1, GROUND], fill=(45, 30, 25, 255))
    d.pieslice([dx0, door_top, dx1, door_top + 120], 180, 360, fill=(45, 30, 25, 255))
    d.rectangle([0, 1230, 30, GROUND], fill=(180, 110, 80, 255))
    # street
    d.rectangle([0, GROUND, W, H], fill=(120, 110, 100, 255))
    for x in range(0, W, 90):
        d.rectangle([x + 4, GROUND + 8, x + 82, GROUND + 50], fill=(140, 130, 118, 255))

    # person outline, from frame 0
    person(d, 610, (255, 255, 255, 240))
    d.text((560, ym(1.7) - 64), '1.7 M', font=font(44), fill=WHITE, stroke_width=5, stroke_fill=(0, 0, 0))

    # pumice layer rising
    ys = ym(m)
    d.rectangle([0, ys, W, GROUND], fill=(225, 215, 195, 255))
    for (gx, gy, gr) in GRAIN:
        y = ys + gy * (GROUND - ys)
        if y < ys + 4:
            continue
        c = 190 + int(40 * ((gx * 7) % 1))
        d.ellipse([gx - gr, y - gr, gx + gr, y + gr], fill=(c, c - 10, c - 30, 255))
    d.line([(0, ys), (W, ys)], fill=(255, 245, 225, 255), width=5)

    # falling stones
    if not done or t < SURGE:
        for (sx, ph, sp, r) in STONES:
            u = (ph + t * 0.9 * sp) % 1.0
            y = TOP + u * (ys - TOP)
            x = sx + 30 * math.sin(ph * 9 + t)
            d.ellipse([x - r, y - r, x + r, y + r], fill=(235, 228, 210, 255), outline=(110, 100, 90, 255), width=2)

    # ruler on the right
    rx = 1000
    d.rectangle([rx - 14, ym(2.9), rx + 14, GROUND], fill=(0, 0, 0, 130))
    for k in range(0, 6):
        mm = k * 0.5
        y = ym(mm)
        d.line([(rx - 30, y), (rx + 14, y)], fill=WHITE, width=4)
        if k % 2 == 0:
            s = f'{int(mm)} M'
            d.text((rx - 40 - d.textlength(s, font=font(38)), y - 24), s, font=font(38), fill=WHITE,
                   stroke_width=4, stroke_fill=(0, 0, 0))

    # target line from frame 0
    yt = ym(DEPTH)
    col = RED if not done else YELLOW
    for x in range(0, W - 10, 40):
        d.line([(x, yt), (x + 24, yt)], fill=col + (255,), width=7)
    lab = '2.4 M BY MORNING'
    d.text((W - 90 - d.textlength(lab, font=font(46)), yt - 66), lab, font=font(46), fill=col,
           stroke_width=5, stroke_fill=(0, 0, 0))

    # pyroclastic surge at the end: hot grey cloud sweeping in from the left
    if t >= SURGE:
        su = min(1, (t - SURGE) / 2.5)
        cl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        c = ImageDraw.Draw(cl)
        front = -200 + su * (W + 500)
        for k in range(70):
            x = front - k * 45 - 40 * math.sin(k * 1.7)
            y = GROUND - 60 - (k % 9) * 80 - 50 * math.sin(k + t * 2)
            r = 130 + (k % 5) * 35
            c.ellipse([x - r, y - r, x + r, y + r], fill=(120, 95, 80, 235))
        c.ellipse([front - 220, GROUND - 420, front + 120, GROUND + 40], fill=(255, 120, 40, 70))
        c.rectangle([0, 1180, max(0, front - 250), GROUND], fill=(110, 90, 75, 200))
        cl = cl.filter(ImageFilter.GaussianBlur(10))
        img = Image.alpha_composite(img, cl)
        d = ImageDraw.Draw(img, 'RGBA')

    d.text((24, GROUND + 60), 'POMPEII, ITALY · 79 AD', font=font(44), fill=WHITE, stroke_width=5, stroke_fill=(0, 0, 0))

    # top band
    d.rectangle([0, 0, W, 590], fill=(10, 18, 34, 255))
    d.rectangle([0, 590, W, TOP], fill=ORANGE + (255,))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([36, 40, 392, 112], 16, fill=RED)
    d.text((56, 48), 'UNREAL BUT TRUE', font=font(46), fill=WHITE)
    tag, hr = clock(t)
    ft = font(54)
    d.text((W - 36 - d.textlength(tag, font=ft), 46), tag, font=ft, fill=YELLOW, stroke_width=4, stroke_fill=(0, 0, 0))
    s = f'{m:.1f} M DEEP'
    text_c(d, 128, s, fit(d, s, 220, 1030), fill=ORANGE, stroke=10)
    s2 = 'OF STONES FELL ON POMPEII'
    text_c(d, 392, s2, fit(d, s2, 56, 1010), fill=WHITE, stroke=6)

    y_cap = 478
    if t >= END_Q:
        text_c(d, y_cap, 'WERE YOU RIGHT?', font(80), fill=YELLOW, stroke=8)
    elif t >= AFTER:
        text_c(d, y_cap, CAP_AFTER, fit(d, CAP_AFTER, 72, 1010), fill=WHITE, stroke=8)
    elif t >= SURGE:
        text_c(d, y_cap, CAP_SURGE, fit(d, CAP_SURGE, 72, 1010), fill=ORANGE, stroke=8)
    elif done:
        pop = min(1, (t - CLIMB) / 0.12)
        text_c(d, y_cap, CAP_DONE, fit(d, CAP_DONE, int(60 + 20 * pop), 1010), fill=YELLOW, stroke=8)
    elif tt < 2.3:
        text_c(d, y_cap, 'GUESS: HOW DEEP BY MORNING?', fit(d, 'GUESS: HOW DEEP BY MORNING?', 76, 1010), stroke=8)
    else:
        ms = [(t_of_depth(0.5), 'KNEE HIGH'), (t_of_depth(1.0), 'WAIST HIGH'), (t_of_depth(1.5), 'CHEST HIGH'),
              (t_of_depth(1.7), 'OVER A PERSON\'S HEAD!'), (t_of_depth(2.0), 'PAST 2 METRES!')]
        ms = [x for x in ms if x[0] <= tt]
        if ms:
            tp, s = max(ms)
        if ms and tt - tp < 1.1:
            pop = min(1, (tt - tp) / 0.12)
            text_c(d, y_cap, s, fit(d, s, int(60 + 18 * pop), 1010), fill=YELLOW, stroke=8)
        else:
            text_c(d, y_cap, 'STILL FALLING' + ('...' if int(tt * 2) % 2 else ''), font(64), stroke=8)
    return img.convert('RGB')


CAP_DONE = os.environ.get('CAP_DONE', 'DEEPER THAN A PERSON IS TALL')
CAP_SURGE = os.environ.get('CAP_SURGE', 'THEN A BURNING ASH CLOUD')
CAP_AFTER = os.environ.get('CAP_AFTER', 'OVER 1,000 VICTIMS FOUND')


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
    print('wrote', out, 'milestones', [(v, round(t_of_depth(v), 2)) for v in (0.5, 1, 1.5, 1.7, 2)], 'total', TOTAL)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == '--still':
        for s in map(float, sys.argv[3:]):
            frame(s).save(f'{sys.argv[1]}_{s:05.2f}.png')
    else:
        main()
