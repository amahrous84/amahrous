#!/usr/bin/env python3
"""Code-rendered Short: the 26 December 2004 Sumatra-Andaman earthquake.

One event, one growing measurement: the fault rupture racing north from off Aceh,
Sumatra, past the Nicobar Islands to the Andaman Islands on a real map, with a km
counter climbing to about 1,300 km. The dashed red outline of the whole rupture and the
red 1,300 KM gauge line are on screen from frame 0. At the end tsunami rings spread.

The rupture is drawn as a smooth line along the trench west of the islands; it is not
the exact fault trace, and the timing is not real time. Facts and sources: see the
publish entry. Land outline: Natural Earth 1:50m land (public domain, cached mask).

Usage: python3 pipeline/anim_sumatra.py out.mp4 [audio_dir]
       python3 pipeline/anim_sumatra.py prefix --still 0 0.5 1 2
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(ROOT, 'fonts', 'Anton-Regular.ttf')
LAND_CACHE = os.path.join(ROOT, '.cache', 'land_mask_4096.png')
TOP = 1300.0
CLIMB = float(os.environ.get('CLIMB', '10.0'))
TOTAL = float(os.environ.get('TOTAL', '19.0'))
LINE_AT = [float(x) for x in os.environ.get('LINE_AT', '0.1,3.0,9.9,13.0').split(',')]
AFTER = float(os.environ.get('AFTER', str(LINE_AT[-1] - 0.1)))
END_Q = TOTAL - 0.7
LAT0, LON0 = 8.6, 94.6
CX, CY = 470, 1259
PK = 0.86                                  # px per km
KX = 111.32 * math.cos(math.radians(LAT0)) * PK
KY = 110.57 * PK
YELLOW, RED, WHITE, ORANGE = (255, 225, 90), (235, 45, 45), (255, 255, 255), (255, 150, 50)
OCEAN, LAND = np.array([24, 84, 150], np.float32), np.array([92, 150, 86], np.float32)

PATH = [(3.32, 95.85), (4.4, 94.75), (5.7, 93.95), (7.0, 93.4), (8.5, 92.95), (10.0, 92.55),
        (11.5, 92.35), (13.0, 92.45), (14.5, 92.75), (15.5, 93.0)]   # epicentre (USGS) then north


def xy(lat, lon):
    return CX + (lon - LON0) * KX, CY - (lat - LAT0) * KY


def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


# cut the path at 1,300 km
SEG = []
acc = 0.0
for a, b in zip(PATH, PATH[1:]):
    L = hav(a, b)
    if acc + L >= TOP:
        f = (TOP - acc) / L
        b = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
        SEG.append((a, b, acc, TOP - acc))
        break
    SEG.append((a, b, acc, L))
    acc += L
END = SEG[-1][1]


def point_at(km):
    for a, b, s, L in SEG:
        if km <= s + L:
            f = (km - s) / L
            return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
    return END


def km_at(t):
    u = min(max(t / CLIMB, 0), 1)
    return TOP * (0.05 + 0.95 * (1 - (1 - u) ** 1.4))


def t_of_km(km):
    u = 1 - (1 - (km / TOP - 0.05) / 0.95) ** (1 / 1.4)
    return u * CLIMB


PLACES = [  # name, lat, lon, km along the rupture where it is "passed", label side
    ('BANDA ACEH', 5.55, 95.32, 230, 'r'),
    ('NICOBAR ISLANDS', 8.0, 93.55, 560, 'r'),
    ('ANDAMAN ISLANDS', 12.0, 92.85, 1000, 'r'),
    ('PHUKET', 7.88, 98.39, None, 'r'),
    ('SUMATRA', 3.0, 97.6, None, 'c'),
    ('MYANMAR', 16.6, 96.6, None, 'c'),
    ('THAILAND', 15.0, 100.2, None, 'c'),
]


def nearest_km(la, lo):
    best = (1e9, 0)
    k = 0.0
    while k <= TOP:
        pla, plo = point_at(k)
        dd = hav((la, lo), (pla, plo))
        best = min(best, (dd, k))
        k += 5
    return best[1]


PLACES = [(n, la, lo, (round(nearest_km(la, lo)) if k else None), sd) for n, la, lo, k, sd in PLACES]


def font(size):
    return ImageFont.truetype(FONT, size)


MASKF = (np.array(Image.open(LAND_CACHE)) > 127).astype(np.float32)
MH, MW = MASKF.shape
YY, XX = np.mgrid[598:H, 0:W].astype(np.float32)
LATG = LAT0 - (YY - CY) / KY
LONG = LON0 + (XX - CX) / KX
fx = ((LONG + 180) % 360) / 360 * MW - 0.5
fy = np.clip((90 - LATG) / 180 * MH - 0.5, 0, MH - 1.001)
x0, y0 = np.floor(fx).astype(np.int32), np.floor(fy).astype(np.int32)
ax, ay = fx - x0, fy - y0
x0m, x1m = x0 % MW, (x0 + 1) % MW
V = (MASKF[y0, x0m] * (1 - ax) + MASKF[y0, x1m] * ax) * (1 - ay) + \
    (MASKF[y0 + 1, x0m] * (1 - ax) + MASKF[y0 + 1, x1m] * ax) * ay
LV = np.clip((V - 0.35) / 0.3, 0, 1)[..., None]
BASE = Image.fromarray((OCEAN * (1 - LV) + LAND * LV).astype(np.uint8))


def text_c(d, y, s, f, fill=WHITE, stroke=7, cx=W / 2):
    w = d.textlength(s, font=f)
    d.text((cx - w / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))


def fit(d, s, size, maxw):
    f = font(size)
    while d.textlength(s, font=f) > maxw and size > 30:
        size -= 4
        f = font(size)
    return f


def path_pts(km_to, step=8):
    pts, k = [], 0.0
    while k < km_to:
        pts.append(xy(*point_at(k)))
        k += step
    pts.append(xy(*point_at(km_to)))
    return pts


FULL = path_pts(TOP)


def frame(t):
    tt = min(t, CLIMB)
    km = km_at(tt)
    done = t >= CLIMB
    shake = 0 if done else 5
    ox, oy = shake * math.sin(t * 53), shake * math.cos(t * 47)
    img = Image.new('RGB', (W, H), (10, 18, 34))
    img.paste(BASE, (int(ox), 598 + int(oy)))
    d = ImageDraw.Draw(img, 'RGBA')

    # tsunami rings after the rupture
    if done:
        a = t - CLIMB
        cxm, cym = xy(*point_at(TOP / 2))
        for k in range(3):
            r = 60 + 520 * (((a * 0.45) + k / 3) % 1.0)
            al = int(220 * max(0, 1 - r / 600))
            d.ellipse([cxm - r * 0.75, cym - r * 1.25, cxm + r * 0.75, cym + r * 1.25], outline=(210, 240, 255, al), width=8)

    # target outline of the whole rupture
    for i in range(0, len(FULL) - 1, 2):
        d.line([FULL[i], FULL[i + 1]], fill=RED + (255,) if not done else YELLOW + (255,), width=6)
    ex, ey = FULL[-1]
    d.ellipse([ex - 12, ey - 12, ex + 12, ey + 12], outline=RED + (255,) if not done else YELLOW + (255,), width=5)

    # the rupture so far: glowing crack
    pts = path_pts(km)
    for wdt, col in ((34, (255, 90, 40, 90)), (18, (255, 120, 50, 200)), (7, (255, 245, 200, 255))):
        d.line(pts, fill=col, width=wdt, joint='curve')
    tx, ty = pts[-1]
    if not done:
        for k in range(3):
            r = 25 + 110 * (((t * 2.2) + k / 3) % 1.0)
            d.ellipse([tx - r, ty - r, tx + r, ty + r], outline=(255, 230, 160, int(240 * (1 - (r - 25) / 110))), width=7)
    sx, sy = xy(*PATH[0])
    d.ellipse([sx - 14, sy - 14, sx + 14, sy + 14], fill=YELLOW + (255,), outline=(0, 0, 0, 255), width=3)

    # places
    f_m = font(40)
    for name, la, lo, k, side in PLACES:
        x, y = xy(la, lo)
        x += ox
        y += oy
        lit = k is not None and km >= k
        hit = lit and tt - t_of_km(k) < 1.1
        if k is not None or name == 'PHUKET':
            rr = 13 if hit else 9
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(YELLOW if lit else WHITE) + (255,), outline=(0, 0, 0, 255), width=3)
            lx = x + 20
            if lx + d.textlength(name, font=f_m) > W - 110:
                lx = x - 20 - d.textlength(name, font=f_m)
            col = YELLOW if lit else (RED if name == 'ANDAMAN ISLANDS' and not done else WHITE)
            d.text((lx, y - 24), name, font=f_m, fill=col, stroke_width=5, stroke_fill=(0, 0, 0))
        else:
            w = d.textlength(name, font=f_m)
            d.text((x - w / 2, y - 20), name, font=f_m, fill=(235, 245, 235), stroke_width=5, stroke_fill=(0, 0, 0))
    d.text((24, 1830), 'INDIAN OCEAN', font=font(44), fill=(200, 225, 255), stroke_width=5, stroke_fill=(0, 0, 0))

    # top band
    d.rectangle([0, 0, W, 590], fill=(10, 18, 34, 255))
    d.rectangle([0, 590, W, 598], fill=ORANGE + (255,))

    # gauge on the right: km, red 1,300 line from frame 0
    gx, g0, g1 = 1026, 1820, 760
    d.rounded_rectangle([gx - 34, g1 - 70, gx + 34, g0 + 26], 14, fill=(0, 0, 0, 170))
    d.rectangle([gx - 6, g1, gx + 6, g0], fill=(255, 255, 255, 110))
    gy = g0 - km / TOP * (g0 - g1)
    d.rectangle([gx - 6, gy, gx + 6, g0], fill=ORANGE + (255,))
    for _, _, _, k, _ in PLACES:
        if k:
            yy = g0 - k / TOP * (g0 - g1)
            d.line([(gx - 16, yy), (gx + 16, yy)], fill=YELLOW + (255,) if km >= k else (255, 255, 255, 255), width=4)
    d.rectangle([gx - 30, g1 - 5, gx + 30, g1 + 5], fill=RED + (255,))
    d.ellipse([gx - 20, gy - 14, gx + 20, gy + 14], fill=(250, 250, 250, 255), outline=(0, 0, 0, 255), width=3)

    d = ImageDraw.Draw(img)
    d.rounded_rectangle([36, 40, 392, 112], 16, fill=RED)
    d.text((56, 48), 'UNREAL BUT TRUE', font=font(46), fill=WHITE)
    tag = 'INDIAN OCEAN · 2004'
    ft = font(46)
    d.text((W - 36 - d.textlength(tag, font=ft), 50), tag, font=ft, fill=WHITE, stroke_width=4, stroke_fill=(0, 0, 0))
    f_t = font(40)
    s = '1,300 KM'
    d.text((gx - 48 - d.textlength(s, font=f_t), g1 - 30), s, font=f_t, fill=RED if not done else YELLOW, stroke_width=5, stroke_fill=(0, 0, 0))

    s = f'{round(km / 10) * 10:,.0f} KM'
    text_c(d, 120, s, fit(d, s, 230, 1030), fill=ORANGE, stroke=10)
    s2 = 'OF SEAFLOOR RIPPED OPEN'
    text_c(d, 392, s2, fit(d, s2, 54, 1010), fill=WHITE, stroke=6)

    y_cap = 478
    if t >= END_Q:
        text_c(d, y_cap, 'WERE YOU RIGHT?', font(80), fill=YELLOW, stroke=8)
    elif t >= AFTER:
        text_c(d, y_cap, CAP_AFTER, fit(d, CAP_AFTER, 72, 1010), fill=WHITE, stroke=8)
    elif done:
        pop = min(1, (t - CLIMB) / 0.12)
        text_c(d, y_cap, CAP_DONE, fit(d, CAP_DONE, int(60 + 20 * pop), 1010), fill=YELLOW, stroke=8)
    elif tt < 2.3:
        s = 'GUESS: HOW LONG DOES IT GET?'
        text_c(d, y_cap, s, fit(d, s, 72, 1010), stroke=8)
    else:
        ms = [(t_of_km(k), 'PAST ' + n) for n, _, _, k, _ in PLACES if k] + [(t_of_km(v), f'PAST {v:,} KM!') for v in (500, 800, 1200)]
        ms = [m for m in ms if m[0] <= tt]
        if ms and tt - max(ms)[0] < 1.1:
            tp, s = max(ms)
            pop = min(1, (tt - tp) / 0.12)
            text_c(d, y_cap, s, fit(d, s, int(60 + 18 * pop), 1010), fill=YELLOW, stroke=8)
        else:
            text_c(d, y_cap, 'STILL TEARING NORTH' + ('...' if int(tt * 2) % 2 else ''), font(64), stroke=8)
    return img


CAP_DONE = os.environ.get('CAP_DONE', 'A MAGNITUDE 9.1 EARTHQUAKE')
CAP_AFTER = os.environ.get('CAP_AFTER', 'ABOUT 228,000 DEAD IN 14 COUNTRIES')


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
    print('wrote', out, 'end', END, 'beats', [(n, round(t_of_km(k), 2)) for n, _, _, k, _ in PLACES if k], 'total', TOTAL)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == '--still':
        for s in map(float, sys.argv[3:]):
            frame(s).save(f'{sys.argv[1]}_{s:05.2f}.png')
    else:
        main()
