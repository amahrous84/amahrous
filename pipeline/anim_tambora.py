#!/usr/bin/env python3
"""Code-rendered Short: the 1815 Tambora eruption, Sumbawa, Indonesia, heard about 2,000 km away.

One event, one growing measurement: a map of Indonesia with sound rings spreading from
Tambora and a distance counter; the 2,000 km ring (southern Sumatra) is marked from frame 0.

Facts (two sources each, see the spec description):
  April 1815, peak about 10 April. Heard on Sumatra: "2,000 km" (The Economist via Rutgers,
  New World Encyclopedia lead), Raffles' 970 geographical miles (about 1,800 km, SciAm blog),
  Wikipedia and NWE body "more than 2,600 km" (Trumon, northern Sumatra). The sound was taken
  for cannon fire (Raffles, quoted by Wikipedia and NWE). At least 10,000 killed directly
  (Wikipedia, National Geographic, The Diplomat); at least 71,000 in total with famine
  (Oppenheimer, via Wikipedia and NWE). VEI 7 (Wikipedia, National Geographic).

Usage: python3 pipeline/anim_tambora.py out.mp4 [audio_dir]
       python3 pipeline/anim_tambora.py prefix --still 0 0.5 1 2
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(ROOT, 'fonts', 'Anton-Regular.ttf')
TOP_KM = 2000
CLIMB = float(os.environ.get('CLIMB', '9'))
TOTAL = float(os.environ.get('TOTAL', '18'))
LINE_AT = [float(x) for x in os.environ.get('LINE_AT', '0.1,4.5,9,12').split(',')]
D0 = 200
YELLOW, RED, WHITE = (255, 225, 90), (230, 40, 40), (255, 255, 255)
LON0, LAT0 = 93.0, 9.0
PXKM = 0.36
KM_DEG = 111.0
TAMB = (118.0, -8.25)


def xy(lon, lat):
    return ((lon - LON0) * KM_DEG * math.cos(math.radians(-4)) * PXKM, 600 + (LAT0 - lat) * KM_DEG * PXKM)


TX, TY = xy(*TAMB)
ISL = {
 'SUMATRA': [(95.3,5.6),(97.5,5.2),(100.3,2.5),(103.8,-1.0),(106.0,-3.0),(105.8,-5.9),(104.5,-5.9),(102.3,-4.0),(100.4,-1.0),(98.7,1.7),(96.0,3.5)],
 'JAVA': [(105.2,-6.8),(106.5,-6.0),(108.3,-6.3),(110.4,-6.9),(112.6,-6.9),(114.4,-7.7),(114.6,-8.7),(112.0,-8.3),(110.0,-8.1),(108.0,-7.8),(106.4,-7.4)],
 'BALI': [(114.4,-8.1),(115.7,-8.4),(115.2,-8.8)],
 'LOMBOK': [(116.0,-8.4),(116.7,-8.3),(116.4,-8.9)],
 'SUMBAWA': [(116.8,-8.6),(117.6,-8.1),(118.2,-8.1),(119.1,-8.3),(119.0,-8.8),(117.5,-9.0)],
 'FLORES': [(119.8,-8.5),(122.8,-8.2),(122.8,-8.7),(120.0,-8.8)],
 'BORNEO': [(109.0,1.5),(109.6,-1.0),(110.3,-3.0),(114.5,-3.8),(116.5,-2.5),(117.6,0.8),(119.0,1.0),(117.8,4.0),(119.2,5.3),(117.0,7.0),(115.3,5.0),(113.0,3.2),(111.0,1.8)],
 'SULAWESI': [(119.5,-5.5),(120.4,-5.6),(120.4,-2.6),(121.2,-2.7),(122.9,-4.5),(121.4,-1.9),(123.3,-1.0),(121.0,-0.9),(120.1,0.6),(124.9,1.6),(120.0,1.0),(119.5,-0.5),(118.8,-2.8)],
 'MALAYSIA': [(100.4,6.5),(101.3,3.0),(103.4,1.3),(104.2,1.4),(103.4,4.0),(102.3,6.2),(101.0,6.8),(99.5,9.5),(98.5,9.5)],
 'AUSTRALIA': [(122,-17),(125,-14.5),(129.5,-14.9),(131,-12.2),(136.8,-12.1),(136,-15),(140,-17.5),(142,-10.7),(146,-18),(150,-30),(114,-30),(113.5,-22)],
}
LABELS = {'JAVA': (109.5, -7.4), 'BORNEO': (113.6, 0.5), 'SULAWESI': (121.5, -3.6), 'AUSTRALIA': (127.0, -19.5), 'MALAYSIA': (101.9, 4.4)}
_sx, _sy = xy(102.0, -3.0)
_a = math.atan2(_sy - TY, _sx - TX)
TARGET = (TX + TOP_KM * PXKM * math.cos(_a), TY + TOP_KM * PXKM * math.sin(_a))   # on the 2,000 km ring, in Sumatra


def font(size):
    return ImageFont.truetype(FONT, size)


def km_at(t):
    u = min(max(t / CLIMB, 0), 1)
    return D0 + (TOP_KM - D0) * (1 - (1 - u) ** 1.5)


def t_of(km):
    u = 1 - (1 - (km - D0) / (TOP_KM - D0)) ** (1 / 1.5)
    return u * CLIMB


def smooth(poly):
    pts = [xy(*p) for p in poly]
    out = []
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        for s in np.linspace(0, 1, 6, endpoint=False):
            out.append((a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s))
    return out


def base():
    g = np.linspace(0, 1, H)[:, None]
    col = np.array([90, 180, 225]) * (1 - g) + np.array([40, 130, 200]) * g
    img = Image.fromarray(np.repeat(col[:, None, :], W, 1).astype(np.uint8), 'RGB')
    d = ImageDraw.Draw(img)
    for k, poly in ISL.items():
        p = smooth(poly)
        d.polygon([(x + 6, y + 8) for x, y in p], fill=(30, 100, 150))
        d.polygon(p, fill=(140, 195, 110), outline=(235, 225, 170))
        d.line(p + [p[0]], fill=(235, 225, 170), width=5)
    img = img.filter(ImageFilter.GaussianBlur(1.2))
    d = ImageDraw.Draw(img)
    for k, (lo, la) in LABELS.items():
        x, y = xy(lo, la)
        f = font(40)
        w = d.textlength(k, font=f)
        d.text((x - w / 2, y - 20), k, font=f, fill=(40, 70, 40), stroke_width=0)
    # top band behind the counter
    d.rectangle([0, 0, W, 560], fill=(20, 40, 70))
    return img


BASE = base()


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
    img = BASE.copy().convert('RGBA')
    km = km_at(min(t, CLIMB))
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    # target ring: 2,000 km, dashed red, from frame 0
    R = TOP_KM * PXKM
    for a in np.arange(0, 360, 6):
        a0, a1 = math.radians(a), math.radians(a + 3.4)
        d.line([(TX + R * math.cos(a0), TY + R * math.sin(a0)), (TX + R * math.cos(a1), TY + R * math.sin(a1))], fill=RED + (255,), width=7)
    # sound rings: the leading ring at the counter, older blasts trailing behind
    r = km * PXKM
    d.ellipse([TX - r, TY - r, TX + r, TY + r], fill=(255, 240, 160, 40))
    for k in range(5):
        rr = r - k * 95 - (t * 160) % 95
        if rr <= 8:
            continue
        a = 255 if k == 0 else int(200 - 35 * k)
        wdt = 14 if k == 0 else 7
        d.ellipse([TX - rr, TY - rr, TX + rr, TY + rr], outline=(255, 235, 120, a), width=wdt)
    img = Image.alpha_composite(img, lay)
    d = ImageDraw.Draw(img)
    # the volcano
    pul = 10 * abs(math.sin(t * 7))
    d.ellipse([TX - 30 - pul, TY - 30 - pul, TX + 30 + pul, TY + 30 + pul], fill=(255, 120, 30))
    d.ellipse([TX - 14, TY - 14, TX + 14, TY + 14], fill=(255, 240, 140))
    f = font(44)
    d.text((TX - 85, TY + 36), 'TAMBORA', font=f, fill=WHITE, stroke_width=5, stroke_fill=(0, 0, 0))
    # target label
    reached = t >= CLIMB
    lab = 'HEARD IN SUMATRA' if reached else 'SUMATRA'
    tx, ty = TARGET
    d.ellipse([tx - 16, ty - 16, tx + 16, ty + 16], fill=YELLOW if reached else RED, outline=(0, 0, 0), width=3)
    d.text((tx - 60, ty + 24), lab, font=font(50), fill=YELLOW if reached else RED, stroke_width=5, stroke_fill=(0, 0, 0))
    d.text((tx - 60, ty + 80), '2,000 KM AWAY', font=font(40), fill=YELLOW if reached else RED, stroke_width=4, stroke_fill=(0, 0, 0))

    # ---- text
    s = f'{int(round(km / 10) * 10):,} KM' if not reached else '2,000 KM'
    text_c(d, 150, s, font(230), fill=YELLOW, stroke=10)
    d.rounded_rectangle([36, 40, 392, 112], 16, fill=RED)
    d.text((56, 48), 'UNREAL BUT TRUE', font=font(46), fill=WHITE)
    tag = 'INDONESIA · 1815'
    d.text((W - 36 - d.textlength(tag, font=font(46)), 48), tag, font=font(46), fill=WHITE, stroke_width=4, stroke_fill=(0, 0, 0))
    tt = min(t, CLIMB)
    PASS = [('BALI', 330), ('JAVA', 900), ('BORNEO', 1150)]
    passed = [(t_of(k), n) for n, k in PASS if km >= k]
    if reached:
        if t >= LINE_AT[3] - 0.1:
            cap = 'AT LEAST 10,000 DIED IN THE ERUPTION'
        elif t >= LINE_AT[2] + 1.6:
            cap = 'PEOPLE THOUGHT IT WAS CANNON FIRE'
        else:
            cap = 'IT WAS HEARD 2,000 KM AWAY'
        text_c(d, 430, cap, fit(d, cap, 76, 1010), stroke=8)
        if t >= TOTAL - 0.8:
            text_c(d, 515, 'WERE YOU RIGHT?', font(64), fill=YELLOW, stroke=7)
    elif tt < 2.3:
        cap = 'GUESS: HOW FAR AWAY WAS IT HEARD?'
        text_c(d, 430, cap, fit(d, cap, 70, 1010), stroke=8)
    elif passed and tt - passed[-1][0] < 1.4:
        cap = 'PAST ' + passed[-1][1]
        pop = min(1, (tt - passed[-1][0]) / 0.12)
        text_c(d, 440, cap, fit(d, cap, int(58 + 20 * pop), 1010), fill=(130, 240, 150), stroke=8)
    else:
        cap = 'THE MOST POWERFUL ERUPTION ON RECORD'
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
