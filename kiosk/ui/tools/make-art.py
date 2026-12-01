#!/usr/bin/env python3
"""Writes the hand-authored SVG artwork for the kiosk overlay into <outdir>.

    python3 tools/make-art.py assets        (run from kiosk/ui; standard library only)

Not shipped to the Pi.  The SVGs in assets/ are the deliverable and can be edited by
hand; this script is only the convenient way to restyle a whole family at once.

Conventions
  edge-*.svg   horizontal tile, 28 px tall, repeats along x.  "top" tiles hang from y=0,
               "bottom" tiles stand on y=28.
  side-*.svg   vertical tile, 28 px wide, repeats along y (mirrored for the right edge).
  corner-*.svg drawn for the TOP-LEFT corner, anchored at (0,0); the overlay mirrors it.
  fly-*.svg    fly-by actors, drawn facing / travelling RIGHT.
"""
import math, os, random, sys

OUT = sys.argv[1]


def n(x):
    return ('%.2f' % x).rstrip('0').rstrip('.') if isinstance(x, float) else str(x)


def write(name, w, h, body):
    if isinstance(body, (list, tuple)):
        body = '\n'.join(body)
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%s" height="%s" viewBox="0 0 %s %s">\n%s\n</svg>\n'
           % (w, h, w, h, body))
    with open(os.path.join(OUT, name), 'w') as f:
        f.write(svg)


# ---------------------------------------------------------------- shape helpers
HEART = ('M0 .9C-.2 .65-1 .2-1-.35C-1-.75-.72-.95-.48-.95C-.25-.95-.08-.8 0-.6'
         'C.08-.8 .25-.95 .48-.95C.72-.95 1-.75 1-.35C1 .2 .2 .65 0 .9Z')


def heart(cx, cy, size, fill, rot=0, op=1, shine=True, stroke=None):
    k = size / 2.0
    s = '<g transform="translate(%s %s) rotate(%s) scale(%s)"%s>' % (
        n(cx), n(cy), n(rot), n(k), '' if op == 1 else ' opacity="%s"' % n(op))
    extra = ''
    if stroke:
        extra = ' stroke="%s" stroke-width="%s" stroke-linejoin="round"' % (stroke, n(1.4 / k))
    s += '<path d="%s" fill="%s"%s/>' % (HEART, fill, extra)
    if shine and size >= 9:
        s += '<ellipse cx="-.47" cy="-.5" rx=".2" ry=".12" transform="rotate(-35 -.47 -.5)" fill="#fff" opacity=".55"/>'
    return s + '</g>'


def star(cx, cy, r, fill, rot=-90, inner=0.42, points=5, extra=''):
    pts = []
    for i in range(points * 2):
        a = math.radians(rot + i * 180.0 / points)
        rr = r if i % 2 == 0 else r * inner
        pts.append('%s,%s' % (n(cx + rr * math.cos(a)), n(cy + rr * math.sin(a))))
    return '<polygon points="%s" fill="%s"%s/>' % (' '.join(pts), fill, extra)


def sparkle(cx, cy, r, fill, op=1):
    c = r * 0.13
    d = 'M0 %s Q%s %s %s 0 Q%s %s 0 %s Q%s %s %s 0 Q%s %s 0 %sZ' % (
        n(-r), n(c), n(-c), n(r), n(c), n(c), n(r), n(-c), n(c), n(-r), n(-c), n(-c), n(-r))
    return '<path transform="translate(%s %s)" d="%s" fill="%s"%s/>' % (
        n(cx), n(cy), d, fill, '' if op == 1 else ' opacity="%s"' % n(op))


def shamrock(cx, cy, size, fill='#2fa24f', vein='#8fe0a4', rot=0, stem=True, stroke=None):
    k = size / 3.8
    s = '<g transform="translate(%s %s) rotate(%s) scale(%s)">' % (n(cx), n(cy), n(rot), n(k))
    if stem:
        s += '<path d="M0 .1Q.25 1 -.3 1.85" stroke="%s" stroke-width=".26" fill="none" stroke-linecap="round"/>' % fill
    extra = ''
    if stroke:
        extra = ' stroke="%s" stroke-width="%s" stroke-linejoin="round"' % (stroke, n(1.2 / k))
    for a in (0, 120, 240):
        s += '<g transform="rotate(%d) translate(0 -.84)">' % a
        s += '<path d="%s" fill="%s"%s/>' % (HEART, fill, extra)
        if size >= 14:
            s += '<path d="M0 .55V-.35" stroke="%s" stroke-width=".1" stroke-linecap="round" opacity=".8"/>' % vein
        s += '</g>'
    return s + '</g>'


MAPLE = ('M0-1L.17-.56L.5-.72L.42-.3L.95-.27L.6 .08L.76 .44L.3 .37L.09 .58L.06 1'
         'L-.06 1L-.09 .58L-.3 .37L-.76 .44L-.6 .08L-.95-.27L-.42-.3L-.5-.72L-.17-.56Z')
OVAL = 'M0-1C.62-.55 .62 .35 .05 .78L.05 1L-.05 1L-.05 .78C-.62 .35-.62-.55 0-1Z'


def leaf(cx, cy, size, fill, rot=0, kind='maple', vein='#00000033'):
    k = size / 2.0
    d = MAPLE if kind == 'maple' else OVAL
    s = '<g transform="translate(%s %s) rotate(%s) scale(%s)">' % (n(cx), n(cy), n(rot), n(k))
    s += '<path d="%s" fill="%s" stroke-linejoin="round"/>' % (d, fill)
    if size >= 12:
        s += '<path d="M0 .6V-.7" stroke="%s" stroke-width=".08" stroke-linecap="round" fill="none"/>' % vein
        if kind == 'maple':
            s += '<path d="M0 .3L.5-.12M0 .3L-.5-.12" stroke="%s" stroke-width=".07" stroke-linecap="round" fill="none"/>' % vein
        else:
            s += '<path d="M0 .2L.3-.1M0 .2L-.3-.1M0-.2L.25-.45M0-.2L-.25-.45" stroke="%s" stroke-width=".06" stroke-linecap="round" fill="none"/>' % vein
    return s + '</g>'


def snowflake(cx, cy, r, color='#ffffff', op=0.95):
    sw = max(1.1, r / 4.2)
    s = '<g transform="translate(%s %s)" stroke="%s" stroke-width="%s" stroke-linecap="round" fill="none" opacity="%s">' % (
        n(cx), n(cy), color, n(sw), n(op))
    for a in (0, 60, 120):
        s += '<g transform="rotate(%d)"><path d="M0 %s V%s' % (a, n(-r), n(r))
        if r >= 4:
            b = r * 0.38
            for sign in (-1, 1):
                y = sign * r * 0.58
                s += ' M%s %s L0 %s L%s %s' % (n(-b), n(y + sign * b * 0.8), n(y), n(b), n(y + sign * b * 0.8))
        s += '"/></g>'
    return s + '</g>'


def pumpkin(cx, base, w, h, face=False):
    cy = base - h * 0.5
    top = base - h
    s = '<g>'
    s += '<path d="M%s %sC%s %s %s %s %s %s" stroke="#4f8a2b" stroke-width="%s" fill="none" stroke-linecap="round"/>' % (
        n(cx), n(top + h * 0.12), n(cx), n(top - h * 0.1), n(cx + w * 0.1), n(top - h * 0.16), n(cx + w * 0.16), n(top - h * 0.14),
        n(max(1.6, w * 0.09)))
    s += '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="#d9620f"/>' % (n(cx - w * 0.26), n(cy + h * 0.03), n(w * 0.24), n(h * 0.44))
    s += '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="#d9620f"/>' % (n(cx + w * 0.26), n(cy + h * 0.03), n(w * 0.24), n(h * 0.44))
    s += '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="#f58220"/>' % (n(cx), n(cy + h * 0.02), n(w * 0.3), n(h * 0.48))
    s += '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="#ffb347" opacity=".55"/>' % (n(cx - w * 0.08), n(cy - h * 0.14), n(w * 0.07), n(h * 0.2))
    if face:
        e = w * 0.1
        ey = cy - h * 0.1
        glow = '#ffe27a'
        for sx in (-1, 1):
            x = cx + sx * w * 0.17
            s += '<path d="M%s %sL%s %sL%s %sZ" fill="%s"/>' % (n(x - e), n(ey + e * 0.8), n(x), n(ey - e), n(x + e), n(ey + e * 0.8), glow)
        my = cy + h * 0.2
        mw = w * 0.26
        s += '<path d="M%s %sL%s %sL%s %sL%s %sL%s %sL%s %sL%s %sZ" fill="%s"/>' % (
            n(cx - mw), n(my - h * 0.05), n(cx - mw * 0.45), n(my + h * 0.02), n(cx), n(my - h * 0.05),
            n(cx + mw * 0.45), n(my + h * 0.02), n(cx + mw), n(my - h * 0.05),
            n(cx + mw * 0.5), n(my + h * 0.15), n(cx - mw * 0.5), n(my + h * 0.15), glow)
    return s + '</g>'


EGG = 'M0-1C.6-1 .8 .02 .8 .36C.8 .76 .45 1 0 1C-.45 1-.8 .76-.8 .36C-.8 .02-.6-1 0-1Z'


def egg(cx, cy, ry, fill, deco, uid, rot=0):
    k = ry
    s = '<g transform="translate(%s %s) rotate(%s) scale(%s)">' % (n(cx), n(cy), n(rot), n(k))
    s += '<clipPath id="%s"><path d="%s"/></clipPath>' % (uid, EGG)
    s += '<path d="%s" fill="%s"/>' % (EGG, fill)
    s += '<g clip-path="url(#%s)">%s</g>' % (uid, deco)
    s += '<ellipse cx="-.3" cy="-.45" rx=".14" ry=".24" transform="rotate(20 -.3 -.45)" fill="#fff" opacity=".5"/>'
    return s + '</g>'


def swag(width, span, y0, sag):
    """String of downward swags: cusps at multiples of `span`."""
    d = 'M0 %s' % n(y0)
    for i in range(int(round(width / span))):
        d += ' Q%s %s %s %s' % (n(span * i + span / 2.0), n(y0 + sag * 2), n(span * (i + 1)), n(y0))
    return d


def swag_y(x, span, y0, sag):
    t = (x % span) / float(span)
    return y0 + sag * 4 * t * (1 - t)


# ---------------------------------------------------------------- winter / Christmas
def winter():
    W, span = 160, 40
    cols = ['#ff4d4d', '#ffd24a', '#3fd17a', '#58b0ff']
    out = ['<path d="%s" fill="none" stroke="#2f8a4e" stroke-width="2" stroke-linecap="round"/>' % swag(W, span, 4, 2.6)]
    for i, c in enumerate(cols):
        x = span * i + span / 2
        out.append('<circle cx="%d" cy="18.5" r="9" fill="%s" opacity=".2"/>' % (x, c))
        out.append('<rect x="%s" y="7.6" width="5.2" height="4.4" rx="1.1" fill="#cfd6dd"/>' % n(x - 2.6))
        out.append('<path d="M%s 16.4C%s 12.4 %s 12.4 %s 16.4C%s 20.6 %s 23.4 %s 26.6C%s 23.4 %s 20.6 %s 16.4Z" fill="%s"/>' % (
            n(x - 4.7), n(x - 4.7), n(x + 4.7), n(x + 4.7), n(x + 4.7), n(x + 1.3), n(x), n(x - 1.3), n(x - 4.7), n(x - 4.7), c))
        out.append('<ellipse cx="%s" cy="16" rx="1.1" ry="2.1" fill="#fff" opacity=".75"/>' % n(x - 1.8))
    write('edge-lights.svg', W, 28, out)

    out = [
        '<path d="M0 28V19C28 13 60 13 96 17.5C126 21 152 21.5 180 17C208 12.5 238 11.5 264 15C288 18 304 20 320 19V28Z" fill="#f2f8ff" opacity=".95"/>',
        '<path d="M0 28V24.5C40 20.5 82 22 122 24.5C170 27 220 22.5 262 22.5C290 22.5 306 24 320 24.5V28Z" fill="#c9e1f6"/>',
        sparkle(60, 16.5, 2.2, '#ffffff'), sparkle(236, 14.5, 2.6, '#ffffff'), sparkle(150, 21.5, 1.8, '#ffffff'),
    ]
    write('edge-snowdrift.svg', 320, 28, out)

    out = [
        snowflake(9, 22, 5.5), snowflake(20, 66, 3.6), snowflake(8, 108, 4.4),
        snowflake(19, 150, 6), snowflake(10, 196, 3.6),
        '<g fill="#fff" opacity=".85"><circle cx="22" cy="24" r="1.5"/><circle cx="5" cy="62" r="1.2"/>'
        '<circle cx="24" cy="110" r="1.4"/><circle cx="5" cy="152" r="1.3"/><circle cx="22" cy="206" r="1.6"/>'
        '<circle cx="14" cy="86" r="1.1"/><circle cx="13" cy="130" r="1"/><circle cx="14" cy="176" r="1.2"/></g>',
    ]
    write('side-snow.svg', 28, 220, out)

    hl = ('M0 0C5-7 9-9 13-7C15-12 22-13 26-9C30-13 37-12 40-7C44-9 51-7 60 0'
          'C51 7 44 9 40 7C37 12 30 13 26 9C22 13 15 12 13 7C9 9 5 7 0 0Z')
    out = ['<g transform="translate(9 9)">']
    for rot, fill, sc in ((80, '#1c7a3c', 0.86), (8, '#1c7a3c', 0.9), (44, '#27984b', 1.04)):
        out.append('<g transform="rotate(%d) scale(%s)"><path d="%s" fill="%s"/>'
                   '<path d="M5 0H52" stroke="#8fe0a4" stroke-width="1.3" stroke-linecap="round" opacity=".8"/></g>' % (rot, n(sc), hl, fill))
    for bx, by, r in ((10, 7, 7), (4, 21, 6.2), (20, 19, 6.6)):
        out.append('<circle cx="%s" cy="%s" r="%s" fill="#e03131"/><circle cx="%s" cy="%s" r="%s" fill="#fff" opacity=".7"/>' % (
            n(bx), n(by), n(r), n(bx - r * 0.3), n(by - r * 0.35), n(r * 0.24)))
    out.append('</g>')
    write('corner-holly.svg', 110, 110, out)

    deer = '''<g id="deer">
<path d="M40 72L15 92M50 76L37 101" stroke="#6f4326" stroke-width="7" stroke-linecap="round"/>
<path d="M92 73L117 88M84 77L101 100" stroke="#6f4326" stroke-width="7" stroke-linecap="round"/>
<g fill="#2b1a10"><circle cx="13" cy="94" r="4.4"/><circle cx="36" cy="103" r="4.4"/><circle cx="119" cy="89" r="4.4"/><circle cx="102" cy="102" r="4.4"/></g>
<ellipse cx="25" cy="55" rx="8" ry="6" fill="#f3e9da"/>
<ellipse cx="62" cy="62" rx="38" ry="17.5" fill="#8d5a3b"/>
<path d="M32 70Q62 86 94 70Q62 78 32 70Z" fill="#b98562"/>
<path d="M80 52L103 24L119 35L98 67Z" fill="#8d5a3b"/>
<ellipse cx="102" cy="17" rx="8" ry="3.8" transform="rotate(-35 102 17)" fill="#6f4326"/>
<path d="M108 19C105 9 109 2 117 0M107 12L99 6M110 6L117 9M114 18C116 10 121 6 128 6M118 10L124 12" stroke="#dcbd8f" stroke-width="3" fill="none" stroke-linecap="round"/>
<ellipse cx="116" cy="29" rx="15.5" ry="10.5" transform="rotate(14 116 29)" fill="#8d5a3b"/>
<ellipse cx="126.5" cy="33" rx="7.5" ry="6" fill="#b98562"/>
<circle cx="117.5" cy="25.5" r="2.2" fill="#1b120c"/>
<path d="M83 50L99 67" stroke="#d32f2f" stroke-width="5.5" stroke-linecap="round"/>
<circle cx="97" cy="67.5" r="3.8" fill="#f2c94c"/>
</g>'''
    out = [
        '<defs>%s</defs>' % deer,
        '<path d="M150 121Q250 96 340 109Q420 82 502 87" fill="none" stroke="#c9a26b" stroke-width="2.4"/>',
        '<use href="#deer" x="252" y="50"/><circle cx="385" cy="83" r="3.4" fill="#2b1a10"/>',
        '<use href="#deer" x="412" y="28"/><circle cx="545.5" cy="61" r="4.4" fill="#ff3b30"/><circle cx="544" cy="59.5" r="1.3" fill="#fff" opacity=".8"/>',
        '<g transform="translate(4 60)">',
        # runners
        '<path d="M6 120H150C176 120 188 106 181 88" fill="none" stroke="#e7b93e" stroke-width="5" stroke-linecap="round"/>',
        '<path d="M44 120V100M124 120V100" stroke="#e7b93e" stroke-width="4"/>',
        # sack
        '<path d="M26 66C8 42 24 10 50 16C72 6 90 36 78 66Z" fill="#2f8f4e"/>',
        '<path d="M44 17C46 9 56 7 60 15" fill="none" stroke="#f2c94c" stroke-width="3" stroke-linecap="round"/>',
        # santa: hat tail trailing, body, head, beard
        '<ellipse cx="108" cy="60" rx="27" ry="27" fill="#d32f2f"/>',
        '<path d="M124 14C120 0 104-5 90 3C84 6 80 11 78 14L100 20Z" fill="#d32f2f"/>',
        '<circle cx="78" cy="14" r="5.5" fill="#fff"/>',
        '<circle cx="113" cy="27" r="13" fill="#f3c9a5"/>',
        '<path d="M99 21Q112 11 127 17" fill="none" stroke="#fff" stroke-width="6.5" stroke-linecap="round"/>',
        '<path d="M100 27C97 46 110 54 120 49C128 45 129 36 126 29C121 35 108 35 100 27Z" fill="#fff"/>',
        '<circle cx="120" cy="25" r="1.7" fill="#1b120c"/><circle cx="125.5" cy="29.5" r="2.4" fill="#f0a58a"/>',
        '<path d="M112 56L143 61" stroke="#b71c1c" stroke-width="12" stroke-linecap="round"/>',
        '<circle cx="146" cy="61" r="6.5" fill="#fff"/>',
        # sleigh body
        '<path d="M16 102C2 72 12 46 38 46C44 46 47 50 47 57V72H140C160 72 168 58 166 40C188 48 194 82 170 102Z" fill="#b71c1c"/>',
        '<path d="M22 93H168" stroke="#f2c94c" stroke-width="4" stroke-linecap="round"/>',
        '<path d="M166 40C160 34 152 36 152 43" fill="none" stroke="#f2c94c" stroke-width="4" stroke-linecap="round"/>',
        '</g>',
    ]
    write('fly-santa.svg', 560, 190, out)


# ---------------------------------------------------------------- new year
def burst(name, c1, c2):
    out = []
    rays = 18
    for i in range(rays):
        a = 2 * math.pi * i / rays
        r0, r1 = (58, 166) if i % 2 == 0 else (72, 138)
        ca, sa = math.cos(a), math.sin(a)
        col = c1 if i % 2 == 0 else c2
        out.append('<path d="M%s %sL%s %s" stroke="%s" stroke-width="%s" stroke-linecap="round"/>' % (
            n(200 + r0 * ca), n(200 + r0 * sa), n(200 + r1 * ca), n(200 + r1 * sa), col, '5' if i % 2 == 0 else '4'))
        out.append('<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (n(200 + (r1 + 15) * ca), n(200 + (r1 + 15) * sa), '5' if i % 2 == 0 else '3.6', col))
    for i in range(9):
        a = 2 * math.pi * (i + 0.5) / 9
        ca, sa = math.cos(a), math.sin(a)
        out.append('<path d="M%s %sL%s %s" stroke="%s" stroke-width="4" stroke-linecap="round"/>' % (
            n(200 + 20 * ca), n(200 + 20 * sa), n(200 + 44 * ca), n(200 + 44 * sa), c2))
    out.append('<circle cx="200" cy="200" r="7" fill="#fff" opacity=".9"/>')
    write(name, 400, 400, out)


def newyear():
    rng = random.Random(2027)
    cols = ['#f2c94c', '#e3e9f0', '#62b0ff', '#ff86bd']
    W = 300
    out = []
    for x, ln, c in ((22, 3, 0), (96, 4, 1), (171, 3, 2), (247, 4, 3)):
        d = 'M%d 0' % x
        for k in range(ln):
            d += 'q%s 3 0 6' % ('4.5' if k % 2 == 0 else '-4.5')
        out.append('<path d="%s" fill="none" stroke="%s" stroke-width="2.2" stroke-linecap="round"/>' % (d, cols[c]))
    for i in range(34):
        x = (i + 0.5) * W / 34.0 + rng.uniform(-3, 3)
        y = 2 + (rng.random() ** 1.6) * 23
        c = cols[i % 4]
        op = 0.95 - y / 28 * 0.35
        if i % 3 == 0:
            out.append('<circle cx="%s" cy="%s" r="%s" fill="%s" opacity="%s"/>' % (n(x), n(y), n(rng.uniform(1.6, 2.6)), c, n(op)))
        else:
            out.append('<rect x="-2" y="-3.2" width="4" height="6.4" rx=".8" transform="translate(%s %s) rotate(%d)" fill="%s" opacity="%s"/>' % (
                n(x), n(y), rng.randint(0, 179), c, n(op)))
    write('edge-confetti.svg', W, 28, out)

    out = []
    spots = [(14, 17, 7, 0), (44, 22, 3.5, 1), (72, 13, 4.5, 1), (104, 19, 8, 0), (136, 23, 3.2, 0), (160, 14, 5, 1),
             (192, 20, 6.5, 0), (222, 23, 3.4, 1), (244, 15, 4.6, 0)]
    for x, y, r, c in spots:
        out.append(sparkle(x, y, r, cols[c]))
    out.append('<g fill="#f2c94c" opacity=".8"><circle cx="30" cy="25" r="1.3"/><circle cx="88" cy="25" r="1.2"/><circle cx="150" cy="25.5" r="1.3"/><circle cx="208" cy="25" r="1.2"/></g>')
    write('edge-sparkle.svg', 260, 28, out)

    out = []
    angles = [7, 20, 33, 45, 57, 70, 83]
    lens = [70, 104, 80, 116, 80, 104, 70]
    for i, (a, ln) in enumerate(zip(angles, lens)):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        col = cols[0] if i % 2 == 1 else cols[1]
        out.append('<path d="M%s %sL%s %s" stroke="%s" stroke-width="3.4" stroke-linecap="round"/>' % (
            n(14 * ca), n(14 * sa), n(ln * ca), n(ln * sa), col))
        out.append('<circle cx="%s" cy="%s" r="3.4" fill="%s"/>' % (n((ln + 10) * ca), n((ln + 10) * sa), col))
    out.append(sparkle(64, 26, 8, '#ffffff'))
    out.append(sparkle(26, 66, 7, '#ffffff'))
    out.append(sparkle(92, 92, 6, cols[0]))
    write('corner-burst.svg', 130, 130, out)

    burst('fly-burst-gold.svg', '#ffd257', '#fff1b8')
    burst('fly-burst-silver.svg', '#eef3f8', '#bcd7f5')
    burst('fly-burst-blue.svg', '#5aa8ff', '#c7e2ff')
    burst('fly-burst-red.svg', '#ff5a52', '#ffc2bd')


# ---------------------------------------------------------------- valentine
def valentine():
    W, span = 180, 60
    red, pink, pale = '#e8365d', '#ff86ac', '#ffd3e0'
    out = ['<path d="%s" fill="none" stroke="#ff9fbd" stroke-width="1.6" stroke-linecap="round"/>' % swag(W, span, 3.5, 2.4)]
    cols = [red, pink, pale, pink, red, pale]
    for i in range(6):
        x = 15 + 30 * i
        y = swag_y(x, span, 3.5, 2.4)
        big = (i % 2 == 0)
        size = 15 if big else 11
        ly = y + (5 if big else 3.5)
        out.append('<path d="M%s %sV%s" stroke="#ff9fbd" stroke-width="1.1"/>' % (n(x), n(y), n(ly + 2)))
        out.append(heart(x, ly + size * 0.55, size, cols[i]))
    write('edge-hearts.svg', W, 28, out)

    out = []
    for x, size, c in ((16, 16, red), (46, 10, pale), (76, 13, pink), (104, 9, red)):
        out.append(heart(x, 28 - size * 0.5 - 2.5, size, c))
    write('edge-heartrow.svg', 120, 28, out)

    out = []
    for x, y, size, c, op, rot in ((9, 20, 13, red, .95, -10), (20, 58, 8, pink, .8, 12), (8, 96, 10, pale, .85, 8),
                                   (19, 138, 14, pink, .95, -8), (9, 180, 9, red, .85, 14), (20, 216, 7, pale, .75, -12)):
        out.append(heart(x, y, size, c, rot=rot, op=op))
    write('side-hearts.svg', 28, 240, out)

    out = [heart(40, 38, 54, red, rot=-14), heart(86, 24, 28, pink, rot=12), heart(24, 86, 22, pale, rot=-6),
           heart(74, 66, 13, pink, rot=10, op=.9)]
    write('corner-hearts.svg', 110, 110, out)

    wing = ('M108 76C82 34 42 20 6 30C18 46 32 54 48 58C32 58 20 62 12 70C28 80 46 80 60 77'
            'C48 81 40 87 36 96C60 100 86 96 110 88Z')
    feather = 'M100 72C80 46 52 36 26 38M96 80C76 68 52 66 30 70M98 86C82 82 64 84 50 90'
    out = [
        '<g id="w"><path d="%s" fill="#ffffff" stroke="#f3b6c8" stroke-width="2" stroke-linejoin="round"/>'
        '<path d="%s" fill="none" stroke="#f3b6c8" stroke-width="1.6" stroke-linecap="round"/></g>' % (wing, feather),
        '<use href="#w" transform="translate(280 0) scale(-1 1)"/>',
        heart(140, 82, 104, '#e8365d'),
    ]
    write('fly-heart.svg', 280, 150, out)


# ---------------------------------------------------------------- st patrick
def stpatrick():
    W = 180
    out = ['<path d="M0 5Q22.5 10.5 45 5T90 5T135 5T180 5" fill="none" stroke="#2f8a4e" stroke-width="2" stroke-linecap="round"/>']
    for i, x in enumerate((22.5, 67.5, 112.5, 157.5)):
        big = i % 2 == 0
        size = 17 if big else 12.5
        vy = 7.6 if big else 2.4
        cy = vy + size * 0.52 + 1
        out.append(shamrock(x, cy, size, fill='#2fa24f' if big else '#49bd69', rot=180))
    for x in (45, 135):
        out.append('<circle cx="%d" cy="12" r="3.6" fill="#f2c94c"/><circle cx="%d" cy="12" r="2" fill="none" stroke="#c99a1f" stroke-width=".9"/>' % (x, x))
    write('edge-shamrocks.svg', W, 28, out)

    out = []
    for x, size, c in ((20, 18, '#2fa24f'), (62, 12, '#49bd69'), (104, 15, '#2fa24f'), (140, 11, '#49bd69')):
        out.append(shamrock(x, 28 - size * 0.56, size, fill=c))
    for x in (42, 84, 124):
        out.append('<ellipse cx="%d" cy="25.6" rx="4.4" ry="2" fill="#f2c94c"/><ellipse cx="%d" cy="24.8" rx="4.4" ry="2" fill="#ffe08a"/>' % (x, x))
    write('edge-clover.svg', 160, 28, out)

    out = [shamrock(40, 40, 70, rot=-28), shamrock(90, 24, 30, fill='#49bd69', rot=20), shamrock(24, 92, 26, fill='#49bd69', rot=-50),
           '<circle cx="78" cy="68" r="5" fill="#f2c94c"/><circle cx="78" cy="68" r="2.8" fill="none" stroke="#c99a1f" stroke-width="1"/>']
    write('corner-shamrock.svg', 116, 116, out)

    write('fly-shamrock.svg', 160, 160, [shamrock(80, 76, 150, stroke='#1f7a3a')])


# ---------------------------------------------------------------- bunting (easter / july 4)
def bunting(name, colors, star_on=None):
    span = 90
    count = len(colors)
    W = 30 * count
    out = []
    for i, c in enumerate(colors):
        x = 15 + 30 * i
        ya, yb, ym = swag_y(x - 12, span, 2.5, 2.2), swag_y(x + 12, span, 2.5, 2.2), swag_y(x, span, 2.5, 2.2)
        out.append('<path d="M%s %sL%s %sL%s %sZ" fill="%s"/>' % (n(x - 12), n(ya), n(x + 12), n(yb), n(x), n(ym + 21.5), c))
        if star_on and c == star_on:
            out.append(star(x, ym + 7.5, 4.2, '#ffffff'))
    out.append('<path d="%s" fill="none" stroke="#e9edf2" stroke-width="1.8" stroke-linecap="round"/>' % swag(W, span, 2.5, 2.2))
    write(name, W, 28, out)


def easter():
    bunting('edge-bunting-pastel.svg', ['#f9a8c6', '#fbe38a', '#a6e7c2', '#c5b3f4', '#9fd6f7', '#fcc79c'])
    rng = random.Random(7)
    W = 280
    back, front = [], []
    x = 0.0
    while x < W:
        h = rng.uniform(9, 16)
        lean = rng.uniform(-2.5, 2.5)
        back.append('M%s 28L%s %sL%s 28Z' % (n(x), n(x + 3.5 + lean), n(28 - h), n(x + 7)))
        x += 7
    x = 3.5
    while x < W:
        h = rng.uniform(5, 10)
        lean = rng.uniform(-2, 2)
        front.append('M%s 28L%s %sL%s 28Z' % (n(x), n(x + 3.5 + lean), n(28 - h), n(x + 7)))
        x += 7
    # wrap-around blade so the tile repeats cleanly
    front.append('M-3.5 28L0 20L3.5 28Z')
    zig = '<path d="M-1-.15L-.5 .15L0-.15L.5 .15L1-.15" fill="none" stroke="#fff" stroke-width=".2"/><path d="M-1 .45H1" stroke="#fff" stroke-width=".14"/>'
    dots = '<g fill="#fff59d"><circle cx="-.35" cy="-.2" r=".16"/><circle cx=".3" cy="-.4" r=".16"/><circle cx=".05" cy=".2" r=".16"/><circle cx="-.45" cy=".5" r=".16"/><circle cx=".5" cy=".3" r=".16"/></g>'
    bands = '<path d="M-1-.3H1" stroke="#ffe08a" stroke-width=".22"/><path d="M-1 .25H1" stroke="#ff9ec4" stroke-width=".22"/>'
    out = ['<path d="%s" fill="#2f9e58"/>' % ''.join(back),
           egg(52, 15.5, 10.5, '#f58fb5', zig, 'e1', rot=-8),
           egg(142, 16.5, 9.5, '#6fbdf2', dots, 'e2', rot=10),
           egg(232, 15.5, 10.5, '#b79bf0', bands, 'e3', rot=-5),
           '<path d="%s" fill="#4cc274"/>' % ''.join(front)]
    write('edge-grass-eggs.svg', W, 28, out)

    def daisy(cx, cy, r, petal, center='#f6c945'):
        s = '<g transform="translate(%s %s)">' % (n(cx), n(cy))
        for k in range(8):
            s += '<ellipse cx="0" cy="%s" rx="%s" ry="%s" transform="rotate(%d)" fill="%s"/>' % (n(-r * 0.62), n(r * 0.24), n(r * 0.4), k * 45, petal)
        s += '<circle r="%s" fill="%s"/>' % (n(r * 0.3), center)
        return s + '</g>'
    out = [
        '<path d="M2 2C30 20 40 30 44 52" fill="none" stroke="#3fae62" stroke-width="3" stroke-linecap="round"/>',
        '<path d="M2 2C24 8 50 10 70 22" fill="none" stroke="#3fae62" stroke-width="3" stroke-linecap="round"/>',
        '<path d="M26 16C40 4 54 6 60 12C50 20 38 22 26 16Z" fill="#4cc274"/>',
        '<path d="M14 26C6 40 10 54 16 60C24 50 24 38 14 26Z" fill="#4cc274"/>',
        daisy(40, 44, 30, '#ffffff'), daisy(84, 24, 19, '#f9a8c6'), daisy(22, 86, 16, '#c5b3f4'),
    ]
    write('corner-flowers.svg', 116, 116, out)

    out = [
        # far ear, tail
        '<g stroke="#c9bfb0" stroke-width="2">',
        '<ellipse cx="112" cy="34" rx="9" ry="31" transform="rotate(-20 112 34)" fill="#ebe4d8"/>',
        '<circle cx="22" cy="98" r="14" fill="#ffffff"/>',
        # hind leg / foot
        '<ellipse cx="50" cy="141" rx="26" ry="9" fill="#f6f2ea"/>',
        # body + haunch
        '<ellipse cx="80" cy="103" rx="50" ry="34" fill="#f6f2ea"/>',
        '</g>',
        '<circle cx="54" cy="112" r="29" fill="#f6f2ea"/>',
        '<path d="M34 92C40 82 62 80 74 96" fill="none" stroke="#d9d0c2" stroke-width="2" stroke-linecap="round"/>',
        # front legs
        '<path d="M110 122Q122 142 140 140" fill="none" stroke="#c9bfb0" stroke-width="13" stroke-linecap="round"/>',
        '<path d="M110 122Q122 142 140 140" fill="none" stroke="#f6f2ea" stroke-width="9.5" stroke-linecap="round"/>',
        # head
        '<circle cx="128" cy="74" r="25" fill="#f6f2ea" stroke="#c9bfb0" stroke-width="2"/>',
        # near ear
        '<ellipse cx="128" cy="30" rx="9.5" ry="31" transform="rotate(6 128 30)" fill="#f6f2ea" stroke="#c9bfb0" stroke-width="2"/>',
        '<ellipse cx="128" cy="31" rx="4.6" ry="23" transform="rotate(6 128 31)" fill="#f7b3c8"/>',
        '<ellipse cx="128" cy="56" rx="9" ry="6" fill="#f6f2ea"/>',
        '<circle cx="136" cy="69" r="4" fill="#2a2320"/><circle cx="137.3" cy="67.6" r="1.3" fill="#fff"/>',
        '<ellipse cx="151.5" cy="78" rx="3.2" ry="2.4" fill="#f08fae"/>',
        '<circle cx="138" cy="84" r="5.5" fill="#f7b3c8" opacity=".55"/>',
        '<path d="M150 81Q147 87 142 86" fill="none" stroke="#b9ad9c" stroke-width="1.6" stroke-linecap="round"/>',
    ]
    write('fly-bunny.svg', 170, 156, out)


def july4():
    red, white, blue = '#e0413e', '#f5f6f8', '#3a6be0'
    bunting('edge-bunting-usa.svg', [red, white, blue, red, white, blue], star_on=blue)
    out = ['<rect x="0" y="22" width="180" height="2" fill="%s"/><rect x="0" y="24" width="180" height="2" fill="%s"/><rect x="0" y="26" width="180" height="2" fill="%s"/>' % (red, white, blue)]
    for i in range(6):
        c = (white, red, white, '#6f97f2', white, red)[i]
        r = 5.6 if i % 2 == 0 else 4.2
        out.append(star(15 + 30 * i, 14.5 if i % 2 == 0 else 15.5, r, c))
    write('edge-stars-usa.svg', 180, 28, out)
    ol = ' stroke="#ffffff" stroke-width="2.4" stroke-linejoin="round"'
    out = [star(40, 42, 32, blue, rot=-104, extra=ol), star(90, 24, 17, red, rot=-78, extra=ol),
           star(24, 94, 14, white, rot=-96), star(76, 72, 9, white, rot=-84), star(108, 56, 6, '#6f97f2', rot=-90)]
    write('corner-stars.svg', 120, 120, out)


# ---------------------------------------------------------------- halloween
def mini_bat(cx, cy, w, fill='#a47be8'):
    k = w / 26.0
    return ('<path transform="translate(%s %s) scale(%s)" d="M0-2.2L-1.6-5L-3 -1.6C-6-4.5-10-4.6-13-2.6C-10.4-2.2-9.4-.6-9.4 1.4'
            'C-7.8 .2-6 .6-5.2 2.4C-4.2 1.2-2.6 1.4-1.8 3L0 4.6L1.8 3C2.6 1.4 4.2 1.2 5.2 2.4C6 .6 7.8 .2 9.4 1.4'
            'C9.4-.6 10.4-2.2 13-2.6C10-4.6 6-4.5 3-1.6L1.6-5Z" fill="%s"/>' % (n(cx), n(cy), n(k), fill))


def spider(cx, top, length, r=4.2, body='#ff8a1f'):
    cy = top + length
    s = '<path d="M%s %sV%s" stroke="#d8d2ea" stroke-width="1" opacity=".9"/>' % (n(cx), n(top), n(cy))
    s += '<g transform="translate(%s %s)" stroke="%s" stroke-width="1.2" fill="none" stroke-linecap="round">' % (n(cx), n(cy), body)
    for sx in (-1, 1):
        for dy, ex, ey in ((-1.5, 7.5, -4.5), (0, 8.5, 0.5), (1.5, 7, 5)):
            s += '<path d="M0 %s Q%s %s %s %s"/>' % (n(dy), n(sx * 4.5), n(dy - 3), n(sx * ex), n(ey))
    s += '</g>'
    s += '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s"/>' % (n(cx), n(cy), n(r), n(r * 1.12), body)
    s += '<circle cx="%s" cy="%s" r=".9" fill="#2a1a05"/><circle cx="%s" cy="%s" r=".9" fill="#2a1a05"/>' % (n(cx - 1.5), n(cy + 1), n(cx + 1.5), n(cy + 1))
    return s


def halloween():
    rng = random.Random(31)
    W = 260
    # slime with drips
    d = 'M0 0H%d V3.2' % W
    drips = [(236, 9), (208, 5), (183, 12), (150, 6), (128, 4), (96, 10), (70, 5), (44, 13), (18, 6)]
    for dx, ln in drips:
        d += ' L%s 3.2 C%s 3.2 %s %s %s %s C%s %s %s %s %s %s C%s %s %s 3.2 %s 3.2' % (
            n(dx + 9), n(dx + 4.5), n(dx + 3.4), n(3.2 + ln * 0.5), n(dx + 3.2), n(3.2 + ln - 2.6),
            n(dx + 3.2), n(3.2 + ln + 1.6), n(dx - 3.2), n(3.2 + ln + 1.6), n(dx - 3.2), n(3.2 + ln - 2.6),
            n(dx - 3.4), n(3.2 + ln * 0.5), n(dx - 4.5), n(dx - 9))
    d += ' L0 3.2Z'
    out = ['<path d="%s" fill="#7b4fc4"/>' % d,
           '<path d="M0 1.2H%d" stroke="#a983ea" stroke-width="1.2" opacity=".7"/>' % W,
           spider(160, 3, 14), spider(57, 3, 9, r=3.4),
           mini_bat(112, 17, 27), mini_bat(222, 19.5, 21, fill='#c3a3f5')]
    write('edge-spiders.svg', W, 28, out)

    W = 300
    out = []
    tufts = []
    for x in range(0, W, 12):
        h = rng.uniform(4, 8)
        tufts.append('M%s 28L%s %sL%s 28L%s %sL%s 28Z' % (n(x), n(x + 2), n(28 - h), n(x + 4), n(x + 6.5), n(28 - h * 0.7), n(x + 9)))
    out.append('<path d="%s" fill="#3f7a35"/>' % ''.join(tufts))
    out.append(pumpkin(42, 27.5, 28, 20, face=True))
    out.append(pumpkin(110, 27.5, 19, 13.5))
    out.append(pumpkin(196, 27.5, 30, 21, face=True))
    out.append(pumpkin(262, 27.5, 18, 12.5))
    # little tombstone
    out.append('<path d="M146 28V16.5C146 10.5 160 10.5 160 16.5V28Z" fill="#9aa3b2"/><path d="M150 17.5H156M153 14.5V22.5" stroke="#5c6475" stroke-width="1.5" stroke-linecap="round"/>')
    write('edge-pumpkins.svg', W, 28, out)

    out = ['<g fill="none" stroke="#e6e3f2" stroke-width="1.7" stroke-linecap="round" opacity=".92">']
    spokes = [0, 22.5, 45, 67.5, 90]
    ln = [122, 118, 112, 118, 122]
    for a, l in zip(spokes, ln):
        out.append('<path d="M0 0L%s %s"/>' % (n(l * math.cos(math.radians(a))), n(l * math.sin(math.radians(a)))))
    for r in (30, 56, 82, 106):
        d = ''
        for i in range(4):
            a0, a1 = math.radians(spokes[i]), math.radians(spokes[i + 1])
            am = (a0 + a1) / 2
            p0 = (r * math.cos(a0), r * math.sin(a0))
            p1 = (r * math.cos(a1), r * math.sin(a1))
            c = (r * 0.8 * math.cos(am), r * 0.8 * math.sin(am))
            d += ('M%s %s' % (n(p0[0]), n(p0[1])) if i == 0 else '') + 'Q%s %s %s %s' % (n(c[0]), n(c[1]), n(p1[0]), n(p1[1]))
        out.append('<path d="%s"/>' % d)
    out.append('</g>')
    out.append(spider(79, 33, 38, r=6))
    write('corner-cobweb.svg', 126, 126, out)

    out = [
        '<path d="M22 84C22 34 50 8 78 8C108 8 134 34 134 84V156Q122 172 110 157Q98 142 86 157Q74 172 62 157Q50 142 38 157Q29 168 22 156Z" fill="#f5f2ff" stroke="#b6abe3" stroke-width="2.5" stroke-linejoin="round"/>',
        '<path d="M22 100C8 96 4 110 8 116C14 114 18 114 22 118Z" fill="#f5f2ff" stroke="#b6abe3" stroke-width="2.5" stroke-linejoin="round"/>',
        '<path d="M134 96C148 90 154 102 151 110C145 108 139 110 134 114Z" fill="#f5f2ff" stroke="#b6abe3" stroke-width="2.5" stroke-linejoin="round"/>',
        '<path d="M120 60C124 80 124 120 120 146" fill="none" stroke="#ddd6f7" stroke-width="6" stroke-linecap="round"/>',
        '<ellipse cx="62" cy="70" rx="8.5" ry="12.5" fill="#2a2440"/><ellipse cx="98" cy="70" rx="8.5" ry="12.5" fill="#2a2440"/>',
        '<circle cx="64.5" cy="65" r="2.6" fill="#fff"/><circle cx="100.5" cy="65" r="2.6" fill="#fff"/>',
        '<ellipse cx="80" cy="101" rx="7.5" ry="9.5" fill="#2a2440"/>',
        '<circle cx="46" cy="90" r="7" fill="#f7a8c8" opacity=".5"/><circle cx="114" cy="90" r="7" fill="#f7a8c8" opacity=".5"/>',
    ]
    write('fly-ghost.svg', 156, 180, out)

    wing = ('M108 52C82 16 42 8 6 24C22 32 32 46 32 62C44 50 58 52 66 68C76 56 92 58 100 76C104 68 108 64 112 62Z')
    out = [
        '<g id="bw"><path d="%s" fill="#6a48a8" stroke="#b79cf0" stroke-width="2.5" stroke-linejoin="round"/>'
        '<path d="M104 54C84 40 60 34 32 62M104 56C90 48 76 50 66 68" fill="none" stroke="#b79cf0" stroke-width="1.4" opacity=".7"/></g>' % wing,
        '<use href="#bw" transform="translate(240 0) scale(-1 1)"/>',
        '<path d="M106 30L104 8L118 24ZM134 30L136 8L122 24Z" fill="#6a48a8" stroke="#b79cf0" stroke-width="2.5" stroke-linejoin="round"/>',
        '<ellipse cx="120" cy="66" rx="17" ry="24" fill="#6a48a8" stroke="#b79cf0" stroke-width="2.5"/>',
        '<circle cx="120" cy="40" r="16" fill="#6a48a8" stroke="#b79cf0" stroke-width="2.5"/>',
        '<circle cx="113.5" cy="38" r="3.6" fill="#ffe27a"/><circle cx="126.5" cy="38" r="3.6" fill="#ffe27a"/>',
        '<circle cx="113.5" cy="38" r="1.5" fill="#2a1a40"/><circle cx="126.5" cy="38" r="1.5" fill="#2a1a40"/>',
        '<path d="M116 47L117.6 51.5L119.2 47ZM120.8 47L122.4 51.5L124 47Z" fill="#fff"/>',
    ]
    write('fly-bat.svg', 240, 110, out)


# ---------------------------------------------------------------- thanksgiving
def thanksgiving():
    orange, red, gold, brown = '#ee7a2b', '#d2452c', '#f0b12e', '#a8692f'
    W = 260
    out = ['<path d="M0 4.5Q32.5 10 65 4.5T130 4.5T195 4.5T260 4.5" fill="none" stroke="#9a6a3a" stroke-width="1.8" stroke-linecap="round"/>']
    spec = [(16, 'maple', orange, 18, 170), (48, 'oval', gold, 16, 205), (82, 'maple', red, 15, 190), (114, 'oval', brown, 15, 160),
            (146, 'maple', gold, 18, 175), (178, 'oval', orange, 16, 200), (212, 'maple', brown, 15, 165), (242, 'oval', red, 15, 195)]
    for x, kind, c, size, rot in spec:
        ph = (x % 130) / 130.0
        vy = 4.5 + 2.75 * math.sin(2 * math.pi * ph)
        out.append(leaf(x, vy + size * 0.5 + 0.5, size, c, rot=rot, kind=kind))
    for x in (32, 98, 162, 228):
        out.append('<circle cx="%d" cy="8.5" r="2.4" fill="#e2572b"/>' % x)
    write('edge-leaves.svg', W, 28, out)

    out = []
    for x, y, kind, c, size, rot in ((9, 22, 'maple', orange, 15, 30), (19, 64, 'oval', gold, 13, -35), (9, 108, 'maple', red, 13, 200),
                                     (18, 152, 'oval', brown, 14, 70), (10, 196, 'maple', gold, 16, -20), (19, 238, 'oval', orange, 12, 140)):
        out.append(leaf(x, y, size, c, rot=rot, kind=kind))
    write('side-leaves.svg', 28, 260, out)

    def wheat(x, h, lean):
        tx = x + lean
        s = '<path d="M%s 28Q%s %s %s %s" fill="none" stroke="#c9972e" stroke-width="1.3" stroke-linecap="round"/>' % (n(x), n(x), n(28 - h * 0.6), n(tx), n(28 - h))
        for k in range(4):
            yy = 28 - h + 1.5 + k * 3.1
            xx = tx - lean * (k * 3.1 / h)
            s += '<ellipse cx="%s" cy="%s" rx="1.6" ry="2.6" transform="rotate(-28 %s %s)" fill="#f0c23b"/>' % (n(xx - 1.9), n(yy), n(xx - 1.9), n(yy))
            s += '<ellipse cx="%s" cy="%s" rx="1.6" ry="2.6" transform="rotate(28 %s %s)" fill="#e6ac2a"/>' % (n(xx + 1.9), n(yy), n(xx + 1.9), n(yy))
        return s

    def acorn(x, y, rot=0):
        return ('<g transform="translate(%s %s) rotate(%s)"><path d="M-4.4-1C-4.4 5 -1.5 8 0 9C1.5 8 4.4 5 4.4-1Z" fill="#c98a3c"/>'
                '<path d="M-5.2-1C-5.2-5.5 5.2-5.5 5.2-1Z" fill="#7a4a22"/><path d="M0-4.5V-7" stroke="#7a4a22" stroke-width="1.4" stroke-linecap="round"/></g>' % (n(x), n(y), n(rot)))
    W = 300
    out = [wheat(14, 18, 3), wheat(24, 20, -1), wheat(34, 16, 4),
           pumpkin(76, 27.5, 28, 19),
           acorn(112, 19, 20), acorn(126, 20.5, -25),
           wheat(160, 19, -3), wheat(170, 17, 2), wheat(181, 20, 4),
           leaf(214, 20, 15, red, rot=100, kind='maple'), leaf(234, 21, 13, gold, rot=250, kind='oval'),
           pumpkin(268, 27.5, 20, 14)]
    write('edge-harvest.svg', W, 28, out)

    out = [leaf(46, 46, 66, orange, rot=128, kind='maple'), leaf(92, 26, 40, gold, rot=75, kind='oval'),
           leaf(26, 92, 36, red, rot=200, kind='maple'), acorn(84, 76, 30), acorn(100, 62, -20)]
    write('corner-leaves.svg', 124, 124, out)

    feathers = []
    cols = ['#d2452c', '#ee7a2b', '#f0b12e', '#d2452c', '#ee7a2b', '#f0b12e', '#d2452c']
    for i, a in enumerate((-102, -82, -62, -42, -22, -2, 18)):
        feathers.append('<g transform="rotate(%d 84 116)"><ellipse cx="84" cy="62" rx="13.5" ry="52" fill="%s" stroke="#7a3a1c" stroke-width="2"/>'
                        '<ellipse cx="84" cy="24" rx="7.5" ry="10" fill="#7a3a1c"/><ellipse cx="84" cy="24" rx="3.6" ry="5" fill="#ffe08a"/></g>' % (a, cols[i]))
    out = ['<g transform="translate(24 0)">'] + feathers + [
        # legs
        '<path d="M92 146V164M112 146V164" stroke="#e99a2a" stroke-width="4" stroke-linecap="round"/>',
        '<path d="M92 164L84 168M92 164L101 168M112 164L104 168M112 164L121 168" stroke="#e99a2a" stroke-width="3.4" stroke-linecap="round"/>',
        # body
        '<ellipse cx="102" cy="116" rx="40" ry="35" fill="#8a5630" stroke="#5a3418" stroke-width="2"/>',
        '<path d="M78 112C84 96 110 94 116 114C108 134 86 134 78 112Z" fill="#6e4222"/>',
        '<path d="M86 108Q96 116 108 108M88 118Q97 124 106 118" fill="none" stroke="#a87044" stroke-width="2" stroke-linecap="round"/>',
        # neck + head
        '<path d="M128 100Q138 84 146 62" fill="none" stroke="#5a3418" stroke-width="20" stroke-linecap="round"/>',
        '<path d="M128 100Q138 84 146 62" fill="none" stroke="#8a5630" stroke-width="16" stroke-linecap="round"/>',
        '<circle cx="148" cy="56" r="14" fill="#8a5630" stroke="#5a3418" stroke-width="2"/>',
        '<path d="M160 52L177 58L160 63Z" fill="#f0b12e" stroke="#b97a14" stroke-width="1.4" stroke-linejoin="round"/>',
        '<path d="M159 62C166 70 164 80 158 82C152 76 154 68 159 62Z" fill="#d93a2f"/>',
        '<circle cx="152" cy="52" r="4.2" fill="#fff"/><circle cx="153.2" cy="52.4" r="2.1" fill="#1b120c"/>',
        # pilgrim hat
        '<rect x="131" y="40" width="34" height="5" rx="2" fill="#23262d" stroke="#8b93a3" stroke-width="1"/>',
        '<path d="M138 41L140 20H157L159 41Z" fill="#23262d" stroke="#8b93a3" stroke-width="1"/>',
        '<rect x="138.6" y="33" width="19.8" height="5" fill="#7a4a22"/>',
        '<rect x="144.5" y="31.6" width="8" height="7.8" rx="1" fill="none" stroke="#f2c94c" stroke-width="2"/>',
        '</g>',
    ]
    write('fly-turkey.svg', 206, 174, out)


winter()
newyear()
valentine()
stpatrick()
easter()
july4()
halloween()
thanksgiving()
print('ok', len(os.listdir(OUT)), 'files')
