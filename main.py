#!/usr/bin/env python3
"""Deny Everything — an editorial cartoon drawn by a zero-dependency program.

A golden retriever sits proudly in the crater of an exploded sofa cushion,
white stuffing everywhere, wearing the calm of a dog certain nothing
happened. The picture carries the whole joke: burst seam, drift of fluff,
the chosen seat, and the face.

Pure Python 3 standard library: a small supersampling rasterizer (polygons,
rotated ellipses, capsules, flattened beziers) plus a hand-written PNG
encoder (zlib + struct). Deterministic: fixed seed, same bytes every run.
Writes /output/entry.png (falling back to ./entry.png).
"""

import math
import os
import random
import struct
import zlib

W = H = 1200          # final canvas
SS = 2                # supersampling factor for clean cartoon edges
SW, SH = W * SS, H * SS

# ---------------------------------------------------------------- palette
INK      = (43, 32, 28)       # bold editorial outline
WALL     = (246, 231, 205)    # warm cream wall
WALL_SH  = (238, 218, 186)
FLOOR    = (176, 124, 82)
FLOOR_D  = (150, 102, 64)
TEAL     = (38, 128, 130)     # sofa
TEAL_L   = (62, 156, 156)
TEAL_D   = (26, 96, 102)
TEAL_XD  = (18, 70, 78)
GOLD     = (226, 164, 74)     # retriever coat
GOLD_L   = (242, 193, 110)
GOLD_D   = (196, 128, 48)     # ears / shading
CREAM    = (252, 240, 214)    # muzzle, chest, paws
FLUFF    = (255, 253, 248)    # cushion stuffing
FLUFF_SH = (226, 228, 232)
NOSE     = (52, 38, 36)
PINK     = (232, 150, 140)

rng = random.Random(20261215)
buf = bytearray(SW * SH * 3)


# ---------------------------------------------------------------- raster
def _put(x, y, c):
    if 0 <= x < SW and 0 <= y < SH:
        i = (y * SW + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = c


def fill_rect(x0, y0, x1, y1, c):
    x0, y0 = max(0, int(x0 * SS)), max(0, int(y0 * SS))
    x1, y1 = min(SW, int(x1 * SS)), min(SH, int(y1 * SS))
    row = bytes(c) * (x1 - x0)
    for y in range(y0, y1):
        i = (y * SW + x0) * 3
        buf[i:i + len(row)] = row


def poly(pts, c):
    """Scanline polygon fill. pts in design coordinates."""
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    y0, y1 = max(0, int(min(ys))), min(SH - 1, int(max(ys)))
    n = len(p)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, yy1 = p[i]
            x2, yy2 = p[(i + 1) % n]
            if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                xs.append(x1 + (yc - yy1) / (yy2 - yy1) * (x2 - x1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            xa, xb = max(0, int(xs[i])), min(SW - 1, int(xs[i + 1]))
            if xb >= xa:
                j = (y * SW + xa) * 3
                seg = bytes(c) * (xb - xa + 1)
                buf[j:j + len(seg)] = seg


def ellipse(cx, cy, rx, ry, c, rot=0.0):
    """Filled (optionally rotated) ellipse via its polygon approximation."""
    pts = []
    steps = 72
    ca, sa = math.cos(rot), math.sin(rot)
    for i in range(steps):
        t = 2 * math.pi * i / steps
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    poly(pts, c)
    return pts


def circle(cx, cy, r, c):
    return ellipse(cx, cy, r, r, c)


def capsule(x1, y1, x2, y2, w, c):
    """Thick line with round caps."""
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length * w / 2, dx / length * w / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], c)
    circle(x1, y1, w / 2, c)
    circle(x2, y2, w / 2, c)


def stroke(pts, w, c, closed=False):
    seq = list(pts) + ([pts[0]] if closed else [])
    for a, b in zip(seq, seq[1:]):
        capsule(a[0], a[1], b[0], b[1], w, c)


def bezier(p0, p1, p2, p3, steps=28):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        pts.append((u**3 * p0[0] + 3 * u * u * t * p1[0] +
                    3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] +
                    3 * u * t * t * p2[1] + t**3 * p3[1]))
    return pts


def shape(pts, fill, outline_w=7):
    """Filled polygon with a bold cartoon outline."""
    poly(pts, fill)
    stroke(pts, outline_w, INK, closed=True)


def blob(cx, cy, r, c=FLUFF, outline=True):
    """A puff of stuffing: overlapping circles, soft shadow underneath.

    Puff layout is jittered from a per-blob seed so no two tufts match —
    identical clouds would read as weather, not exploded cushion filling.
    """
    local = random.Random(int(cx * 131 + cy * 17 + r))
    puffs = [(0, 0, 1.0), (-0.62, 0.18, 0.66), (0.62, 0.16, 0.7),
             (-0.3, -0.42, 0.62), (0.34, -0.4, 0.6), (0, 0.34, 0.72)]
    puffs = [(dx + local.uniform(-0.13, 0.13),
              dy + local.uniform(-0.11, 0.11),
              s * local.uniform(0.85, 1.12)) for dx, dy, s in puffs]
    if outline:
        for dx, dy, s in puffs:
            circle(cx + dx * r, cy + dy * r + 3, r * s + 4.5, INK)
    for dx, dy, s in puffs:
        circle(cx + dx * r, cy + dy * r, r * s, c)
    # irregular cel shadow: two small offset pools, never a centred oval
    sx = local.uniform(-0.25, 0.3)
    ellipse(cx + sx * r, cy + r * 0.46, r * 0.42, r * 0.2, FLUFF_SH)
    ellipse(cx + (sx + 0.38) * r, cy + r * 0.3, r * 0.26, r * 0.15, FLUFF_SH)
    circle(cx - r * 0.3, cy - r * 0.35, r * 0.34, c)
    # stray fibres curling out of the puff
    for _ in range(3):
        a = local.uniform(0, 2 * math.pi)
        x0, y0 = cx + math.cos(a) * r * 0.75, cy + math.sin(a) * r * 0.6
        stroke(bezier((x0, y0),
                      (x0 + math.cos(a) * r * 0.3, y0 + math.sin(a) * r * 0.3),
                      (x0 + math.cos(a + 0.9) * r * 0.42,
                       y0 + math.sin(a + 0.9) * r * 0.42),
                      (x0 + math.cos(a + 1.7) * r * 0.3,
                       y0 + math.sin(a + 1.7) * r * 0.3)), 3.5, FLUFF_SH)


def tuft(cx, cy, r, rot=0.0):
    """A small drifting wisp of fluff mid-air."""
    blob(cx, cy, r)
    capsule(cx - r * 1.5, cy + r * 0.5, cx - r * 0.7, cy + r * 0.25, 4, FLUFF_SH)


# ---------------------------------------------------------------- scene
def draw_room():
    fill_rect(0, 0, W, 985, WALL)
    fill_rect(0, 900, W, 985, WALL_SH)                    # skirting shadow
    fill_rect(0, 985, W, H, FLOOR)
    for i, y in enumerate(range(1015, H, 46)):            # floor boards
        fill_rect(0, y, W, y + 4, FLOOR_D)
        fill_rect((i * 317) % W, y - 42, (i * 317) % W + 4, y, FLOOR_D)
    # rug under the sofa
    ellipse(600, 1085, 520, 92, (196, 96, 84))
    ellipse(600, 1085, 470, 76, (212, 120, 102))
    ellipse(600, 1085, 400, 58, (196, 96, 84))

    # picture frame knocked askew (storytelling: something happened here)
    cx, cy, ang = 205, 215, math.radians(-13)
    ca, sa = math.cos(ang), math.sin(ang)
    def rotp(x, y):
        return (cx + x * ca - y * sa, cy + x * sa + y * ca)
    shape([rotp(-105, -80), rotp(105, -80), rotp(105, 80), rotp(-105, 80)],
          (146, 96, 58), 7)
    shape([rotp(-86, -62), rotp(86, -62), rotp(86, 62), rotp(-86, 62)],
          (196, 224, 232), 5)
    # little landscape inside, also tilted with the frame
    poly([rotp(-86, 62), rotp(-30, -6), rotp(18, 40), rotp(52, 2),
          rotp(86, 62)], (110, 168, 116))
    circle(*rotp(52, -38), 17, (250, 205, 92))
    # nail + slipped wire
    circle(cx, cy - 108, 6, INK)
    stroke([(cx, cy - 108), rotp(-60, -80)], 3.5, INK)
    stroke([(cx, cy - 108), rotp(80, -80)], 3.5, INK)

    # floor lamp on the right, knocked leaning, shade crooked and high
    # enough to read above the sofa back
    capsule(1118, 985, 1082, 470, 13, INK)
    capsule(1118, 985, 1082, 470, 7, (120, 92, 66))
    ellipse(1120, 992, 54, 14, INK)
    ellipse(1120, 988, 48, 12, (120, 92, 66))
    shade = [(1012, 478), (1042, 338), (1140, 358), (1152, 492)]
    shape(shade, (250, 214, 140), 7)
    poly([(1014, 460), (1150, 474), (1152, 492), (1012, 478)], (238, 188, 106))
    stroke([(1014, 460), (1150, 474)], 5, INK)
    circle(1082, 486, 11, (255, 240, 190))               # bulb peeking out


def draw_sofa():
    # backrest
    shape([(150, 500), (1050, 500), (1050, 780), (150, 780)], TEAL, 8)
    # back cushions: two intact, centre one sagging behind the crater
    for x0 in (185, 715):
        shape([(x0, 525), (x0 + 300, 525), (x0 + 300, 745), (x0, 745)],
              TEAL_L, 7)
        stroke([(x0 + 22, 548), (x0 + 278, 548), (x0 + 278, 722),
                (x0 + 22, 722)], 4, TEAL_D, closed=True)
        circle(x0 + 150, 635, 9, TEAL_D)                  # button
    # centre back cushion, deflated and slumped
    shape([(500, 545), (700, 545), (715, 745), (485, 745)], TEAL_D, 7)
    stroke(bezier((520, 590), (580, 640), (640, 590), (690, 635)), 5, TEAL_XD)
    stroke(bezier((515, 665), (585, 705), (645, 665), (700, 700)), 5, TEAL_XD)

    # arms
    for x0 in (105, 960):
        shape([(x0, 600), (x0 + 135, 600), (x0 + 135, 925), (x0, 925)],
              TEAL, 8)
        ellipse(x0 + 67, 600, 72, 34, TEAL_L)
        stroke(bezier((x0 + 2, 600), (x0 + 40, 562), (x0 + 95, 562),
                      (x0 + 133, 600)), 7, INK)
        stroke([(x0 + 24, 660), (x0 + 24, 900)], 4, TEAL_D)

    # seat base + legs
    shape([(150, 845), (1050, 845), (1050, 945), (150, 945)], TEAL_D, 8)
    for x in (195, 975):
        shape([(x, 945), (x + 34, 945), (x + 28, 995), (x + 6, 995)],
              (110, 76, 48), 6)

    # intact side seat cushions (the contrast that sells the explosion)
    for x0 in (235, 745):
        shape([(x0, 735), (x0 + 225, 735), (x0 + 225, 852), (x0, 852)],
              TEAL_L, 7)
        stroke([(x0 + 18, 756), (x0 + 207, 756), (x0 + 207, 832),
                (x0 + 18, 832)], 4, TEAL_D, closed=True)


def draw_crater():
    """The exploded centre cushion: dark hole, torn flaps, stuffing volcano."""
    # cushion shell remains
    shape([(455, 735), (745, 735), (745, 855), (455, 855)], TEAL_D, 7)
    # the burst hole
    ellipse(600, 800, 150, 62, TEAL_XD)
    ellipse(600, 800, 132, 52, (10, 44, 50))
    # torn fabric flaps curling outward — big enough to read past the dog:
    # jagged triangles with the pale underside of the fabric showing
    flaps = [
        [(486, 776), (366, 690), (446, 700), (420, 628), (524, 722)],
        [(714, 776), (838, 686), (758, 698), (786, 622), (680, 722)],
        [(512, 848), (438, 940), (516, 902), (534, 960), (578, 862)],
        [(692, 848), (770, 936), (690, 898), (674, 956), (628, 862)],
        [(600, 740), (556, 652), (600, 692), (648, 648), (644, 740)],
    ]
    for f in flaps:
        shape(f, TEAL_L, 6)
        stroke([f[0], f[2]], 4, TEAL_D)
        stroke([f[2], f[4]], 4, TEAL_D)
    # the burst seam itself: a jagged tear line with snapped stitching,
    # running across the front face of the cushion where all can see it
    seam = [(452, 862), (500, 838), (540, 868), (588, 840), (632, 870),
            (678, 842), (720, 866), (752, 848)]
    stroke(seam, 7, INK)
    for x in range(468, 745, 34):                         # broken stitches
        stroke([(x, 884), (x + 16, 880)], 4, (250, 240, 210))
    # torn flaps draped over the front edge of the seat, pale underside out,
    # jagged hems — the burst seam's evidence, clear of the dog and fluff
    for flap in ([(398, 842), (468, 850), (452, 918), (424, 892),
                  (404, 936), (384, 900)],
                 [(806, 850), (868, 842), (884, 902), (856, 928),
                  (838, 890), (818, 920)]):
        shape(flap, (126, 196, 192), 6)
        stroke([flap[0], flap[1]], 5, TEAL_D)
        for i in range(3):                                # snapped stitches
            x = flap[0][0] + 14 + i * 22
            stroke([(x, 862), (x + 12, 860)], 4, (250, 240, 210))
    # stuffing volcano heaped around where the dog will sit — peaks beside
    # his torso so the crater reads even with the king enthroned in it
    for cx, cy, r in [(478, 800, 52), (722, 800, 52), (520, 845, 58),
                      (685, 845, 58), (600, 862, 64), (455, 845, 42),
                      (748, 845, 42), (412, 726, 42), (790, 726, 42),
                      (452, 700, 32), (752, 700, 32)]:
        blob(cx, cy, r)


def draw_dog():
    # feathered tail curving out to the right, fluff caught in it
    tail = bezier((720, 830), (860, 880), (945, 845), (962, 760))
    stroke(tail, 74, INK)
    stroke(tail, 58, GOLD)
    stroke(bezier((740, 848), (860, 892), (930, 852), (945, 782)), 30, GOLD_L)
    for t in (0.25, 0.5, 0.75):                          # feather scallops
        i = int(t * (len(tail) - 1))
        x, y = tail[i]
        stroke(bezier((x - 26, y + 18), (x, y + 34), (x + 26, y + 18),
                      (x + 30, y - 4)), 5, GOLD_D)
    blob(905, 812, 30)

    # haunches (sitting, knees out) with feathering scallops
    for cx, rot in [(452, 0.5), (748, -0.5)]:
        pts = ellipse(cx, 795, 92, 108, GOLD, rot)
        stroke(pts, 7, INK, closed=True)
        ellipse(cx, 812, 58, 74, GOLD_L, rot)
        side = -1 if cx < 600 else 1
        for dy in (-16, 34):
            stroke(bezier((cx + side * 66, 795 + dy),
                          (cx + side * 40, 818 + dy),
                          (cx + side * 8, 822 + dy),
                          (cx - side * 16, 806 + dy)), 5, GOLD_D)
    # hind paws pointing forward, cream toes
    for cx in (430, 770):
        pts = ellipse(cx, 892, 62, 34, CREAM)
        stroke(pts, 7, INK, closed=True)
        for dx in (-24, 0, 24):
            stroke([(cx + dx, 872), (cx + dx, 894)], 4.5, INK)

    # torso: proud upright chest
    torso = (bezier((512, 545), (478, 660), (482, 790), (520, 868)) +
             [(680, 868)] +
             bezier((680, 868), (718, 790), (722, 660), (688, 545)) +
             bezier((688, 545), (640, 512), (560, 512), (512, 545)))
    shape(torso, GOLD, 8)
    # cream chest bib with a soft scalloped feather edge
    bib = [(545, 560), (655, 560), (668, 684), (636, 662), (640, 728),
           (610, 702), (612, 768), (584, 734), (570, 788), (550, 726),
           (532, 688)]
    poly(bib, CREAM)
    stroke(bib[2:], 5, GOLD_D)
    for x, y in [(600, 640), (578, 706), (622, 700), (600, 762)]:
        stroke(bezier((x - 20, y), (x - 6, y + 16), (x + 10, y + 16),
                      (x + 22, y)), 4, (232, 214, 178))
    # soft cel shade down the right side
    shade = bezier((688, 560), (716, 680), (714, 790), (682, 860))
    stroke(shade, 26, GOLD_D)
    stroke(bezier((512, 560), (486, 680), (488, 790), (518, 858)), 7, INK)
    stroke(bezier((688, 545), (722, 660), (718, 790), (680, 868)), 7, INK)

    # planted front leg (his right, viewer left) — paw pressed into fluff,
    # angled like a column taking his regal weight
    leg = [(498, 682), (552, 694), (536, 848), (486, 840)]
    shape(leg, GOLD_L, 7)
    stroke(bezier((512, 720), (506, 780), (504, 820), (502, 842)), 5, GOLD_D)
    pts = ellipse(508, 862, 48, 29, CREAM)
    stroke(pts, 7, INK, closed=True)
    for dx in (-20, 2):
        stroke([(508 + dx, 846), (508 + dx, 868)], 4.5, INK)

    # raised front leg (viewer right): the dismissive "not me" wave —
    # shoulder high, forearm near-vertical, paw flapping at the wrist
    arm = bezier((664, 606), (756, 584), (826, 556), (850, 522))
    stroke(arm, 66, INK)
    stroke(arm, 50, GOLD_L)
    # waving paw, pads to camera
    pts = ellipse(862, 492, 44, 52, CREAM, rot=0.35)
    stroke(pts, 7, INK, closed=True)
    ellipse(858, 508, 20, 16, PINK, rot=0.35)             # main pad
    for dx, dy in [(-30, -34), (-8, -44), (16, -42), (34, -26)]:
        ellipse(862 + dx, 492 + dy, 10, 13, PINK, rot=0.35)
    # motion arcs for the wave
    for r in (78, 104):
        arc = [(862 + r * math.cos(a), 492 + r * math.sin(a))
               for a in [math.radians(d) for d in range(-72, 38, 6)]]
        stroke(arc, 6, INK)

    draw_head()


def draw_head():
    cx, cy = 600, 392
    # long drop ears past the cheeks, darker gold, feathered tips
    for side in (-1, 1):
        ex = cx + side * 168
        ear = (bezier((cx + side * 96, cy - 128), (ex + side * 46, cy - 92),
                      (ex + side * 40, cy + 60), (ex, cy + 168)) +
               [(ex - side * 18, cy + 128), (ex + side * 6, cy + 190),
                (ex - side * 34, cy + 150)] +
               bezier((ex - side * 52, cy + 120), (ex - side * 66, cy),
                      (cx + side * 118, cy - 60), (cx + side * 96, cy - 128)))
        shape(ear, GOLD_D, 8)
        stroke(bezier((ex + side * 8, cy - 60), (ex + side * 16, cy + 40),
                      (ex - side * 2, cy + 120), (ex - side * 8, cy + 158)),
               6, (168, 104, 36))
        stroke(bezier((ex - side * 30, cy - 30), (ex - side * 22, cy + 60),
                      (ex - side * 30, cy + 110), (ex - side * 26, cy + 140)),
               5, (168, 104, 36))

    # broad skull, chin held high
    skull = (bezier((cx - 152, cy + 30), (cx - 168, cy - 92),
                    (cx - 92, cy - 168), (cx, cy - 170)) +
             bezier((cx, cy - 170), (cx + 92, cy - 168),
                    (cx + 168, cy - 92), (cx + 152, cy + 30)) +
             bezier((cx + 152, cy + 30), (cx + 140, cy + 128),
                    (cx + 74, cy + 172), (cx, cy + 174)) +
             bezier((cx, cy + 174), (cx - 74, cy + 172),
                    (cx - 140, cy + 128), (cx - 152, cy + 30)))
    shape(skull, GOLD, 8)
    # forehead highlight + cheek shading
    ellipse(cx - 34, cy - 104, 84, 46, GOLD_L, rot=-0.15)
    ellipse(cx + 118, cy + 66, 40, 78, GOLD_D, rot=0.25)
    stroke(skull, 8, INK, closed=True)

    # cream muzzle, substantial and gentle
    pts = ellipse(cx, cy + 96, 104, 76, CREAM)
    stroke(pts, 6, GOLD_D, closed=True)
    ellipse(cx, cy + 128, 62, 40, (255, 248, 232))

    # broad dark nose
    nose = [(cx - 42, cy + 52), (cx + 42, cy + 52), (cx + 34, cy + 92),
            (cx, cy + 106), (cx - 34, cy + 92)]
    shape(nose, NOSE, 6)
    ellipse(cx - 16, cy + 66, 15, 8, (140, 118, 112), rot=-0.3)
    for side in (-1, 1):                                  # nostrils
        ellipse(cx + side * 19, cy + 82, 8, 11, (24, 16, 15), rot=side * 0.4)

    # smug closed-mouth smile, one corner lifted higher (the denial smirk)
    stroke(bezier((cx, cy + 106), (cx, cy + 122), (cx, cy + 128),
                  (cx, cy + 134)), 6, INK)
    stroke(bezier((cx, cy + 134), (cx - 30, cy + 150), (cx - 58, cy + 146),
                  (cx - 74, cy + 128)), 7, INK)
    stroke(bezier((cx, cy + 134), (cx + 34, cy + 152), (cx + 66, cy + 142),
                  (cx + 82, cy + 116)), 7, INK)
    circle(cx + 84, cy + 112, 5, INK)                     # smirk dimple

    # half-lidded almond eyes glancing sideways — "I saw nothing"
    for side in (-1, 1):
        ex, ey = cx + side * 82, cy - 28
        pts = ellipse(ex, ey, 30, 21, (255, 252, 246))
        stroke(pts, 6, INK, closed=True)
        # iris + pupil pushed hard to HIS left (viewer left): the glance away
        circle(ex - 16, ey + 4, 12.5, (96, 58, 30))
        circle(ex - 17, ey + 4, 7.5, (26, 17, 14))
        circle(ex - 20, ey - 1, 3.5, (255, 255, 255))
        # heavy upper lid covering the top half — unshakeable calm
        lid = (bezier((ex - 32, ey - 6), (ex - 12, ey - 26),
                      (ex + 16, ey - 26), (ex + 32, ey - 8)) +
               bezier((ex + 32, ey - 8), (ex + 10, ey + 2),
                      (ex - 14, ey + 2), (ex - 32, ey - 6)))
        poly(lid, GOLD)
        stroke(bezier((ex - 32, ey - 6), (ex - 10, ey + 3),
                      (ex + 14, ey + 3), (ex + 32, ey - 8)), 7, INK)
        # raised brow, innocent as a saint
        stroke(bezier((ex - 34, ey - 52), (ex - 6, ey - 70),
                      (ex + 22, ey - 68), (ex + 38, ey - 50)), 8, GOLD_D)

    # a tuft of stuffing perched on his head like a hat — evidence he ignores
    blob(cx + 58, cy - 178, 40)
    blob(cx + 8, cy - 196, 30)
    # one small tuft stuck to an ear
    blob(cx - 196, cy + 96, 24)


def draw_fluff_everywhere():
    # drifts on the floor
    for cx, cy, r in [(240, 1032, 46), (392, 1078, 56), (820, 1072, 60),
                      (968, 1028, 44), (600, 1118, 52), (140, 1096, 38),
                      (1072, 1104, 40), (486, 1018, 34), (716, 1024, 36)]:
        blob(cx, cy, r)
    # fluff stuck to the sofa arms
    blob(168, 566, 34)
    blob(1032, 566, 30)
    blob(300, 768, 30)                                    # on intact cushions
    blob(905, 762, 34)
    # tufts still drifting mid-air
    for cx, cy, r in [(318, 420, 30), (896, 360, 34), (262, 640, 26),
                      (958, 700, 28), (420, 268, 24), (792, 214, 26),
                      (150, 830, 28), (1064, 852, 26)]:
        tuft(cx, cy, r)
    # tiny stray wisps, seeded
    for _ in range(26):
        x = rng.uniform(90, 1110)
        y = rng.uniform(180, 980)
        if 400 < x < 800 and 200 < y < 900:
            continue                                      # keep the dog clean
        r = rng.uniform(7, 15)
        circle(x, y, r, FLUFF)
        circle(x + r * 0.8, y + r * 0.3, r * 0.7, FLUFF)


def render():
    draw_room()
    draw_sofa()
    draw_crater()
    draw_dog()
    # foreground stuffing heaped over his base — he is planted IN the crater,
    # but kept low enough that the burst seam and planted paw stay visible
    for cx, cy, r in [(448, 922, 38), (756, 922, 38), (600, 936, 42),
                      (526, 930, 33), (678, 930, 33)]:
        blob(cx, cy, r)
    draw_fluff_everywhere()
    return downsample()


def downsample():
    """Box-downsample the supersampled buffer to the final canvas."""
    out = bytearray(W * H * 3)
    n = SS * SS
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * SW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]; g += buf[i + 1]; b += buf[i + 2]
            j = (y * W + x) * 3
            out[j], out[j + 1], out[j + 2] = r // n, g // n, b // n
    return bytes(out)


def write_png(path, pixels):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + pixels[y * W * 3:(y + 1) * W * 3]
                   for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(raw, 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    pixels = render()
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        size = write_png(path, pixels)
    except OSError:
        path = "./entry.png"
        size = write_png(path, pixels)
    print(f"Deny Everything: wrote {path} ({W}x{H}, {size} bytes) — "
          "the dog saw nothing.")


if __name__ == "__main__":
    main()
