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

# Skin B (qipao) palette: dark brown twin tails, red/gold dress, yellow fur.
HAIR_B = (96, 58, 46)
HAIR_B_DARK = (66, 36, 30)
HAIR_B_SHADOW = (48, 25, 22)
HAIR_B_LIGHT = (146, 96, 76)
QIPAO = (150, 28, 36)
QIPAO_DARK = (96, 14, 22)
QIPAO_SHADE = (120, 19, 28)
QIPAO_LIGHT = (198, 64, 66)
QIPAO_TRIM = (226, 182, 92)
GOLD_LIGHT = (250, 220, 142)
GOLD_DARK = (152, 106, 38)
FUR = (242, 200, 92)
FUR_DARK = (196, 144, 46)
FUR_LIGHT = (255, 230, 152)
BUN_SHADE = (216, 198, 164)
TIGHTS_SHADE = (214, 194, 168)
PINK = (238, 138, 164)
PINK_LIGHT = (250, 186, 200)
STRING = (196, 46, 40)
BUN_COVER = (250, 240, 216)
TIGHTS = (246, 232, 212)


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


def draw_face(c, hx, hy, expr="open", blush_alpha=50, style="maid"):
    cx = 64 + hx
    cy = 37 + hy

    # Rounded Q-style face.
    c.ellipse(cx, cy, 15.6, 16.8, SKIN)
    c.ellipse(cx, cy + 9.2, 11.5, 4.6, SKIN_SHADE, 45)

    # Ear and a small gold stud.
    c.ellipse(cx + 16, cy + 2, 2.8, 4.0, SKIN)
    c.ellipse(cx + 16.2, cy + 2, 1.6, 2.4, SKIN_SHADE, 90)
    c.circle(cx + 16.5, cy + 5.7, 1.15, GOLD)

    if style == "maid":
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
    else:
        # Centre-parted brown fringe under the twin bun ornaments.
        c.ellipse(cx - 5, cy - 14.6, 12.8, 5.8, HAIR_B)
        c.ellipse(cx + 5, cy - 14.6, 12.8, 5.8, HAIR_B)
        c.polygon([(cx - 18, cy - 8), (cx - 20, cy + 1), (cx - 15, cy + 3),
                   (cx - 13, cy - 3)], HAIR_B)
        c.polygon([(cx + 18, cy - 8), (cx + 20, cy + 1), (cx + 15, cy + 3),
                   (cx + 13, cy - 3)], HAIR_B)
        c.line(cx, cy - 20.0, cx, cy - 12.0, 0.9, HAIR_B_SHADOW, 180)
        c.polyline([(cx - 15, cy - 15), (cx - 8, cy - 18.5), (cx - 2, cy - 19.0)],
                   1.1, HAIR_B_LIGHT, 135)
        c.polyline([(cx + 2, cy - 19.0), (cx + 8, cy - 18.5), (cx + 15, cy - 15)],
                   1.1, HAIR_B_LIGHT, 135)

    # Proud, asymmetric brows; softened for the shy reaction.
    if expr in ("down", "sleep", "drink", "happy"):
        c.polyline([(cx - 14, cy - 3.8), (cx - 9, cy - 5.6),
                    (cx - 4, cy - 4.0)], 1.2, HAIR_SHADOW, 230)
        c.polyline([(cx + 4, cy - 4.0), (cx + 9, cy - 5.6),
                    (cx + 14, cy - 3.6)], 1.2, HAIR_SHADOW, 230)
    elif expr == "angry":
        c.polyline([(cx - 15, cy - 5.0), (cx - 9, cy - 2.4),
                    (cx - 4, cy - 1.2)], 1.6, HAIR_SHADOW, 245)
        c.polyline([(cx + 4, cy - 1.2), (cx + 9, cy - 2.4),
                    (cx + 15, cy - 5.0)], 1.6, HAIR_SHADOW, 245)
    elif expr == "fear":
        c.polyline([(cx - 14, cy - 8.0), (cx - 9, cy - 10.0),
                    (cx - 4, cy - 8.0)], 1.2, HAIR_SHADOW, 230)
        c.polyline([(cx + 4, cy - 8.0), (cx + 9, cy - 10.0),
                    (cx + 14, cy - 8.0)], 1.2, HAIR_SHADOW, 230)
    elif expr == "worried":
        c.polyline([(cx - 14, cy - 4.0), (cx - 9, cy - 6.8),
                    (cx - 4, cy - 4.2)], 1.2, HAIR_SHADOW, 230)
        c.polyline([(cx + 4, cy - 4.2), (cx + 9, cy - 6.8),
                    (cx + 14, cy - 4.0)], 1.2, HAIR_SHADOW, 230)
    elif expr in ("spoiled", "disgust"):
        c.polyline([(cx - 14, cy - 4.0), (cx - 9, cy - 6.6),
                    (cx - 4, cy - 3.4)], 1.2, HAIR_SHADOW, 230)
        c.polyline([(cx + 4, cy - 6.0), (cx + 10, cy - 7.2),
                    (cx + 15, cy - 5.0)], 1.2, HAIR_SHADOW, 225)
    else:
        c.polyline([(cx - 15, cy - 3.6), (cx - 9, cy - 6.4),
                    (cx - 3, cy - 4.0)], 1.4, HAIR_SHADOW, 245)
        c.polyline([(cx + 4, cy - 3.8), (cx + 10, cy - 5.0),
                    (cx + 15, cy - 2.8)], 1.15, HAIR_SHADOW, 235)

    # Amber eyes.
    eye_y = cy + 3
    for side in (-1, 1):
        ex = cx + side * 9.5
        open_eye = expr in ("open", "proud", "worried") or (expr == "cheeky" and side == 1)
        if open_eye:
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
        elif expr == "cheeky":  # wink
            c.polyline([(ex - 4.3, eye_y + 1.2), (ex, eye_y - 1.8),
                        (ex + 4.3, eye_y + 1.2)], 1.3, EYE_DARK, 235)
        elif expr == "angry":
            c.ellipse(ex, eye_y + 0.3, 4.4, 4.2, EYE_DARK)
            c.ellipse(ex, eye_y + 0.9, 3.2, 3.0, EYE)
            c.ellipse(ex, eye_y + 1.1, 1.2, 1.8, PUPIL)
            c.polyline([(ex - 4.5, eye_y - 0.3), (ex, eye_y - 1.8),
                        (ex + 4.5, eye_y - 0.3)], 1.9, EYE_DARK, 245)
        elif expr == "fear":
            c.ellipse(ex, eye_y, 5.5, 6.2, EYE_DARK)
            c.ellipse(ex, eye_y, 4.8, 5.5, (252, 246, 236))
            c.ellipse(ex, eye_y + 0.4, 2.9, 3.5, EYE)
            c.ellipse(ex, eye_y + 0.7, 1.0, 1.6, PUPIL)
            c.circle(ex - 1.2, eye_y - 1.4, 1.0, (255, 255, 255), 235)
        elif expr == "disgust":
            c.ellipse(ex, eye_y, 4.8, 2.6, EYE_DARK)
            c.ellipse(ex, eye_y, 3.8, 1.7, EYE)
            c.ellipse(ex, eye_y, 1.1, 1.2, PUPIL)
            c.polyline([(ex - 4.6, eye_y - 0.8), (ex, eye_y - 1.8),
                        (ex + 4.6, eye_y - 0.8)], 1.2, EYE_DARK, 240)
        elif expr in ("spoiled", "sleep"):
            c.polyline([(ex - 4.4, eye_y), (ex, eye_y + 2.1),
                        (ex + 4.4, eye_y)], 1.2, EYE_DARK, 235)
        elif expr in ("drink", "happy"):
            c.polyline([(ex - 4.3, eye_y + 1.2), (ex, eye_y - 1.8),
                        (ex + 4.3, eye_y + 1.2)], 1.1, EYE_DARK, 235)
        elif expr == "down":
            c.ellipse(ex, eye_y + 0.5, 4.3, 4.7, EYE_DARK)
            c.ellipse(ex, eye_y + 1.1, 3.3, 3.4, EYE)
            c.ellipse(ex, eye_y + 1.5, 1.2, 1.8, PUPIL)
            c.circle(ex - 1.1, eye_y - 0.8, 1.0, (255, 255, 255), 220)
            c.polyline([(ex - 4.4, eye_y - 1.0), (ex, eye_y - 2.0),
                        (ex + 4.4, eye_y - 1.0)], 2.2, EYE_DARK, 245)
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
    elif expr == "angry":
        c.ellipse(cx, cy + 12.0, 3.3, 2.2, (118, 28, 34))
        c.ellipse(cx, cy + 12.2, 1.8, 1.0, (70, 18, 22))
    elif expr == "fear":
        c.ellipse(cx, cy + 11.8, 2.2, 1.9, (120, 42, 44))
    elif expr == "cheeky":
        c.polyline([(cx - 4.2, cy + 10.8), (cx + 1.0, cy + 12.2),
                    (cx + 6.5, cy + 9.0)], 1.35, (150, 42, 46), 235)
    elif expr == "disgust":
        c.polyline([(cx - 4.0, cy + 11.2), (cx - 1.0, cy + 9.8),
                    (cx + 2.0, cy + 11.6), (cx + 4.5, cy + 10.2)],
                   1.1, (138, 52, 54), 235)
    elif expr in ("spoiled", "worried"):
        c.polyline([(cx - 3.6, cy + 11.4), (cx - 1.2, cy + 10.2),
                    (cx + 1.2, cy + 12.0), (cx + 3.6, cy + 10.8)],
                   1.0, (148, 46, 48), 230)
    elif expr == "drink":
        c.polyline([(cx - 2.6, cy + 11.2), (cx, cy + 12.0),
                    (cx + 2.6, cy + 11.2)], 0.9, (148, 46, 48), 230)
    else:
        c.polyline([(cx - 4.0, cy + 11.0), (cx + 1.0, cy + 12.2),
                    (cx + 6.5, cy + 9.2)], 1.25, (150, 42, 46), 235)

    c.ellipse(cx - 9.5, cy + 8.4, 3.2, 1.5, BLUSH, blush_alpha)
    c.ellipse(cx + 9.5, cy + 8.4, 3.2, 1.5, BLUSH, blush_alpha)

    if style != "maid":
        # Soft rim light and forehead sheen for the qipao face.
        c.polyline([(cx - 14.6, cy - 1.0), (cx - 16.0, cy + 4.5),
                    (cx - 13.6, cy + 9.6)], 0.7, (255, 243, 233), 130)
        c.polyline([(cx - 7, cy - 15.4), (cx, cy - 17.0),
                    (cx + 7, cy - 15.8)], 0.55, (255, 246, 238), 110)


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


def draw_standing_body(c, dx, dy, leg_l, leg_r, draw_arms=True):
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
    if draw_arms:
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


def draw_flower(c, x, y, r):
    for k in range(5):
        a = -math.pi / 2 + k * math.tau / 5
        px = x + math.cos(a) * r * 0.86
        py = y + math.sin(a) * r * 0.86
        c.circle(px + 0.35, py + 0.45, r * 0.60, (206, 98, 130))
        c.circle(px, py, r * 0.58, PINK)
        c.circle(px - 0.35, py - 0.4, r * 0.32, PINK_LIGHT, 215)
    c.circle(x, y, r * 0.46, GOLD_DARK)
    c.circle(x - 0.2, y - 0.2, r * 0.38, (250, 216, 122))
    c.circle(x - 0.5, y - 0.6, r * 0.16, GOLD_LIGHT, 220)


def draw_tassel(c, x, y, length=10.0):
    c.circle(x, y, 1.8, GOLD_DARK)
    c.circle(x, y, 1.45, QIPAO_TRIM)
    c.circle(x - 0.4, y - 0.4, 0.55, GOLD_LIGHT, 220)
    for k in range(4):
        spread = (k - 1.5) * 0.55
        c.line(x + spread * 0.4, y + 1.0,
               x + spread, y + length + 1.2, 0.55, STRING, 235)
    c.line(x, y + 1.0, x, y + length, 1.0, (164, 32, 34))
    c.circle(x, y + length, 0.7, (164, 32, 34), 200)


def draw_qipao_hair(c, hx, hy, sway=0.0, sleeping=False):
    cx = 64 + hx * 0.4
    cy = 34 + hy * 0.5

    # Layered hair mass with side volume and a soft rim light.
    c.ellipse(cx, cy - 1.6, 26.6, 22.4, HAIR_B_SHADOW)
    c.ellipse(cx, cy - 2.2, 24.8, 20.6, HAIR_B_DARK)
    c.ellipse(cx, cy - 2.8, 23.0, 18.9, HAIR_B)
    c.ellipse(cx - 4.0, cy - 7.0, 16.0, 10.0, (116, 70, 52), 130)
    c.ellipse(cx - 15.0, cy + 3.0, 8.6, 13.0, HAIR_B_DARK, 200)
    c.ellipse(cx + 15.0, cy + 3.0, 8.6, 13.0, HAIR_B_DARK, 200)
    c.polyline([(cx - 20, cy - 9), (cx - 13, cy - 16), (cx - 2, cy - 19)],
               1.2, HAIR_B_LIGHT, 150)
    c.polyline([(cx + 4, cy - 19), (cx + 14, cy - 16), (cx + 20, cy - 9)],
               1.0, HAIR_B_LIGHT, 120)
    c.polyline([(cx - 22, cy - 4), (cx - 23, cy + 6), (cx - 21, cy + 13)],
               0.9, HAIR_B_LIGHT, 95)

    for side in (-1, 1):
        if sleeping:
            anchors = [
                (cx + side * 18, cy + 4),
                (cx + side * 32, cy + 20),
                (cx + side * 24, cy + 40),
                (cx + side * 32, cy + 56),
            ]
        else:
            anchors = [
                (cx + side * 18, cy + 3),
                (cx + side * 30 + sway * 0.2, cy + 20),
                (cx + side * 24, cy + 39),
                (cx + side * 29 + sway * 0.45, cy + 56),
            ]
        pts = smooth_path(anchors, 8)
        c.polyline(pts, 10.0, HAIR_B_SHADOW)
        c.polyline(pts, 8.2, HAIR_B_DARK)
        c.polyline([(x - side * 0.9, y - 0.5) for x, y in pts], 6.2, HAIR_B,
                   255)
        # Individual strands and a bright edge catch the light.
        c.polyline([(x - side * 1.6, y - 0.7) for x, y in pts],
                   1.3, HAIR_B_LIGHT, 125)
        inner = [(x + side * 1.4, y + 0.6) for x, y in pts[4:]]
        c.polyline(inner, 0.7, HAIR_B_SHADOW, 150)
        tip = anchors[-1]
        c.circle(tip[0], tip[1], 4.1, HAIR_B_DARK)
        c.circle(tip[0] - side * 0.9, tip[1] - 0.9, 1.5, HAIR_B_LIGHT, 150)
        c.line(tip[0] - side * 1.5, tip[1] + 1.0, tip[0] - side * 2.4,
               tip[1] + 4.2, 1.2, HAIR_B, 230)


def draw_qipao_ornaments(c, hx, hy):
    cx = 64 + hx * 0.4
    cy = 34 + hy * 0.5
    for side in (-1, 1):
        bx = cx + side * 16.0
        by = cy - 14.5
        c.circle(bx, by, 7.9, HAIR_B_SHADOW)
        c.circle(bx, by, 7.1, BUN_SHADE)
        c.circle(bx - 0.4, by - 0.5, 6.4, BUN_COVER)
        c.ellipse(bx, by + 2.0, 5.4, 2.6, (222, 204, 172), 190)
        c.circle(bx - side * 1.4, by - 1.8, 3.4, (255, 248, 232), 210)
        # Swirled bun-cover seam and a bright crescent highlight.
        c.polyline([(bx - 3.6, by + 0.4), (bx - 1.2, by - 2.2),
                    (bx + 2.4, by - 1.6)], 0.55, (208, 190, 158), 200)
        c.polyline([(bx - 4.6, by - 3.2), (bx - 1.0, by - 5.2),
                    (bx + 3.0, by - 4.4)], 0.7, (255, 250, 236), 225)
        # Red tie ring around the bun with a gold edge.
        c.ellipse(bx, by + 5.6, 4.7, 1.35, GOLD_DARK)
        c.ellipse(bx, by + 5.4, 4.3, 1.1, STRING)
        c.ellipse(bx, by + 5.2, 4.1, 0.75, QIPAO_TRIM, 210)
        draw_flower(c, bx + side * 4.8, by - 4.6, 2.8)
        draw_tassel(c, bx + side * 5.6, by + 2.8, 10.5)


def draw_qipao_shoes(c, dx, dy, leg_l, leg_r):
    for side, lift in ((-1, leg_l), (1, leg_r)):
        x = 64 + dx + side * 8.0
        c.ellipse(x + 0.3, 120.0 + dy - lift, 5.4, 2.7, (58, 8, 14), 190)
        c.ellipse(x, 119.6 + dy - lift, 5.0, 2.5, QIPAO_DARK)
        c.ellipse(x - 1.0, 118.9 + dy - lift, 2.2, 0.85, QIPAO_TRIM, 190)
        c.circle(x - 1.6, 118.9 + dy - lift, 0.55, GOLD_LIGHT, 210)


def draw_qipao_body(c, dx, dy, leg_l, leg_r, draw_arms=True):
    draw_qipao_shoes(c, dx, dy, leg_l, leg_r)

    # Opaque tights: no bare leg above the shoe.
    for side in (-1, 1):
        lift = leg_l if side < 0 else leg_r
        x = 64 + dx + side * 8.0
        c.line(x + 0.7, 104 + dy, x + 0.7, 118.8 + dy - lift * 0.5, 5.2,
               TIGHTS_SHADE)
        c.line(x, 104 + dy, x, 118.8 + dy - lift * 0.5, 4.4, TIGHTS)
        c.line(x - 1.2, 106 + dy, x - 1.2, 117.5 + dy - lift * 0.5, 0.55,
               (255, 248, 238), 170)

    # Long red qipao skirt with layered shading; hem below the knee.
    c.polygon([(52 + dx, 78 + dy), (76 + dx, 78 + dy),
               (86 + dx, 112 + dy), (42 + dx, 112 + dy)], QIPAO_DARK)
    c.polygon([(54 + dx, 80 + dy), (74 + dx, 80 + dy),
               (83 + dx, 110 + dy), (45 + dx, 110 + dy)], QIPAO)
    c.polygon([(54 + dx, 80 + dy), (62 + dx, 80 + dy),
               (58 + dx, 109 + dy), (45 + dx, 110 + dy)], QIPAO_SHADE, 175)
    c.polygon([(70 + dx, 80 + dy), (74 + dx, 80 + dy),
               (83 + dx, 110 + dy), (78 + dx, 110 + dy)], QIPAO_SHADE, 110)
    c.polyline([(54.6 + dx, 80 + dy), (48.4 + dx, 103 + dy), (45 + dx, 110 + dy)],
               1.0, QIPAO_LIGHT, 165)
    c.polyline([(74 + dx, 80 + dy), (79 + dx, 96 + dy), (83 + dx, 110 + dy)],
               1.0, QIPAO_LIGHT, 135)
    # Cloth folds.
    c.polyline([(60 + dx, 82 + dy), (56 + dx, 94 + dy), (52 + dx, 108 + dy)],
               0.75, QIPAO_DARK, 135)
    c.polyline([(61.2 + dx, 83 + dy), (57.2 + dx, 94 + dy), (53.2 + dx, 107.8 + dy)],
               0.45, QIPAO_LIGHT, 100)
    c.polyline([(68 + dx, 82 + dy), (73 + dx, 94 + dy), (77 + dx, 108 + dy)],
               0.7, QIPAO_DARK, 115)
    c.polyline([(69.2 + dx, 83 + dy), (74.2 + dx, 94 + dy), (78.2 + dx, 107.8 + dy)],
               0.45, QIPAO_LIGHT, 85)

    # Gold hem: dark base, bright line and embroidery dots.
    c.line(45 + dx, 109.6 + dy, 83 + dx, 109.6 + dy, 2.9, GOLD_DARK)
    c.line(45 + dx, 109.3 + dy, 83 + dx, 109.3 + dy, 1.7, QIPAO_TRIM)
    for i in range(6):
        c.circle(47 + i * 6.4 + dx, 109.2 + dy, 0.75, GOLD_LIGHT, 220)
    c.line(45 + dx, 112.0 + dy, 83 + dx, 112.0 + dy, 0.8, GOLD_DARK, 140)

    # Gold scroll embroidery on the skirt.
    c.polyline([(52 + dx, 95 + dy), (57 + dx, 92 + dy), (62 + dx, 95 + dy),
                (57 + dx, 98 + dy), (52 + dx, 95 + dy)], 0.9, GOLD_DARK, 150)
    c.polyline([(52 + dx, 95 + dy), (57 + dx, 92.6 + dy), (61.4 + dx, 95 + dy),
                (57 + dx, 97.4 + dy), (52 + dx, 95 + dy)], 0.65, QIPAO_TRIM, 220)
    c.polyline([(72 + dx, 90 + dy), (77 + dx, 87 + dy), (82 + dx, 90 + dy),
                (77 + dx, 93 + dy), (72 + dx, 90 + dy)], 0.85, GOLD_DARK, 140)
    c.polyline([(72 + dx, 90 + dy), (77 + dx, 87.6 + dy), (81.4 + dx, 90 + dy),
                (77 + dx, 92.4 + dy), (72 + dx, 90 + dy)], 0.6, QIPAO_TRIM, 210)
    c.circle(77 + dx, 90 + dy, 0.8, GOLD_LIGHT, 220)

    # Side slit opens only below the knee.
    c.line(82 + dx, 110 + dy, 84 + dx, 99 + dy, 1.2, QIPAO_DARK)
    c.line(83.1 + dx, 110 + dy, 85.0 + dx, 99.4 + dy, 0.55, QIPAO_LIGHT, 190)

    # Fully closed bodice, chest shading and a gold embroidery motif.
    c.polygon([(50 + dx, 60 + dy), (78 + dx, 60 + dy),
               (76 + dx, 80 + dy), (52 + dx, 80 + dy)], QIPAO)
    c.polygon([(50 + dx, 60 + dy), (58 + dx, 60 + dy),
               (55 + dx, 80 + dy), (52 + dx, 80 + dy)], QIPAO_SHADE, 150)
    c.polygon([(72 + dx, 60 + dy), (78 + dx, 60 + dy),
               (76 + dx, 80 + dy), (73 + dx, 80 + dy)], QIPAO_SHADE, 95)
    c.polyline([(50 + dx, 61 + dy), (50.5 + dx, 70 + dy), (52 + dx, 79 + dy)],
               1.0, QIPAO_LIGHT, 155)
    c.polyline([(58 + dx, 63 + dy), (62 + dx, 70 + dy), (60 + dx, 78 + dy)],
               0.6, QIPAO_DARK, 90)
    c.polyline([(70 + dx, 63 + dy), (66 + dx, 70 + dy), (68 + dx, 78 + dy)],
               0.6, QIPAO_DARK, 85)

    # Gold cloud motif below the closed collar, fully on fabric.
    c.polyline([(57 + dx, 74 + dy), (59 + dx, 68.5 + dy), (64 + dx, 66.5 + dy),
                (69 + dx, 68.5 + dy), (71 + dx, 74 + dy)], 1.1, GOLD_DARK, 200)
    c.polyline([(57 + dx, 74 + dy), (59 + dx, 69 + dy), (64 + dx, 67 + dy),
                (69 + dx, 69 + dy), (71 + dx, 74 + dy)], 0.75, QIPAO_TRIM, 235)
    c.polyline([(60 + dx, 72.5 + dy), (62 + dx, 70 + dy), (64 + dx, 71 + dy),
                (66 + dx, 70 + dy), (68 + dx, 72.5 + dy)], 0.55, GOLD_LIGHT, 210)
    c.circle(64 + dx, 70.3 + dy, 1.0, GOLD_DARK)
    c.circle(64 + dx, 70.2 + dy, 0.65, GOLD_LIGHT, 230)

    c.ellipse(50 + dx, 62 + dy, 5.9, 5.1, QIPAO)
    c.ellipse(78 + dx, 62 + dy, 5.9, 5.1, QIPAO)

    # Mandarin collar, closed above the collarbone.
    c.ellipse(64 + dx, 55 + dy, 4.8, 5.2, SKIN)
    c.ellipse(64 + dx, 57.2 + dy, 8.1, 3.8, GOLD_DARK)
    c.ellipse(64 + dx, 57.0 + dy, 7.8, 3.5, QIPAO_DARK)
    c.ellipse(64 + dx, 57.2 + dy, 7.8, 1.2, QIPAO_TRIM, 235)
    c.polyline([(57.2 + dx, 55.6 + dy), (64 + dx, 54.8 + dy),
                (70.8 + dx, 55.6 + dy)], 0.6, GOLD_LIGHT, 200)

    for oy in (63.0, 69.0, 75.0):
        c.circle(64 + dx, oy + dy, 1.35, GOLD_DARK)
        c.circle(64 + dx, oy + dy, 1.05, QIPAO_TRIM)
        c.circle(63.7 + dx, oy - 0.25 + dy, 0.35, GOLD_LIGHT, 230)
        c.line(60.5 + dx, oy - 0.4 + dy, 67.5 + dx, oy + 1.2 + dy,
               0.6, GOLD_DARK, 190)

    # Short sleeves with shade and rim light.
    c.ellipse(50 + dx, 62 + dy, 6.2, 5.2, QIPAO_SHADE)
    c.ellipse(50 + dx, 61.5 + dy, 5.9, 4.9, QIPAO)
    c.ellipse(78 + dx, 62 + dy, 6.2, 5.2, QIPAO_SHADE)
    c.ellipse(78 + dx, 61.5 + dy, 5.9, 4.9, QIPAO)
    c.polyline([(45.0 + dx, 61 + dy), (47 + dx, 58 + dy), (51 + dx, 57.2 + dy)],
               0.7, QIPAO_LIGHT, 180)
    c.polyline([(83.0 + dx, 61 + dy), (81 + dx, 58 + dy), (77 + dx, 57.2 + dy)],
               0.7, QIPAO_LIGHT, 150)
    if draw_arms:
        c.line(50 + dx, 63 + dy, 54 + dx, 81 + dy, 6.0, QIPAO)
        c.line(78 + dx, 63 + dy, 74 + dx, 81 + dy, 6.0, QIPAO)
        c.ellipse(54 + dx, 81.0 + dy, 2.9, 1.9, QIPAO_TRIM)
        c.ellipse(74 + dx, 81.0 + dy, 2.9, 1.9, QIPAO_TRIM)
        c.ellipse(54 + dx, 81.0 + dy, 2.5, 1.5, QIPAO)
        c.ellipse(74 + dx, 81.0 + dy, 2.5, 1.5, QIPAO)
        draw_glove(c, 59 + dx, 84.5 + dy, 2.4)
        draw_glove(c, 69 + dx, 84.5 + dy, 2.4)
        draw_glove(c, 64 + dx, 85.5 + dy, 2.1)
        c.line(59 + dx, 84.8 + dy, 64 + dx, 85.4 + dy, 0.4, GLOVE_LINE, 170)


def draw_fur_shawl(c, dx, dy):
    puffs = [(44, 64, 5.4), (50, 60.8, 4.7), (78, 60.8, 4.7), (84, 64, 5.4),
             (39, 70, 4.8), (38, 76, 4.6), (41, 82, 4.2),
             (89, 70, 4.8), (90, 76, 4.6), (87, 82, 4.2),
             (45, 58.5, 3.4), (83, 58.5, 3.4)]
    # Dark under-layer merges the puffs into one fluffy shawl.
    for x, y, r in puffs:
        c.circle(x + dx, y + dy, r + 1.0, FUR_DARK)
    for x, y, r in puffs:
        c.circle(x + dx - 0.25, y + dy - 0.45, r, FUR)
    # Lit tops and individual fur strands give the pile its texture.
    for x, y, r in puffs:
        c.circle(x + dx - r * 0.30, y + dy - r * 0.45, r * 0.55,
                 FUR_LIGHT, 205)
        for k in range(3):
            a = -2.6 + k * 0.55
            c.line(x + dx + math.cos(a) * (r - 0.6),
                   y + dy + math.sin(a) * (r - 0.6),
                   x + dx + math.cos(a) * (r + 1.3),
                   y + dy + math.sin(a) * (r + 1.3), 0.45, FUR_LIGHT, 190)
    c.polyline([(45 + dx, 63 + dy), (52 + dx, 59.5 + dy)], 0.9, FUR_LIGHT, 190)
    c.polyline([(83 + dx, 63 + dy), (76 + dx, 59.5 + dy)], 0.9, FUR_LIGHT, 190)


def draw_qipao_sleeping_body(c, breath):
    # Skirt pooled on the floor with layered folds and a gold hem.
    c.ellipse(64, 113.0, 34.5, 9.4, QIPAO_DARK)
    c.ellipse(64, 111.2 + breath * 0.2, 30.5, 8.2, QIPAO_SHADE)
    c.ellipse(64, 110.4 + breath * 0.2, 29.0, 7.6, QIPAO)
    c.ellipse(62, 108.6 + breath * 0.2, 22.0, 5.2, QIPAO_LIGHT, 45)
    c.ellipse(64, 113.0, 28, 6.6, QIPAO_TRIM, 70)
    for ox in (-16, -6, 5, 14):
        c.polyline([(64 + ox, 106.5), (63 + ox * 1.05, 110.0),
                    (64 + ox * 1.12, 113.5)], 0.6, QIPAO_DARK, 110)
    c.ellipse(48, 119.6, 4.4, 2.2, QIPAO_DARK)
    c.ellipse(80, 119.6, 4.4, 2.2, QIPAO_DARK)
    c.ellipse(48, 118.9, 2.2, 0.8, QIPAO_TRIM, 170)
    c.ellipse(80, 118.9, 2.2, 0.8, QIPAO_TRIM, 170)

    c.ellipse(63, 88, 13.0, 15.0, QIPAO)
    c.ellipse(58.5, 88, 8.0, 14.6, QIPAO_SHADE, 120)
    c.polyline([(50.2, 82), (50.0, 94), (51.6, 103)], 0.8, QIPAO_LIGHT, 140)
    c.polyline([(57, 79), (54, 94), (50, 108)], 0.8, QIPAO_SHADE, 120)
    c.polyline([(71, 79), (74, 94), (78, 108)], 0.8, QIPAO_SHADE, 110)
    c.polyline([(57.8, 80), (54.8, 94), (50.8, 107)], 0.4, QIPAO_LIGHT, 90)
    c.polyline([(56, 96), (61, 93), (66, 96), (61, 99), (56, 96)],
               0.55, GOLD_DARK, 110)
    c.polyline([(56, 96), (61, 93.5), (65.4, 96), (61, 98.5), (56, 96)],
               0.4, QIPAO_TRIM, 160)

    # Closed mandarin collar with gold edging.
    c.ellipse(62, 63, 4.8, 5.2, SKIN)
    c.ellipse(62, 65.2, 7.9, 3.2, GOLD_DARK)
    c.ellipse(62, 65.0, 7.6, 3.0, QIPAO_DARK)
    c.ellipse(62, 65.2, 7.6, 0.9, QIPAO_TRIM, 225)

    # Resting arms with gold cuffs and white gloves.
    c.ellipse(51, 70, 5.5, 4.6, QIPAO)
    c.ellipse(75, 70, 5.5, 4.6, QIPAO)
    c.line(52, 71, 56.6, 95, 5.4, QIPAO_SHADE)
    c.line(51, 71, 56, 95, 4.8, QIPAO)
    c.line(74, 71, 70, 95, 4.8, QIPAO)
    c.polyline([(51.8, 73), (53.4, 82), (55.2, 92)], 0.7, QIPAO_LIGHT, 130)
    c.ellipse(56, 95.5, 2.7, 1.7, QIPAO_TRIM)
    c.ellipse(70, 95.5, 2.7, 1.7, QIPAO_TRIM)
    draw_glove(c, 59, 97, 2.3)
    draw_glove(c, 69, 97, 2.3)

    # Yellow fur shawl resting over the shoulders, with pile texture.
    for x, y, r in ((47, 67, 4.9), (53, 63.5, 4.3),
                    (75, 63.5, 4.3), (81, 67, 4.9),
                    (45, 61, 3.4), (83, 61, 3.4)):
        c.circle(x, y, r + 0.9, FUR_DARK)
    for x, y, r in ((47, 67, 4.9), (53, 63.5, 4.3),
                    (75, 63.5, 4.3), (81, 67, 4.9),
                    (45, 61, 3.4), (83, 61, 3.4)):
        c.circle(x - 0.25, y - 0.4, r, FUR)
        c.circle(x - r * 0.3, y - r * 0.45, r * 0.5, FUR_LIGHT, 200)
        for k in range(2):
            a = -2.5 + k * 0.7
            c.line(x + math.cos(a) * (r - 0.4), y + math.sin(a) * (r - 0.4),
                   x + math.cos(a) * (r + 1.2), y + math.sin(a) * (r + 1.2),
                   0.45, FUR_LIGHT, 185)


def draw_action_arms(c, dx, dy, left, right, sleeve=DRESS):
    for side, hand in ((-1, left), (1, right)):
        sx = 64 + dx + side * 14
        sy = 63 + dy
        ex = (sx + hand[0]) / 2.0 + side * 5.0
        ey = (sy + hand[1]) / 2.0 + 4.0
        pts = smooth_path([(sx, sy), (ex, ey), hand], 6)
        if sleeve == DRESS:
            c.polyline(pts, 6.2, sleeve)
        else:
            c.polyline(pts, 7.4, QIPAO_DARK, 190)
            c.polyline(pts, 6.0, sleeve)
            c.polyline([(x - side * 1.0, y - 0.7) for x, y in pts],
                       1.0, QIPAO_LIGHT, 135)
        cuff = pts[max(0, int(len(pts) * 0.78))]
        if sleeve == DRESS:
            draw_glove_cuff(c, cuff[0], cuff[1])
        else:
            c.ellipse(cuff[0], cuff[1], 3.1, 2.0, GOLD_DARK)
            c.ellipse(cuff[0], cuff[1], 2.7, 1.7, QIPAO_TRIM)
            c.ellipse(cuff[0], cuff[1], 2.3, 1.3, sleeve)
        draw_glove(c, hand[0], hand[1], 2.25)


def draw_water_sleeve(c, hand, side, phase):
    for k in range(2):
        ctrl = (hand[0] + side * (10 + k * 7), hand[1] + 14 + phase * 8)
        end = (hand[0] + side * (18 + k * 8), hand[1] + 34 + phase * 12 + k * 4)
        pts = [qbez(hand, ctrl, end, i / 10.0) for i in range(11)]
        c.polyline(pts, 3.3, APRON, 210)
        c.polyline(pts, 1.0, RIBBON, 150)


def draw_sword(c, hand, angle):
    blade = 27.0
    tip = (hand[0] + math.cos(angle) * blade, hand[1] + math.sin(angle) * blade)
    tail = (hand[0] - math.cos(angle) * 5.0, hand[1] - math.sin(angle) * 5.0)
    c.line(tail[0], tail[1], tip[0], tip[1], 2.6, (36, 34, 42))
    c.line(tail[0], tail[1], tip[0], tip[1], 1.5, (226, 232, 240))
    px = -math.sin(angle) * 4.2
    py = math.cos(angle) * 4.2
    c.line(hand[0] - px, hand[1] - py, hand[0] + px, hand[1] + py, 2.0, GOLD)
    c.circle(hand[0], hand[1], 2.3, GOLD)
    c.circle(hand[0], hand[1], 1.0, RIBBON_DARK)


def draw_cup(c, hand):
    c.ellipse(hand[0], hand[1] + 0.5, 3.2, 2.6, (238, 247, 250))
    c.line(hand[0] - 3.0, hand[1] - 1.0, hand[0] + 3.0, hand[1] - 1.0, 0.8,
           (170, 200, 210), 220)
    c.ellipse(hand[0], hand[1] - 0.5, 2.3, 0.9, (184, 220, 228), 230)
    for ox in (-1.5, 0.5):
        c.polyline([(hand[0] + ox, hand[1] - 4.0),
                    (hand[0] + ox + 1.0, hand[1] - 7.0),
                    (hand[0] + ox - 0.5, hand[1] - 10.0)], 0.7,
                   (220, 236, 240), 180)


def draw_pole(c):
    c.line(96, 15, 96, 121, 3.2, (142, 134, 122))
    c.line(96, 15, 96, 121, 1.3, (222, 212, 194))
    c.ellipse(96, 121, 5.5, 1.8, (86, 76, 70), 150)
    c.circle(96, 15, 2.1, GOLD)


def draw_gym_ribbon(c, hand, phase):
    pts = []
    for i in range(16):
        u = i / 15.0
        x = hand[0] - 8 - u * 26 + math.sin(phase + u * 7.0) * 5.0
        y = hand[1] + 2 + u * 34 + math.cos(phase + u * 6.0) * 4.0
        pts.append((x, y))
    c.polyline(pts, 2.2, RIBBON, 210)
    c.polyline(pts, 0.8, (255, 220, 210), 170)


def draw_anger_marks(c, cx, cy):
    for i in range(3):
        x = cx + 17 + i * 3.0
        y = cy - 16 - i * 2.0
        c.line(x - 2.5, y + 3.5, x + 2.5, y - 3.5, 1.2, (218, 58, 54), 225)
        c.line(x - 2.5, y - 3.5, x + 2.5, y + 3.5, 1.2, (218, 58, 54), 225)


def draw_sweat(c, cx, cy):
    for ox, oy, s in ((18, -10, 2.0), (22, -3, 1.5), (15, -16, 1.3)):
        x = cx + ox
        y = cy + oy
        c.triangle((x, y - s * 1.7), (x - s, y + s * 0.2), (x + s, y + s * 0.2),
                   (132, 196, 226), 220)
        c.circle(x, y + s * 0.5, s * 0.85, (132, 196, 226), 220)


def draw_stink(c, cx, cy):
    for i in range(2):
        x = cx - 24 - i * 4
        y = cy - 12 - i * 5
        pts = []
        for k in range(9):
            u = k / 8.0
            pts.append((x + math.sin(u * 6.0 + i) * 3.0, y - u * 12.0))
        c.polyline(pts, 1.3, (124, 176, 104), 210)


def draw_sparkles(c, cx, cy):
    for x, y, s in ((cx + 20, cy - 13, 3.0), (cx - 22, cy - 9, 2.2)):
        c.line(x - s, y, x + s, y, 1.0, GOLD, 230)
        c.line(x, y - s, x, y + s, 1.0, GOLD, 230)
        c.circle(x, y, 0.9, (255, 246, 210), 230)


def draw_tears(c, cx, cy):
    for ox in (-10.0, 10.0):
        c.ellipse(cx + ox, cy + 9, 1.4, 2.4, (150, 206, 236), 210)
        c.circle(cx + ox, cy + 11.5, 1.0, (150, 206, 236), 210)


def draw_spoiled(c, frame, frames, skin="a"):
    t = frame / float(frames) * math.tau
    rock = math.sin(t * 2.0) * 2.2
    kick = math.sin(t * 3.0) * 3.0
    qipao = skin != "a"
    hair, hair_dark, hair_shadow = (
        (HAIR, HAIR_DARK, HAIR_SHADOW) if not qipao
        else (HAIR_B, HAIR_B_DARK, HAIR_B_SHADOW))
    dress, dress_dark = (DRESS, DRESS_DARK) if not qipao else (QIPAO, QIPAO_DARK)
    panel = APRON if not qipao else QIPAO_TRIM
    shoe = SHOE if not qipao else QIPAO_DARK

    c.ellipse(64, 119.8, 31, 2.1, (20, 12, 10), 45)

    # Hair spread on the floor.
    hx = 40 + rock
    c.ellipse(hx, 101, 24, 18, hair_shadow)
    c.ellipse(hx, 100, 22, 16, hair_dark)
    c.ellipse(hx, 99, 20.5, 14.5, hair)
    for side in (-1, 1):
        c.ellipse(hx + side * 22, 111, 8, 4.5, hair_shadow)
        c.ellipse(hx + side * 22, 110, 6.5, 3.5, hair)

    # Body curled on the floor.
    bx = 75 + rock * 0.5
    c.ellipse(bx, 108, 25, 11, dress_dark)
    c.ellipse(bx, 107, 22, 9, dress)
    c.ellipse(bx, 108, 14, 7, panel)
    for i in range(7):
        c.circle(bx - 12 + i * 4, 114 + math.sin(i) * 0.6, 1.3, panel, 240)

    # Kicking legs and shoes.
    c.line(88 + rock, 104, 96 + rock, 94 - kick, 6.0, TIGHTS if qipao else GLOVE, 255)
    c.ellipse(97 + rock, 92 - kick, 4.6, 2.4, shoe)
    c.line(96 + rock, 106, 104 + rock, 99 + kick * 0.5, 5.6,
           TIGHTS if qipao else GLOVE, 255)
    c.ellipse(105 + rock, 97 + kick * 0.5, 4.4, 2.3, shoe)

    # Flailing arms.
    c.line(bx - 6, 104, 58 + rock, 91 + kick, 5.4, dress)
    draw_glove(c, 57 + rock, 89 + kick, 2.2)
    c.line(bx - 16, 108, 34 + rock, 113 - kick * 0.5, 5.2, dress)
    draw_glove(c, 32 + rock, 113 - kick * 0.5, 2.1)

    if qipao:
        # Layered sheen and folds so the lying qipao keeps the same finish.
        c.ellipse(bx - 5, 105.0, 12.0, 5.2, QIPAO_LIGHT, 55)
        c.ellipse(bx + 6, 110.0, 12.5, 4.2, QIPAO_DARK, 95)
        c.ellipse(bx, 111.6, 18.0, 4.4, QIPAO_TRIM, 65)
        c.polyline([(bx - 12, 110), (bx - 2, 112), (bx + 10, 111)],
                   0.6, QIPAO_TRIM, 150)
        c.polyline([(hx - 16, 88), (hx - 6, 85), (hx + 8, 88)],
                   1.0, HAIR_B_LIGHT, 130)
        c.polyline([(hx + 14, 103), (hx + 22, 106), (hx + 26, 110)],
                   0.7, HAIR_B_LIGHT, 110)
        puffs = [(47, 100, 4.2), (53, 98, 3.6), (78, 100, 4.2),
                 (84, 99, 3.4), (50, 96.5, 3.0), (81, 96, 2.8)]
        for x, y, r in puffs:
            c.circle(x + rock * 0.4, y, r + 0.9, FUR_DARK)
        for x, y, r in puffs:
            c.circle(x + rock * 0.4 - 0.3, y - 0.4, r, FUR)
            c.circle(x + rock * 0.4 - r * 0.3, y - r * 0.45,
                     r * 0.5, FUR_LIGHT, 200)

    # Head (upright Q face, lying on its side).
    draw_face(c, hx - 64, 65, "spoiled", 135,
              style="qipao" if qipao else "maid")
    draw_tears(c, hx, 102)
    for i in range(3):
        c.circle(112 + i * 3, 118 - i * 2, 1.8 + i * 0.4, (190, 176, 160), 90)


def draw_special(c, kind, frame, frames, skin="a"):
    t = frame / float(frames) * math.tau
    breath = math.sin(t)

    if kind == "emotion_spoiled":
        draw_spoiled(c, frame, frames, skin)
        return

    dx = dy = 0.0
    hx = hy = 0.0
    sway = 0.0
    leg_l = leg_r = 0.0
    left = (59.0, 84.5)
    right = (69.0, 84.5)
    expr = "proud"
    blush = 60
    pole = False

    if kind == "dance_chinese":
        dx = math.sin(t * 2.0) * 3.0
        dy = -abs(math.sin(t)) * 1.5
        hx = dx * 0.4
        hy = -dy * 0.6
        sway = math.sin(t * 2.0) * 8.0
        left = (34 + dx, 60 + math.sin(t) * 8 + dy)
        right = (94 + dx, 60 - math.sin(t) * 8 + dy)
        leg_l = max(0.0, math.sin(t)) * 1.5
        leg_r = max(0.0, -math.sin(t)) * 1.5
        blush = 70
    elif kind == "dance_indian":
        dx = math.sin(t * 2.0) * 4.0
        dy = -abs(math.sin(t * 2.0)) * 1.0
        hx = math.sin(t * 2.0 + 0.7) * 2.0
        sway = math.sin(t * 2.0) * 7.0
        left = (46 + dx, 44 + math.sin(t) * 5 + dy)
        right = (86 + dx, 68 - math.sin(t) * 5 + dy)
        blush = 75
    elif kind == "dance_sword":
        dx = math.sin(t) * 2.0
        dy = -abs(math.sin(t)) * 1.2
        hx = math.sin(t + 0.5) * 1.5
        sway = math.sin(t * 2.0) * 4.0
        left = (40 + dx, 70 + dy)
        right = (88 + dx, 56 + math.sin(t) * 6 + dy)
        leg_l = 1.0 if frame % 2 == 0 else 0.0
        leg_r = 1.0 if frame % 2 == 1 else 0.0
        blush = 60
    elif kind == "dance_gym":
        dx = math.sin(t * 2.0) * 2.0
        dy = -abs(math.sin(t * 2.0)) * 2.0
        sway = math.sin(t * 2.0) * 4.0
        if frame in (0, 1, 2):
            left = (46 + dx, 40 + dy)
            right = (82 + dx, 40 + dy)
        elif frame == 3:
            left = (40 + dx, 58 + dy)
            right = (82 + dx, 40 + dy)
        else:
            left = (46 + dx, 40 + dy)
            right = (90 + dx, 60 + dy)
        leg_l = 3.0 if frame in (1, 4) else 0.0
        blush = 75
    elif kind == "dance_energetic":
        dx = math.sin(t * 2.0) * 3.0
        dy = -abs(math.sin(t * 2.0)) * 2.2
        hx = math.sin(t * 2.0 + 0.5) * 2.0
        sway = math.sin(t * 4.0) * 7.0
        left = (42 + dx, 48 + math.sin(t) * 12 + dy)
        right = (86 + dx, 48 - math.sin(t) * 12 + dy)
        leg_l = max(0.0, math.sin(t * 2.0)) * 2.0
        leg_r = max(0.0, -math.sin(t * 2.0)) * 2.0
        blush = 85
    elif kind == "dance_pole":
        dx = 2.0 + math.sin(t * 2.0) * 1.5
        dy = -abs(math.sin(t)) * 1.0
        hx = 1.0
        sway = math.sin(t * 2.0) * 4.0
        right = (93.0, 46 + math.sin(t) * 10 + dy)
        left = (42 + dx, 64 - math.sin(t) * 6 + dy)
        leg_l = max(0.0, math.sin(t)) * 3.0
        blush = 60
        pole = True
    elif kind == "emotion_angry":
        dx = math.sin(t * 4.0) * 2.0
        dy = -abs(math.sin(t * 4.0)) * 1.6
        hx = math.sin(t * 4.0 + 0.5) * 2.0
        sway = math.sin(t * 4.0) * 4.0
        left = (70 + dx, 66 + dy)
        right = (58 + dx, 66 + dy)
        leg_l = 2.0 if frame % 2 == 0 else 0.0
        leg_r = 2.0 if frame % 2 == 1 else 0.0
        expr = "angry"
        blush = 130
    elif kind == "emotion_fear":
        dx = -2.0 + math.sin(t * 8.0) * 1.2
        dy = math.sin(t * 8.0) * 0.4
        hx = -2.0 + math.sin(t * 8.0) * 0.6
        hy = 1.0
        sway = math.sin(t * 8.0) * 3.0
        left = (46 + dx, 56 + dy)
        right = (82 + dx, 56 + dy)
        expr = "fear"
        blush = 30
    elif kind == "emotion_cheeky":
        dx = math.sin(t * 2.0) * 1.2
        hx = 2.0
        hy = -1.0
        sway = math.sin(t) * 3.0
        left = (48 + dx, 76 + dy)
        right = (70 + dx, 48 + dy)
        expr = "cheeky"
        blush = 95
    elif kind == "emotion_disgust":
        dx = -2.0
        hx = -4.0
        sway = -2.0
        left = (46 + dx, 78 + dy)
        right = (68 + dx, 48 + dy)
        expr = "disgust"
        blush = 45
    elif kind == "remind_drink":
        dy = -abs(math.sin(t * 2.0)) * 0.8
        hy = -1.0
        sway = 2.0
        left = (48.0, 76.0)
        right = (66 + math.sin(t * 2.0) * 2.0, 50 - math.sin(t * 2.0) * 2.0)
        expr = "drink"
        blush = 80
    elif kind == "remind_toilet":
        dx = math.sin(t * 4.0) * 1.2
        hy = 1.0
        sway = 2.0
        left = (52 + dx, 84.0)
        right = (60 + dx, 80.0)
        leg_l = 2.0 if frame % 2 == 0 else 0.0
        expr = "worried"
        blush = 100
    elif kind == "remind_move":
        dx = math.sin(t * 2.0) * 2.0
        dy = -abs(math.sin(t * 2.0)) * 1.6
        hy = -1.0
        sway = math.sin(t * 2.0) * 5.0
        left = (46 + dx, 38 + dy)
        right = (82 + dx, 38 + dy)
        leg_l = max(0.0, math.sin(t * 2.0)) * 1.5
        leg_r = max(0.0, -math.sin(t * 2.0)) * 1.5
        expr = "happy"
        blush = 80

    if pole:
        draw_pole(c)
    if skin == "a":
        draw_cape(c, dx, dy)
        draw_standing_body(c, dx, dy, leg_l, leg_r, draw_arms=False)
        draw_cape_front(c, dx, dy)
        draw_hair(c, hx, hy, sway)
        draw_face(c, hx, hy, expr, blush)
        draw_action_arms(c, dx, dy, left, right)
    else:
        draw_qipao_body(c, dx, dy, leg_l, leg_r, draw_arms=False)
        draw_qipao_hair(c, hx, hy, sway)
        draw_face(c, hx, hy, expr, blush, style="qipao")
        draw_qipao_ornaments(c, hx, hy)
        draw_fur_shawl(c, dx, dy)
        draw_action_arms(c, dx, dy, left, right, sleeve=QIPAO)

    if kind == "dance_chinese":
        draw_water_sleeve(c, left, -1, math.sin(t * 2.0))
        draw_water_sleeve(c, right, 1, math.sin(t * 2.0))
    elif kind == "dance_sword":
        draw_sword(c, right, -1.2 + math.sin(t) * 1.8)
    elif kind == "dance_gym":
        draw_gym_ribbon(c, right, t * 2.0)
    elif kind == "remind_drink":
        draw_cup(c, right)

    if kind == "emotion_angry":
        draw_anger_marks(c, 64 + hx, 37 + hy)
    elif kind == "emotion_fear":
        draw_sweat(c, 64 + hx, 37 + hy)
    elif kind == "emotion_cheeky":
        draw_sparkles(c, 64 + hx, 37 + hy)
    elif kind == "emotion_disgust":
        draw_stink(c, 64 + hx, 37 + hy)


def draw_maid(c, kind, frame, frames, skin="a"):
    t = frame / float(frames) * math.tau
    breath = math.sin(t)
    qipao = skin != "a"

    if kind == "sleep":
        if qipao:
            draw_qipao_sleeping_body(c, breath)
            draw_qipao_hair(c, -2.0, 10.0, breath * 2.0, sleeping=True)
            draw_face(c, -2.0, 10.0, "sleep", 60, style="qipao")
            draw_qipao_ornaments(c, -2.0, 10.0)
        else:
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
        if qipao:
            # Chin up, quietly proud; one hand lifted, one resting on the hip.
            head_dx = 0.6 + breath * 0.3
            head_dy = -0.6 + breath * 0.5
            expr = "blink" if frame in (6, 7) else "proud"

    c.ellipse(64 + body_dx * 0.3, 120.2, 22, 2.5, (20, 12, 10), 50)
    if qipao:
        if kind == "walk":
            arms = ((47.0, 79.0 + math.sin(t) * 3.0),
                    (81.0, 79.0 - math.sin(t) * 3.0))
        elif kind == "pet":
            arms = ((56.0, 70.0), (72.0, 68.0))
        else:
            arms = ((52.0, 62.0 - breath * 0.8), (77.0, 82.0))
        draw_qipao_body(c, body_dx, body_dy, leg_l, leg_r, draw_arms=False)
        draw_qipao_hair(c, head_dx, head_dy, sway)
        draw_face(c, head_dx, head_dy, expr, blush, style="qipao")
        draw_qipao_ornaments(c, head_dx, head_dy)
        draw_fur_shawl(c, body_dx, body_dy)
        draw_action_arms(c, body_dx, body_dy, arms[0], arms[1], sleeve=QIPAO)
    else:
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


def render_frame(kind, frame, frames, skin="a"):
    c = Canvas(FRAME * SS, SS)
    if kind in ("idle", "walk", "sleep", "pet"):
        draw_maid(c, kind, frame, frames, skin)
    else:
        draw_special(c, kind, frame, frames, skin)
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
    base_specs = [("idle", 8), ("walk", 8), ("sleep", 6), ("pet", 6)]
    action_specs = [
        ("dance_chinese", 6), ("dance_indian", 6), ("dance_sword", 6),
        ("dance_gym", 6), ("dance_energetic", 6), ("dance_pole", 6),
        ("emotion_angry", 6), ("emotion_fear", 6), ("emotion_cheeky", 6),
        ("emotion_disgust", 6), ("emotion_spoiled", 6),
        ("remind_drink", 6), ("remind_toilet", 6), ("remind_move", 6),
    ]
    skins = [("skin_a", "a"), ("skin_b", "b")]
    for skin_dir, skin in skins:
        base_preview = []
        action_preview = []
        for kind, count in base_specs + action_specs:
            outdir = ROOT / "assets" / "frames" / skin_dir / kind
            outdir.mkdir(parents=True, exist_ok=True)
            files = []
            for i in range(count):
                rgba = render_frame(kind, i, count, skin)
                path = outdir / f"frame_{i:02d}.png"
                path.write_bytes(png_bytes(rgba, FRAME, FRAME))
                files.append(path)
                print(f"wrote {path.relative_to(ROOT)}")
            if (kind, count) in base_specs:
                base_preview.append((kind, files))
            else:
                action_preview.append((kind, files))

        (ROOT / "docs").mkdir(exist_ok=True)
        suffix = "" if skin == "a" else f"_{skin_dir}"
        (ROOT / "docs" / f"preview_frames{suffix}.png").write_bytes(
            write_preview(base_preview))
        (ROOT / "docs" / f"preview_actions{suffix}.png").write_bytes(
            write_preview(action_preview))
        print(f"wrote docs/preview_frames{suffix}.png")
        print(f"wrote docs/preview_actions{suffix}.png")

    icon = ico_bytes([(16, draw_maid_icon(16)),
                      (32, draw_maid_icon(32)),
                      (48, draw_maid_icon(48))])
    (ROOT / "assets" / "icon.ico").write_bytes(icon)
    print("wrote assets/icon.ico")


if __name__ == "__main__":
    main()
