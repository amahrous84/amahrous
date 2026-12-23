#!/usr/bin/env python3
"""Code-rendered Short: the 1986 Lake Nyos gas cloud, Cameroon.

One event, one growing measurement: a top-down map of the valleys below Lake Nyos, with
the invisible CO2 cloud (drawn pale) flowing down them and a distance counter. The target
village (Subum, about 10 km from the lake) is marked from frame 0. Follows pipeline/FORMAT.md.

Facts (two sources each, see the spec description):
  21 August 1986, about 9:30 pm. About 1,700 people died (USGS OFR 87-97 "at least 1700";
  USGS image page 1,700; Wikipedia 1,746; NASA "nearly 1,800"). Subum, about 10 km from the
  lake, was hit (USGS OFR 87-97; Wikipedia lists Subum among villages within 23 km; Wikipedia
  says people died up to 25 km away). Cloud about 50 m thick (Wikipedia; USGS 100 to 50 m).
  CO2 is heavier than air, so it flowed down the valleys.

Usage: python3 pipeline/anim_nyos.py out.mp4 [audio_dir]
       python3 pipeline/anim_nyos.py prefix --still 0 0.5 1 2
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(ROOT, 'fonts', 'Anton-Regular.ttf')
TOP_KM = 10
CLIMB = float(os.environ.get('CLIMB', '9'))
TOTAL = float(os.environ.get('TOTAL', '18'))
LINE_AT = [float(x) for x in os.environ.get('LINE_AT', '0.1,4.5,9,12').split(',')]
D0 = 0.8
YELLOW, RED, WHITE = (255, 225, 90), (230, 40, 40), (255, 255, 255)
rng = np.random.default_rng(1986)

LAKE = (560, 720)
# main valley: lake -> Nyos -> Subum, as (x, y) control points with km along it
MAIN = [(560, 760), (600, 900), (540, 1060), (620, 1230), (520, 1400), (600, 1560), (540, 1720), (590, 1820)]
BRANCH = [(600, 900), (760, 1000), (880, 1150), (930, 1330)]   # toward Cha
BRANCH2 = [(540, 1060), (360, 1130), (220, 1260), (150, 1420)]  # toward Fang


def font(size):
    return ImageFont.truetype(FONT, size)


def resample(pts, n=400):
    pts = np.array(pts, float)
    seg = np.hypot(*np.diff(pts, axis=0).T)
    cum = np.concatenate([[0], np.cumsum(seg)])
    s = np.linspace(0, cum[-1], n)
    xs = np.interp(s, cum, pts[:, 0]); ys = np.interp(s, cum, pts[:, 1])
    # smooth
    k = np.ones(15) / 15
    xs = np.convolve(np.pad(xs, 7, mode='edge'), k, 'valid'); ys = np.convolve(np.pad(ys, 7, mode='edge'), k, 'valid')
    return np.stack([xs, ys], 1), s / cum[-1]


MP, MF = resample(MAIN)
B1, B1F = resample(BRANCH, 200)
B2, B2F = resample(BRANCH2, 200)
KM_MAIN = 10.0           # the main valley spans 10 km to Subum
KM_B1 = 6.0              # branch lengths (illustrative)
KM_B2 = 6.5
B1_AT = 1.3              # km along the main valley where branches split
B2_AT = 3.2
VILLAGES = [('NYOS', 2.0, 'main'), ('CHA', 6.0, 'b1'), ('FANG', 6.5, 'b2'), ('SUBUM', 10.0, 'main')]


def pt_on(path, frac):
    pts, f = path
    i = min(int(frac * (len(pts) - 1)), len(pts) - 1)
    return pts[i]


def km_main(t):
    u = min(max(t / CLIMB, 0), 1)
    return D0 + (TOP_KM - D0) * (1 - (1 - u) ** 1.5)


def t_of(km):
    u = 1 - (1 - (km - D0) / (TOP_KM - D0)) ** (1 / 1.5)
    return u * CLIMB


def ground():
    img = Image.new('RGB', (W, H), (120, 170, 90))
    d = ImageDraw.Draw(img)
    r = np.random.default_rng(7)
    for _ in range(900):  # patches of grass and forest
        x, y = r.uniform(0, W), r.uniform(560, H)
        s = r.uniform(10, 40)
        c = [(105, 150, 80), (120, 165, 88), (95, 140, 75), (128, 170, 92)][int(r.integers(0, 4))]
        d.ellipse([x - s, y - s * 0.7, x + s, y + s * 0.7], fill=c)
    # ridges (darker) between valleys
    for _ in range(140):
        x, y = r.uniform(0, W), r.uniform(560, H)
        d.ellipse([x - 26, y - 14, x + 26, y + 14], fill=(78, 120, 66))
    img = img.filter(ImageFilter.GaussianBlur(2))
    d = ImageDraw.Draw(img)
    for pts in (MP, B1, B2):   # valley floors and the river
        d.line([tuple(p) for p in pts], fill=(190, 200, 140), width=100, joint='curve')
    for pts in (MP, B1, B2):
        d.line([tuple(p) for p in pts], fill=(70, 140, 200), width=8, joint='curve')
    # crater rim and lake
    d.ellipse([LAKE[0] - 150, LAKE[1] - 110, LAKE[0] + 150, LAKE[1] + 110], fill=(110, 95, 70))
    d.ellipse([LAKE[0] - 120, LAKE[1] - 85, LAKE[0] + 120, LAKE[1] + 85], fill=(150, 110, 60))  # the lake turned red-brown
    # sky band at the top behind the counter
    sky = Image.new('RGB', (W, 560), (0, 0, 0))
    g = np.linspace(0, 1, 560)[:, None]
    col = np.array([80, 140, 215]) * (1 - g) + np.array([175, 215, 240]) * g
    sky = Image.fromarray(np.repeat(col[:, None, :], W, 1).astype(np.uint8), 'RGB')
    img.paste(sky, (0, 0))
    d.polygon([(0, 560), (0, 520), (200, 470), (420, 530), (640, 460), (860, 520), (W, 480), (W, 560)], fill=(95, 140, 80))
    return img


BASE = ground()


def house(d, x, y, grey):
    c = (150, 150, 150) if grey else (215, 120, 70)
    for dx, dy in ((-34, -6), (0, 10), (32, -10), (-10, -30)):
        d.rectangle([x + dx - 13, y + dy - 10, x + dx + 13, y + dy + 10], fill=c, outline=(40, 30, 20))
        d.polygon([(x + dx - 16, y + dy - 10), (x + dx + 16, y + dy - 10), (x + dx, y + dy - 24)], fill=(90, 70, 50), outline=(40, 30, 20))


def text_c(d, y, s, f, fill=WHITE, stroke=7, cx=W / 2):
    w = d.textlength(s, font=f)
    d.text((cx - w / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))


def fit(d, s, size, maxw):
    f = font(size)
    while d.textlength(s, font=f) > maxw and size > 30:
        size -= 4
        f = font(size)
    return f


def reach(t):
    """km reached on main valley, branch 1, branch 2."""
    km = km_main(min(t, CLIMB))
    b1 = min(max(km - B1_AT, 0) * 0.9, KM_B1)
    b2 = min(max(km - B2_AT, 0) * 1.0, KM_B2)
    return km, b1, b2


def cloud_layer(t):
    km, b1, b2 = reach(t)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    # puff over the lake
    for k in range(10):
        a = k * 0.63 + t * 0.8
        r = 70 + 20 * math.sin(t * 2 + k)
        x, y = LAKE[0] + 90 * math.cos(a), LAKE[1] + 60 * math.sin(a)
        d.ellipse([x - r, y - r * 0.7, x + r, y + r * 0.7], fill=(248, 250, 252, 200))
    for pts, frac, wid in ((MP, km / KM_MAIN, 1.0), (B1, b1 / KM_B1, 0.8), (B2, b2 / KM_B2, 0.8)):
        if frac <= 0:
            continue
        n = int(frac * (len(pts) - 1))
        for i in range(0, n + 1, 4):
            x, y = pts[i]
            front = (n - i) < 30
            r = wid * (62 + 16 * math.sin(i * 0.31 + t * 5)) * (1.25 if front else 1)
            d.ellipse([x - r, y - r * 0.75, x + r, y + r * 0.75], fill=(248, 250, 252, 185))
    lay = lay.filter(ImageFilter.GaussianBlur(9))
    return lay, (km, b1, b2)


def frame(t):
    img = BASE.copy().convert('RGBA')
    lay, (km, b1, b2) = cloud_layer(t)
    d0 = ImageDraw.Draw(img)
    reached_v = {}
    for name, vkm, br in VILLAGES:
        if br == 'main':
            p = MP[int(vkm / KM_MAIN * (len(MP) - 1))]; hit = km >= vkm
        elif br == 'b1':
            p = B1[-1]; hit = b1 >= KM_B1 - 0.05
        else:
            p = B2[-1]; hit = b2 >= KM_B2 - 0.05
        reached_v[name] = hit
        house(d0, p[0] + (70 if name != 'FANG' else 60), p[1], hit)
    img = Image.alpha_composite(img, lay)
    d = ImageDraw.Draw(img)
    # labels
    for name, vkm, br in VILLAGES:
        p = MP[int(vkm / KM_MAIN * (len(MP) - 1))] if br == 'main' else (B1[-1] if br == 'b1' else B2[-1])
        x = p[0] + 70
        if name == 'SUBUM':
            continue
        f = font(38)
        col = YELLOW if reached_v[name] else WHITE
        w = d.textlength(name, font=f)
        d.text((min(max(x - w / 2, 10), W - w - 10), p[1] + 30), name, font=f, fill=col, stroke_width=4, stroke_fill=(0, 0, 0))
    # target: Subum ring, from frame 0
    sp = MP[-1]
    sx, sy = sp[0] + 70, sp[1]
    pul = 6 * math.sin(t * 6)
    d.ellipse([sx - 95 - pul, sy - 70 - pul, sx + 95 + pul, sy + 70 + pul], outline=RED, width=8)
    lab = 'SUBUM, 10 KM AWAY' if t >= CLIMB else 'SUBUM'
    f = font(48)
    w = d.textlength(lab, font=f)
    d.text((sx - 110 - w, sy - 30), lab, font=f, fill=YELLOW if t >= CLIMB else RED, stroke_width=5, stroke_fill=(0, 0, 0))
    # lake label
    d.text((LAKE[0] + 140, LAKE[1] - 70), 'LAKE NYOS', font=font(44), fill=WHITE, stroke_width=5, stroke_fill=(0, 0, 0))
    # km ticks along the main valley
    for k in range(1, 10):
        p = MP[int(k / KM_MAIN * (len(MP) - 1))]
        on = km >= k
        d.text((p[0] - 120, p[1] - 18), f'{k} KM', font=font(30), fill=YELLOW if on else (235, 235, 235), stroke_width=3, stroke_fill=(0, 0, 0))

    # ---- text
    s = f'{km:.1f} KM' if km < 9.95 else '10 KM'
    text_c(d, 150, s, font(230), fill=YELLOW, stroke=10)
    d.rounded_rectangle([36, 40, 392, 112], 16, fill=RED)
    d.text((56, 48), 'UNREAL BUT TRUE', font=font(46), fill=WHITE)
    tag = 'CAMEROON · 1986'
    d.text((W - 36 - d.textlength(tag, font=font(46)), 48), tag, font=font(46), fill=WHITE, stroke_width=4, stroke_fill=(0, 0, 0))
    tt = min(t, CLIMB)
    passed = [(t_of(v), n) for n, v, br in VILLAGES if br == 'main' and n != 'SUBUM' and km >= v]
    if t >= CLIMB:
        cap = 'ABOUT 1,700 PEOPLE DIED THAT NIGHT' if t >= LINE_AT[3] - 0.1 else 'GAS FROM ONE LAKE'
        text_c(d, 430, cap, fit(d, cap, 76, 1010), stroke=8)
        if t >= TOTAL - 0.8:
            text_c(d, 515, 'WERE YOU RIGHT?', font(64), fill=YELLOW, stroke=7)
    elif tt < 2.3:
        cap = 'GUESS: HOW FAR DID THE GAS SPREAD?'
        text_c(d, 430, cap, fit(d, cap, 70, 1010), stroke=8)
    elif passed and tt - passed[-1][0] < 1.5:
        cap = 'PAST ' + passed[-1][1] + ' VILLAGE'
        pop = min(1, (tt - passed[-1][0]) / 0.12)
        text_c(d, 440, cap, fit(d, cap, int(58 + 20 * pop), 1010), fill=(130, 240, 150), stroke=8)
    elif tt < 5.5:
        cap = 'INVISIBLE CO2, HEAVIER THAN AIR'
        text_c(d, 440, cap, fit(d, cap, 64, 1010), stroke=8)
    else:
        cap = 'IT FLOWED DOWN THE VALLEYS'
        text_c(d, 440, cap, fit(d, cap, 64, 1010), stroke=8)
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
