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

HAIR = (96, 66, 50)
HAIR_DARK = (71, 47, 37)
HAIR_LIGHT = (130, 94, 72)
SKIN = (242, 206, 184)
SKIN_SHADE = (225, 179, 157)
DRESS = (47, 66, 88)
DRESS_DARK = (34, 49, 66)
APRON = (247, 241, 230)
APRON_SHADE = (214, 202, 186)
RIBBON = (126, 59, 74)
RIBBON_DARK = (96, 42, 53)
EYE = (55, 42, 36)
BLUSH = (232, 142, 142)
SHOE = (56, 41, 36)
GLOVE = (239, 233, 223)
GLOVE_LINE = (199, 187, 172)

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
    w = max(0.8, size * 0.24)
    c.line(x, y, x + size, y, w, (138, 138, 196), alpha)
    c.line(x + size, y, x, y + size, w, (138, 138, 196), alpha)
    c.line(x, y + size, x + size, y + size, w, (138, 138, 196), alpha)


def draw_bow(c, cx, cy, size, color, dark):
    c.triangle((cx - size * 0.15, cy),
               (cx - size * 1.25, cy - size * 0.62),
               (cx - size * 1.25, cy + size * 0.62), color, 255)
    c.triangle((cx + size * 0.15, cy),
               (cx + size * 1.25, cy - size * 0.62),
               (cx + size * 1.25, cy + size * 0.62), color, 255)
    c.circle(cx, cy, size * 0.38, dark, 255)


def draw_head(c, hx, hy, expr="open", blush_alpha=55):
    """Adult, rounded head with low side locks, bangs and a maid headdress."""
    cx = 64 + hx
    cy = 26 + hy

    # Hair mass and a soft nape.
    c.ellipse(cx, cy - 0.8, 8.2, 8.6, HAIR_DARK)
    c.ellipse(cx, cy - 1.0, 7.4, 8.0, HAIR)
    c.ellipse(cx, cy + 5.4, 6.3, 4.3, HAIR_DARK)
    c.ellipse(cx, cy + 5.1, 5.7, 3.8, HAIR)

    # Side locks over the shoulders.
    for side in (-1, 1):
        c.ellipse(cx + side * 8.0, cy + 5.2, 2.8, 7.6, HAIR_DARK)
        c.ellipse(cx + side * 8.0, cy + 4.9, 2.1, 6.9, HAIR)

    # Rounded face.
    c.ellipse(cx, cy + 0.5, 6.4, 6.9, SKIN)
    c.ellipse(cx, cy + 3.6, 4.6, 2.2, SKIN_SHADE, 55)

    # Side-swept fringe.
    c.polygon([(cx - 6.5, cy - 5.5), (cx - 1.9, cy - 7.4),
               (cx + 4.4, cy - 6.9), (cx + 6.3, cy - 4.4),
               (cx + 3.1, cy - 5.1), (cx + 0.2, cy - 3.1),
               (cx - 3.1, cy - 4.2), (cx - 6.2, cy - 2.9)], HAIR)
    c.polyline([(cx - 5.2, cy - 6.4), (cx - 1.4, cy - 7.7),
                (cx + 3.1, cy - 7.0)], 0.6, HAIR_LIGHT, 115)

    # Frilled headdress.
    band = [(cx - 8.2, cy - 5.5), (cx - 4.8, cy - 7.7), (cx, cy - 8.5),
            (cx + 4.8, cy - 7.7), (cx + 8.2, cy - 5.5)]
    c.polyline(band, 2.6, APRON, 255)
    for ox, oy in [(-8.1, -6.1), (-5.0, -8.1), (-1.6, -8.8),
                   (1.6, -8.8), (5.0, -8.1), (8.1, -6.1)]:
        c.circle(cx + ox, cy + oy, 1.55, APRON, 255)
    draw_bow(c, cx, cy - 8.7, 1.7, RIBBON, RIBBON_DARK)

    # Brows.
    for side in (-1, 1):
        ex = cx + side * 3.3
        c.line(ex - 1.1, cy - 2.0, ex + 1.1, cy - 2.3, 0.4, HAIR_DARK, 160)

    # Eyes (small and calm, suitable for an adult face).
    eye_y = cy + 1.0
    for side in (-1, 1):
        ex = cx + side * 3.3
        if expr == "open":
            c.ellipse(ex, eye_y, 1.15, 1.55, EYE)
            c.circle(ex - 0.4, eye_y - 0.55, 0.38, (255, 255, 255), 235)
            c.line(ex + side * 1.25, eye_y - 1.25, ex + side * 1.8, eye_y - 0.9,
                   0.45, EYE, 200)
        elif expr == "down":
            c.ellipse(ex, eye_y + 0.3, 1.0, 1.05, EYE)
            c.line(ex - 1.3, eye_y - 0.5, ex + 1.3, eye_y - 0.65, 0.65, EYE, 230)
        elif expr == "sleep":
            c.polyline([(ex - 1.1, eye_y), (ex, eye_y + 0.65),
                        (ex + 1.1, eye_y)], 0.7, EYE, 230)
        else:  # blink
            c.polyline([(ex - 1.1, eye_y), (ex, eye_y + 0.4),
                        (ex + 1.1, eye_y)], 0.75, EYE, 230)

    # Nose and a restrained smile.
    c.line(cx, cy + 2.5, cx - 0.3, cy + 3.1, 0.4, SKIN_SHADE, 180)
    if expr == "sleep":
        c.polyline([(cx - 0.95, cy + 4.4), (cx, cy + 4.65),
                    (cx + 0.95, cy + 4.4)], 0.6, (145, 88, 92), 220)
    elif expr == "down":
        c.polyline([(cx - 1.0, cy + 4.4), (cx, cy + 4.85),
                    (cx + 1.0, cy + 4.4)], 0.65, (145, 88, 92), 225)
    else:
        c.polyline([(cx - 1.3, cy + 4.3), (cx, cy + 4.8),
                    (cx + 1.3, cy + 4.3)], 0.6, (150, 92, 96), 210)

    # Soft blush.
    c.ellipse(cx - 4.2, cy + 3.6, 1.9, 0.9, BLUSH, blush_alpha)
    c.ellipse(cx + 4.2, cy + 3.6, 1.9, 0.9, BLUSH, blush_alpha)


def draw_glove(c, x, y, r):
    c.circle(x, y, r + 0.45, GLOVE_LINE)
    c.circle(x, y, r, GLOVE)
    c.line(x - r * 0.55, y - r * 0.2, x + r * 0.35, y - r * 0.05,
           0.35, GLOVE_LINE, 150)


def draw_glove_cuff(c, x, y):
    c.ellipse(x, y, 2.7, 1.8, GLOVE_LINE)
    c.ellipse(x, y, 2.4, 1.55, GLOVE)
    c.circle(x + 0.9, y - 0.15, 0.34, RIBBON, 190)


def draw_shoes(c, dx, dy, leg_l, leg_r):
    for side, lift in ((-1, leg_l), (1, leg_r)):
        x = 64 + dx + side * 7.0
        c.ellipse(x, 119.8 + dy - lift, 4.4, 2.2, SHOE)
        c.ellipse(x - 1.0, 119.0 + dy - lift, 1.9, 0.8, (93, 68, 58), 120)


def draw_standing_body(c, dx, dy, leg_l, leg_r):
    draw_shoes(c, dx, dy, leg_l, leg_r)

    # Long, softly flared skirt.
    c.polygon([(54 + dx, 60 + dy), (74 + dx, 60 + dy),
               (79 + dx, 88 + dy), (92 + dx, 116 + dy),
               (36 + dx, 116 + dy), (49 + dx, 88 + dy)], DRESS_DARK)
    c.polygon([(56 + dx, 62 + dy), (72 + dx, 62 + dy),
               (77 + dx, 90 + dy), (87 + dx, 114 + dy),
               (41 + dx, 114 + dy), (51 + dx, 90 + dy)], DRESS)
    for x0, x1 in ((57, 53), (64, 64), (71, 75)):
        c.line(x0 + dx, 70 + dy, x1 + dx, 113 + dy, 0.7, DRESS_DARK, 90)
    for i in range(13):
        c.circle(38 + i * 4.3 + dx, 115.0 + dy, 1.5, APRON, 255)

    # Bodice with high, modest neckline.
    c.polygon([(53 + dx, 40 + dy), (75 + dx, 40 + dy),
               (78 + dx, 51 + dy), (73 + dx, 61 + dy),
               (55 + dx, 61 + dy), (50 + dx, 51 + dy)], DRESS)
    c.ellipse(53 + dx, 41.5 + dy, 5.0, 4.2, DRESS)
    c.ellipse(75 + dx, 41.5 + dy, 5.0, 4.2, DRESS)

    # Neck, white collar, wine ribbon.
    c.ellipse(64 + dx, 36.6 + dy, 3.1, 4.0, SKIN)
    c.ellipse(64 + dx, 38.8 + dy, 7.0, 2.3, APRON)
    draw_bow(c, 64 + dx, 40.0 + dy, 1.8, RIBBON, RIBBON_DARK)

    # Apron bib, straps and skirt panel.
    c.polygon([(58 + dx, 43 + dy), (70 + dx, 43 + dy),
               (71 + dx, 56 + dy), (57 + dx, 56 + dy)], APRON)
    c.line(58 + dx, 44 + dy, 55 + dx, 39.5 + dy, 0.9, APRON, 255)
    c.line(70 + dx, 44 + dy, 73 + dx, 39.5 + dy, 0.9, APRON, 255)
    c.polygon([(56 + dx, 57 + dy), (72 + dx, 57 + dy),
               (80 + dx, 112 + dy), (48 + dx, 112 + dy)], APRON)
    c.line(55 + dx, 58 + dy, 73 + dx, 58 + dy, 2.2, APRON)
    c.line(56 + dx, 59 + dy, 49 + dx, 111 + dy, 0.6, APRON_SHADE, 160)
    c.line(72 + dx, 59 + dy, 79 + dx, 111 + dy, 0.6, APRON_SHADE, 160)
    for i in range(9):
        c.circle(50 + i * 3.5 + dx, 112 + dy, 1.15, APRON, 255)
    draw_bow(c, 55 + dx, 58 + dy, 1.4, RIBBON, RIBBON_DARK)

    # Long sleeves and white gloves.
    c.ellipse(52 + dx, 43 + dy, 5.0, 4.0, DRESS)
    c.ellipse(76 + dx, 43 + dy, 5.0, 4.0, DRESS)
    c.line(52 + dx, 44 + dy, 55.5 + dx, 61 + dy, 5.8, DRESS)
    c.line(76 + dx, 44 + dy, 72.5 + dx, 61 + dy, 5.8, DRESS)
    draw_glove_cuff(c, 56 + dx, 61.8 + dy)
    draw_glove_cuff(c, 72 + dx, 61.8 + dy)
    draw_glove(c, 59 + dx, 65 + dy, 2.15)
    draw_glove(c, 69 + dx, 65 + dy, 2.15)
    draw_glove(c, 64 + dx, 66.2 + dy, 1.95)
    c.line(59 + dx, 65.4 + dy, 64 + dx, 66.0 + dy, 0.4, GLOVE_LINE, 180)


def draw_sleeping_body(c, breath):
    # Shoes peeking from the pooled skirt.
    c.ellipse(48, 119.6, 4.2, 2.1, SHOE)
    c.ellipse(80, 119.6, 4.2, 2.1, SHOE)

    # Long skirt spread on the floor.
    c.ellipse(64, 111.5 + breath * 0.2, 33, 8.5, DRESS_DARK)
    c.ellipse(64, 110.4, 29.5, 7.5, DRESS)
    for i in range(13):
        x = 38 + i * 4.4
        y = 115.2 + math.sin((x - 38) / 52 * math.pi) * 1.2
        c.circle(x, y, 1.45, APRON, 255)

    # Torso leaning, navy yoke and apron over the lap.
    c.ellipse(63, 72, 13.5, 8.0, DRESS)
    c.ellipse(63, 84, 11, 14, DRESS)
    c.polygon([(56, 72), (71, 72), (80, 113), (47, 113)], APRON)
    c.ellipse(64, 112.5, 17, 2.8, APRON)
    c.line(55, 72, 72, 72, 1.8, APRON)
    draw_bow(c, 63, 73, 1.4, RIBBON, RIBBON_DARK)
    c.line(56, 74, 48, 111, 0.6, APRON_SHADE, 160)
    c.line(71, 74, 79, 111, 0.6, APRON_SHADE, 160)
    c.line(63, 75, 63, 110, 0.6, APRON_SHADE, 90)

    # Neck and collar.
    c.ellipse(62, 57.5, 3.0, 3.8, SKIN)
    c.ellipse(62, 59.8, 6.8, 2.2, APRON)
    draw_bow(c, 62, 61.2, 1.7, RIBBON, RIBBON_DARK)

    # Resting arms and gloves.
    c.ellipse(54, 68, 4.6, 3.6, DRESS)
    c.ellipse(74, 68, 4.6, 3.6, DRESS)
    c.line(55, 70, 58, 92, 4.8, DRESS)
    c.line(73, 70, 70, 92, 4.8, DRESS)
    draw_glove_cuff(c, 58, 92.8)
    draw_glove_cuff(c, 70, 92.8)
    draw_glove(c, 60, 96, 2.0)
    draw_glove(c, 68, 96, 2.0)
    c.line(60, 96, 68, 96, 0.4, GLOVE_LINE, 160)


def draw_maid(c, kind, frame, frames):
    t = frame / float(frames) * math.tau
    breath = math.sin(t)

    if kind == "sleep":
        draw_sleeping_body(c, breath)
        draw_head(c, -2.0, 20.0 + breath * 0.5, "sleep", 70)
        for i in range(3):
            prog = ((frame / float(frames)) + i / 3.0) % 1.0
            draw_z(c, 82 + prog * 12, 36 - prog * 28,
                   3.4 + prog * 2.4, int(200 * (1.0 - prog)))
        return

    if kind == "walk":
        bob = abs(math.sin(t)) * 1.0
        body_dx = math.sin(t) * 0.8
        body_dy = -bob
        head_dx = body_dx * 0.3
        head_dy = -bob
        leg_l = max(0.0, math.sin(t)) * 1.8
        leg_r = max(0.0, -math.sin(t)) * 1.8
        expr = "open"
        blush = 55
    elif kind == "pet":
        body_dx = math.sin(t) * 0.6
        body_dy = math.sin(t * 2.0) * 0.3
        head_dx = -0.7 + math.sin(t + 0.6) * 0.3
        head_dy = 3.0 + math.sin(t * 2.0) * 0.15
        leg_l = leg_r = 0.0
        expr = "down"
        blush = 130
    else:
        body_dx = 0.0
        body_dy = breath * 0.25
        head_dx = breath * 0.2
        head_dy = breath * 0.5
        leg_l = leg_r = 0.0
        expr = "blink" if frame in (6, 7) else "open"
        blush = 55

    c.ellipse(64 + body_dx * 0.3, 119.8, 21, 2.2, (20, 15, 10), 50)
    draw_standing_body(c, body_dx, body_dy, leg_l, leg_r)
    draw_head(c, head_dx, head_dy, expr, blush)


def draw_maid_icon(size=32):
    c = Canvas(size * 8, size / 4.0)

    # Hair and side locks.
    c.ellipse(16, 12.5, 7.4, 7.9, HAIR_DARK)
    c.ellipse(16, 12.3, 6.6, 7.2, HAIR)
    c.ellipse(8.8, 19.5, 2.3, 6.2, HAIR_DARK)
    c.ellipse(23.2, 19.5, 2.3, 6.2, HAIR_DARK)
    c.ellipse(8.8, 19.3, 1.8, 5.7, HAIR)
    c.ellipse(23.2, 19.3, 1.8, 5.7, HAIR)

    # Face.
    c.ellipse(16, 14.3, 5.6, 6.1, SKIN)
    c.polygon([(10.4, 9.0), (13.4, 7.6), (17.2, 7.8), (21.4, 9.2),
               (19.2, 11.4), (16.0, 10.4), (12.6, 11.4)], HAIR)

    # Headdress.
    c.polyline([(9.2, 8.0), (12.4, 5.8), (16, 5.0), (19.6, 5.8), (22.8, 8.0)],
               1.9, APRON)
    for x, y in [(9.8, 7.2), (13.0, 5.2), (16, 4.4), (19.0, 5.2), (22.2, 7.2)]:
        c.circle(x, y, 1.0, APRON)
    draw_bow(c, 16, 4.6, 1.3, RIBBON, RIBBON_DARK)

    # Face details.
    c.ellipse(13.4, 14.6, 1.0, 1.35, EYE)
    c.ellipse(18.6, 14.6, 1.0, 1.35, EYE)
    c.circle(13.1, 14.1, 0.35, (255, 255, 255), 230)
    c.circle(18.3, 14.1, 0.35, (255, 255, 255), 230)
    c.ellipse(11.1, 17.0, 1.4, 0.7, BLUSH, 85)
    c.ellipse(20.9, 17.0, 1.4, 0.7, BLUSH, 85)
    c.polyline([(14.7, 18.1), (16, 18.6), (17.3, 18.1)], 0.45, (150, 92, 96), 220)

    # Neck, collar, dress and apron.
    c.ellipse(16, 21.0, 2.4, 2.6, SKIN)
    c.ellipse(16, 22.2, 5.4, 1.6, APRON)
    c.polygon([(10.5, 23.2), (21.5, 23.2), (24.0, 31.0), (8.0, 31.0)], DRESS)
    c.polygon([(14.0, 23.4), (18.0, 23.4), (19.6, 30.8), (12.4, 30.8)], APRON)
    draw_bow(c, 16, 23.0, 1.2, RIBBON, RIBBON_DARK)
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
