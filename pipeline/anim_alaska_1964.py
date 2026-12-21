#!/usr/bin/env python3
"""Code-rendered Short: the 1964 Great Alaska earthquake (M9.2), shaking for about 4.5 minutes.

One event, one growing measurement: a shaking street scene and a seismograph strip, with a
clock counting the shaking up to about 4:30 (USGS: about 4.5 minutes; Wikipedia: 4 min 38 s).
The clock runs fast, not real time. Follows pipeline/FORMAT.md.

Usage: CLIMB=.. TOTAL=.. LINE_AT=a,b,c,d python3 pipeline/anim_alaska_1964.py out.mp4 [audio_dir]
       python3 pipeline/anim_alaska_1964.py prefix --still 0 0.5 1 2
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(ROOT, 'fonts', 'Anton-Regular.ttf')
CLIMB = float(os.environ.get('CLIMB', '10'))
TOTAL = float(os.environ.get('TOTAL', '19'))
LINE_AT = [float(x) for x in os.environ.get('LINE_AT', '0.1,4,10,13.5').split(',')]
END_S = 270.0                      # about 4.5 minutes
T0 = 6.0                           # seconds of shaking already shown at frame 0
YELLOW, RED, WHITE = (255, 225, 90), (230, 40, 40), (255, 255, 255)
STRIP_Y, X0, X1 = 1560, 70, 1010
rng = np.random.default_rng(1964)
NOISE = rng.normal(0, 1, 4000)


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


def secs(t):
    u = min(max(t / CLIMB, 0), 1)
    return T0 + (END_S - T0) * (1 - (1 - u) ** 1.25)


def t_of(s):
    u = 1 - (1 - (s - T0) / (END_S - T0)) ** (1 / 1.25)
    return u * CLIMB


def amp(s):
    """Shaking strength over the quake (builds fast, stays strong, fades at the end)."""
    return min(1, s / 20) * (1 - max(0, (s - 230) / 40) ** 2) if s < END_S else 0


def x_of(s):
    return X0 + (X1 - X0) * s / END_S


def bg():
    g = np.linspace(0, 1, H)[:, None]
    top, bot = np.array([90, 160, 225]), np.array([200, 225, 245])
    col = top * (1 - g) + bot * g
    img = Image.fromarray(np.repeat(col[:, None, :], W, 1).astype(np.uint8), 'RGB')
    d = ImageDraw.Draw(img)
    # snowy mountains
    d.polygon([(0, 900), (180, 640), (330, 820), (520, 600), (720, 830), (900, 660), (W, 820), (W, 1100), (0, 1100)],
              fill=(130, 150, 175))
    for px, py in [(180, 640), (520, 600), (900, 660)]:
        d.polygon([(px, py), (px - 60, py + 80), (px + 60, py + 80)], fill=(245, 248, 252))
    return img


BG = bg()


def frame(t):
    s = secs(min(t, CLIMB)) if t < CLIMB else END_S
    shaking = t < CLIMB
    a = amp(s) if shaking else 0
    img = BG.copy()
    d = ImageDraw.Draw(img, 'RGBA')
    dx = a * 26 * math.sin(t * 47) + a * 10 * math.sin(t * 83)
    dy = a * 8 * math.sin(t * 61)
    # ground with growing cracks
    d.rectangle([0, 1100 + dy, W, 1380 + dy], fill=(225, 232, 240))
    d.rectangle([0, 1180 + dy, W, 1260 + dy], fill=(80, 85, 95))       # road
    for k in range(6):
        d.line([(80 + k * 180 + dx * 0.3, 1220 + dy), (140 + k * 180, 1222)], fill=(250, 220, 80), width=6)
    crack = min(1, (s - 20) / 200) if s > 20 else 0
    if crack > 0:
        pts = [(W * 0.15, 1150)]
        for k in range(1, 14):
            pts.append((W * 0.15 + k * 60 * crack * 1.1, 1150 + 40 * math.sin(k * 1.7) + 20 * k * crack))
        d.line(pts, fill=(30, 30, 35), width=int(4 + 10 * crack))
    # houses and a power pole, shaking
    for hx, hw, hh, col in [(90, 260, 230, (200, 70, 60)), (420, 300, 280, (70, 120, 190)), (790, 220, 200, (230, 180, 70))]:
        lean = dx * (1.0 + hx / 900)
        base = 1110 + dy
        top = base - hh
        d.polygon([(hx, base), (hx + hw, base), (hx + hw + lean, top), (hx + lean, top)], fill=col + (255,), outline=(20, 20, 30))
        d.polygon([(hx - 14 + lean, top), (hx + hw + 14 + lean, top), (hx + hw / 2 + lean * 1.2, top - 110)],
                  fill=(60, 60, 70, 255))
        for wx in (hx + hw * 0.25, hx + hw * 0.65):
            d.rectangle([wx + lean * 0.5, base - hh * 0.75, wx + 40 + lean * 0.5, base - hh * 0.45], fill=(250, 240, 180))
    px = 1000
    d.line([(px, 1110 + dy), (px + dx * 2.2, 760)], fill=(90, 60, 40), width=12)
    d.line([(px - 50 + dx * 2.1, 790), (px + 50 + dx * 2.3, 790)], fill=(90, 60, 40), width=8)
    # seismograph strip
    d.rounded_rectangle([40, STRIP_Y - 190, W - 40, STRIP_Y + 210], 24, fill=(250, 250, 245, 255), outline=(40, 40, 50), width=4)
    for m in range(0, 5):
        xx = x_of(m * 60)
        d.line([(xx, STRIP_Y - 170), (xx, STRIP_Y + 150)], fill=(200, 200, 210), width=3)
        d.text((xx - 30, STRIP_Y + 156), f'{m} MIN', font=font(32), fill=(60, 60, 70))
    # target line at the end, visible from frame 0
    xe = x_of(END_S)
    for y in range(STRIP_Y - 180, STRIP_Y + 150, 30):
        d.line([(xe, y), (xe, y + 16)], fill=RED + (255,), width=7)
    d.text((xe - 200, STRIP_Y - 240), 'IT STOPS HERE' if shaking else 'ABOUT 4.5 MIN', font=font(46),
           fill=RED if shaking else YELLOW, stroke_width=5, stroke_fill=(0, 0, 0))
    # trace up to now
    n = max(2, int(s * 4))
    tr = []
    for i in range(n):
        ss = i / 4
        tr.append((x_of(ss), STRIP_Y + amp(ss) * 140 * NOISE[i % 4000] * 0.55 * (0.7 + 0.3 * math.sin(ss))))
    d.line(tr, fill=(200, 30, 30), width=3)
    if shaking:
        d.ellipse([tr[-1][0] - 12, tr[-1][1] - 12, tr[-1][0] + 12, tr[-1][1] + 12], fill=(200, 30, 30))

    d = ImageDraw.Draw(img)
    d.rounded_rectangle([36, 40, 392, 112], 16, fill=RED)
    d.text((56, 48), 'UNREAL BUT TRUE', font=font(46), fill=WHITE)
    tag = 'ALASKA · 1964'
    d.text((W - 36 - d.textlength(tag, font=font(46)), 48), tag, font=font(46), fill=WHITE, stroke_width=4,
           stroke_fill=(0, 0, 0))
    m, sec = divmod(int(s), 60)
    clock = f'{m}:{sec:02d}'
    text_c(d, 130, clock, font(230), fill=YELLOW, stroke=10)
    text_c(d, 380, 'OF NONSTOP SHAKING', font(60), stroke=6)
    if not shaking:
        s2 = '139 DIED, MOST FROM ITS TSUNAMIS' if t >= LINE_AT[3] - 0.1 else 'MAGNITUDE 9.2: THE BIGGEST IN US HISTORY'
        text_c(d, 470, s2, fit(d, s2, 62, 1010), stroke=7)
        if t >= TOTAL - 0.8:
            text_c(d, 550, 'WERE YOU RIGHT?', font(60), fill=YELLOW, stroke=7)
    elif t < 2.4:
        text_c(d, 470, 'GUESS: HOW LONG DID IT SHAKE?', fit(d, 'GUESS: HOW LONG DID IT SHAKE?', 70, 1010))
    else:
        for mm in (1, 2, 3, 4):
            if 0 <= t - t_of(mm * 60) < 1.3:
                s2 = f'{mm} MINUTE{"S" if mm > 1 else ""}... STILL SHAKING'
                text_c(d, 470, s2, fit(d, s2, 70, 1010), fill=(130, 240, 150), stroke=7)
                break
        else:
            text_c(d, 470, 'A REAL EARTHQUAKE. ALASKA.', font(60), stroke=7)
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
    print('wrote', out, 'minute beats', [round(t_of(m * 60), 2) for m in (1, 2, 3, 4)], 'total', TOTAL)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == '--still':
        for s in map(float, sys.argv[3:]):
            frame(s).save(f'{sys.argv[1]}_{s:05.2f}.png')
    else:
        main()
