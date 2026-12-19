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

HAIR = (176, 42, 50)
HAIR_DARK = (118, 22, 32)
HAIR_LIGHT = (224, 96, 82)
HAIR_SHADOW = (88, 16, 26)
SKIN = (250, 218, 202)
SKIN_SHADE = (232, 182, 164)
DRESS = (118, 30, 42)
DRESS_DARK = (82, 18, 28)
CAPE = (66, 22, 30)
CAPE_DARK = (46, 14, 20)
APRON = (248, 240, 226)
APRON_SHADE = (218, 202, 180)
RIBBON = (196, 58, 58)
RIBBON_DARK = (130, 26, 34)
GOLD = (214, 166, 78)
EYE = (212, 146, 38)
EYE_DARK = (66, 40, 22)
PUPIL = (38, 24, 16)
BLUSH = (240, 142, 134)
SHOE = (58, 26, 30)
GLOVE = (250, 245, 235)
GLOVE_LINE = (206, 192, 174)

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

def smooth_path(points, samples=6):
    """Catmull-Rom through the anchors, returned as a dense polyline."""
    if len(points) < 2:
        return list(points)
    padded = [points[0]] + list(points) + [points[-1]]
    out = []
    for i in range(1, len(padded) - 2):
        p0, p1, p2, p3 = padded[i - 1], padded[i], padded[i + 1], padded[i + 2]
        for step in range(samples):
            t = step / float(samples)
            t2 = t * t
            t3 = t2 * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                       (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                       (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    out.append(points[-1])
    return out


def draw_z(c, x, y, size, alpha):
    w = max(0.9, size * 0.25)
    c.line(x, y, x + size, y, w, (146, 136, 186), alpha)
    c.line(x + size, y, x, y + size, w, (146, 136, 186), alpha)
    c.line(x, y + size, x + size, y + size, w, (146, 136, 186), alpha)


def draw_bow(c, cx, cy, size, color, dark, center=None):
    c.triangle((cx - size * 0.15, cy),
               (cx - size * 1.3, cy - size * 0.65),
               (cx - size * 1.3, cy + size * 0.65), color, 255)
    c.triangle((cx + size * 0.15, cy),
               (cx + size * 1.3, cy - size * 0.65),
               (cx + size * 1.3, cy + size * 0.65), color, 255)
    c.circle(cx, cy, size * 0.4, center if center else dark, 255)


def draw_hair_lock(c, pts, width, highlight=True):
    c.polyline(pts, width + 3.0, HAIR_SHADOW)
    c.polyline(pts, width, HAIR)
    if highlight and len(pts) > 3:
        half = pts[:max(2, len(pts) // 2)]
        c.polyline([(x - 1.2, y - 1.0) for x, y in half],
                   max(1.0, width * 0.2), HAIR_LIGHT, 150)


def draw_flyaway(c, pts):
    c.polyline(pts, 1.9, HAIR_SHADOW)
    c.polyline(pts, 1.0, HAIR)
    c.circle(pts[-1][0], pts[-1][1], 1.5, HAIR)


def draw_hair(c, hx, hy, sway, sleeping=False):
    cx = 64 + hx * 0.5
    cy = 34 + hy * 0.5

    # Big, rounded hair silhouette.
    c.ellipse(cx, cy - 2.0, 26, 22, HAIR_SHADOW)
    c.ellipse(cx, cy - 2.5, 24.2, 20.2, HAIR_DARK)
    c.ellipse(cx, cy - 3.0, 22.6, 18.6, HAIR)

    for side in (-1, 1):
        if sleeping:
            anchors = [
                (cx + side * 20, cy + 4),
                (cx + side * 38, cy + 18),
                (cx + side * 28, cy + 38),
                (cx + side * 44, cy + 54),
                (cx + side * 34, cy + 62),
            ]
        else:
            anchors = [
                (cx + side * 20, cy + 2),
                (cx + side * 32, cy + 20),
                (cx + side * 22, cy + 38),
                (cx + side * 34, cy + 56),
                (cx + side * 26 + sway * side * 0.7, cy + 68),
            ]
        pts = smooth_path(anchors, 6)
        draw_hair_lock(c, pts, 7.0)
        end = anchors[-1]
        curl = [end,
                (end[0] + side * 8, end[1] + 3),
                (end[0] + side * 4, end[1] + 10),
                (end[0] - side * 4, end[1] + 8),
                (end[0] - side * 6, end[1] + 2)]
        draw_hair_lock(c, smooth_path(curl, 4), 4.6, False)

        if sleeping:
            inner = [(cx + side * 14, cy + 12),
                     (cx + side * 26, cy + 26),
                     (cx + side * 21, cy + 38),
                     (cx + side * 27, cy + 48)]
        else:
            inner = [(cx + side * 14, cy + 10),
                     (cx + side * 25, cy + 24),
                     (cx + side * 20, cy + 38),
                     (cx + side * 26, cy + 49)]
        draw_hair_lock(c, smooth_path(inner, 5), 4.8, False)

        c.polyline([(x - side * 0.8, y - 1.0) for x, y in pts[2:9]],
                   1.4, HAIR_LIGHT, 140)

        if sleeping:
            # Extra curls resting on the floor beside the skirt.
            floor = [(cx + side * 26, cy + 66),
                     (cx + side * 42, cy + 68),
                     (cx + side * 46, cy + 74),
                     (cx + side * 35, cy + 76)]
            draw_hair_lock(c, smooth_path(floor, 4), 4.2, False)

    if not sleeping:
        # Smooth, flyaway strands instead of hard angular loops.
        for start, ctrl, end in [
            ((cx + 8, cy - 20), (cx + 24, cy - 34), (cx + 32, cy - 20)),
            ((cx - 14, cy - 16), (cx - 28, cy - 24), (cx - 32, cy - 12)),
            ((cx - 20, cy + 7), (cx - 33, cy + 3), (cx - 35, cy - 8)),
            ((cx + 20, cy + 14), (cx + 33, cy + 18), (cx + 30, cy + 27)),
        ]:
            pts = [qbez(start, ctrl, end, i / 8.0) for i in range(9)]
            c.polyline(pts, 1.7, HAIR_SHADOW, 230)
            c.polyline(pts, 0.9, HAIR, 255)
            c.circle(end[0], end[1], 1.4, HAIR)

    # Glossy waves on the crown.
    c.polyline([(cx - 18, cy - 10), (cx - 9, cy - 16), (cx + 3, cy - 17),
                (cx + 13, cy - 14)], 1.9, HAIR_LIGHT, 135)
    c.polyline([(cx - 20, cy - 16), (cx - 12, cy - 20), (cx - 3, cy - 20)],
               1.2, HAIR_LIGHT, 105)


def draw_face(c, hx, hy, expr="open", blush_alpha=50):
    cx = 64 + hx
    cy = 37 + hy

    # Rounded Q-style face.
    c.ellipse(cx, cy, 15.6, 16.8, SKIN)
    c.ellipse(cx, cy + 9.2, 11.5, 4.6, SKIN_SHADE, 45)

    # Ear and a small gold stud.
    c.ellipse(cx + 16, cy + 2, 2.8, 4.0, SKIN)
    c.ellipse(cx + 16.2, cy + 2, 1.6, 2.4, SKIN_SHADE, 90)
    c.circle(cx + 16.5, cy + 5.7, 1.15, GOLD)

    # Side-swept fringe, raised enough to show the proud brows.
    c.ellipse(cx - 4, cy - 13.8, 15.0, 6.2, HAIR)
    c.ellipse(cx + 10, cy - 13.2, 8.0, 6.0, HAIR)
    c.polygon([(cx - 18, cy - 8), (cx - 21, cy + 2), (cx - 16, cy + 5),
               (cx - 13, cy - 2)], HAIR)
    c.line(cx + 5, cy - 19, cx + 10, cy - 9, 0.8, HAIR_SHADOW, 150)
    c.polyline([(cx - 16, cy - 14), (cx - 8, cy - 18), (cx + 2, cy - 19),
                (cx + 10, cy - 17)], 1.2, HAIR_LIGHT, 135)

    # Frilled cream headdress across the crown.
    band = [(cx - 22, cy - 15.5), (cx - 15, cy - 19.0), (cx - 5, cy - 20.5),
            (cx + 5, cy - 20.5), (cx + 15, cy - 18.5), (cx + 22, cy - 14.5)]
    c.polyline(band, 4.2, APRON, 255)
    for ox, oy in [(-21, -17), (-14, -20.2), (-5, -21.8), (5, -21.8),
                   (14, -19.8), (21, -16)]:
        c.circle(cx + ox, cy + oy, 2.0, APRON, 255)
    draw_bow(c, cx + 1, cy - 21.4, 2.3, RIBBON, RIBBON_DARK, GOLD)

    # Proud, asymmetric brows; softened for the shy reaction.
    if expr in ("down", "sleep"):
        c.polyline([(cx - 14, cy - 3.8), (cx - 9, cy - 5.6),
                    (cx - 4, cy - 4.0)], 1.2, HAIR_SHADOW, 230)
        c.polyline([(cx + 4, cy - 4.0), (cx + 9, cy - 5.6),
                    (cx + 14, cy - 3.6)], 1.2, HAIR_SHADOW, 230)
    else:
        c.polyline([(cx - 15, cy - 3.6), (cx - 9, cy - 6.4),
                    (cx - 3, cy - 4.0)], 1.4, HAIR_SHADOW, 245)
        c.polyline([(cx + 4, cy - 3.8), (cx + 10, cy - 5.0),
                    (cx + 15, cy - 2.8)], 1.15, HAIR_SHADOW, 235)

    # Amber eyes.
    eye_y = cy + 3
    for side in (-1, 1):
        ex = cx + side * 9.5
        if expr == "open":
            c.ellipse(ex, eye_y, 4.8, 5.6, EYE_DARK)
            c.ellipse(ex, eye_y + 0.35, 3.8, 4.4, EYE)
            c.ellipse(ex, eye_y + 0.7, 1.35, 2.2, PUPIL)
            c.circle(ex - 1.3, eye_y - 1.8, 1.3, (255, 255, 255), 245)
            c.circle(ex + 1.4, eye_y + 2.1, 0.6, (255, 255, 255), 150)
            c.polyline([(ex - 4.5, eye_y - 1.3), (ex, eye_y - 2.8),
                        (ex + 4.5, eye_y - 1.2)], 1.25, EYE_DARK, 240)
            c.polyline([(ex - 4.7, eye_y - 2.2), (ex, eye_y - 4.6),
                        (ex + 4.7, eye_y - 1.8)], 0.7, EYE_DARK, 200)
            c.line(ex + side * 4.6, eye_y - 1.5, ex + side * 6.0, eye_y - 2.6,
                   0.9, EYE_DARK, 220)
        elif expr == "down":
            c.ellipse(ex, eye_y + 0.5, 4.3, 4.7, EYE_DARK)
            c.ellipse(ex, eye_y + 1.1, 3.3, 3.4, EYE)
            c.ellipse(ex, eye_y + 1.5, 1.2, 1.8, PUPIL)
            c.circle(ex - 1.1, eye_y - 0.8, 1.0, (255, 255, 255), 220)
            c.polyline([(ex - 4.4, eye_y - 1.0), (ex, eye_y - 2.0),
                        (ex + 4.4, eye_y - 1.0)], 2.2, EYE_DARK, 245)
        elif expr == "sleep":
            c.polyline([(ex - 4.4, eye_y), (ex, eye_y + 2.1),
                        (ex + 4.4, eye_y)], 1.2, EYE_DARK, 235)
        else:  # blink
            c.polyline([(ex - 4.4, eye_y), (ex, eye_y + 1.6),
                        (ex + 4.4, eye_y)], 1.0, EYE_DARK, 230)

    # Nose.
    c.line(cx, cy + 7.0, cx - 0.5, cy + 8.2, 0.6, SKIN_SHADE, 180)

    # Small, confident mouth.
    if expr == "sleep":
        c.polyline([(cx - 2.4, cy + 11.0), (cx, cy + 11.5),
                    (cx + 2.4, cy + 11.0)], 0.8, (148, 46, 48), 225)
    elif expr == "down":
        c.polyline([(cx - 3.0, cy + 11.0), (cx, cy + 12.0),
                    (cx + 3.0, cy + 11.0)], 0.9, (148, 46, 48), 230)
    else:
        c.polyline([(cx - 4.0, cy + 11.0), (cx + 1.0, cy + 12.2),
                    (cx + 6.5, cy + 9.2)], 1.25, (150, 42, 46), 235)

    c.ellipse(cx - 9.5, cy + 8.4, 3.2, 1.5, BLUSH, blush_alpha)
    c.ellipse(cx + 9.5, cy + 8.4, 3.2, 1.5, BLUSH, blush_alpha)


def draw_cape(c, dx, dy):
    # Long burgundy cape behind the body; a high collar adds presence.
    c.ellipse(64 + dx, 56.5 + dy, 12.5, 4.2, CAPE_DARK)
    c.polygon([(48 + dx, 58 + dy), (80 + dx, 58 + dy),
               (94 + dx, 104 + dy), (86 + dx, 112 + dy),
               (72 + dx, 104 + dy), (64 + dx, 108 + dy),
               (56 + dx, 104 + dy), (42 + dx, 112 + dy),
               (34 + dx, 104 + dy)], CAPE_DARK)
    c.polygon([(51 + dx, 61 + dy), (77 + dx, 61 + dy),
               (88 + dx, 103 + dy), (80 + dx, 108 + dy),
               (64 + dx, 101 + dy), (48 + dx, 108 + dy),
               (40 + dx, 103 + dy)], CAPE)
    c.line(54 + dx, 70 + dy, 44 + dx, 104 + dy, 0.8, CAPE_DARK, 130)
    c.line(74 + dx, 70 + dy, 84 + dx, 104 + dy, 0.8, CAPE_DARK, 130)


def draw_cape_front(c, dx, dy):
    # Small shoulder mantle, leaving the apron and closed neckline visible.
    c.polygon([(48 + dx, 58 + dy), (57 + dx, 59.5 + dy),
               (55 + dx, 70 + dy), (46 + dx, 77 + dy),
               (39 + dx, 70 + dy)], CAPE)
    c.polygon([(80 + dx, 58 + dy), (71 + dx, 59.5 + dy),
               (73 + dx, 70 + dy), (82 + dx, 77 + dy),
               (89 + dx, 70 + dy)], CAPE)
    c.polyline([(57 + dx, 59.5 + dy), (55 + dx, 70 + dy),
                (46 + dx, 77 + dy)], 0.8, GOLD, 150)
    c.polyline([(71 + dx, 59.5 + dy), (73 + dx, 70 + dy),
                (82 + dx, 77 + dy)], 0.8, GOLD, 150)
    c.line(56 + dx, 60.0 + dy, 72 + dx, 60.0 + dy, 0.7, GOLD, 180)
    c.circle(64 + dx, 59.5 + dy, 1.5, GOLD)


def draw_shoes(c, dx, dy, leg_l, leg_r):
    for side, lift in ((-1, leg_l), (1, leg_r)):
        x = 64 + dx + side * 8.0
        c.ellipse(x, 119.6 + dy - lift, 4.8, 2.4, SHOE)
        c.ellipse(x - 1.1, 118.8 + dy - lift, 2.0, 0.8, (104, 58, 56), 120)


def draw_standing_body(c, dx, dy, leg_l, leg_r):
    draw_shoes(c, dx, dy, leg_l, leg_r)

    # Long crimson skirt, ankle length.
    c.polygon([(52 + dx, 78 + dy), (76 + dx, 78 + dy),
               (88 + dx, 116 + dy), (40 + dx, 116 + dy)], DRESS_DARK)
    c.polygon([(54 + dx, 80 + dy), (74 + dx, 80 + dy),
               (84 + dx, 114 + dy), (44 + dx, 114 + dy)], DRESS)
    c.line(58 + dx, 86 + dy, 50 + dx, 113 + dy, 0.8, DRESS_DARK, 100)
    c.line(70 + dx, 86 + dy, 78 + dx, 113 + dy, 0.8, DRESS_DARK, 100)
    for i in range(13):
        c.circle(42 + i * 3.7 + dx, 115.0 + dy, 1.45, APRON, 255)

    # Bodice with a fully closed, high neckline.
    c.polygon([(50 + dx, 59 + dy), (78 + dx, 59 + dy),
               (76 + dx, 80 + dy), (52 + dx, 80 + dy)], DRESS)
    c.ellipse(50 + dx, 61 + dy, 6.0, 5.0, DRESS)
    c.ellipse(78 + dx, 61 + dy, 6.0, 5.0, DRESS)

    # Neck, cream collar and gold brooch.
    c.ellipse(64 + dx, 55 + dy, 5.0, 5.5, SKIN)
    c.ellipse(64 + dx, 57.5 + dy, 8.6, 3.2, APRON)
    c.circle(64 + dx, 59.0 + dy, 1.7, GOLD)
    c.circle(64 + dx, 59.0 + dy, 0.7, RIBBON_DARK)

    # Cream apron bib and long skirt panel.
    c.polygon([(57 + dx, 61 + dy), (71 + dx, 61 + dy),
               (71 + dx, 79 + dy), (57 + dx, 79 + dy)], APRON)
    c.line(57 + dx, 61 + dy, 52 + dx, 57 + dy, 0.9, APRON, 255)
    c.line(71 + dx, 61 + dy, 76 + dx, 57 + dy, 0.9, APRON, 255)
    c.polygon([(56 + dx, 79 + dy), (72 + dx, 79 + dy),
               (80 + dx, 112 + dy), (48 + dx, 112 + dy)], APRON)
    c.line(55 + dx, 79 + dy, 73 + dx, 79 + dy, 2.1, APRON)
    c.line(56 + dx, 80 + dy, 49 + dx, 111 + dy, 0.6, APRON_SHADE, 160)
    c.line(72 + dx, 80 + dy, 79 + dx, 111 + dy, 0.6, APRON_SHADE, 160)
    for i in range(9):
        c.circle(50 + i * 3.5 + dx, 112 + dy, 1.15, APRON, 255)
    draw_bow(c, 55 + dx, 79 + dy, 1.5, RIBBON, RIBBON_DARK, GOLD)

    # Small puff sleeves and white gloves.
    c.ellipse(50 + dx, 62 + dy, 6.0, 5.0, DRESS)
    c.ellipse(78 + dx, 62 + dy, 6.0, 5.0, DRESS)
    c.line(50 + dx, 63 + dy, 54 + dx, 81 + dy, 6.0, DRESS)
    c.line(78 + dx, 63 + dy, 74 + dx, 81 + dy, 6.0, DRESS)
    draw_glove_cuff(c, 54 + dx, 81.5 + dy)
    draw_glove_cuff(c, 74 + dx, 81.5 + dy)
    draw_glove(c, 59 + dx, 84.5 + dy, 2.4)
    draw_glove(c, 69 + dx, 84.5 + dy, 2.4)
    draw_glove(c, 64 + dx, 85.5 + dy, 2.1)
    c.line(59 + dx, 84.8 + dy, 64 + dx, 85.4 + dy, 0.4, GLOVE_LINE, 170)


def draw_glove(c, x, y, r):
    c.circle(x, y, r + 0.45, GLOVE_LINE)
    c.circle(x, y, r, GLOVE)
    c.line(x - r * 0.55, y - r * 0.2, x + r * 0.35, y - r * 0.05,
           0.35, GLOVE_LINE, 150)


def draw_glove_cuff(c, x, y):
    c.ellipse(x, y, 2.8, 1.9, GLOVE_LINE)
    c.ellipse(x, y, 2.5, 1.65, GLOVE)
    c.circle(x + 0.9, y - 0.15, 0.35, GOLD, 190)


def draw_sleeping_body(c, breath):
    # Cape and skirt pooled on the floor.
    c.ellipse(64, 112.5, 34, 9.0, CAPE_DARK)
    c.ellipse(64, 111.0 + breath * 0.2, 30, 8.0, DRESS_DARK)
    c.ellipse(64, 110.0, 27, 7.0, DRESS)
    c.ellipse(48, 119.6, 4.4, 2.2, SHOE)
    c.ellipse(80, 119.6, 4.4, 2.2, SHOE)
    for i in range(13):
        x = 44 + i * 3.3
        y = 114.5 + math.sin((x - 44) / 40 * math.pi) * 0.9
        c.circle(x, y, 1.4, APRON, 255)

    # Torso and long apron.
    c.ellipse(63, 88, 13.0, 15.0, DRESS)
    c.polygon([(57, 78), (71, 78), (79, 111), (49, 111)], APRON)
    c.ellipse(64, 111, 17, 3.0, APRON)
    c.line(56, 79, 49, 110, 0.6, APRON_SHADE, 160)
    c.line(72, 79, 79, 110, 0.6, APRON_SHADE, 160)

    # Neck, collar, brooch.
    c.ellipse(62, 63, 4.8, 5.2, SKIN)
    c.ellipse(62, 65.5, 8.2, 3.0, APRON)
    c.circle(62, 67.0, 1.6, GOLD)
    c.circle(62, 67.0, 0.65, RIBBON_DARK)

    # Resting arms and gloves.
    c.ellipse(51, 70, 5.5, 4.6, DRESS)
    c.ellipse(75, 70, 5.5, 4.6, DRESS)
    c.line(51, 71, 56, 95, 5.4, DRESS)
    c.line(75, 71, 70, 95, 5.4, DRESS)
    draw_glove_cuff(c, 56, 95.5)
    draw_glove_cuff(c, 70, 95.5)
    draw_glove(c, 59, 97, 2.3)
    draw_glove(c, 69, 97, 2.3)
    c.line(59, 97, 69, 97, 0.4, GLOVE_LINE, 160)


def draw_maid(c, kind, frame, frames):
    t = frame / float(frames) * math.tau
    breath = math.sin(t)

    if kind == "sleep":
        draw_sleeping_body(c, breath)
        draw_hair(c, -2.0, 10.0, breath * 2.0, sleeping=True)
        draw_face(c, -2.0, 10.0, "sleep", 60)
        for i in range(3):
            prog = ((frame / float(frames)) + i / 3.0) % 1.0
            draw_z(c, 82 + prog * 12, 40 - prog * 30,
                   3.6 + prog * 2.4, int(200 * (1.0 - prog)))
        return

    if kind == "walk":
        bob = abs(math.sin(t)) * 1.5
        body_dx = math.sin(t) * 0.8
        body_dy = -bob
        head_dx = body_dx * 0.3
        head_dy = -bob * 0.8
        leg_l = max(0.0, math.sin(t)) * 1.8
        leg_r = max(0.0, -math.sin(t)) * 1.8
        sway = math.sin(t * 2.0) * 5.0
        expr = "open"
        blush = 50
    elif kind == "pet":
        body_dx = math.sin(t) * 0.4
        body_dy = math.sin(t * 2.0) * 0.2
        head_dx = -0.5 + math.sin(t + 0.6) * 0.3
        head_dy = 2.5 + math.sin(t * 2.0) * 0.15
        leg_l = leg_r = 0.0
        sway = math.sin(t * 2.0) * 2.0
        expr = "down"
        blush = 135
    else:
        body_dx = 0.0
        body_dy = breath * 0.6
        head_dx = breath * 0.4
        head_dy = breath * 0.8
        leg_l = leg_r = 0.0
        sway = breath * 3.0
        expr = "blink" if frame in (6, 7) else "open"
        blush = 50

    c.ellipse(64 + body_dx * 0.3, 120.2, 22, 2.5, (20, 12, 10), 50)
    draw_cape(c, body_dx, body_dy)
    draw_standing_body(c, body_dx, body_dy, leg_l, leg_r)
    draw_cape_front(c, body_dx, body_dy)
    draw_hair(c, head_dx, head_dy, sway)
    draw_face(c, head_dx, head_dy, expr, blush)


def draw_maid_icon(size=32):
    c = Canvas(size * 8, size / 4.0)

    # Big red hair.
    c.ellipse(16, 12.0, 10.8, 9.8, HAIR_SHADOW)
    c.ellipse(16, 12.0, 9.8, 8.8, HAIR)
    c.ellipse(7.0, 20.0, 3.0, 7.0, HAIR_SHADOW)
    c.ellipse(7.0, 19.6, 2.3, 6.2, HAIR)
    c.ellipse(25.0, 20.0, 3.0, 7.0, HAIR_SHADOW)
    c.ellipse(25.0, 19.6, 2.3, 6.2, HAIR)

    # Face and fringe.
    c.ellipse(16, 15.5, 7.4, 8.0, SKIN)
    c.ellipse(13.6, 9.8, 7.0, 4.0, HAIR)
    c.ellipse(19.0, 9.8, 4.0, 3.4, HAIR)
    c.polygon([(13.2, 14.6), (14.8, 8.8), (20.6, 8.4), (21.8, 12.8),
               (18.8, 11.2), (16.8, 13.6)], HAIR)
    c.line(19.2, 8.8, 20.8, 12.0, 0.5, HAIR_SHADOW, 150)

    # Cream headdress.
    c.polyline([(6.8, 8.0), (10.2, 5.2), (16, 4.0), (21.8, 5.2), (25.2, 8.0)],
               2.1, APRON)
    for x, y in [(7.5, 7.2), (11.0, 4.8), (16, 3.8), (21.0, 4.8), (24.5, 7.2)]:
        c.circle(x, y, 1.2, APRON)
    draw_bow(c, 16, 4.4, 1.4, RIBBON, RIBBON_DARK, GOLD)

    # Amber eyes, proud brows, smirk.
    for ex in (12.4, 19.6):
        c.ellipse(ex, 15.6, 2.0, 2.3, EYE_DARK)
        c.ellipse(ex, 15.8, 1.5, 1.8, EYE)
        c.ellipse(ex, 16.0, 0.6, 1.0, PUPIL)
        c.circle(ex - 0.6, 14.8, 0.55, (255, 255, 255), 230)
    c.polyline([(9.6, 12.4), (12.4, 11.2), (14.6, 12.4)], 0.7, HAIR_SHADOW, 230)
    c.polyline([(17.4, 12.6), (20.0, 12.0), (22.2, 13.0)], 0.6, HAIR_SHADOW, 220)
    c.polyline([(13.8, 19.2), (16.6, 19.8), (19.0, 18.4)], 0.6, (150, 42, 46), 230)
    c.ellipse(10.2, 18.0, 1.5, 0.7, BLUSH, 80)
    c.ellipse(21.8, 18.0, 1.5, 0.7, BLUSH, 80)

    # Closed collar, cape and apron.
    c.ellipse(16, 22.6, 4.0, 2.2, SKIN)
    c.ellipse(16, 23.4, 5.6, 1.7, APRON)
    c.circle(16, 24.4, 1.0, GOLD)
    c.polygon([(10.0, 23.8), (22.0, 23.8), (25.0, 31.0), (7.0, 31.0)], CAPE)
    c.polygon([(13.4, 24.0), (18.8, 24.0), (20.4, 30.8), (12.0, 30.8)], APRON)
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
