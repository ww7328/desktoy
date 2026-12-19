#!/usr/bin/env python3
"""Generate placeholder maid pet artwork for DeskToy.

The character is a cute, fully-clothed chibi maid drawn with simple geometry:
chestnut twin tails, white frilled headdress, navy dress, white apron and
Mary Jane shoes.  Nothing is photorealistic and nothing is sexualised.

Frames are rendered at 4x resolution and box-filtered down to 128x128 RGBA.

Outputs:
  assets/frames/idle/frame_00.png ...  (8 frames, loop)
  assets/frames/walk/frame_00.png ...  (8 frames, loop)
  assets/frames/sleep/frame_00.png ... (6 frames, loop)
  assets/frames/pet/frame_00.png ...   (6 frames, click reaction)
  assets/icon.ico                      (16/32/48, 32bpp)
  docs/preview_frames.png              (contact sheet)
"""

import math
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FRAME = 128
SS = 4

HAIR = (122, 78, 55)
HAIR_DARK = (91, 56, 40)
HAIR_LIGHT = (158, 111, 81)
SKIN = (255, 224, 204)
SKIN_SHADE = (243, 195, 174)
DRESS = (58, 78, 104)
DRESS_DARK = (43, 59, 80)
APRON = (255, 250, 242)
APRON_SHADE = (230, 219, 205)
RIBBON = (214, 112, 132)
RIBBON_DARK = (177, 82, 103)
EYE = (58, 44, 38)
BLUSH = (246, 150, 158)
SHOE = (72, 49, 41)
SOCK = (252, 248, 240)


class Canvas:
    """Straight-alpha RGBA float canvas with a few vector primitives."""

    def __init__(self, size, unit=1.0):
        self.w = size
        self.h = size
        self.unit = unit
        n = size * size
        self.r = [0.0] * n
        self.g = [0.0] * n
        self.b = [0.0] * n
        self.a = [0.0] * n

    def blend(self, i, color, alpha):
        sa = alpha / 255.0
        if sa <= 0.0:
            return
        da = self.a[i]
        oa = sa + da * (1.0 - sa)
        if oa <= 0.0:
            return
        inv = da * (1.0 - sa)
        self.r[i] = (color[0] * sa + self.r[i] * inv) / oa
        self.g[i] = (color[1] * sa + self.g[i] * inv) / oa
        self.b[i] = (color[2] * sa + self.b[i] * inv) / oa
        self.a[i] = oa

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        u = self.unit
        self._ellipse(cx * u, cy * u, rx * u, ry * u, color, alpha)

    def _ellipse(self, cx, cy, rx, ry, color, alpha=255):
        if rx <= 0 or ry <= 0:
            return
        y0 = max(0, int(math.floor(cy - ry)))
        y1 = min(self.h - 1, int(math.ceil(cy + ry)))
        for y in range(y0, y1 + 1):
            dy = (y + 0.5 - cy) / ry
            if abs(dy) > 1.0:
                continue
            dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
            x0 = max(0, int(math.floor(cx - dx)))
            x1 = min(self.w - 1, int(math.ceil(cx + dx)))
            base = y * self.w
            for x in range(x0, x1 + 1):
                self.blend(base + x, color, alpha)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def triangle(self, p0, p1, p2, color, alpha=255):
        u = self.unit
        self._triangle((p0[0] * u, p0[1] * u), (p1[0] * u, p1[1] * u),
                       (p2[0] * u, p2[1] * u), color, alpha)

    def _triangle(self, p0, p1, p2, color, alpha=255):
        x0 = max(0, int(math.floor(min(p0[0], p1[0], p2[0]))))
        x1 = min(self.w - 1, int(math.ceil(max(p0[0], p1[0], p2[0]))))
        y0 = max(0, int(math.floor(min(p0[1], p1[1], p2[1]))))
        y1 = min(self.h - 1, int(math.ceil(max(p0[1], p1[1], p2[1]))))

        def edge(ax, ay, bx, by, px, py):
            return (px - ax) * (by - ay) - (py - ay) * (bx - ax)

        area = edge(p0[0], p0[1], p1[0], p1[1], p2[0], p2[1])
        if abs(area) < 1e-6:
            return
        sign = 1.0 if area > 0 else -1.0
        for y in range(y0, y1 + 1):
            py = y + 0.5
            base = y * self.w
            for x in range(x0, x1 + 1):
                px = x + 0.5
                w0 = edge(p0[0], p0[1], p1[0], p1[1], px, py) * sign
                w1 = edge(p1[0], p1[1], p2[0], p2[1], px, py) * sign
                w2 = edge(p2[0], p2[1], p0[0], p0[1], px, py) * sign
                if w0 >= 0 and w1 >= 0 and w2 >= 0:
                    self.blend(base + x, color, alpha)

    def polygon(self, points, color, alpha=255):
        for i in range(1, len(points) - 1):
            self.triangle(points[0], points[i], points[i + 1], color, alpha)

    def line(self, x0, y0, x1, y1, width, color, alpha=255):
        u = self.unit
        self._line(x0 * u, y0 * u, x1 * u, y1 * u, width * u, color, alpha)

    def _line(self, x0, y0, x1, y1, width, color, alpha=255):
        r = width / 2.0
        xmin = max(0, int(math.floor(min(x0, x1) - r)))
        xmax = min(self.w - 1, int(math.ceil(max(x0, x1) + r)))
        ymin = max(0, int(math.floor(min(y0, y1) - r)))
        ymax = min(self.h - 1, int(math.ceil(max(y0, y1) + r)))
        dx = x1 - x0
        dy = y1 - y0
        length2 = dx * dx + dy * dy
        for y in range(ymin, ymax + 1):
            py = y + 0.5
            base = y * self.w
            for x in range(xmin, xmax + 1):
                px = x + 0.5
                if length2 <= 1e-9:
                    t = 0.0
                else:
                    t = ((px - x0) * dx + (py - y0) * dy) / length2
                    t = max(0.0, min(1.0, t))
                ddx = px - (x0 + t * dx)
                ddy = py - (y0 + t * dy)
                if ddx * ddx + ddy * ddy <= r * r:
                    self.blend(base + x, color, alpha)

    def polyline(self, points, width, color, alpha=255):
        for i in range(len(points) - 1):
            self.line(points[i][0], points[i][1], points[i + 1][0],
                      points[i + 1][1], width, color, alpha)
        for p in points:
            self.circle(p[0], p[1], width / 2.0, color, alpha)


    def downsample(self, out_size):
        factor = self.w // out_size
        out = bytearray(out_size * out_size * 4)
        for oy in range(out_size):
            for ox in range(out_size):
                sa = sr = sg = sb = 0.0
                for yy in range(factor):
                    row = (oy * factor + yy) * self.w
                    for xx in range(factor):
                        i = row + ox * factor + xx
                        a = self.a[i] * 255.0
                        sa += a
                        sr += self.r[i] * a
                        sg += self.g[i] * a
                        sb += self.b[i] * a
                o = (oy * out_size + ox) * 4
                if sa > 1e-6:
                    out[o + 0] = max(0, min(255, int(round(sr / sa))))
                    out[o + 1] = max(0, min(255, int(round(sg / sa))))
                    out[o + 2] = max(0, min(255, int(round(sb / sa))))
                    out[o + 3] = max(0, min(255, int(round(sa / (factor * factor)))))
                else:
                    out[o + 3] = 0
        return bytes(out)


def qbez(p0, p1, p2, t):
    u = 1.0 - t
    return (u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
            u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1])


def draw_z(c, x, y, size, alpha):
    w = max(1.2, size * 0.28)
    c.line(x, y, x + size, y, w, (142, 142, 204), alpha)
    c.line(x + size, y, x, y + size, w, (142, 142, 204), alpha)
    c.line(x, y + size, x + size, y + size, w, (142, 142, 204), alpha)


def draw_heart(c, cx, cy, size, alpha=235):
    color = RIBBON
    c.circle(cx - size * 0.34, cy - size * 0.16, size * 0.42, color, alpha)
    c.circle(cx + size * 0.34, cy - size * 0.16, size * 0.42, color, alpha)
    c.triangle((cx - size * 0.72, cy - size * 0.02),
               (cx + size * 0.72, cy - size * 0.02),
               (cx, cy + size * 0.82), color, alpha)


def draw_bow(c, cx, cy, size, color, dark):
    c.triangle((cx - size * 0.15, cy),
               (cx - size * 1.25, cy - size * 0.62),
               (cx - size * 1.25, cy + size * 0.62), color, 255)
    c.triangle((cx + size * 0.15, cy),
               (cx + size * 1.25, cy - size * 0.62),
               (cx + size * 1.25, cy + size * 0.62), color, 255)
    c.circle(cx, cy, size * 0.38, dark, 255)


def draw_tails(c, hx, hy, sway, sleeping=False):
    for side in (-1, 1):
        if sleeping:
            base = (64 + side * 27 + hx * 0.4, 58 + hy * 0.4)
            ctrl = (64 + side * 54 + sway * side, 90)
            end = (64 + side * 44 + sway * side * 1.5, 111)
        else:
            base = (34 + side * 0 + hx * 0.5 if side < 0 else 94 + hx * 0.5, 41 + hy * 0.5)
            ctrl = (64 + side * 52 + sway * side, 68 + hy * 0.3)
            end = (64 + side * 41 + sway * side * 1.4, 103)
        pts = [qbez(base, ctrl, end, i / 10.0) for i in range(11)]
        radii = [7.0, 6.8, 6.4, 6.0, 5.5, 5.0, 4.6, 4.2, 3.8, 3.5, 3.2]
        for p, r in zip(pts, radii):
            c.circle(p[0], p[1], r + 1.4, HAIR_DARK)
        for p, r in zip(pts, radii):
            c.circle(p[0], p[1], r, HAIR)
        for i in range(2, 6):
            c.circle(pts[i][0] - side * 1.2, pts[i][1], 1.8, HAIR_LIGHT, 150)


def draw_tail_ribbons(c, hx, hy):
    draw_bow(c, 34 + hx * 0.5, 41 + hy * 0.5, 3.6, RIBBON, RIBBON_DARK)
    draw_bow(c, 94 + hx * 0.5, 41 + hy * 0.5, 3.6, RIBBON, RIBBON_DARK)


def draw_back_hair(c, hx, hy, sleeping=False):
    cy = 48 + hy
    c.ellipse(64 + hx * 0.55, cy, 31, 30, HAIR_DARK)
    c.ellipse(64 + hx * 0.55, cy - 0.8, 29.6, 28.4, HAIR)
    if sleeping:
        c.ellipse(49 + hx * 0.55, cy + 9, 10, 11, HAIR_DARK)
        c.ellipse(49 + hx * 0.55, cy + 9, 8.4, 9.4, HAIR)
        c.ellipse(79 + hx * 0.55, cy + 9, 10, 11, HAIR_DARK)
        c.ellipse(79 + hx * 0.55, cy + 9, 8.4, 9.4, HAIR)


def draw_face(c, hx, hy, expr, blush_extra=0, tilt=0):
    """Head, bangs, headdress and face.  Coordinates are in 128-space."""
    cx = 64 + hx
    cy = 54 + hy
    # Side locks framing the face.
    c.ellipse(cx - 26, cy + 1, 7.2, 15.5, HAIR_DARK)
    c.ellipse(cx - 26, cy + 0.5, 5.8, 14.0, HAIR)
    c.ellipse(cx + 26, cy + 1, 7.2, 15.5, HAIR_DARK)
    c.ellipse(cx + 26, cy + 0.5, 5.8, 14.0, HAIR)

    # Face.
    c.ellipse(cx, cy, 23, 21.5, SKIN)
    c.ellipse(cx, cy + 10, 17, 9, SKIN_SHADE, 70)

    # Fringe / bangs.
    tufts = [
        ((38, 39), (50, 34), (47, 49)),
        ((46, 35), (59, 32), (55, 50)),
        ((54, 33), (67, 32), (63, 51)),
        ((65, 32), (77, 33), (73, 50)),
        ((73, 34), (85, 39), (80, 49)),
    ]
    for i, (p0, p1, p2) in enumerate(tufts):
        color = HAIR_LIGHT if i == 2 else HAIR
        c.triangle((p0[0] + hx, p0[1] + hy), (p1[0] + hx, p1[1] + hy),
                   (p2[0] + hx, p2[1] + hy), color, 255)
    c.polyline([(43 + hx, 33 + hy), (52 + hx, 29 + hy), (61 + hx, 28 + hy)],
               1.6, HAIR_LIGHT, 110)

    # Maid headdress: white frilled band + rose ribbon.
    band = [(41, 34), (47, 28), (55, 24), (64, 23), (73, 24), (81, 28), (87, 34)]
    c.polyline([(x + hx, y + hy) for x, y in band], 5.4, APRON, 255)
    for x, y in [(42, 31), (49, 25), (57, 22), (64, 21), (71, 22), (79, 25), (86, 31)]:
        c.circle(x + hx, y + hy, 3.1, APRON, 255)
    draw_bow(c, cx, 23 + hy, 3.7, RIBBON, RIBBON_DARK)

    # Blush.
    blush_alpha = min(220, 92 + blush_extra)
    rx = 5.2 + blush_extra * 0.015
    c.ellipse(cx - 21, cy + 9, rx, 3.0, BLUSH, blush_alpha)
    c.ellipse(cx + 21, cy + 9, rx, 3.0, BLUSH, blush_alpha)

    eye_dx = tilt
    for side in (-1, 1):
        ex = cx + side * 11 + eye_dx
        ey = cy + 2
        if expr == "open":
            c.ellipse(ex, ey, 4.1, 5.4, EYE)
            c.circle(ex - 1.2, ey - 1.8, 1.45, (255, 255, 255), 245)
            c.circle(ex + 1.1, ey + 1.6, 0.7, (255, 255, 255), 150)
            c.line(ex + side * 3.2, ey - 4.4, ex + side * 5.0, ey - 3.0, 1.2, EYE, 220)
        elif expr == "happy":
            c.polyline([(ex - 4.4, ey + 1.4), (ex, ey - 2.4), (ex + 4.4, ey + 1.4)],
                       2.2, EYE, 255)
        elif expr == "sleep":
            c.polyline([(ex - 4.4, ey), (ex, ey + 2.4), (ex + 4.4, ey)],
                       1.9, EYE, 255)
        else:  # blink
            c.polyline([(ex - 4.4, ey), (ex, ey + 1.8), (ex + 4.4, ey)],
                       2.0, EYE, 255)

    # Nose + mouth.
    c.circle(cx, cy + 7.5, 0.9, SKIN_SHADE, 190)
    if expr == "happy":
        c.ellipse(cx, cy + 11.0, 2.6, 2.0, (150, 82, 88), 235)
    elif expr == "sleep":
        c.polyline([(cx - 2.2, cy + 11), (cx, cy + 11.8), (cx + 2.2, cy + 11)],
                   1.4, EYE, 210)
    else:
        c.polyline([(cx - 2.8, cy + 10.4), (cx, cy + 12.2), (cx + 2.8, cy + 10.4)],
                   1.5, EYE, 210)


def draw_legs(c, dx, dy, leg_l, leg_r):
    for side, lift in ((-1, leg_l), (1, leg_r)):
        x = 64 + dx + side * 10
        top = 103 + dy
        bottom = 114 + dy - lift
        c.line(x, top, x, bottom, 9.6, (220, 203, 190))
        c.line(x, top, x, bottom, 7.4, SOCK)
        c.line(x - 3.6, bottom - 7, x + 3.6, bottom - 7, 1.2, (225, 214, 203), 200)
        c.ellipse(x, bottom + 2.2, 7.0, 4.2, SHOE)
        c.line(x - 5.2, bottom, x + 5.2, bottom, 1.1, (105, 70, 58), 170)


def draw_standing_body(c, dx, dy, leg_l, leg_r, hands_up=False):
    # Legs and shoes sit behind the skirt.
    draw_legs(c, dx, dy, leg_l, leg_r)

    # Skirt.
    c.polygon([(45 + dx, 86 + dy), (83 + dx, 86 + dy),
               (95 + dx, 109 + dy), (33 + dx, 109 + dy)], DRESS_DARK)
    c.polygon([(48 + dx, 87 + dy), (80 + dx, 87 + dy),
               (91 + dx, 107 + dy), (37 + dx, 107 + dy)], DRESS)
    for i in range(11):
        c.circle(36 + i * 5.4 + dx, 108.5 + dy, 3.0, APRON, 255)

    # Bodice, collar and neck.
    c.ellipse(64 + dx, 70 + dy, 6.5, 7.0, SKIN)
    c.polygon([(50 + dx, 72 + dy), (78 + dx, 72 + dy),
               (83 + dx, 88 + dy), (45 + dx, 88 + dy)], DRESS)
    c.ellipse(64 + dx, 72 + dy, 10.5, 4.6, APRON)
    draw_bow(c, 64 + dx, 74.5 + dy, 2.9, RIBBON, RIBBON_DARK)

    # Apron bib and skirt.
    c.polygon([(56 + dx, 74 + dy), (72 + dx, 74 + dy),
               (70 + dx, 87 + dy), (58 + dx, 87 + dy)], APRON)
    c.polygon([(58 + dx, 86 + dy), (70 + dx, 86 + dy),
               (79 + dx, 105 + dy), (49 + dx, 105 + dy)], APRON)
    c.line(45 + dx, 87 + dy, 83 + dx, 87 + dy, 3.8, APRON)
    c.line(58 + dx, 86 + dy, 49 + dx, 105 + dy, 1.1, APRON_SHADE, 180)
    c.line(70 + dx, 86 + dy, 79 + dx, 105 + dy, 1.1, APRON_SHADE, 180)
    draw_bow(c, 45 + dx, 87 + dy, 2.4, RIBBON, RIBBON_DARK)

    # Puff sleeves and cuffs.
    c.ellipse(42 + dx, 78 + dy, 9.0, 7.4, DRESS)
    c.ellipse(86 + dx, 78 + dy, 9.0, 7.4, DRESS)
    c.ellipse(43 + dx, 85 + dy, 5.4, 3.3, APRON)
    c.ellipse(85 + dx, 85 + dy, 5.4, 3.3, APRON)

    if not hands_up:
        c.line(44 + dx, 85 + dy, 56 + dx, 94 + dy, 6.0, SKIN)
        c.line(84 + dx, 85 + dy, 72 + dx, 94 + dy, 6.0, SKIN)
        c.circle(57 + dx, 95 + dy, 4.3, SKIN)
        c.circle(71 + dx, 95 + dy, 4.3, SKIN)


def draw_pet_arms(c, dx, dy):
    c.line(44 + dx, 85 + dy, 47 + dx, 69 + dy, 6.0, SKIN)
    c.line(84 + dx, 85 + dy, 81 + dx, 69 + dy, 6.0, SKIN)
    c.circle(48 + dx, 71 + dy, 3.3, APRON)
    c.circle(80 + dx, 71 + dy, 3.3, APRON)
    c.circle(47 + dx, 64 + dy, 5.1, SKIN_SHADE)
    c.circle(81 + dx, 64 + dy, 5.1, SKIN_SHADE)
    c.circle(47 + dx, 64 + dy, 4.2, SKIN)
    c.circle(81 + dx, 64 + dy, 4.2, SKIN)
    c.circle(48 + dx, 63 + dy, 1.1, (255, 255, 255), 140)
    c.circle(80 + dx, 63 + dy, 1.1, (255, 255, 255), 140)


def draw_sleeping_body(c, breath):
    # Shoes peeking out from under the skirt.
    c.ellipse(50, 114, 4.4, 2.4, SHOE)
    c.ellipse(78, 114, 4.4, 2.4, SHOE)

    # Soft skirt mound.
    c.ellipse(64, 103 + breath * 0.4, 34, 17, DRESS_DARK)
    c.ellipse(64, 102 + breath * 0.4, 31.5, 15.4, DRESS)
    for i in range(10):
        x = 39 + i * 5.6
        y = 113 + math.sin((x - 39) / 56 * math.pi) * 2.0
        c.circle(x, y, 2.8, APRON, 255)

    # Bodice and apron pooling on the lap.
    c.ellipse(64, 88 + breath * 0.4, 18, 10.5, DRESS)
    c.ellipse(48, 86 + breath * 0.4, 7.5, 5.2, DRESS)
    c.ellipse(80, 86 + breath * 0.4, 7.5, 5.2, DRESS)
    c.polygon([(55, 89), (73, 89), (84, 107), (44, 107)], APRON)
    c.ellipse(64, 107, 20, 4.2, APRON)
    c.line(55, 90, 45, 106, 1.1, APRON_SHADE, 170)
    c.line(73, 90, 83, 106, 1.1, APRON_SHADE, 170)
    draw_bow(c, 64, 90, 2.4, RIBBON, RIBBON_DARK)

    # Resting arms.
    c.line(46, 87, 55, 97, 5.6, SKIN)
    c.line(82, 87, 73, 97, 5.6, SKIN)
    c.circle(56, 97, 4.0, SKIN)
    c.circle(72, 97, 4.0, SKIN)

    # Neck, collar, ribbon.
    c.ellipse(62, 76, 6.0, 6.0, SKIN)
    c.ellipse(62, 77, 9.5, 4.2, APRON)
    draw_bow(c, 62, 79, 2.6, RIBBON, RIBBON_DARK)


def draw_maid(c, kind, frame, frames):
    t = frame / float(frames) * math.tau
    breath = math.sin(t)

    if kind == "sleep":
        draw_tails(c, -2, 13 + breath * 0.6, breath * 2.0, sleeping=True)
        draw_back_hair(c, -2, 13 + breath * 0.6, sleeping=True)
        draw_sleeping_body(c, breath)
        draw_face(c, -2, 13 + breath * 0.6, "sleep", tilt=0)
        for i in range(3):
            prog = ((frame / float(frames)) + i / 3.0) % 1.0
            draw_z(c, 86 + prog * 12, 42 - prog * 28,
                   4.0 + prog * 3.0, int(210 * (1.0 - prog)))
        return

    if kind == "walk":
        bob = abs(math.sin(t)) * 3.0
        body_dx = math.sin(t) * 1.2
        body_dy = -bob
        head_dx = body_dx * 0.4
        head_dy = -bob
        leg_l = max(0.0, math.sin(t)) * 4.0
        leg_r = max(0.0, -math.sin(t)) * 4.0
        sway = math.sin(t * 2.0) * 6.0
        expr = "open"
        blush = 0
        hands_up = False
        tilt = 0
    elif kind == "pet":
        body_dx = math.sin(t) * 1.6
        body_dy = math.sin(t * 2.0) * 0.8
        head_dx = math.sin(t + 0.7) * 2.2
        head_dy = math.sin(t * 2.0 + 0.4) * 1.0
        leg_l = leg_r = 0.0
        sway = math.sin(t * 2.0) * 5.0
        expr = "happy"
        blush = 90
        hands_up = True
        tilt = 0
    else:
        body_dx = 0.0
        body_dy = breath * 0.8
        head_dx = breath * 0.5
        head_dy = breath * 1.5
        leg_l = leg_r = 0.0
        sway = breath * 5.0
        expr = "blink" if frame in (6, 7) else "open"
        blush = 0
        hands_up = False
        tilt = math.sin(t * 0.5) * 1.2

    # Shadow.
    c.ellipse(64 + body_dx * 0.4, 120, 28, 4.4, (20, 15, 10), 55)

    draw_tails(c, head_dx, head_dy, sway)
    draw_back_hair(c, head_dx, head_dy)
    draw_standing_body(c, body_dx, body_dy, leg_l, leg_r, hands_up)
    draw_face(c, head_dx, head_dy, expr, blush, tilt)
    draw_tail_ribbons(c, head_dx, head_dy)

    if hands_up:
        draw_pet_arms(c, body_dx, body_dy)
        for i in range(3):
            prog = ((frame / float(frames)) + i / 3.0) % 1.0
            side = -1 if i % 2 == 0 else 1
            hx = 64 + side * (20 + i * 4) + math.sin(t + i) * 2
            hy = 40 - prog * 22
            draw_heart(c, hx, hy, 4.2 + prog * 2.2, int(220 * (1.0 - prog)))
            c.circle(hx + side * 8, hy + 3, 0.9, (255, 255, 255), 170)


def draw_maid_icon(size=32):
    c = Canvas(size * 8)
    s = size * 8 / 32.0

    def P(v):
        return v * s

    # Twin tails.
    c.ellipse(P(6.5), P(18), P(4.2), P(8.0), HAIR_DARK)
    c.ellipse(P(25.5), P(18), P(4.2), P(8.0), HAIR_DARK)
    c.ellipse(P(6.5), P(18), P(3.2), P(7.0), HAIR)
    c.ellipse(P(25.5), P(18), P(3.2), P(7.0), HAIR)

    # Hair + face.
    c.circle(P(16), P(15), P(12.4), HAIR_DARK)
    c.circle(P(16), P(15), P(11.4), HAIR)
    c.ellipse(P(16), P(18), P(9.0), P(8.4), SKIN)

    # Fringe.
    c.triangle((P(7), P(13)), (P(12), P(10)), (P(10), P(20)), HAIR)
    c.triangle((P(11), P(10)), (P(17), P(9)), (P(15), P(21)), HAIR)
    c.triangle((P(16), P(9)), (P(22), P(10)), (P(20), P(21)), HAIR)
    c.triangle((P(21), P(10)), (P(26), P(14)), (P(24), P(20)), HAIR)

    # Headdress.
    c.polyline([(P(7), P(9)), (P(11), P(5.5)), (P(16), P(4.5)),
                (P(21), P(5.5)), (P(25), P(9))], P(1.8), APRON)
    for x, y in [(8, 7), (12, 4.5), (16, 3.5), (20, 4.5), (24, 7)]:
        c.circle(P(x), P(y), P(1.3), APRON)
    draw_bow(c, P(16), P(5.0), P(1.6), RIBBON, RIBBON_DARK)

    # Face details.
    c.ellipse(P(12), P(17.5), P(1.5), P(1.9), EYE)
    c.ellipse(P(20), P(17.5), P(1.5), P(1.9), EYE)
    c.circle(P(11.5), P(16.8), P(0.5), (255, 255, 255), 240)
    c.circle(P(19.5), P(16.8), P(0.5), (255, 255, 255), 240)
    c.ellipse(P(8.5), P(20.5), P(2.0), P(1.1), BLUSH, 120)
    c.ellipse(P(23.5), P(20.5), P(2.0), P(1.1), BLUSH, 120)
    c.polyline([(P(14.5), P(21.0)), (P(16), P(22.2)), (P(17.5), P(21.0))],
               P(0.6), EYE, 220)

    # Collar and dress.
    c.ellipse(P(16), P(26.5), P(5.0), P(2.2), APRON)
    c.polygon([(P(11), P(27)), (P(21), P(27)), (P(24), P(31)), (P(8), P(31))], DRESS_DARK)
    draw_bow(c, P(16), P(27.5), P(1.4), RIBBON, RIBBON_DARK)
    return c.downsample(size)


def png_bytes(rgba, width, height):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)
        raw.extend(rgba[y * stride:(y + 1) * stride])
    return (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def render_frame(kind, frame, frames):
    c = Canvas(FRAME * SS, SS)
    draw_maid(c, kind, frame, frames)
    return c.downsample(FRAME)


def ico_bytes(images):
    entries = []
    payload = b""
    offset = 6 + 16 * len(images)
    for size, rgba in images:
        bgra = bytearray()
        for y in range(size - 1, -1, -1):
            row = y * size * 4
            for x in range(size):
                i = row + x * 4
                bgra.extend((rgba[i + 2], rgba[i + 1], rgba[i], rgba[i + 3]))
        and_mask = b"\x00" * ((((size + 31) // 32) * 4) * size)
        header = struct.pack("<IiiHHIIiiII", 40, size, size * 2, 1, 32, 0, 0, 0, 0, 0, 0)
        image = header + bytes(bgra) + and_mask
        entries.append((size, len(image), offset + len(payload)))
        payload += image
    out = struct.pack("<HHH", 0, 1, len(images))
    for size, length, off in entries:
        out += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, length, off)
    return out + payload


def png_decode(path):
    data = Path(path).read_bytes()
    pos = 8
    width = height = 0
    idat = bytearray()
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        tag = data[pos + 4:pos + 8]
        payload = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            width, height = struct.unpack(">II", payload[:8])
        elif tag == b"IDAT":
            idat.extend(payload)
        elif tag == b"IEND":
            break
    raw = zlib.decompress(bytes(idat))

    def paeth(a, b, c):
        p = a + b - c
        pa = abs(p - a)
        pb = abs(p - b)
        pc = abs(p - c)
        if pa <= pb and pa <= pc:
            return a
        if pb <= pc:
            return b
        return c

    stride = width * 4
    out = bytearray()
    previous = bytearray(stride)
    for y in range(height):
        start = y * (stride + 1)
        filter_type = raw[start]
        row = bytearray(raw[start + 1:start + 1 + stride])
        for i in range(stride):
            left = row[i - 4] if i >= 4 else 0
            up = previous[i]
            up_left = previous[i - 4] if i >= 4 else 0
            if filter_type == 0:
                predictor = 0
            elif filter_type == 1:
                predictor = left
            elif filter_type == 2:
                predictor = up
            elif filter_type == 3:
                predictor = (left + up) // 2
            else:
                predictor = paeth(left, up, up_left)
            row[i] = (row[i] + predictor) & 0xFF
        out.extend(row)
        previous = row
    return bytes(out), width, height


def write_preview(paths):
    cell = 96
    cols = max(len(files) for _, files in paths)
    rows = len(paths)
    bg = (246, 244, 240, 255)
    width = cell * cols
    sheet = bytearray(bg * (width * cell * rows))
    for row, (_, files) in enumerate(paths):
        for col, f in enumerate(files):
            rgba, w, h = png_decode(f)
            for y in range(cell):
                sy = y * h // cell
                for x in range(cell):
                    sx = x * w // cell
                    si = (sy * w + sx) * 4
                    a = rgba[si + 3] / 255.0
                    di = ((row * cell + y) * width + col * cell + x) * 4
                    for k in range(3):
                        sheet[di + k] = int(rgba[si + k] * a + bg[k] * (1 - a))
                    sheet[di + 3] = 255
    return png_bytes(bytes(sheet), width, cell * rows)


def main():
    frame_specs = [("idle", 8), ("walk", 8), ("sleep", 6), ("pet", 6)]
    preview = []
    for kind, count in frame_specs:
        outdir = ROOT / "assets" / "frames" / kind
        outdir.mkdir(parents=True, exist_ok=True)
        files = []
        for i in range(count):
            rgba = render_frame(kind, i, count)
            path = outdir / f"frame_{i:02d}.png"
            path.write_bytes(png_bytes(rgba, FRAME, FRAME))
            files.append(path)
            print(f"wrote {path.relative_to(ROOT)}")
        preview.append((kind, files))

    icon = ico_bytes([(16, draw_maid_icon(16)),
                      (32, draw_maid_icon(32)),
                      (48, draw_maid_icon(48))])
    (ROOT / "assets" / "icon.ico").write_bytes(icon)
    print("wrote assets/icon.ico")

    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "preview_frames.png").write_bytes(write_preview(preview))
    print("wrote docs/preview_frames.png")


if __name__ == "__main__":
    main()
