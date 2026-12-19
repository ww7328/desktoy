#!/usr/bin/env python3
"""Generate placeholder pet artwork for DeskToy.

Everything is drawn procedurally (no external assets) and written as RGBA PNG
frames.  Frames are rendered at 4x resolution and box-filtered down, which is
enough antialiasing for a 128x128 cartoon pet.

Outputs:
  assets/frames/idle/frame_00.png ...  (8 frames)
  assets/frames/walk/frame_00.png ...  (8 frames)
  assets/frames/sleep/frame_00.png ... (6 frames)
  assets/icon.ico                      (32x32, 32bpp)
  docs/preview_frames.png              (contact sheet for the README)
"""

import math
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FRAME = 128
SS = 4
BODY = (247, 168, 94)
BODY_DARK = (224, 139, 72)
OUTLINE = (92, 58, 38)
CREAM = (255, 233, 205)
EAR_PINK = (244, 158, 162)
EYE = (58, 43, 34)
PINK = (242, 146, 155)
TEAL = (72, 178, 188)
GOLD = (250, 204, 88)


class Canvas:
    """Straight-alpha RGBA float canvas with a few vector primitives."""

    def __init__(self, size):
        self.w = size
        self.h = size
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

    def line(self, x0, y0, x1, y1, width, color, alpha=255):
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
        """Box-filter to out_size with premultiplied accumulation."""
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
    c.line(x, y, x + size, y, w, (150, 150, 210), alpha)
    c.line(x + size, y, x, y + size, w, (150, 150, 210), alpha)
    c.line(x, y + size, x + size, y + size, w, (150, 150, 210), alpha)


def draw_pet(c, kind, frame, frames, dir_=1):
    S = c.w / FRAME  # supersample scale
    def P(v):
        return v * S

    t = frame / float(frames) * math.tau
    breath = math.sin(t)

    if kind == "sleep":
        bob = 0.0
        body_cy = 94.0 + breath * 0.7
        body_rx = 35.0 + breath * 0.7
        body_ry = 22.0 + breath * 0.5
        head_cy = 63.0 + breath * 0.7
        head_r = 28.0
        paw_y = 108.0
        tail_sway = 0.0
        eye_closed = True
        shadow_rx = 37.0
    elif kind == "walk":
        bob = abs(math.sin(t)) * 3.2
        body_cy = 86.0 - bob
        body_rx = 32.0
        body_ry = 27.0
        head_cy = 52.0 - bob
        head_r = 30.0
        paw_y = 106.0 - bob
        tail_sway = math.sin(t * 2.0) * 7.0
        eye_closed = False
        shadow_rx = 31.0
    else:
        bob = breath * 1.8
        body_cy = 86.0 + bob * 0.35
        body_rx = 32.0
        body_ry = 27.0
        head_cy = 52.0 + bob * 0.65
        head_r = 30.0
        paw_y = 106.0 + bob * 0.2
        tail_sway = breath * 6.0
        eye_closed = frame in (6, 7)
        shadow_rx = 31.0

    # Ground shadow (no shadow for sleeping pet? keep a soft one).
    c.ellipse(P(64), P(117), P(shadow_rx), P(5.5), (20, 15, 10), 55 if kind != "sleep" else 42)

    body_dx = 0.0
    head_dx = 0.0
    if kind == "walk":
        body_dx = dir_ * 1.0
        head_dx = dir_ * 2.0

    # Tail behind the body.
    if kind == "sleep":
        pts = [(90.0, 103.0), (101.0, 104.0), (105.0, 96.0), (94.0, 92.0)]
    else:
        pts = [qbez((88.0, 97.0 + body_cy - 86.0),
                    (114.0 + tail_sway, 96.0 + body_cy - 86.0),
                    (103.0 + tail_sway * 0.4, 66.0 + body_cy - 86.0), i / 10.0)
               for i in range(11)]
    for p in pts:
        c.circle(P(p[0]), P(p[1]), P(6.6), OUTLINE, 255)
    for p in pts:
        c.circle(P(p[0]), P(p[1]), P(4.6), BODY, 255)

    # Ears (behind the head).
    ear_y = head_cy
    left_ear = ((38.0 + head_dx, ear_y - 8.0),
                (46.0 + head_dx, ear_y - 33.0),
                (61.0 + head_dx, ear_y - 15.0))
    right_ear = ((90.0 + head_dx, ear_y - 8.0),
                 (82.0 + head_dx, ear_y - 33.0),
                 (67.0 + head_dx, ear_y - 15.0))
    for ear, flip in ((left_ear, False), (right_ear, True)):
        c.triangle(*[(P(x), P(y)) for x, y in ear], OUTLINE, 255)
        cx = sum(p[0] for p in ear) / 3.0
        cy = sum(p[1] for p in ear) / 3.0
        inner = tuple((cx + (x - cx) * 0.68, cy + (y - cy) * 0.68) for x, y in ear)
        c.triangle(*[(P(x), P(y)) for x, y in inner], BODY, 255)
        inner2 = tuple((cx + (x - cx) * 0.42, cy + (y - cy) * 0.42 + 3.0) for x, y in ear)
        c.triangle(*[(P(x), P(y)) for x, y in inner2], EAR_PINK, 235)

    # Body.
    c.ellipse(P(64 + body_dx), P(body_cy), P(body_rx + 2.2), P(body_ry + 2.2), OUTLINE, 255)
    c.ellipse(P(64 + body_dx), P(body_cy), P(body_rx), P(body_ry), BODY, 255)
    c.ellipse(P(64 + body_dx), P(body_cy + 3.0), P(body_rx * 0.56), P(body_ry * 0.75), CREAM, 255)

    # Back paws / feet.
    leg_l = leg_r = 0.0
    if kind == "walk":
        leg_l = max(0.0, math.sin(t)) * 4.0
        leg_r = max(0.0, -math.sin(t)) * 4.0
    for side, lift in ((-1, leg_l), (1, leg_r)):
        fx = 64 + body_dx + side * 15.0
        fy = paw_y - lift
        c.ellipse(P(fx), P(fy + 1.0), P(8.2), P(5.4), OUTLINE, 255)
        c.ellipse(P(fx), P(fy), P(7.0), P(4.5), CREAM, 255)

    # Head.
    c.circle(P(64 + head_dx), P(head_cy), P(head_r + 2.4), OUTLINE, 255)
    c.circle(P(64 + head_dx), P(head_cy), P(head_r), BODY, 255)

    # Cheeks.
    c.ellipse(P(42 + head_dx), P(head_cy + 10.0), P(5.2), P(3.2), PINK, 80)
    c.ellipse(P(86 + head_dx), P(head_cy + 10.0), P(5.2), P(3.2), PINK, 80)

    # Eyes.
    eye_dx = 0.0
    if kind == "idle":
        eye_dx = math.sin(t * 0.5) * 1.4
    for side in (-1, 1):
        ex = 64 + head_dx + side * 13.0 + eye_dx
        ey = head_cy + 2.0
        if eye_closed:
            c.polyline([(P(ex - 4.2), P(ey)), (P(ex), P(ey + 2.2)),
                        (P(ex + 4.2), P(ey))], P(1.9), EYE, 255)
        else:
            c.ellipse(P(ex), P(ey), P(3.6), P(4.5), EYE, 255)
            c.circle(P(ex - 1.2), P(ey - 1.4), P(1.2), (255, 255, 255), 235)

    # Nose + mouth.
    c.triangle((P(60.5 + head_dx), P(head_cy + 9.5)),
               (P(67.5 + head_dx), P(head_cy + 9.5)),
               (P(64.0 + head_dx), P(head_cy + 13.0)), PINK, 255)
    c.polyline([(P(64.0 + head_dx), P(head_cy + 13.0)),
                (P(61.0 + head_dx), P(head_cy + 16.5)),
                (P(57.5 + head_dx), P(head_cy + 15.0))], 1.5, EYE, 210)
    c.polyline([(P(64.0 + head_dx), P(head_cy + 13.0)),
                (P(67.0 + head_dx), P(head_cy + 16.5)),
                (P(70.5 + head_dx), P(head_cy + 15.0))], 1.5, EYE, 210)

    # Whiskers.
    for side in (-1, 1):
        bx = 64 + head_dx + side * 17.0
        by = head_cy + 12.0
        for k in (-1, 0, 1):
            c.line(P(bx), P(by + k * 2.5),
                   P(bx + side * 13.0), P(by + k * 5.0 - 1.0), 1.1, (140, 102, 74), 120)

    # Collar + bell.
    c.line(P(45 + head_dx), P(body_cy - 8.0), P(83 + head_dx), P(body_cy - 8.0), P(5.0), TEAL, 255)
    c.circle(P(64 + head_dx), P(body_cy - 5.0), P(4.6), OUTLINE, 255)
    c.circle(P(64 + head_dx), P(body_cy - 5.0), P(3.6), GOLD, 255)
    c.circle(P(63 + head_dx), P(body_cy - 6.2), P(1.1), (255, 250, 220), 220)

    # Animated Zzz.
    if kind == "sleep":
        for i in range(3):
            prog = ((frame / float(frames)) + i / 3.0) % 1.0
            zx = 86.0 + prog * 12.0
            zy = 46.0 - prog * 30.0
            size = 4.0 + prog * 3.5
            alpha = int(210 * (1.0 - prog))
            draw_z(c, P(zx), P(zy), P(size), alpha)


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
    c = Canvas(FRAME * SS)
    draw_pet(c, kind, frame, frames)
    return c.downsample(FRAME)


def render_icon(size=32):
    c = Canvas(size * 8)
    s = size * 8 / 32.0
    def P(v):
        return v * s
    c.ellipse(P(16), P(29), P(13), P(4), (20, 15, 10), 35)
    for pts in (((7, 16), (8, 2), (15, 11)), ((25, 16), (24, 2), (17, 11))):
        c.triangle(*[(P(x), P(y)) for x, y in pts], OUTLINE, 255)
        cx = sum(p[0] for p in pts) / 3.0
        cy = sum(p[1] for p in pts) / 3.0
        inner = tuple((cx + (x - cx) * 0.6, cy + (y - cy) * 0.6) for x, y in pts)
        c.triangle(*[(P(x), P(y)) for x, y in inner], BODY, 255)
    c.circle(P(16), P(17), P(12.5), OUTLINE, 255)
    c.circle(P(16), P(17), P(11.0), BODY, 255)
    c.circle(P(11.5), P(16), P(2.8), EYE, 255)
    c.circle(P(20.5), P(16), P(2.8), EYE, 255)
    c.circle(P(10.8), P(15.0), P(1.0), (255, 255, 255), 235)
    c.circle(P(19.8), P(15.0), P(1.0), (255, 255, 255), 235)
    c.triangle((P(13.5), P(20)), (P(18.5), P(20)), (P(16), P(22.5)), PINK, 255)
    c.ellipse(P(7.5), P(21), P(2.6), P(1.6), PINK, 80)
    c.ellipse(P(24.5), P(21), P(2.6), P(1.6), PINK, 80)
    return c.downsample(size)


def ico_bytes(images):
    """images: list of (size, rgba). 32bpp BMP entries with alpha."""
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


def write_preview(paths):
    cell = FRAME
    cols = 8
    rows = 3
    sheet = bytearray()
    bg = (246, 244, 240, 255)
    for y in range(cell * rows):
        for x in range(cell * cols):
            sheet.extend(bg)
    for row, (kind, files) in enumerate(paths):
        for col, f in enumerate(files):
            rgba = png_decode(f)
            for y in range(cell):
                for x in range(cell):
                    si = (y * cell + x) * 4
                    a = rgba[si + 3] / 255.0
                    di = ((row * cell + y) * (cell * cols) + col * cell + x) * 4
                    for k in range(3):
                        sheet[di + k] = int(rgba[si + k] * a + bg[k] * (1 - a))
                    sheet[di + 3] = 255
    return png_bytes(bytes(sheet), cell * cols, cell * rows)


def png_decode(path):
    """Tiny PNG decoder for our own 8-bit RGBA frames (filter 0 rows)."""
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
    stride = width * 4
    out = bytearray()
    for y in range(height):
        start = y * (stride + 1)
        if raw[start] != 0:
            raise ValueError("unexpected PNG filter")
        out.extend(raw[start + 1:start + 1 + stride])
    return bytes(out)


def main():
    frame_specs = [("idle", 8), ("walk", 8), ("sleep", 6)]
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

    icon = ico_bytes([(16, render_icon(16)),
                      (32, render_icon(32)),
                      (48, render_icon(48))])
    (ROOT / "assets" / "icon.ico").write_bytes(icon)
    print("wrote assets/icon.ico")

    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "preview_frames.png").write_bytes(write_preview(preview))
    print("wrote docs/preview_frames.png")


if __name__ == "__main__":
    main()
