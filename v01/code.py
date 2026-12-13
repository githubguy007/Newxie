"""Newxie Nine v01. Standalone CircuitPython display diagnostic."""
import time
import board
import displayio
from bitmaptools import fill_region

W, H = 135, 240
# Five columns, seven rows, one mask per row.
DIGITS = (
    (4, 12, 4, 4, 4, 4, 14),
    (14, 17, 1, 2, 4, 8, 31),
    (30, 1, 1, 14, 1, 1, 30),
    (2, 6, 10, 18, 31, 2, 2),
    (31, 16, 16, 30, 1, 1, 30),
    (6, 8, 16, 30, 17, 17, 14),
    (31, 1, 2, 4, 8, 8, 8),
    (14, 17, 17, 14, 17, 17, 14),
    (14, 17, 17, 15, 1, 2, 12),
)
COLORS = (0x07101A, 0xFFFFFF, 0xFF0000, 0x00FF00, 0x0000FF,
          0xFFB432, 0x19334B, 0x356582)


def card(bitmap, index):
    bitmap.fill(1)
    fill_region(bitmap, 2, 2, W-2, H-2, 0)
    for row in range(13):
        fill_region(bitmap, 67-row, 9+row, 68+row, 10+row, 5)
    fill_region(bitmap, 64, 22, 71, 32, 5)
    for row, mask in enumerate(DIGITS[index]):
        for col in range(5):
            if mask & (16 >> col):
                x, y = 15 + col*21, 46 + row*21
                fill_region(bitmap, x, y, x+21, y+21, 1)
    # The center seam marks the future hinge.
    fill_region(bitmap, 2, 119, W-2, 121, 6)
    for col in range(3):
        x = 12 + col*38
        fill_region(bitmap, x, 209, x+35, 227, 2+col)


def refresh(display):
    if not display.refresh(minimum_frames_per_second=0):
        raise RuntimeError("Display refresh skipped")


def sweep(displays, buffers, count):
    start = time.monotonic_ns()
    for step in range(count):
        for display, bitmap in zip(displays, buffers):
            bitmap.fill(6)
            x = step * (W-15) // (count-1)
            fill_region(bitmap, x, 0, x+15, H, 7)
            refresh(display)
    return (time.monotonic_ns() - start) / 1000000 / count


def run():
    displays = board.DISPLAYS
    if len(displays) != 9:
        raise RuntimeError("Expected nine displays")
    palette = displayio.Palette(len(COLORS))
    for i, color in enumerate(COLORS):
        palette[i] = color
    buffers = []
    for i, display in enumerate(displays):
        print("J%d: %dx%d rotation %d" %
              (i+1, display.width, display.height, display.rotation))
        if (display.width, display.height) != (W, H):
            raise RuntimeError("Expected portrait displays")
        display.auto_refresh = False
        display.brightness = 1.0
        bitmap = displayio.Bitmap(W, H, len(COLORS))
        buffers.append(bitmap)
        group = displayio.Group()
        group.append(displayio.TileGrid(bitmap, pixel_shader=palette))
        display.root_group = group
        card(bitmap, i)
        refresh(display)
    while True:
        print("Newxie v01 | check 1-9, arrows up, RGB left to right")
        time.sleep(8)
        for i, display in enumerate(displays):
            for color in (2, 3, 4):
                buffers[i].fill(color)
                refresh(display)
                time.sleep(0.35)
            card(buffers[i], i)
            refresh(display)
        one = sweep(displays[:1], buffers[:1], 30)
        all_nine = sweep(displays, buffers, 20)
        print("Full redraw incl. drawing | J1 %.2f ms | nine %.2f ms (%.2f sets/s)"
              % (one, all_nine, 1000/all_nine))
        for i, display in enumerate(displays):
            card(buffers[i], i)
            refresh(display)


run()
