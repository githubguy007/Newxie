"""Newxie v07. Eastern time clock, synchronized over USB."""
import gc
import time
import board
import rtc
import usb_cdc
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
    def __init__(self, display, moving):
        self.display = display
        display.auto_refresh = False
        group = displayio.Group()
        self.face, _ = layer(group, 240, 0)
        self.data = memoryview(self.face)
        if len(self.data) != 2*SIZE:
            raise RuntimeError("Unexpected bitmap stride")
        if moving:
            self.leaf, _ = layer(group, HALF, 0, True)
            self.grid = group[-1]
            self.dst = memoryview(self.leaf)
        hinges(group)
        display.root_group = group
        display.brightness = 0.0

    def set_card(self, value, cards, symbols):
        if value < 10:
            self.data[:SIZE], self.data[SIZE:] = cards[value]
        else:
            symbols.seek((value-10)*2*SIZE)
            if symbols.readinto(self.data) != 2*SIZE:
                raise RuntimeError("Incomplete symbols.bin")
        self.face.dirty()
        refresh(self.display)
        self.display.brightness = 1.0

    def draw(self, frame, digit):
        palette, strips, start, end = frame
        self.grid.pixel_shader = palette
        self.leaf.fill(0)
        self.dst[start:end] = strips[digit]
        refresh(self.display)


def flip_together(panels, active, old, new, cards, motion):
    # Refresh every moving digit at this angle before advancing the hinge.
    fall, land, rebound = motion
    for i in active:
        panel = panels[i]
        panel.data[:SIZE] = cards[new[i]][0]
        panel.face.dirty(0, 0, W, HALF)
        panel.grid.y = 0
    for frame in fall:
        for i in active:
            panels[i].draw(frame, old[i])
            if frame is fall[0] and i == active[0]:
                first = time.monotonic_ns()
        if frame is fall[0]:
            spread = (time.monotonic_ns()-first)//1000000
            if len(active) == 1:
                time.sleep(0.014)
    for i in active:
        panels[i].grid.y = HALF
    for frame in land:
        for i in active:
            panels[i].draw(frame, new[i])
    for i in active:
        panel = panels[i]
        panel.leaf.fill(0)
        panel.data[SIZE:] = cards[new[i]][1]
        panel.face.dirty(0, HALF, W, 240)
        refresh(panel.display)
    for frame in rebound:
        for i in active:
            panels[i].draw(frame, new[i])
    if rebound:
        for i in active:
            panels[i].leaf.fill(0)
            refresh(panels[i].display)
    return spread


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


# RTC stays in UTC. Apply current US rules using the standard-time date.
def eastern(utc):
    standard = time.localtime(utc - 5*3600)
    month, day, hour = standard[1:4]
    sunday = day - (standard[6]+1) % 7
    dst = 3 < month < 11
    if month == 3:
        dst = sunday >= 15 or (sunday >= 8 and (day != sunday or hour >= 2))
    elif month == 11:
        dst = sunday < 1 or (day == sunday and day <= 7 and hour < 1)
    return time.localtime(utc - 4*3600) if dst else standard


def layout(utc):
    if time.localtime(utc)[0] < 2026:
        return (13, 13, 10, 13, 13, 10, 13, 13, 13)
    hour, minute, second = eastern(utc)[3:6]
    h = hour % 12 or 12
    return (h//10, h%10, 10, minute//10, minute%10, 10,
            second//10, second%10, 11 if hour < 12 else 12)


def sync_usb(port, pending):
    if port is None or not port.in_waiting:
        return False
    changed = False
    for char in port.read(min(128, port.in_waiting)):
        if char == 10:
            try:
                fields = bytes(pending).decode().strip().split()
                if len(fields) == 7 and fields[0] == "UTC":
                    values = tuple(int(x) for x in fields[1:])
                    if 2026 <= values[0] <= 2099:
                        rtc.RTC().datetime = time.struct_time(values + (0, -1, -1))
                        print("UTC accepted", values)
                        changed = True
            except (ValueError, OverflowError):
                print("Bad UTC input")
            pending.clear()
        elif len(pending) < 48:
            pending.append(char)
        else:
            pending.clear()
    return changed


def run():
    if len(board.DISPLAYS) != 9:
        raise RuntimeError("Expected nine displays")
    cards = load_cards()
    panels = []
    for i in ORDER:
        display = board.DISPLAYS[i]
        if (display.width, display.height) != (W, 240):
            raise RuntimeError("Expected portrait display")
        panels.append(Panel(display, i not in (2, 5, 8)))
    symbols = open("symbols.bin", "rb")
    shown = layout(time.time())
    for i, panel in enumerate(panels):
        panel.set_card(shown[i], cards, symbols)
    print("v07 preparing frames")
    fall = cache(cards, FALL, True)
    land = cache(cards, LAND, False)
    rebound = cache(cards, REBOUND, False)
    # Fewer intermediate angles on big carries keep the stroke brisk.
    motions = (None, (fall, land, rebound),
               (fall[1::2] + fall[4:], land[1:], rebound),
               (fall[1::2] + fall[4:], land[1:], ()),
               (fall[1::2], land[1:2], ()))
    print("v07 ready | free", gc.mem_free())
    pending = []
    last = None
    while True:
        synced = sync_usb(usb_cdc.console, pending)
        now = time.time()
        if now == last and not synced:
            time.sleep(0.01)
            continue
        target = layout(now)
        animate = last is not None and now == last+1 and not synced
        last = now
        changed = [i for i in ORDER if shown[i] != target[i]]
        if not changed:
            continue
        # Start with the seconds units that trigger the carry.
        active = [i for i in (7, 6, 4, 3, 1, 0)
                  if animate and i in changed and shown[i] < 10 and target[i] < 10]
        start = time.monotonic_ns()
        spread = 0
        if active:
            motion = motions[min(len(active), 4)]
            spread = flip_together(panels, active, shown, target, cards, motion)
        for i in changed:
            if i not in active:
                panels[i].set_card(target[i], cards, symbols)
        shown = target
        elapsed = (time.monotonic_ns()-start)//1000000
        if usb_cdc.console and usb_cdc.console.connected:
            print("clock", "".join("0123456789:AP-"[n] for n in shown),
                  "changed", changed, elapsed, "ms | release spread", spread, "ms")
        if target[7] == 0:
            gc.collect()


run()
