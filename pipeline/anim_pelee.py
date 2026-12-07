#!/usr/bin/env python3
"""Code-rendered Short: Mount Pelee, 8 May 1902. A burning cloud (pyroclastic surge) crosses
Saint-Pierre, Martinique, in under a minute. Side view: volcano left, town right, the far edge
of the town marked from frame 0, a seconds counter running as the cloud swallows the houses.
Not real time and not to scale. Facts and sources: see the publish entry.

Usage: python3 pipeline/anim_pelee.py out.mp4 [audio_dir]
       python3 pipeline/anim_pelee.py prefix --still 0 0.5 1 2
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(ROOT, 'fonts', 'Anton-Regular.ttf')
W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(ROOT, 'fonts', 'Anton-Regular.ttf')
CLIMB = float(os.environ.get('CLIMB', '8.5'))
TOTAL = float(os.environ.get('TOTAL', '18.0'))
LINE_AT = [float(x) for x in os.environ.get('LINE_AT', '0.1,2.6,8.5,13.0').split(',')]
YELLOW, RED, WHITE = (255, 225, 90), (230, 40, 40), (255, 255, 255)
GROUND_Y = 1500
SEA_Y = 1580
X0, X1 = 330, 1040          # cloud front start / far edge of the town
TOWN0 = 470
SEC_END = 58                 # counter stops just under a minute
rng = np.random.default_rng(1902)
HOUSES = []
x = TOWN0
while x < X1 - 20:
    w = rng.uniform(44, 70)
    h = rng.uniform(70, 190)
    HOUSES.append((x + w / 2, w, h, tuple(int(c) for c in rng.choice([(235, 225, 205), (240, 210, 170), (225, 235, 240), (245, 235, 215)]))))
    x += w + rng.uniform(4, 10)
PUFFS = [(rng.uniform(0, 1), rng.uniform(-1, 1), rng.uniform(0.6, 1.2), rng.uniform(0, 6.3)) for _ in range(150)]


def font(size):
    return ImageFont.truetype(FONT, size)


def prog(t):
    u = min(max(t / CLIMB, 0), 1)
    return 0.12 + 0.88 * (1 - (1 - u) ** 1.25)


def t_of_x(xf):
    p = (xf - X0) / (X1 - X0)
    p = (p - 0.12) / 0.88
    return CLIMB * (1 - (1 - min(max(p, 0), 1)) ** (1 / 1.25))


def ground_y(x):
    # volcano slope from the summit (x=150) down to the shore at TOWN0
    if x < 150:
        return 720 + (150 - x) * 1.1
    if x < TOWN0:
        u = (x - 150) / (TOWN0 - 150)
        return 720 + (GROUND_Y - 720) * (u ** 0.8)
    return GROUND_Y


def sky():
    g = np.linspace(0, 1, H)[:, None]
    top, bot = np.array([70, 125, 195]), np.array([235, 200, 170])
    col = top * (1 - g) + bot * g
    return Image.fromarray(np.repeat(col[:, None, :], W, 1).astype(np.uint8), 'RGB')


SKY = sky()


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
    # inset: the seabed off Norway collapsing (loops so it always moves)
    px0, py0, px1, py1 = 24, 560, 430, 790
    d.rounded_rectangle([px0, py0, px1, py1], 18, fill=(12, 40, 80, 235), outline=WHITE, width=4)
    shelf = [(px0 + 6, py0 + 70), (px0 + 120, py0 + 80), (px1 - 60, py1 - 30), (px1 - 6, py1 - 24), (px1 - 6, py1 - 6), (px0 + 6, py1 - 6)]
    d.polygon(shelf, fill=(110, 140, 80, 255))
    ph = (t % 2.4) / 2.4
    for k in range(4):
        u = (ph + k * 0.25) % 1.0
        cx = px0 + 120 + u * (px1 - px0 - 200)
        cy = py0 + 80 + u * (py1 - py0 - 110) - 24
        r = 26 + 30 * u
        d.ellipse([cx - r * 1.4, cy - r * 0.8, cx + r * 1.4, cy + r * 0.8], fill=(40, 120, 200, int(255 - 120 * u)))
        for j in range(3):
            d.ellipse([cx - r * 1.4 - 30 * (j + 1), cy - 10 - 12 * j, cx - r * 1.4 - 30 * j, cy + 14 - 12 * j], fill=(220, 240, 255, 150))
    d.text((px0 + 16, py0 + 8), 'DAM 14 MILES UP', font=font(40), fill=WHITE, stroke_width=4, stroke_fill=(0, 0, 0))
    if t >= LINE_AT[2]:
        d.text((px0 + 16, py1 - 70), '20 MILLION TONS', font=font(52), fill=YELLOW, stroke_width=5, stroke_fill=(0, 0, 0))
    else:
        d.text((px0 + 16, py1 - 62), 'BURSTING...', font=font(40), fill=(255, 190, 90), stroke_width=4, stroke_fill=(0, 0, 0))
    pts = [(slope_x(m), y_of(m)) for m in np.arange(0, 16, 0.15)]
    d.polygon(pts + [(W, y_of(16)), (W, SEA_Y)], fill=(86, 110, 70, 255))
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
    d.text((W - 40 - d.textlength('IT STOPS HERE', font=font(46)), ty - 66), 'IT STOPS HERE' if not reached else '35 FT',
           font=font(46), fill=RED if not reached else YELLOW, stroke_width=5, stroke_fill=(0, 0, 0))

    d.text((24, SEA_Y + 40), 'JOHNSTOWN, PENNSYLVANIA', font=font(44), fill=WHITE, stroke_width=5, stroke_fill=(0, 0, 0))

    d = ImageDraw.Draw(img)
    s = f'{hm * 3.281:,.0f} FT'
    text_c(d, 150, s, font(230), fill=YELLOW, stroke=10)
    d.rounded_rectangle([36, 40, 392, 112], 16, fill=RED)
    d.text((56, 48), 'UNREAL BUT TRUE', font=font(46), fill=WHITE)
    d.text((W - 36 - d.textlength('USA · 1889', font=font(46)), 48), 'USA · 1889', font=font(46), fill=WHITE,
           stroke_width=4, stroke_fill=(0, 0, 0))
    y_cap = 440
    END_Q = TOTAL - 0.7
    if t >= END_Q:
        text_c(d, y_cap, 'WERE YOU RIGHT?', font(80), fill=YELLOW, stroke=8)
    elif t >= LINE_AT[3]:
        s = '2,209 PEOPLE DIED'
        text_c(d, y_cap, s, fit(d, s, 72, 1010), fill=WHITE, stroke=8)
    elif reached:
        pop = min(1, (t - CLIMB) / 0.12)
        s = 'A WALL OF WATER AT 40 MPH'
        text_c(d, y_cap, s, fit(d, s, int(60 + 16 * pop), 1010), fill=YELLOW, stroke=8)
    elif tt < 2.3:
        s = 'GUESS: HOW HIGH WAS THE WATER?'
        text_c(d, y_cap, s, fit(d, s, 74, 1010), stroke=8)
    else:
        ms = [(t_of(3.05), 'PAST 10 FT!'), (t_of(6.1), 'PAST 20 FT!'), (t_of(7.0), 'OVER THE HOUSE'), (t_of(9.0), 'PAST 3 FLOORS'), (t_of(9.15), 'PAST 30 FT!')]
        ms = [x for x in ms if x[0] <= tt]
        if ms:
            tp, s = max(ms)
            pop = min(1, (tt - tp) / 0.12)
            text_c(d, y_cap, s, fit(d, s, int(60 + 18 * pop), 1010), fill=(130, 240, 150), stroke=8)
    return img.convert('RGB')


def frame(t):
    tt = min(t, CLIMB)
    p = prog(tt)
    front = X0 + (X1 - X0) * p
    reached = t >= CLIMB
    sec = SEC_END * (p - 0.12) / 0.88
    img = SKY.copy().convert('RGBA')
    d = ImageDraw.Draw(img, 'RGBA')
    # sea and the volcano
    d.rectangle([0, SEA_Y, W, H], fill=(22, 86, 150, 255))
    for k in range(6):
        yy = SEA_Y + 30 + k * 40
        d.line([(xx, yy + 7 * math.sin(xx / 60 + t * 5 + k)) for xx in range(0, W + 30, 30)], fill=(120, 190, 240, 170), width=4)
    vol = [(xx, ground_y(xx)) for xx in range(-20, TOWN0 + 1, 10)] + [(W, GROUND_Y), (W, SEA_Y), (-20, SEA_Y)]
    d.polygon(vol, fill=(92, 104, 80, 255))
    d.polygon([(110, 760), (150, 720), (195, 760), (170, 790), (130, 790)], fill=(70, 60, 55, 255))
    d.rectangle([TOWN0 - 10, GROUND_Y, W, SEA_Y], fill=(150, 135, 110, 255))
    # the town
    for k, (hx, hw, hh, col) in enumerate(HOUSES):
        top = GROUND_Y - hh
        d.rectangle([hx - hw / 2, top, hx + hw / 2, GROUND_Y], fill=col + (255,), outline=(40, 45, 60, 255), width=2)
        d.polygon([(hx - hw / 2 - 5, top), (hx + hw / 2 + 5, top), (hx, top - 22)], fill=(170, 70, 50, 255))
        for wy in np.arange(top + 18, GROUND_Y - 20, 38):
            d.rectangle([hx - 7, wy, hx + 7, wy + 16], fill=(90, 130, 170, 255))
    # target: the far edge of the town
    for yy in range(980, SEA_Y, 40):
        d.line([(X1, yy), (X1, yy + 22)], fill=(RED if not reached else YELLOW) + (255,), width=7)
    lab = 'END OF TOWN' if not reached else 'GONE'
    f46 = font(46)
    d.text((X1 - d.textlength(lab, font=f46) - 4, 920), lab, font=f46, fill=RED if not reached else YELLOW, stroke_width=5, stroke_fill=(0, 0, 0))
    # the burning cloud: from the summit down the slope to the front, tallest near the front
    cloud = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cloud)
    for a, b, sz, ph in PUFFS:
        cx = 120 + (front - 120) * a ** 0.7 + 14 * math.sin(t * 3 + ph)
        base = ground_y(min(cx, TOWN0 + 1)) if cx < TOWN0 else GROUND_Y
        hgt = 260 + 330 * a
        cy = base - 40 - (0.5 + 0.5 * b) * hgt - 20 * math.sin(t * 2.5 + ph)
        r = (70 + 60 * a) * sz
        g = int(95 + 70 * (1 - a) + 25 * b)
        cd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(g, g - 8, g - 18, 250))
    for k in range(10):
        gx = 140 + (front - 140) * k / 9
        gy = (ground_y(gx) if gx < TOWN0 else GROUND_Y) - 30
        rr = 40 + 20 * math.sin(t * 7 + k)
        cd.ellipse([gx - rr * 1.6, gy - rr, gx + rr * 1.6, gy + rr * 0.6], fill=(255, 130, 40, 70))
    cloud = cloud.filter(ImageFilter.GaussianBlur(5))
    img = Image.alpha_composite(img, cloud)
    d = ImageDraw.Draw(img, 'RGBA')
    # front marker and speed tag
    d.text((X1 - 300, 1220), 'SAINT-PIERRE', font=font(48), fill=WHITE, stroke_width=5, stroke_fill=(0, 0, 0))
    d.text((X1 - d.textlength(lab, font=f46) - 4, 920), lab, font=f46, fill=RED if not reached else YELLOW, stroke_width=5, stroke_fill=(0, 0, 0))
    fy = GROUND_Y - 560
    d.text((min(front - 150, X1 - 330), fy - 70), '160+ KM/H', font=font(50), fill=(255, 190, 90), stroke_width=5, stroke_fill=(0, 0, 0))
    d.text((24, SEA_Y + 50), 'SAINT-PIERRE, MARTINIQUE', font=font(44), fill=WHITE, stroke_width=5, stroke_fill=(0, 0, 0))
    d = ImageDraw.Draw(img)
    s = f'{sec:.0f} S' if not reached else 'UNDER 1 MIN'
    text_c(d, 150, s, fit(d, s, 230, 1000), fill=YELLOW, stroke=10)
    d.rounded_rectangle([36, 40, 392, 112], 16, fill=RED)
    d.text((56, 48), 'UNREAL BUT TRUE', font=font(46), fill=WHITE)
    d.text((W - 36 - d.textlength('MARTINIQUE · 1902', font=font(46)), 48), 'MARTINIQUE · 1902', font=font(46), fill=WHITE,
           stroke_width=4, stroke_fill=(0, 0, 0))
    y_cap = 440
    if t >= TOTAL - 0.7:
        text_c(d, y_cap, 'WERE YOU RIGHT?', font(80), fill=YELLOW, stroke=8)
    elif t >= LINE_AT[3]:
        s = 'ABOUT 28,000 DIED · ONLY A FEW SURVIVED'
        text_c(d, y_cap, s, fit(d, s, 72, 1010), fill=WHITE, stroke=8)
    elif reached:
        pop = min(1, (t - CLIMB) / 0.12)
        s = 'A BURNING CLOUD AT 160+ KM/H'
        text_c(d, y_cap, s, fit(d, s, int(60 + 16 * pop), 1010), fill=YELLOW, stroke=8)
    elif tt < 2.3:
        s = 'GUESS: HOW LONG DID THE CITY LAST?'
        text_c(d, y_cap, s, fit(d, s, 74, 1010), stroke=8)
    else:
        n = len(HOUSES)
        ms = [(t_of_x(HOUSES[int(n * q)][0]), lab) for q, lab in ((0.0, 'IT HITS THE TOWN!'), (0.25, 'A QUARTER GONE'), (0.5, 'HALF THE CITY!'), (0.75, 'THREE QUARTERS!'), (0.93, 'ALMOST ALL OF IT'))]
        ms = [x for x in ms if x[0] <= tt]
        if ms:
            tp, s = max(ms)
            pop = min(1, (tt - tp) / 0.12)
            text_c(d, y_cap, s, fit(d, s, int(60 + 18 * pop), 1010), fill=(255, 170, 90), stroke=8)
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
    print('wrote', out, 'beats', [round(t_of_x(x), 2) for x, *_ in HOUSES[::3]], 'total', TOTAL)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == '--still':
        for s in map(float, sys.argv[3:]):
            frame(s).save(f'{sys.argv[1]}_{s:05.2f}.png')
    else:
        main()
