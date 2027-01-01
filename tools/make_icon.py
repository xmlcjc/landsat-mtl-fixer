# -*- coding: utf-8 -*-
"""生成打包用应用图标 build/app.ico（深蓝圆角底 + 白色对勾），纯标准库实现。

用法：
    python tools/make_icon.py [输出路径]
默认输出到项目根目录的 build/app.ico。
"""

from __future__ import annotations

import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BG = (0x22, 0x38, 0x4F)
BORDER = (0x2F, 0x6F, 0xB2)
FG = (0xFF, 0xFF, 0xFF)


def sample(size: float, x: float, y: float) -> tuple[int, int, int, int]:
    """返回 (r, g, b, a)：圆角方块底色、描边与对勾。"""
    radius = size * 0.22
    cx = min(max(x, radius), size - radius)
    cy = min(max(y, radius), size - radius)
    dist = math.hypot(x - cx, y - cy)
    if dist > radius:
        return (0, 0, 0, 0)
    if dist > radius - max(1.0, size * 0.06):
        return BORDER + (255,)
    p1 = (size * 0.26, size * 0.52)
    p2 = (size * 0.43, size * 0.69)
    p3 = (size * 0.76, size * 0.33)
    thickness = max(1.2, size * 0.11)

    def seg_dist(px: float, py: float, a: tuple[float, float],
                 b: tuple[float, float]) -> float:
        ax, ay = a
        bx, by = b
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy
        u = 0.0 if l2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
        return math.hypot(px - (ax + u * dx), py - (ay + u * dy))

    if min(seg_dist(x, y, p1, p2), seg_dist(x, y, p2, p3)) <= thickness / 2:
        return FG + (255,)
    return BG + (255,)


def render(size: int, supersample: int = 4) -> list[list[tuple[int, int, int, int]]]:
    """超采样渲染，返回逐行 RGBA。"""
    rows = []
    for py in range(size):
        row = []
        for px in range(size):
            r = g = b = a = 0
            for sy in range(supersample):
                for sx in range(supersample):
                    x = px + (sx + 0.5) / supersample
                    y = py + (sy + 0.5) / supersample
                    cr, cg, cb, ca = sample(size, x, y)
                    r += cr * ca
                    g += cg * ca
                    b += cb * ca
                    a += ca
            total = supersample * supersample
            if a == 0:
                row.append((0, 0, 0, 0))
            else:
                row.append((round(r / a), round(g / a), round(b / a), round(a / total)))
        rows.append(row)
    return rows


def bmp_entry(size: int, rows: list[list[tuple[int, int, int, int]]]) -> bytes:
    """生成 ICO 内嵌的 32 位 BMP（含 AND 掩码）。"""
    header = struct.pack("<IiiHHIIiiII", 40, size, size * 2, 1, 32, 0,
                         size * size * 4, 0, 0, 0, 0)
    xor = bytearray()
    for y in range(size - 1, -1, -1):
        for (r, g, b, a) in rows[y]:
            xor += bytes((b, g, r, a))
    mask_row_bytes = ((size + 31) // 32) * 4
    mask = bytearray()
    for y in range(size - 1, -1, -1):
        bits = bytearray(mask_row_bytes)
        for x, (_r, _g, _b, a) in enumerate(rows[y]):
            if a < 128:
                bits[x // 8] |= 0x80 >> (x % 8)
        mask += bits
    return header + bytes(xor) + bytes(mask)


def build_icon(sizes: tuple[int, ...] = (16, 24, 32, 48)) -> bytes:
    images = [(s, bmp_entry(s, render(s))) for s in sizes]
    header = struct.pack("<HHH", 0, 1, len(images))
    offset = 6 + 16 * len(images)
    entries = bytearray()
    data = bytearray()
    for s, img in images:
        entries += struct.pack("<BBBBHHII", s, s, 0, 0, 1, 32, len(img), offset)
        data += img
        offset += len(img)
    return header + bytes(entries) + bytes(data)


def main(argv: list[str]) -> int:
    out = Path(argv[1]) if len(argv) > 1 else ROOT / "build" / "app.ico"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(build_icon())
    print(f"已生成 {out}（{out.stat().st_size} 字节）")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
