"""Newxie v05. Nine split flaps with a travelling release."""
import gc
import time
import board
import displayio
from bitmaptools import fill_region

W, HALF = 135, 120
# Projected heights in pixels, relative light, and perspective in percent.
# Small angular steps at release, a fast pass through horizontal, then impact.
FALL = ((118, 101, 2), (112, 103, 4), (98, 102, 7),
        (75, 93, 10), (40, 74, 12))
LAND = ((8, 46, 12), (60, 63, 10), (104, 88, 6))
REBOUND = ((116, 96, 3),)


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
            cards.append((data[:SIZE], data[SIZE:]))
    return cards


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

    def show(self, frames, digit, release=False):
        for palette, strips, start, end in frames:
            self.grid.pixel_shader = palette
            self.leaf.fill(0)
            self.dst[start:end] = strips[digit]
            refresh(self.display)
            if release:
                time.sleep(0.014)  # Brief hesitation as the latch releases.
                release = False

    def settle(self, card):
        self.leaf.fill(0)
        self.data[SIZE:] = card[1]
        self.face.dirty(0, HALF, W, 240)
        refresh(self.display)

    def flip(self, old, cards, fall, land, rebound):
        new = (old+1) % 10
        card = cards[new]
        self.data[:SIZE] = card[0]
        self.face.dirty(0, 0, W, HALF)
        self.grid.y = 0
        self.show(fall, old, release=True)
        self.grid.y = HALF
        self.show(land, new)
        self.settle(card)
        self.show(rebound, new)
        self.leaf.fill(0)
        refresh(self.display)


def cache(cards, phases, top):
    # Store only the visible rows. The card behind the rotating leaf stays
    # at full brightness. Project from the hinge toward the approaching lip.
    frames = []
    for height, light, depth in phases:
        palette = displayio.Palette(256)
        paint(palette, light)
        palette.make_transparent(0)
        projection = []
        for row in range(height):
            t = (row+0.5)/height
            distance = min(HALF-1, int(HALF*t/(1+depth*0.01*(1-t))))
            sy = HALF-1-distance if top else distance
            dy = height-1-row if top else row
            projection.append((dy*STRIDE, sy*STRIDE))
        strips = []
        edge = 0 if top else (height-1)*STRIDE
        rim = bytes([25 if top else 3])*(W-8)
        for card in cards:
            source = card[0 if top else 1]
            strip = bytearray(height*STRIDE)
            for dst, src in projection:
                strip[dst:dst+STRIDE] = source[src:src+STRIDE]
            strip[edge+4:edge+W-4] = rim
            strips.append(strip)
        offset = SIZE-height*STRIDE if top else 0
        frames.append((palette, strips, offset, offset+height*STRIDE))
        gc.collect()
    return frames


def run():
    displays = board.DISPLAYS
    if len(displays) != 9:
        raise RuntimeError("Expected nine displays")
    cards = load_cards()
    panels = []
    for i, index in enumerate(ORDER):
        display = displays[index]
        if (display.width, display.height) != (W, 240):
            raise RuntimeError("Expected portrait display")
        panels.append(Panel(display, cards[i+1]))
        print("display %d digit %d rotation %d light %.1f" %
              (index+1, i+1, display.rotation, display.brightness))
    gc.collect()
    print("v05 123456789 | preparing frames")
    fall = cache(cards, FALL, True)
    land = cache(cards, LAND, False)
    rebound = cache(cards, REBOUND, False)
    print("cache ready | free", gc.mem_free())
    first = 1
    while True:
        time.sleep(2 if first == 1 else 1)
        gc.collect()
        start = time.monotonic_ns()
        last = start
        timings = []
        for i, panel in enumerate(panels):
            panel.flip((first+i)%10, cards, fall, land, rebound)
            now = time.monotonic_ns()
            timings.append((now-last)//1000000)
            last = now
        print("first %d | sweep %.1f ms | panel ms" %
              (first, (last-start)/1000000), timings)
        first = (first+1) % 10


run()
