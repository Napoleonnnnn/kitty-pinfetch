"""Make assets/sample.gif: a small pixel-art campfire. Needs Pillow.

Run from the project folder:  python3 tools/make_sample_gif.py
"""
import random
from pathlib import Path

from PIL import Image

SIZE, SCALE, FRAMES = 32, 8, 16
BG = (21, 20, 22)
LOG, LOG_DARK = (120, 72, 40), (82, 48, 28)
FIRE = [(255, 236, 160), (255, 196, 70), (240, 120, 40), (190, 60, 40)]
STAR = (200, 200, 220)

random.seed(7)
stars = [(random.randrange(SIZE), random.randrange(12)) for _ in range(10)]
frames = []
for f in range(FRAMES):
    img = Image.new("RGB", (SIZE, SIZE), BG)
    px = img.load()
    for i, (x, y) in enumerate(stars):
        if (f + i) % 5:
            px[x, y] = STAR
    for x in range(8, 24):                      # two crossed logs
        y1 = 27 + (x - 8) // 6
        y2 = 29 - (x - 8) // 6
        for y in (y1, y2):
            px[x, y] = LOG
            px[x, y + 1] = LOG_DARK
    rnd = random.Random(f * 31)
    for y in range(10, 27):                     # flames
        half = max(0, int((y - 10) * 0.45) + rnd.randint(-1, 1))
        for x in range(16 - half, 16 + half):
            d = abs(x - 15.5) / max(1, half) + (27 - y) / 30 + rnd.random() * 0.25
            level = min(3, int(d * 2.2))
            if rnd.random() > 0.08 * level:
                px[x, y] = FIRE[level]
    for _ in range(2):                          # sparks
        sx, sy = 12 + rnd.randrange(8), 4 + rnd.randrange(6)
        px[sx, sy] = FIRE[1]
    frames.append(img.resize((SIZE * SCALE, SIZE * SCALE), Image.NEAREST))

out = Path(__file__).resolve().parent.parent / "assets" / "sample.gif"
frames[0].save(out, save_all=True, append_images=frames[1:], duration=110, loop=0, optimize=True)
print(f"Saved {out}")
