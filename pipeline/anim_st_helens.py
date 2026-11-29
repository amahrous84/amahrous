#!/usr/bin/env python3
"""Code-rendered Short: Mount St. Helens, Washington, 18 May 1980.

One event, one growing measurement: side view of the mountain's north side sliding away
(the largest landslide in recorded history, about 2.8 km3), with a counter in Olympic
swimming pools (2,500 m3 each) climbing to about 1.1 million. Eleven pool icons (100,000
each) fill with rock one by one; the red 1.1 MILLION gauge line is on screen from frame 0.

The profile and the slide are drawn by hand, not to scale, and not in real time.
Facts and sources: see the publish entry.

Usage: python3 pipeline/anim_st_helens.py out.mp4 [audio_dir]
       python3 pipeline/anim_st_helens.py prefix --still 0 0.5 1 2
"""
import math, os, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(ROOT, 'fonts', 'Anton-Regular.ttf')
TOP = 1_100_000                  # about 2.8 km3 / 2,500 m3
CLIMB = float(os.environ.get('CLIMB', '10.0'))
TOTAL = float(os.environ.get('TOTAL', '19.0'))
LINE_AT = [float(x) for x in os.environ.get('LINE_AT', '0.1,2.9,9.9,13.0').split(',')]
AFTER = float(os.environ.get('AFTER', str(LINE_AT[-1] - 0.1)))
END_Q = TOTAL - 0.7
YELLOW, RED, WHITE, ORANGE = (255, 225, 90), (235, 45, 45), (255, 255, 255), (255, 150, 50)
ROCK = (122, 92, 66)
GROUND = 1780
BEFORE = [(-60, GROUND), (200, 1350), (380, 1050), (440, 960), (500, 1050), (620, 1240), (760, 1460), (1000, GROUND)]
AFTER_P = [(-60, GROUND), (200, 1350), (380, 1075), (405, 1110), (470, 1330), (600, 1390), (760, 1490), (1000, GROUND)]
random.seed(11)
PART = [(k / 140, random.uniform(14, 30), random.uniform(-40, 40), random.uniform(0.8, 1.3)) for k in range(140)]


def count(t):
    u = min(max(t / CLIMB, 0), 1)
    return TOP * (0.03 + 0.97 * (1 - (1 - u) ** 1.4))


def t_of(n):
    u = 1 - (1 - (n / TOP - 0.03) / 0.97) ** (1 / 1.4)
    return u * CLIMB


def font(size):
    return ImageFont.truetype(FONT, size)


def clip_above(poly, Y):
    out = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        ina, inb = a[1] <= Y, b[1] <= Y
        if ina:
            out.append(a)
        if ina != inb:
            f = (Y - a[1]) / (b[1] - a[1])
            out.append((a[0] + (b[0] - a[0]) * f, Y))
    return out


def text_c(d, y, s, f, fill=WHITE, stroke=7, cx=W / 2):
    w = d.textlength(s, font=f)
    d.text((cx - w / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))


def fit(d, s, size, maxw):
    f = font(size)
    while d.textlength(s, font=f) > maxw and size > 30:
        size -= 4
        f = font(size)
    return f


def pool(d, x, y, fill_frac, pop):
    s = 1 + 0.3 * pop
    w, h = 64 * s, 34 * s
    d.rectangle([x - w / 2, y - h / 2, x + w / 2, y + h / 2], fill=(70, 170, 235, 255), outline=WHITE + (255,), width=3)
    for k in range(1, 4):
        yy = y - h / 2 + h * k / 4
        d.line([(x - w / 2 + 4, yy), (x + w / 2 - 4, yy)], fill=(255, 255, 255, 140), width=2)
    if fill_frac > 0:
        d.rectangle([x - w / 2 + 3, y + h / 2 - 3 - (h - 6) * fill_frac, x + w / 2 - 3, y + h / 2 - 3], fill=ROCK + (255,))


def path_pos(s):
    """Debris path: from the broken north side down the slope, then out along the valley."""
    p = [(600, 1300), (760, 1520), (900, 1720), (1200, 1760)]
    L = [math.dist(p[i], p[i + 1]) for i in range(3)]
    for i in range(3):
        if s <= L[i]:
            f = s / L[i]
            return p[i][0] + (p[i + 1][0] - p[i][0]) * f, p[i][1] + (p[i + 1][1] - p[i][1]) * f
        s -= L[i]
    return p[-1]


def frame(t):
    tt = min(t, CLIMB)
    n = count(tt)
    f = n / TOP
    done = t >= CLIMB
    img = Image.new('RGBA', (W, H), (10, 18, 34, 255))
    d = ImageDraw.Draw(img, 'RGBA')
    for y in range(598, GROUND, 6):
        g = (y - 598) / (GROUND - 598)
        d.rectangle([0, y, W, y + 6], fill=(int(90 + 110 * g), int(160 + 60 * g), int(230 + 15 * g), 255))
    d.rectangle([0, GROUND, W, H], fill=(70, 110, 60, 255))

    # ash and blast cloud (blurred)
    cl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    c = ImageDraw.Draw(cl)
    for k in range(40):
        u = (k / 40 + t * 0.35) % 1.0
        x = 470 + u * 700 * min(1, f * 1.5)
        y = 1250 - 260 * u + 30 * math.sin(k * 1.7 + t)
        r = 40 + 90 * u
        c.ellipse([x - r, y - r, x + r, y + r], fill=(120, 115, 110, int(170 * (1 - u) * min(1, f * 3))))
    if t > 1.0:
        for k in range(30):
            u = (k / 30 + t * 0.4) % 1.0
            hgt = min(1, (t - 1.0) / 8)
            y = 1150 - u * 600 * hgt
            x = 440 + 40 * math.sin(k * 2.3 + t * 1.5) * (1 + u * 3)
            r = 40 + 80 * u
            c.ellipse([x - r, y - r, x + r, y + r], fill=(105, 100, 98, int(200 * (1 - u * 0.6))))
    cl = cl.filter(ImageFilter.GaussianBlur(7))
    img = Image.alpha_composite(img, cl)
    d = ImageDraw.Draw(img, 'RGBA')

    # mountain: original outline dashed, current profile filled
    for a, b in zip(BEFORE, BEFORE[1:]):
        for i in range(0, 10, 2):
            fa, fb = i / 10, (i + 1) / 10
            d.line([(a[0] + (b[0] - a[0]) * fa, a[1] + (b[1] - a[1]) * fa), (a[0] + (b[0] - a[0]) * fb, a[1] + (b[1] - a[1]) * fb)],
                   fill=(255, 255, 255, 200), width=4)
    prof = [(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f) for a, b in zip(BEFORE, AFTER_P)]
    d.polygon(prof, fill=(110, 112, 100, 255))
    snow = clip_above(prof, 1150)
    if len(snow) >= 3:
        d.polygon(snow, fill=(245, 248, 252, 255))
    d.line(prof, fill=(60, 60, 55, 255), width=5)
    d.text((300, 890), 'BEFORE: 2,950 M', font=font(40), fill=WHITE, stroke_width=5, stroke_fill=(0, 0, 0))

    # debris flowing out and piling up in the valley
    for ph, r, off, sp in PART:
        if ph > f:
            continue
        s = (tt - t_of(max(ph, 0.03) * TOP)) * 520 * sp if not done else 2000
        x, y = path_pos(min(s, 1100))
        if s >= 1100:
            continue
        d.ellipse([x - r, y - r + off * 0.2, x + r, y + r + off * 0.2], fill=ROCK + (255,), outline=(70, 50, 35, 255), width=2)
    pile = 90 * f
    d.polygon([(700, GROUND), (850, GROUND - pile * 0.8), (1000, GROUND - pile), (1080, GROUND - pile), (1080, GROUND)], fill=ROCK + (255,))

    # pools: one per 100,000, filling with rock
    shown = n / 100_000
    for k in range(11):
        x, y = 70 + (k % 6) * 92, 650 + (k // 6) * 62
        fr = min(max(shown - k, 0), 1)
        pop = max(0, 1 - (tt - t_of((k + 1) * 100_000)) / 0.25) if fr >= 1 and not done and (k + 1) * 100_000 <= TOP else 0
        pool(d, x, y, fr, pop)
    d.text((24, GROUND + 60), 'MOUNT ST. HELENS, WASHINGTON', font=font(44), fill=WHITE, stroke_width=5, stroke_fill=(0, 0, 0))

    # top band
    d.rectangle([0, 0, W, 590], fill=(10, 18, 34, 255))
    d.rectangle([0, 590, W, 598], fill=ORANGE + (255,))

    # gauge on the right
    gx, g0, g1 = 1026, 1700, 760
    d.rounded_rectangle([gx - 34, g1 - 70, gx + 34, g0 + 26], 14, fill=(0, 0, 0, 170))
    d.rectangle([gx - 6, g1, gx + 6, g0], fill=(255, 255, 255, 110))
    gy = g0 - f * (g0 - g1)
    d.rectangle([gx - 6, gy, gx + 6, g0], fill=ORANGE + (255,))
    for m in range(1, 11):
        yy = g0 - m * 100_000 / TOP * (g0 - g1)
        d.line([(gx - 12, yy), (gx + 12, yy)], fill=YELLOW + (255,) if n >= m * 100_000 else (255, 255, 255, 255), width=3)
    d.rectangle([gx - 30, g1 - 5, gx + 30, g1 + 5], fill=RED + (255,))
    d.ellipse([gx - 20, gy - 14, gx + 20, gy + 14], fill=(250, 250, 250, 255), outline=(0, 0, 0, 255), width=3)

    d = ImageDraw.Draw(img)
    d.rounded_rectangle([36, 40, 392, 112], 16, fill=RED)
    d.text((56, 48), 'UNREAL BUT TRUE', font=font(46), fill=WHITE)
    tag = 'USA · 1980'
    ft = font(46)
    d.text((W - 36 - d.textlength(tag, font=ft), 50), tag, font=ft, fill=WHITE, stroke_width=4, stroke_fill=(0, 0, 0))
    f_t = font(36)
    s = '1.1 MILLION'
    d.text((gx - 44 - d.textlength(s, font=f_t), g1 - 26), s, font=f_t, fill=RED if not done else YELLOW, stroke_width=5, stroke_fill=(0, 0, 0))

    s = '1.1 MILLION' if done else f'{round(n / 1000) * 1000:,.0f}'
    text_c(d, 120, s, fit(d, s, 230, 1030), fill=ORANGE, stroke=10)
    s2 = 'OLYMPIC POOLS OF ROCK, SLIDING AWAY'
    text_c(d, 392, s2, fit(d, s2, 52, 1010), fill=WHITE, stroke=6)

    y_cap = 478
    if t >= END_Q:
        text_c(d, y_cap, 'WERE YOU RIGHT?', font(80), fill=YELLOW, stroke=8)
    elif t >= AFTER:
        text_c(d, y_cap, CAP_AFTER, fit(d, CAP_AFTER, 72, 1010), fill=WHITE, stroke=8)
    elif done:
        pop = min(1, (t - CLIMB) / 0.12)
        text_c(d, y_cap, CAP_DONE, fit(d, CAP_DONE, int(58 + 20 * pop), 1010), fill=YELLOW, stroke=8)
    elif tt < 2.3:
        s = 'GUESS: HOW MANY POOLS?'
        text_c(d, y_cap, s, fit(d, s, 76, 1010), stroke=8)
    else:
        m = int(n // 100_000) * 100_000
        if m and tt - t_of(m) < 1.0:
            pop = min(1, (tt - t_of(m)) / 0.12)
            s = f'PAST {m:,}!'
            text_c(d, y_cap, s, font(int(62 + 18 * pop)), fill=YELLOW, stroke=8)
        else:
            text_c(d, y_cap, 'STILL SLIDING' + ('...' if int(tt * 2) % 2 else ''), font(64), stroke=8)
    return img.convert('RGB')


CAP_DONE = os.environ.get('CAP_DONE', 'THE BIGGEST LANDSLIDE EVER RECORDED')
CAP_AFTER = os.environ.get('CAP_AFTER', '57 DIED · THE TOP LOST 400 M')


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
    print('wrote', out, 'beats', [(m, round(t_of(m * 100_000), 2)) for m in range(1, 12)], 'total', TOTAL)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == '--still':
        for s in map(float, sys.argv[3:]):
            frame(s).save(f'{sys.argv[1]}_{s:05.2f}.png')
    else:
        main()
