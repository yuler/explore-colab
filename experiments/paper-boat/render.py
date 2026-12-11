"""Red paper boat drifting across rainy water. Pillow draws frames, FFmpeg encodes.

Runs on a default Colab CPU runtime. Output: /content/boat.mp4
(pass another path as argv[1] to render elsewhere).
"""
import math
import random
import subprocess
import sys

from PIL import Image, ImageDraw

# ---- settings you are likely to tweak ----------------------------------
BOAT_COLOR = (214, 40, 40)      # RGB of the paper boat
BOAT_SPEED = 140                # pixels per second (left -> right)
# -------------------------------------------------------------------------

WIDTH, HEIGHT, FPS, DURATION = 640, 360, 24, 5
FRAMES = FPS * DURATION
# Inside a Colab kernel sys.argv holds kernel args, so only accept a *.mp4 path.
OUTPUT = next((a for a in sys.argv[1:] if a.endswith(".mp4")), "/content/boat.mp4")

WATER_TOP = 190                 # y where the water begins
BOAT_START_X = -60              # boat centre at t=0 (off-screen left)
BOAT_BASELINE = 245             # y of the boat's waterline
DROP_COUNT = 45
DROP_FALL_TIME = 0.30           # seconds from sky to water
RIPPLE_LIFE = 1.3               # seconds
RIPPLE_MAX_R = 42               # px (horizontal radius)

rng = random.Random(7)
# (impact time, x, y on water)
DROPS = sorted(
    (rng.uniform(0.2, DURATION - 0.3), rng.uniform(10, WIDTH - 10),
     rng.uniform(WATER_TOP + 25, HEIGHT - 15))
    for _ in range(DROP_COUNT)
)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def background():
    img = Image.new("RGB", (WIDTH, HEIGHT))
    d = ImageDraw.Draw(img)
    for y in range(HEIGHT):
        if y < WATER_TOP:
            c = lerp((120, 130, 150), (170, 180, 195), y / WATER_TOP)  # rainy sky
        else:
            c = lerp((70, 110, 140), (25, 55, 85), (y - WATER_TOP) / (HEIGHT - WATER_TOP))
        d.line([(0, y), (WIDTH, y)], fill=c)
    return img


BG = background()


def draw_boat(layer, cx, base_y, tilt):
    d = ImageDraw.Draw(layer)
    dark = tuple(int(v * 0.65) for v in BOAT_COLOR)
    light = tuple(min(255, int(v * 1.25) + 15) for v in BOAT_COLOR)

    def p(x, y):  # local coords -> screen, with a small tilt around the waterline
        return (cx + x, base_y + y + tilt * x)

    # hull (trapezoid) and its darker side fold
    d.polygon([p(-42, -14), p(42, -14), p(28, 4), p(-28, 4)], fill=BOAT_COLOR)
    d.polygon([p(-42, -14), p(42, -14), p(38, -9), p(-38, -9)], fill=light)
    d.polygon([p(-28, 4), p(28, 4), p(24, 1), p(-24, 1)], fill=dark)
    # sail: two folded triangles
    d.polygon([p(0, -62), p(-30, -14), p(0, -14)], fill=light)
    d.polygon([p(0, -62), p(30, -14), p(0, -14)], fill=dark)
    d.line([p(0, -62), p(0, -14)], fill=(255, 220, 220), width=1)


def render_frame(i):
    t = i / FPS
    img = BG.copy().convert("RGBA")

    # ripples (drawn under the boat)
    ripples = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ripples)
    for t0, x, y in DROPS:
        age = t - t0
        if 0 <= age < RIPPLE_LIFE:
            k = age / RIPPLE_LIFE
            for ring in range(3):
                kk = k - ring * 0.12
                if kk <= 0:
                    continue
                rx = RIPPLE_MAX_R * kk
                ry = rx * 0.32
                alpha = int(210 * (1 - kk) ** 1.5)
                rd.ellipse([x - rx, y - ry, x + rx, y + ry],
                           outline=(235, 245, 255, alpha), width=1)
    img = Image.alpha_composite(img, ripples)

    # boat with gentle bobbing
    cx = BOAT_START_X + BOAT_SPEED * t
    bob = 2.5 * math.sin(t * 5.0)
    tilt = 0.05 * math.sin(t * 3.2)
    boat = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw_boat(boat, cx, BOAT_BASELINE + bob, tilt)
    # soft reflection / waterline shadow
    sh = ImageDraw.Draw(boat)
    sh.ellipse([cx - 44, BOAT_BASELINE + bob + 2, cx + 44, BOAT_BASELINE + bob + 12],
               fill=(10, 30, 50, 90))
    img = Image.alpha_composite(img, boat)

    # falling raindrops
    rain = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    dd = ImageDraw.Draw(rain)
    for t0, x, y in DROPS:
        age = t0 - t
        if 0 < age <= DROP_FALL_TIME:
            ty = y * (1 - age / DROP_FALL_TIME)  # falls from the top to the water
            dd.line([(x, ty - 14), (x, ty)], fill=(220, 230, 245, 200), width=1)
    img = Image.alpha_composite(img, rain)
    return img.convert("RGB")


def main():
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}",
        "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        OUTPUT,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for i in range(FRAMES):
            proc.stdin.write(render_frame(i).tobytes())
    finally:
        proc.stdin.close()
        code = proc.wait()
    if code != 0:
        sys.exit(f"ffmpeg failed with exit code {code}")
    print(f"wrote {OUTPUT}: {FRAMES} frames, {WIDTH}x{HEIGHT}, {FPS} fps, {DURATION}s")


if __name__ == "__main__":
    main()
