"""Newxie v02. One rotating leaf on J5, from 0 through 9."""
import gc
import time
import board
import displayio
from bitmaptools import fill_region

W, HALF = 135, 120
# Projected height and illumination as the leaf approaches the viewer,
# passes edge-on, then strikes the stop and rebounds.
FALL = ((118, 100), (113, 102), (102, 104), (84, 100),
        (59, 91), (30, 76), (3, 58))
LAND = ((34, 50), (67, 67), (95, 84), (114, 96),
        (120, 100), (115, 94), (118, 98), (120, 100))


def paint(palette, light):
    for i in range(1, 64):
        # Cool graphite through warm ivory.
        v = (i - 1) * 4 * light // 100
        r = min(255, v + v // 28)
        b = min(255, v * 9 // 10 + min(v, 9))
        palette[i] = (r << 16) | (min(255, v) << 8) | b


def layer(group, height, y, transparent=False):
    bitmap = displayio.Bitmap(W, height, 256)
    palette = displayio.Palette(256)
    paint(palette, 100)
    if transparent:
        palette.make_transparent(0)
    group.append(displayio.TileGrid(bitmap, pixel_shader=palette, y=y))
    return bitmap, palette


def hinges(group):
    pins, palette = layer(group, 22, HALF-11, True)
    for x in (3, W-12):
        fill_region(pins, x, 0, x+9, 22, 1)
        for row, tone in enumerate((9, 22, 38, 27, 17, 9, 5, 3, 12, 6)):
            for offset in (1, 11):
                y = offset + row
                fill_region(pins, x+1, y, x+8, y+1, tone)


def refresh(display):
    if not display.refresh(minimum_frames_per_second=0):
        raise RuntimeError("J5 refresh skipped")


def benchmark(display, face, height):
    start = time.monotonic_ns()
    for n in range(12):
        fill_region(face, 0, 0, W, height, 6 + n % 2)
        refresh(display)
    return (time.monotonic_ns() - start) / 12000000


def turn(display, overlay, source, top):
    leaf, palette = overlay
    dst, src = memoryview(leaf), memoryview(source)
    for height, light in (FALL if top else LAND):
        leaf.fill(0)
        paint(palette, light)
        # Sample each projected row outward from the hinge.
        for row in range(height):
            distance = (2*row+1)*HALF // (2*height)
            sy = HALF-1-distance if top else HALF+distance
            dy = HALF-1-row if top else row
            dst[dy*136:(dy+1)*136] = src[sy*136:(sy+1)*136]
        edge = HALF-height if top else height-1
        fill_region(leaf, 3, edge, W-3, edge+1, 25 if top else 4)
        refresh(display)
    leaf.fill(0)


def copy_rows(face, card, start, end):
    memoryview(face)[start*136:end*136] = memoryview(card)[start*136:end*136]
    face.dirty(0, start, W, end)


def read_card(file, bitmap, digit):
    data = memoryview(bitmap)
    size = 136 * 240
    if len(data) != size:
        raise RuntimeError("Unexpected bitmap stride")
    file.seek(digit * size)
    if file.readinto(data) != size:
        raise RuntimeError("Incomplete cards.bin")


def run():
    display = board.DISPLAYS[4]
    for d in board.DISPLAYS:
        d.auto_refresh = False
        d.brightness = 1.0 if d is display else 0.0
    group = displayio.Group()
    face, _ = layer(group, 240, 0)
    upper = layer(group, HALF, 0, True)
    lower = layer(group, HALF, HALF, True)
    hinges(group)
    current = displayio.Bitmap(W, 240, 256)
    upcoming = displayio.Bitmap(W, 240, 256)
    display.root_group = group
    refresh(display)
    full = benchmark(display, face, 240)
    half = benchmark(display, face, HALF)
    print("v02 J5 | full %.2f ms | half %.2f ms" % (full, half))
    with open("cards.bin", "rb") as file:
        digit = 0
        read_card(file, current, digit)
        copy_rows(face, current, 0, 240)
        refresh(display)
        while True:
            following = (digit + 1) % 10
            read_card(file, upcoming, following)
            gc.collect()
            time.sleep(1)
            start = time.monotonic_ns()
            copy_rows(face, upcoming, 0, HALF)
            turn(display, upper, current, True)
            turn(display, lower, upcoming, False)
            copy_rows(face, upcoming, HALF, 240)
            refresh(display)
            elapsed = (time.monotonic_ns() - start) / 1000000
            print("J5 %d -> %d | %.1f ms" % (digit, following, elapsed))
            current, upcoming = upcoming, current
            digit = following


run()
