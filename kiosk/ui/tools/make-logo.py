"""Derive transparent logo variants from a site logo (source is never modified).

    python3 tools/make-logo.py /path/to/site/branding/logo.jpg /path/to/site/branding

Run from kiosk/ui with Pillow installed.

Not shipped to the Pi.  Re-run it if the company supplies a new logo.jpg.

logo.png       white keyed out to alpha (un-premultiplied against white) - for light pages
logo-dark.png  same, with neutral dark tones lifted to white for a dark dashboard;
               bright colours are retained.
"""
import sys
from PIL import Image

src, outdir = sys.argv[1], sys.argv[2]
OUT_W = 960
BRIGHT_VALUE = 0.66          # pixels at least this bright (max channel) are left alone in the dark variant

im = Image.open(src).convert('RGB')
W, H = im.size
px = im.load()
light = Image.new('RGBA', (W, H))
dark = Image.new('RGBA', (W, H))
lp, dp = light.load(), dark.load()
for y in range(H):
    for x in range(W):
        r, g, b = px[x, y]
        r, g, b = r / 255.0, g / 255.0, b / 255.0
        a = 1.0 - min(r, g, b)
        if a < 0.03:                      # JPEG haze on the white ground
            lp[x, y] = (255, 255, 255, 0)
            dp[x, y] = (255, 255, 255, 0)
            continue
        k = 1.0 - a
        fr, fg, fb = (r - k) / a, (g - k) / a, (b - k) / a
        fr, fg, fb = [min(1.0, max(0.0, c)) for c in (fr, fg, fb)]
        ao = min(1.0, (a - 0.03) / 0.95)
        A = int(round(ao * 255))
        lp[x, y] = (int(round(fr * 255)), int(round(fg * 255)), int(round(fb * 255)), A)
        v = max(fr, fg, fb)
        t = min(1.0, max(0.0, (BRIGHT_VALUE - v) / BRIGHT_VALUE))
        t = t * t * (3 - 2 * t)           # smoothstep: retains bright colours and lifts black to white
        dr, dg, db = fr + t * (1 - fr), fg + t * (1 - fg), fb + t * (1 - fb)
        dp[x, y] = (int(round(dr * 255)), int(round(dg * 255)), int(round(db * 255)), A)

def save(img, name):
    h = round(H * OUT_W / W)
    small = img.convert('RGBa').resize((OUT_W, h), Image.LANCZOS).convert('RGBA')
    small.save(f'{outdir}/{name}', optimize=True)
    print(name, small.size)

save(light, 'logo.png')
save(dark, 'logo-dark.png')
