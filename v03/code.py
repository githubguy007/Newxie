"""Newxie v03. Nine split flaps, one shared animation timeline."""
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
        raise RuntimeError("Display refresh skipped")


STRIDE = 136
SIZE = STRIDE * HALF
# Logical left-to-right positions in board.DISPLAYS.
ORDER = (0, 1, 2, 3, 4, 5, 6, 7, 8)


def load_cards():
    cards = []
    with open("cards.bin", "rb") as file:
        for digit in range(10):
            data = memoryview(file.read(2*SIZE))
            if len(data) != 2*SIZE:
                raise RuntimeError("Incomplete cards.bin")
            rows = tuple(data[i:i+STRIDE] for i in range(0, 2*SIZE, STRIDE))
            cards.append((data[:SIZE], data[SIZE:], rows))
    return cards


def phases(top):
    # Build the projection and light tables once, outside timed flips.
    frames = []
    for height, light in (FALL if top else LAND):
        palette = displayio.Palette(256)
        paint(palette, light)
        palette.make_transparent(0)
        projections = []
        for row in range(height):
            distance = (2*row+1)*HALF // (2*height)
            sy = HALF-1-distance if top else HALF+distance
            dy = HALF-1-row if top else row
            projections.append((dy*STRIDE, (dy+1)*STRIDE, sy))
        frames.append((palette, projections, HALF-height if top else height-1))
    return frames


class Panel:
    def __init__(self, display, card):
        self.display = display
        display.auto_refresh = False
        group = displayio.Group()
        self.face, _ = layer(group, 240, 0)
        self.data = memoryview(self.face)
        if len(self.data) != 2*SIZE:
            raise RuntimeError("Unexpected bitmap stride")
        self.data[:SIZE], self.data[SIZE:] = card[0], card[1]
        self.leaf, _ = layer(group, HALF, 0, True)
        self.grid = group[-1]
        self.dst = memoryview(self.leaf)
        hinges(group)
        display.root_group = group
        refresh(display)
        display.brightness = 1.0

    def draw(self, frame, rows, top):
        palette, projection, edge = frame
        self.grid.pixel_shader = palette
        self.leaf.fill(0)
        dst = self.dst
        for start, end, sy in projection:
            dst[start:end] = rows[sy]
        fill_region(self.leaf, 3, edge, W-3, edge+1, 25 if top else 4)


def flip(panels, cards, first, fall, land):
    old = [cards[(first+i) % 10] for i in range(9)]
    new = [cards[(first+i+1) % 10] for i in range(9)]
    gc.collect()
    start = time.monotonic_ns()
    worst = 0
    for top, frames, sources in ((True, fall, old), (False, land, new)):
        for frame in frames:
            for i, panel in enumerate(panels):
                if frame is frames[0]:
                    panel.grid.y = 0 if top else HALF
                    if top:
                        panel.data[:SIZE] = new[i][0]
                        panel.face.dirty(0, 0, W, HALF)
                panel.draw(frame, sources[i][2], top)
            # Finish this phase across the row before advancing any panel.
            for i, panel in enumerate(panels):
                refresh(panel.display)
                if i == 0:
                    first_done = time.monotonic_ns()
            worst = max(worst, time.monotonic_ns() - first_done)
    for i, panel in enumerate(panels):
        panel.leaf.fill(0)
        panel.data[SIZE:] = new[i][1]
        panel.face.dirty(0, HALF, W, 240)
        refresh(panel.display)
        if i == 0:
            first_done = time.monotonic_ns()
    end = time.monotonic_ns()
    elapsed = (end - start) / 1000000
    frames = len(fall) + len(land) + 1
    print("first %d -> %d | %.1f ms | %.2f row fps | max skew %.1f ms" %
          (first, (first+1)%10, elapsed, frames*1000/elapsed,
           max(worst, end-first_done)/1000000))


def run():
    displays = board.DISPLAYS
    if len(displays) != 9:
        raise RuntimeError("Expected nine displays")
    cards = load_cards()
    fall, land = phases(True), phases(False)
    panels = []
    for i, index in enumerate(ORDER):
        display = displays[index]
        if (display.width, display.height) != (W, 240):
            raise RuntimeError("Expected portrait display")
        panels.append(Panel(display, cards[i+1]))
        print("display %d digit %d rotation %d light %.1f" %
              (index+1, i+1, display.rotation, display.brightness))
    gc.collect()
    print("v03 123456789 | free", gc.mem_free())
    first = 1
    while True:
        time.sleep(6 if first == 1 else 1)
        flip(panels, cards, first, fall, land)
        first = (first+1) % 10


run()
