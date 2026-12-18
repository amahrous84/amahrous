#!/usr/bin/env python3
"""Code-rendered Short: the 1929 Grand Banks undersea landslide that cut 12 transatlantic cables.

One event, one growing measurement: a map of the Grand Banks slope with 12 cables; a mud
avalanche (turbidity current) spreads downslope from the epicentre and snaps them one by one.
Counter: cables cut, with an elapsed-hours clock. First six broke at the quake, the last
about 13 h 17 min later (EARTH Magazine 2017; EarthDate 246). Intermediate break times are
drawn evenly, not exact. Follows pipeline/FORMAT.md.

Usage: CLIMB=.. TOTAL=.. LINE_AT=a,b,c,d python3 pipeline/anim_grand_banks.py out.mp4 [audio_dir]
       python3 pipeline/anim_grand_banks.py prefix --still 0 0.5 1 2
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(ROOT, 'fonts', 'Anton-Regular.ttf')
CLIMB = float(os.environ.get('CLIMB', '11'))
TOTAL = float(os.environ.get('TOTAL', '19'))
LINE_AT = [float(x) for x in os.environ.get('LINE_AT', '0.1,3.6,11,15').split(',')]
YELLOW, RED, WHITE = (255, 225, 90), (235, 45, 45), (255, 255, 255)
EPI = (430, 700)
NC = 12
CY = [760 + k * 88 for k in range(NC)]          # cable y positions (screen), top = shallow
# screen time each cable snaps: first six fast at the start, the rest spread to CLIMB
CUT_T = [0.0 + 0.2 * k for k in range(6)] + list(np.linspace(2.6, CLIMB, 6))
CUT_H = [0.0] * 6 + [1.0, 3.0, 5.0, 7.5, 10.3, 13.29]   # elapsed hours shown (last is 13 h 17 min)
rng = np.random.default_rng(1929)


def font(s):
    return ImageFont.truetype(FONT, s)


def text_c(d, y, s, f, fill=WHITE, stroke=7, cx=W / 2):
    w = d.textlength(s, font=f)
    d.text((cx - w / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))


def fit(d, s, size, maxw):
    f = font(size)
    while d.textlength(s, font=f) > maxw and size > 30:
        size -= 4
        f = font(size)
    return f


def cable_y(k, x):
    return CY[k] + 18 * math.sin(x / 170 + k * 0.7) - (x - W / 2) * 0.05


def front_y(t):
    """Screen y reached by the avalanche front at time t (passes each cable at its cut time)."""
    pts_t = [-0.3] + CUT_T
    pts_y = [EPI[1]] + [CY[k] + 6 for k in range(NC)]
    if t >= pts_t[-1]:
        return pts_y[-1] + (t - pts_t[-1]) * 25
    return float(np.interp(t, pts_t, pts_y))


def hours(t):
    return float(np.interp(t, CUT_T, CUT_H))


def bg():
    g = np.linspace(0, 1, H)[:, None]
    top, bot = np.array([110, 190, 235]), np.array([20, 60, 130])
    col = top * (1 - g) + bot * g
    img = Image.fromarray(np.repeat(col[:, None, :], W, 1).astype(np.uint8), 'RGB')
    d = ImageDraw.Draw(img, 'RGBA')
    # shallow bank (lighter) and Newfoundland coast at the top
    d.polygon([(0, 560), (300, 600), (620, 640), (900, 610), (W, 580), (W, 0), (0, 0)], fill=(150, 215, 240, 255))
    d.polygon([(0, 330), (160, 300), (260, 360), (380, 290), (520, 340), (640, 260), (800, 310), (960, 250), (W, 280),
               (W, 0), (0, 0)], fill=(96, 170, 96, 255))
    d.text((40, 470), 'GRAND BANKS', font=font(34), fill=(40, 90, 130))
    return img


BG = bg()


def frame(t):
    img = BG.copy()
    d = ImageDraw.Draw(img, 'RGBA')
    fy = front_y(t)
    # mud avalanche: a fan spreading downslope from the epicentre
    if fy > EPI[1]:
        spread = (fy - EPI[1]) * 0.55 + 60
        pts = [(EPI[0] - 40, EPI[1] - 20), (EPI[0] + 40, EPI[1] - 20)]
        right = [(EPI[0] + 40 + spread * ((y - EPI[1]) / max(fy - EPI[1], 1)) ** 0.8 + 14 * math.sin(y / 40 + t * 6), y)
                 for y in np.linspace(EPI[1], fy, 24)]
        left = [(EPI[0] - 40 - spread * 0.8 * ((y - EPI[1]) / max(fy - EPI[1], 1)) ** 0.8 + 14 * math.sin(y / 33 - t * 5), y)
                for y in np.linspace(fy, EPI[1], 24)]
        d.polygon(pts[1:] + right + [(EPI[0], fy + 30)] + left + pts[:1], fill=(150, 105, 60, 235))
        # churning front
        for k in range(18):
            a = rng.uniform(0, math.pi)
            r = rng.uniform(12, 30)
            ox = EPI[0] + math.cos(a) * spread * rng.uniform(-0.8, 1.0)
            oy = fy + math.sin(a) * rng.uniform(-10, 30)
            d.ellipse([ox - r, oy - r, ox + r, oy + r], fill=(185, 140, 90, 220))
    # cables
    ncut = 0
    for k in range(NC):
        cut = t >= CUT_T[k]
        ncut += cut
        pts = [(x, cable_y(k, x)) for x in range(0, W + 20, 20)]
        if not cut:
            d.line(pts, fill=(250, 250, 250, 255), width=7)
        else:
            gx = EPI[0] + (k * 37 % 120) - 40
            d.line([p for p in pts if p[0] < gx - 24], fill=RED + (255,), width=7)
            d.line([p for p in pts if p[0] > gx + 24], fill=RED + (255,), width=7)
            dt = t - CUT_T[k]
            if dt < 0.5:
                r = 30 + 90 * dt
                gy = cable_y(k, gx)
                for j in range(10):
                    a = j * math.pi / 5 + k
                    d.line([(gx + math.cos(a) * r * 0.4, gy + math.sin(a) * r * 0.4),
                            (gx + math.cos(a) * r, gy + math.sin(a) * r)], fill=YELLOW + (255,), width=6)
    # target: the deepest cable, visible from frame 0
    ly = cable_y(NC - 1, 60)
    d.text((24, ly - 58), 'CABLE 12', font=font(40), fill=YELLOW if t >= CUT_T[-1] else WHITE,
           stroke_width=5, stroke_fill=(0, 0, 0))
    # epicentre star
    s = 34 + 6 * math.sin(t * 10)
    star = [(EPI[0] + (s if i % 2 == 0 else s * 0.45) * math.cos(i * math.pi / 5 - math.pi / 2),
             EPI[1] + (s if i % 2 == 0 else s * 0.45) * math.sin(i * math.pi / 5 - math.pi / 2)) for i in range(10)]
    d.polygon(star, fill=YELLOW + (255,), outline=(0, 0, 0))

    d = ImageDraw.Draw(img)
    d.rounded_rectangle([36, 40, 392, 112], 16, fill=RED)
    d.text((56, 48), 'UNREAL BUT TRUE', font=font(46), fill=WHITE)
    tag = 'ATLANTIC · 1929'
    d.text((W - 36 - d.textlength(tag, font=font(46)), 48), tag, font=font(46), fill=WHITE, stroke_width=4,
           stroke_fill=(0, 0, 0))
    big = f'{ncut} CABLES CUT' if ncut != 1 else '1 CABLE CUT'
    text_c(d, 120, big, fit(d, big, 160, 1020), fill=YELLOW, stroke=10)
    hh = hours(t)
    clock = f'+{int(hh)} H {int((hh % 1) * 60):02d} MIN AFTER THE QUAKE'
    text_c(d, 310, clock, fit(d, clock, 56, 1000), fill=WHITE, stroke=6)
    if t >= CLIMB:
        s2 = '28 PEOPLE DIED IN THE TSUNAMI' if t >= LINE_AT[3] - 0.1 else 'THE MUD RACED AT UP TO 100 KM/H'
        text_c(d, 395, s2, fit(d, s2, 66, 1010), stroke=7)
        if t >= TOTAL - 0.8:
            text_c(d, 475, 'WERE YOU RIGHT?', font(60), fill=YELLOW, stroke=7)
    elif t < 2.4:
        text_c(d, 395, 'GUESS: HOW MANY CABLES DID IT CUT?', fit(d, 'GUESS: HOW MANY CABLES DID IT CUT?', 66, 1010))
    else:
        s2 = 'AN UNDERSEA MUD AVALANCHE'
        text_c(d, 395, s2, font(62), stroke=7)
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
        mix = ''.join(f'[a{k}]' for k in range(len(clips)))
        cmd += ['-filter_complex', parts + f'{mix}amix=inputs={len(clips)}:normalize=0[aout]',
                '-map', '0:v', '-map', '[aout]', '-c:a', 'aac', '-b:a', '160k', '-t', str(TOTAL)]
    cmd += ['-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', out]
    subprocess.run(cmd, check=True)
    print('wrote', out, 'cuts', [round(x, 2) for x in CUT_T], 'total', TOTAL)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == '--still':
        for s in map(float, sys.argv[3:]):
            frame(s).save(f'{sys.argv[1]}_{s:05.2f}.png')
    else:
        main()
