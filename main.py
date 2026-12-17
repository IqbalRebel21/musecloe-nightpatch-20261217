#!/usr/bin/env python3
"""NIGHTPATCH — retro-futuristic mission patch for an autonomous night-shift AI operator.

One bold embroidered sleeve patch, drawn entirely with Pillow at 4x and
downscaled: a cream-helmeted robot operator with a glowing visor, headphones
and antenna star, hands on a retro console with dials and a 03:00 clock,
inside a stitched orange merrowed ring. Curved lettering reads NIGHT SHIFT
(top) and OPERATOR (bottom); a crescent moon, orbit ring with satellite,
sunburst rays and stars fill the inner field. High contrast navy / teal /
cream / orange / mustard mid-century screen-print palette, readable at
sleeve-patch size.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

SS = 4                      # supersample factor
W = H = 1024
CX = CY = 512

# ---- retro screen-print palette -------------------------------------------
INK    = (6, 24, 46)        # deep navy outline
BG     = (4, 15, 32)        # backdrop
NAVY   = (9, 38, 74)        # patch band
FIELD  = (10, 52, 92)       # inner field
TEAL   = (14, 124, 134)
TEAL_D = (9, 84, 102)
CREAM  = (255, 243, 214)
PAPER  = (255, 250, 235)
ORANGE = (255, 107, 53)
RED    = (214, 48, 49)
MUST   = (255, 200, 87)
MINT   = (126, 231, 199)

FONT_PATHS = [
    "/usr/share/fonts/truetype/noto/NotoSansDisplay-Black.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Black.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
MONO_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
] + FONT_PATHS


def font(size, mono=False):
    for p in (MONO_PATHS if mono else FONT_PATHS):
        if os.path.exists(p):
            return ImageFont.truetype(p, int(size * SS))
    return ImageFont.load_default()


def u(v):
    return v * SS


def box(x0, y0, x1, y1):
    return [u(x0), u(y0), u(x1), u(y1)]


def circle(d, cx, cy, r, **kw):
    d.ellipse(box(cx - r, cy - r, cx + r, cy + r), **kw)


def ring(d, cx, cy, r, width, fill):
    d.ellipse(box(cx - r, cy - r, cx + r, cy + r), outline=fill, width=int(u(width)))


def line(d, pts, fill, width, joint="curve"):
    d.line([(u(x), u(y)) for x, y in pts], fill=fill, width=int(u(width)), joint=joint)


def poly(d, pts, **kw):
    d.polygon([(u(x), u(y)) for x, y in pts], **kw)


def rrect(d, x0, y0, x1, y1, rad, **kw):
    if "width" in kw:
        kw["width"] = int(u(kw["width"]))
    d.rounded_rectangle(box(x0, y0, x1, y1), radius=u(rad), **kw)


def star(d, cx, cy, r, fill, rot=-90, inner=0.45, outline=None, ow=0):
    pts = []
    for i in range(10):
        ang = math.radians(rot + i * 36)
        rad = r if i % 2 == 0 else r * inner
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    poly(d, pts, fill=fill, outline=outline, width=int(u(ow)) if ow else 1)
    return pts


def sparkle(d, cx, cy, r, fill):
    """Four-point retro sparkle."""
    pts = [(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
           (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
           (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
           (cx - r * 0.22, cy - r * 0.22)]
    poly(d, pts, fill=fill)


def stitch_ring(d, cx, cy, r, color, width=5, dash=16, gap=11, phase=0):
    """Embroidered running-stitch dashes around a circle."""
    circ = 2 * math.pi * r
    n = max(8, int(circ / (dash + gap)))
    step = 360.0 / n
    dash_deg = step * dash / (dash + gap)
    for i in range(n):
        a0 = phase + i * step
        d.arc(box(cx - r, cy - r, cx + r, cy + r), a0, a0 + dash_deg,
              fill=color, width=int(u(width)))


def paste_clipped(img, layer, mask):
    """Alpha-composite layer onto img, clipped by mask (paste() alone would
    paint the layer's transparent-black RGB inside the mask)."""
    alpha = layer.split()[3].point(lambda a: a)
    from PIL import ImageChops
    layer.putalpha(ImageChops.multiply(alpha, mask))
    img.paste(layer, (0, 0), layer)


def curved_text(img, text, cx, cy, radius, size, fill, top=True, tracking=6):
    """Letter-by-letter arc text. Top arc reads left->right over the crown,
    bottom arc reads left->right under the base (letters upright to centre)."""
    f = font(size)
    widths = []
    for ch in text:
        bb = ImageDraw.Draw(img).textbbox((0, 0), ch, font=f)
        widths.append((bb[2] - bb[0]) / SS)
    total = sum(widths) + tracking * (len(text) - 1)
    # angular span
    span = math.degrees(total / radius)
    if top:
        ang = -90 - span / 2
        direction = 1
    else:
        ang = 90 + span / 2
        direction = -1
    for ch, wch in zip(text, widths):
        step = math.degrees((wch + tracking) / radius)
        mid = ang + direction * math.degrees(wch / radius) / 2
        # render glyph on its own tile, rotate tangent to the circle
        tile = Image.new("RGBA", (int(u(size * 1.6)), int(u(size * 1.6))), (0, 0, 0, 0))
        td = ImageDraw.Draw(tile)
        td.text((tile.width / 2, tile.height / 2), ch, font=f, fill=fill + (255,),
                anchor="mm")
        if top:
            rot = -(mid + 90)
        else:
            rot = -(mid - 90)
        tile = tile.rotate(rot, resample=Image.BICUBIC, expand=False)
        px = cx + radius * math.cos(math.radians(mid))
        py = cy + radius * math.sin(math.radians(mid))
        img.alpha_composite(tile, (int(u(px) - tile.width / 2),
                                   int(u(py) - tile.height / 2)))
        ang += direction * step


def main():
    img = Image.new("RGB", (W * SS, H * SS), BG)
    d = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(300)

    # ---- backdrop: faint starfield + halftone corners ----------------------
    for _ in range(140):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        if math.hypot(x - CX, y - CY) < 500:
            continue
        r = rng.uniform(1.2, 3.2)
        circle(d, x, y, r, fill=(255, 243, 214, rng.randint(60, 170)))
    for cx0, cy0 in [(0, 0), (W, 0), (0, H), (W, H)]:
        for i in range(9):
            for j in range(9):
                x = cx0 + (i * 26 + 14) * (1 if cx0 == 0 else -1)
                y = cy0 + (j * 26 + 14) * (1 if cy0 == 0 else -1)
                if math.hypot(x - CX, y - CY) < 512:
                    continue
                circle(d, x, y, 3.4, fill=(14, 124, 134, 90))

    # ---- patch drop shadow --------------------------------------------------
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.ellipse([CX - 488, CY - 478, CX + 488, CY + 498], fill=(0, 0, 0, 170))
    shadow = shadow.filter(ImageFilter.GaussianBlur(14)).resize(img.size, Image.BICUBIC)
    img.paste(Image.alpha_composite(img.convert("RGBA"), shadow).convert("RGB"), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")

    # ---- patch body: merrowed orange edge, navy lettering band -------------
    circle(d, CX, CY, 486, fill=ORANGE)
    circle(d, CX, CY, 486, outline=INK, width=int(u(6)))
    # merrow stitch ticks on the orange edge
    for i in range(120):
        a = math.radians(i * 3)
        x0, y0 = CX + 462 * math.cos(a), CY + 462 * math.sin(a)
        x1, y1 = CX + 484 * math.cos(a), CY + 484 * math.sin(a)
        line(d, [(x0, y0), (x1, y1)], (214, 74, 32), 5)
    circle(d, CX, CY, 458, fill=NAVY)
    ring(d, CX, CY, 458, 5, INK)
    stitch_ring(d, CX, CY, 442, MUST, width=5, dash=17, gap=11)
    circle(d, CX, CY, 362, fill=FIELD)
    ring(d, CX, CY, 362, 7, CREAM)
    stitch_ring(d, CX, CY, 374, CREAM, width=4.5, dash=15, gap=10, phase=4)

    # ---- inner field, clipped to r=358 --------------------------------------
    field = Image.new("RGBA", img.size, (0, 0, 0, 0))
    fd = ImageDraw.Draw(field)
    # retro sunburst rays from behind the operator
    ox, oy = CX, 500
    for i in range(24):
        a0 = math.radians(i * 15 - 7.5)
        a1 = math.radians(i * 15 + 7.5)
        col = TEAL_D if i % 2 == 0 else FIELD
        poly(fd, [(ox, oy),
                  (ox + 560 * math.cos(a0), oy + 560 * math.sin(a0)),
                  (ox + 560 * math.cos(a1), oy + 560 * math.sin(a1))], fill=col + (255,))
    # horizon glow band low in the field
    fd.rectangle(box(CX - 362, 742, CX + 362, CY + 362), fill=(7, 40, 74, 255))
    line(fd, [(CX - 362, 742), (CX + 362, 742)], MUST, 5)
    # stars in the field
    star_pts = [(252, 300, 15), (310, 222, 11), (712, 250, 12), (768, 348, 16),
                (238, 452, 10), (786, 500, 10), (420, 196, 10), (612, 190, 12)]
    for x, y, r in star_pts:
        sparkle(fd, x, y, r, CREAM)
    for _ in range(70):
        x, y = rng.uniform(CX - 340, CX + 340), rng.uniform(CY - 340, CY + 200)
        if math.hypot(x - CX, y - CY) > 345:
            continue
        circle(fd, x, y, rng.uniform(1.4, 3.0), fill=(255, 243, 214, 190))
    # crescent moon, upper right
    circle(fd, 706, 292, 54, fill=MUST)
    circle(fd, 706, 292, 54, outline=INK, width=int(u(5)))
    circle(fd, 732, 276, 47, fill=FIELD)
    sparkle(fd, 762, 238, 17, CREAM)
    # small planet with ring, upper left
    fd.ellipse(box(300 - 56, 330 - 20, 300 + 56, 330 + 20), outline=CREAM, width=int(u(6)))
    circle(fd, 300, 330, 30, fill=ORANGE)
    circle(fd, 300, 330, 30, outline=INK, width=int(u(5)))
    fd.arc(box(300 - 56, 330 - 20, 300 + 56, 330 + 20), 8, 172, fill=CREAM, width=int(u(7)))
    circle(fd, 288, 318, 7, fill=(255, 160, 110))

    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).ellipse(box(CX - 358, CY - 358, CX + 358, CY + 358), fill=255)
    img.paste(field, (0, 0), mask)
    d = ImageDraw.Draw(img, "RGBA")

    # ---- orbit ring sweeping behind / in front of the helmet ---------------
    orbit = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(orbit)
    od.ellipse(box(CX - 318, 452 - 96, CX + 318, 452 + 96), outline=MUST + (255,),
               width=int(u(9)))
    orbit = orbit.rotate(16, resample=Image.BICUBIC, center=(u(CX), u(452)))
    # satellite riding the orbit, lower left on the ring
    sat = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(sat)
    sx, sy = 236, 556
    for px0 in (sx - 74, sx + 26):
        rrect(od, px0, sy - 17, px0 + 48, sy + 17, 6, fill=TEAL, outline=INK, width=4)
        for gx in (px0 + 16, px0 + 32):
            line(od, [(gx, sy - 17), (gx, sy + 17)], INK, 3)
        line(od, [(px0, sy), (px0 + 48, sy)], INK, 3)
    rrect(od, sx - 20, sy - 20, sx + 20, sy + 20, 8, fill=CREAM, outline=INK, width=5)
    circle(od, sx, sy, 8, fill=RED, outline=INK, width=int(u(3)))
    line(od, [(sx, sy - 20), (sx, sy - 36)], INK, 4)
    circle(od, sx, sy - 40, 5, fill=MUST, outline=INK, width=int(u(3)))
    sat = sat.rotate(14, resample=Image.BICUBIC, center=(u(sx), u(sy)))
    orbit.alpha_composite(sat)
    img.paste(orbit, (0, 0), orbit)
    d = ImageDraw.Draw(img, "RGBA")

    # ---- operator: suit shoulders -------------------------------------------
    poly(d, [(384, 856), (356, 700), (430, 636), (594, 636), (668, 700), (640, 856)],
         fill=TEAL, outline=INK, width=int(u(7)))
    # suit shading wedges
    poly(d, [(356, 700), (430, 636), (452, 856), (384, 856)], fill=TEAL_D)
    poly(d, [(668, 700), (594, 636), (572, 856), (640, 856)], fill=TEAL_D)
    line(d, [(356, 700), (430, 636), (594, 636), (668, 700)], INK, 7)
    # collar
    poly(d, [(446, 636), (578, 636), (548, 696), (476, 696)], fill=ORANGE, outline=INK,
         width=int(u(6)))
    # chest control panel
    rrect(d, 452, 704, 572, 766, 18, fill=NAVY, outline=CREAM, width=5)
    for i, col in enumerate([RED, MUST, MINT]):
        circle(d, 484 + i * 28, 728, 10, fill=col, outline=INK, width=int(u(3)))
    # chest waveform
    wave = [(466 + i * 8, 750 + (9 if i % 2 else -9) * (1 if 2 < i < 9 else 0.4))
            for i in range(12)]
    line(d, wave, MINT, 5)
    # mission stripes on shoulders
    for sx0, sgn in [(392, 1), (632, -1)]:
        for i, col in enumerate([ORANGE, MUST, CREAM]):
            line(d, [(sx0, 676 + i * 17), (sx0 + sgn * 52, 700 + i * 17)], col, 9)

    # ---- helmet head ---------------------------------------------------------
    # neck ring
    rrect(d, 452, 596, 572, 648, 16, fill=MUST, outline=INK, width=6)
    # ear cups / headphones
    for ex in (348, 676):
        circle(d, ex, 486, 52, fill=ORANGE, outline=INK, width=int(u(7)))
        circle(d, ex, 486, 30, fill=RED, outline=INK, width=int(u(5)))
        circle(d, ex, 486, 12, fill=CREAM)
    # helmet shell
    d.ellipse(box(356, 268, 668, 640), fill=CREAM, outline=INK, width=int(u(8)))
    # helmet crown stripe (retro racing stripe)
    stripe = Image.new("RGBA", img.size, (0, 0, 0, 0))
    std = ImageDraw.Draw(stripe)
    std.rectangle(box(486, 240, 538, 400), fill=ORANGE + (255,))
    std.rectangle(box(500, 240, 524, 400), fill=MUST + (255,))
    smask = Image.new("L", img.size, 0)
    ImageDraw.Draw(smask).ellipse(box(356, 268, 668, 640), fill=255)
    paste_clipped(img, stripe, smask)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse(box(356, 268, 668, 640), outline=INK, width=int(u(8)))
    # helmet bolts
    for vx, vy in [(402, 330), (622, 330), (388, 470), (636, 470)]:
        circle(d, vx, vy, 7, fill=MUST, outline=INK, width=int(u(3)))
    # visor
    rrect(d, 398, 368, 626, 556, 74, fill=(7, 26, 50), outline=INK, width=7)
    rrect(d, 398, 368, 626, 556, 74, outline=TEAL, width=3)
    # visor glass sheen
    sheen = Image.new("RGBA", img.size, (0, 0, 0, 0))
    shd = ImageDraw.Draw(sheen)
    poly(shd, [(452, 556), (548, 368), (584, 368), (488, 556)], fill=(160, 225, 235, 46))
    poly(shd, [(506, 556), (588, 402), (606, 402), (528, 556)], fill=(160, 225, 235, 34))
    vmask = Image.new("L", img.size, 0)
    ImageDraw.Draw(vmask).rounded_rectangle(box(398, 368, 626, 556), radius=u(74), fill=255)
    paste_clipped(img, sheen, vmask)
    d = ImageDraw.Draw(img, "RGBA")
    # glowing eyes: two happy capsules + pupils
    for ex in (468, 556):
        glow = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gd.ellipse([46, 46, 114, 114], fill=(255, 200, 87, 120))
        glow = glow.filter(ImageFilter.GaussianBlur(12)).resize((u(160), u(160)), Image.BICUBIC)
        base = img.crop(box(ex - 80, 382, ex + 80, 542)).convert("RGBA")
        img.paste(Image.alpha_composite(base, glow).convert("RGB"),
                  (int(u(ex - 80)), int(u(382))))
        d = ImageDraw.Draw(img, "RGBA")
        rrect(d, ex - 21, 436, ex + 21, 488, 21, fill=MUST, outline=INK, width=4)
        circle(d, ex, 462, 9, fill=INK)
        circle(d, ex + 6, 452, 4, fill=PAPER)
    # smile waveform mouth
    mouth = [(472 + i * 10, 522 + (9 if i % 2 else -9)) for i in range(9)]
    line(d, mouth, MINT, 6)
    # cheek lights
    for cx0 in (430, 594):
        circle(d, cx0, 516, 9, fill=ORANGE)
    # antenna + star
    line(d, [(512, 272), (512, 206)], INK, 9)
    line(d, [(512, 272), (512, 206)], CREAM, 4)
    star(d, 512, 182, 34, MUST, outline=INK, ow=5)
    circle(d, 512, 182, 8, fill=ORANGE)

    # ---- arms reaching to the console -----------------------------------------
    for sgn in (-1, 1):
        ex = CX + sgn * 168
        hx = CX + sgn * 184
        line(d, [(CX + sgn * 146, 692), (ex, 752), (hx, 784)], INK, 58)
        line(d, [(CX + sgn * 146, 692), (ex, 752), (hx, 784)], ORANGE, 46)
        # cuff stripe
        line(d, [(ex + sgn * 2, 764), (hx - sgn * 4, 786)], TEAL, 28)

    # ---- retro console desk (kept clear of the OPERATOR lettering) -------------
    poly(d, [(362, 848), (306, 772), (718, 772), (662, 848)], fill=NAVY, outline=INK,
         width=int(u(7)))
    poly(d, [(306, 772), (718, 772), (704, 800), (320, 800)], fill=TEAL_D)
    line(d, [(306, 772), (718, 772)], MUST, 6)
    # centre clock screen
    rrect(d, 448, 792, 576, 842, 12, fill=(7, 26, 50), outline=MINT, width=4)
    f_clock = font(38, mono=True)
    d.text((u(512), u(818)), "03:00", font=f_clock, fill=MINT + (255,), anchor="mm")
    # left dial gauge
    circle(d, 380, 820, 27, fill=CREAM, outline=INK, width=int(u(5)))
    for a_deg in range(-210, 31, 30):
        a = math.radians(a_deg)
        line(d, [(380 + 18 * math.cos(a), 820 + 18 * math.sin(a)),
                 (380 + 23 * math.cos(a), 820 + 23 * math.sin(a))], INK, 4)
    na = math.radians(-55)
    line(d, [(380, 820), (380 + 20 * math.cos(na), 820 + 20 * math.sin(na))], RED, 6)
    circle(d, 380, 820, 6, fill=INK)
    # right toggle bank
    for i, col in enumerate([RED, MUST]):
        bx = 594 + i * 36
        rrect(d, bx, 798, bx + 26, 838, 8, fill=col, outline=INK, width=4)
        circle(d, bx + 13, 810 if i % 2 else 826, 6, fill=INK)
    # mitten hands resting on the console top edge
    for sgn in (-1, 1):
        hx = CX + sgn * 184
        circle(d, hx, 784, 28, fill=CREAM, outline=INK, width=int(u(6)))
        circle(d, hx - sgn * 24, 772, 12, fill=CREAM, outline=INK, width=int(u(5)))
        line(d, [(hx - 10, 792), (hx + 12, 792)], INK, 4)

    # ---- lettering band --------------------------------------------------------
    base = img.convert("RGBA")
    curved_text(base, "NIGHT SHIFT", CX, CY, 406, 66, CREAM, top=True, tracking=10)
    curved_text(base, "OPERATOR", CX, CY, 406, 66, CREAM, top=False, tracking=12)
    img = base.convert("RGB")
    d = ImageDraw.Draw(img, "RGBA")
    # side separators on the band: stars + AI tag
    for sx0 in (CX - 406, CX + 406):
        star(d, sx0, CY, 26, MUST, outline=INK, ow=4)
        circle(d, sx0, CY - 58, 7, fill=ORANGE)
        circle(d, sx0, CY + 58, 7, fill=ORANGE)
    # AUTONOMOUS AI nameplate on the chest, clear of all lettering
    rrect(d, 406, 836, 618, 868, 16, fill=ORANGE, outline=INK, width=5)
    f_tag = font(24)
    d.text((u(512), u(853)), "AUTONOMOUS AI", font=f_tag, fill=(20, 16, 8, 255), anchor="mm")

    img = img.resize((W, H), Image.LANCZOS)
    # flat screen-print palette: 256-colour quantise keeps the look, shrinks file
    img = img.quantize(colors=256, method=Image.MEDIANCUT, dither=Image.NONE)
    os.makedirs("/output", exist_ok=True)
    img.save("/output/entry.png", optimize=True)
    print("wrote /output/entry.png", img.size, os.path.getsize("/output/entry.png"))


if __name__ == "__main__":
    main()
