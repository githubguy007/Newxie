"""Newxie v22. Local time clock, NTP and USB sync."""
import board

# Soft reloads skip boot.py. Keep every panel dark until its first refresh.
for screen in board.DISPLAYS:
    screen.brightness = 0.0
    screen.auto_refresh = False

import gc
import os
import time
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


THEMES = ("imperial", "rebel", "freighter", "nixie", "in14", "arcade")
colors = None


# Keep these IDs stable even if the touch cycle is reordered.
THEME_IDS = {"imperial": 1, "rebel": 2, "freighter": 3, "nixie": 4, "arcade": 5, "in14": 6}
MARK = b"NXCLK1"


def saved_theme():
    try:
        import microcontroller
        record = bytes(microcontroller.nvm[:8])
        if record[:6] == MARK and record[6] ^ record[7] == 255:
            for index, name in enumerate(THEMES):
                if THEME_IDS[name] == record[6]:
                    print("Restoring", name)
                    return index
    except Exception as exc:
        print("Theme memory unavailable", type(exc).__name__)
    return 0


def remember(name):
    try:
        import microcontroller
        memory = microcontroller.nvm
        old = bytes(memory[:8])
        key = THEME_IDS[name]
        record = MARK + bytes((key, 255-key))
        if old == record:
            return
        if old[:6] != MARK and old not in (bytes(8), b"\xff"*8):
            print("Theme memory occupied")
            return
        memory[:8] = record
        if bytes(memory[:8]) != record:
            raise OSError("Theme write verification failed")
        print("Saved theme", name)
    except Exception as exc:
        print("Theme save unavailable", type(exc).__name__)


def paint(palette, light):
    if colors:
        for i in range(len(colors)//3):
            r, g, b = colors[3*i:3*i+3]
            palette[i] = ((min(255,r*light//100)<<16) |
                          (min(255,g*light//100)<<8) | min(255,b*light//100))
        return
    # Amber lamp surround, lens, core, and the red registration mark.
    for i, rgb in enumerate(((108,54,14),(227,130,34),(255,203,104),(183,54,35))):
        r,g,b = rgb
        palette[64+i] = (min(255,r*light//100)<<16) | ((g*light//100)<<8) | (b*light//100)
    for i in range(1, 64):
        # Cool graphite through warm ivory.
        v = (i - 1) * 4 * light // 100
        r = min(255, v + v // 28)
        b = min(255, v * 83 // 100 + min(v, 11))
        palette[i] = (r << 16) | (min(255, v*97//100) << 8) | b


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


class PackedTheme:
    def __init__(self, name):
        global colors
        self.file = open(name + ".pak", "rb")
        colors = self.file.read(self.file.read(1)[0]*3)
        self.parts = []
        for i in range(18 if name == "in14" else 14):
            a, b = self.file.read(2)
            length = a*256+b
            self.parts.append((self.file.tell(), length))
            self.file.seek(self.file.tell()+length)

    def read(self, index):
        import zlib
        offset, length = self.parts[index]
        self.file.seek(offset)
        data = zlib.decompress(self.file.read(length))
        if len(data) != 2*SIZE:
            raise ValueError("Bad card size")
        return memoryview(data)

    def digits(self):
        cards = []
        for i in range(10):
            data = self.read(i)
            cards.append((data[:SIZE], data[SIZE:]))
            gc.collect()
        return cards

    def close(self):
        self.file.close()


class Touch:
    def __init__(self):
        self.pad = None
        self.armed = False
        self.tap = None
        self.zone_next = False
        self.double = False
        self.since = None
        self.check = 0
        try:
            import adafruit_mpr121
            self.pad = adafruit_mpr121.MPR121(board.I2C())
            print("MPR121 online", self.pad.touched())
        except Exception as exc:
            print("Touch unavailable", type(exc).__name__)

    def held(self):
        self.zone_next = False
        self.double = False
        now = time.monotonic()
        if self.pad is None or now < self.check:
            return False
        self.check = now + 0.04
        try:
            mask = self.pad.touched() & 0xfff
        except OSError:
            self.since = None
            self.tap = None
            self.check = now + 2
            return False
        if not mask:
            if self.armed and self.since is not None:
                # Require two short releases on the same single electrode.
                duration = now - self.since
                if 0.035 <= duration <= 0.35 and not (self.mask & (self.mask-1)):
                    if (self.tap and self.mask == self.tap[0] and
                            0.035 <= self.since-self.tap[1] <= 0.40):
                        self.double = True
                        self.tap = None
                    else:
                        self.tap = (self.mask, now)
                else:
                    self.tap = None
            self.since = None
            self.armed = True
        elif self.armed:
            if self.since is None or mask != self.mask:
                self.mask = mask
                self.since = now
            elif mask & (mask-1):
                # Require exactly two separated pads to avoid finger overlap.
                rest = mask & (mask-1)
                if not (rest & (rest-1)) and not (mask & (mask >> 1)) and now-self.since >= 2:
                    self.armed = False
                    self.tap = None
                    self.zone_next = True
            elif now - self.since >= 1:
                self.armed = False
                self.tap = None
                return True
        return False


class Panel:
    def __init__(self, display, moving, flat=False):
        self.display = display
        display.auto_refresh = False
        group = displayio.Group()
        self.face, self.ink = layer(group, 240, 0)
        self.face_grid = group[-1]
        self.data = memoryview(self.face)
        if len(self.data) != 2*SIZE:
            raise RuntimeError("Unexpected bitmap stride")
        if moving:
            # A narrow copy of the stationary card sits behind the live edge.
            self.shade, shade_ink = layer(group, 16, 0, True)
            paint(shade_ink, 52)
            self.shadow = group[-1]
            self.band = memoryview(self.shade)
            self.leaf, _ = layer(group, HALF, 0, True)
            self.grid = group[-1]
            self.dst = memoryview(self.leaf)
        if not flat:
            hinges(group)
        display.root_group = group
        display.brightness = 0.0

    def set_card(self, value, cards, symbols):
        if value < 10:
            self.data[:SIZE], self.data[SIZE:] = cards[value]
        elif isinstance(symbols, PackedTheme):
            self.data[:] = symbols.read(value)
        else:
            symbols.seek((value-10)*2*SIZE)
            if symbols.readinto(self.data) != 2*SIZE:
                raise RuntimeError("Incomplete symbols.bin")
        self.face.dirty()
        refresh(self.display)
        self.display.brightness = 1.0

    def draw(self, frame, digit, lift=0):
        palette, strips, start, end, width = frame
        top = self.grid.y == 0
        # The upper edge reveals the new card. The lower edge shades the
        # previous digit until impact. Never cross the central hinge.
        edge = start//STRIDE if top else end//STRIDE-lift
        if top:
            y = max(0, edge-width)
            rows = edge-y
        else:
            y = HALF+edge
            rows = min(width, HALF-edge)
        self.shadow.y = y
        self.shade.fill(0)
        self.band[:rows*STRIDE] = self.data[y*STRIDE:(y+rows)*STRIDE]
        self.grid.pixel_shader = palette
        self.leaf.fill(0)
        self.dst[start:end] = strips[digit]
        if lift:
            fill_region(self.leaf, 0, edge, W, end//STRIDE, 0)
            fill_region(self.leaf, 4, edge-1, W-4, edge, 4)
        refresh(self.display)


def stroke(panel, old, new, card, motion, single):
    # Yield after each refresh so a neighbouring flap can move independently.
    fall, land, rebound = motion
    panel.data[:SIZE] = card[0]
    panel.face.dirty(0, 0, W, HALF)
    panel.grid.y = 0
    for frame in fall:
        panel.draw(frame, old)
        if single and frame is fall[0]:
            time.sleep(0.014)
        yield
    panel.grid.y = HALF
    for frame in land:
        panel.draw(frame, new)
        yield
    panel.leaf.fill(0)
    panel.shade.fill(0)
    panel.data[SIZE:] = card[1]
    panel.face.dirty(0, HALF, W, 240)
    refresh(panel.display)
    yield
    for frame in rebound:
        # Vary the travel by up to two pixels without caching more frames.
        panel.draw(frame, new, (old+new+new//4)%3)
        yield
    if rebound:
        panel.leaf.fill(0)
        panel.shade.fill(0)
        refresh(panel.display)
        yield


def carry(panels, active, old, new, cards, motion):
    # Release the next latch near the hinge crossing. Only two flaps
    # share refresh time, even when all six digits roll over.
    fall, land, rebound = motion
    steps = len(fall) + len(land) + 1 + 2*len(rebound)
    gap = (steps+1)//2
    jobs = [stroke(panels[i], old[i], new[i], cards[new[i]], motion,
                   len(active) == 1) for i in active]
    releases = []
    for tick in range(steps + gap*(len(jobs)-1)):
        for j, job in enumerate(jobs):
            phase = tick - j*gap
            if 0 <= phase < steps:
                next(job)
                if phase == 0:
                    if not releases:
                        first = time.monotonic_ns()
                    releases.append((time.monotonic_ns()-first)//1000000)
    return releases


def cache(cards, phases, top):
    # Project from the hinge toward the approaching lip.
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
        rim = bytes([30 if top else 3])*(W-8)
        bevel = bytes([14 if top else 8])*(W-8)
        inner = edge + (STRIDE if top else -STRIDE)
        for card in cards:
            source = card[0 if top else 1]
            strip = bytearray(height*STRIDE)
            for dst, src in projection:
                strip[dst:dst+STRIDE] = source[src:src+STRIDE]
            strip[edge+4:edge+W-4] = rim
            strip[inner+4:inner+W-4] = bevel
            strips.append(strip)
        offset = SIZE-height*STRIDE if top else 0
        width = min(16, 2 + depth * (1 if top else 2))
        frames.append((palette, strips, offset, offset+height*STRIDE, width))
        gc.collect()
    return frames


DIGESTS = {'rebel': b'\x7f\xf5\xb8\\\xe7`\xaf9\x88s\x01v\x8dAM=\x94\xc34\x04\xb8\xc5\xa2\xb9\x06\xa3\xdc\xaaF8\xf2q', 'imperial': b's\xa2\xa7\n\xb6\xc4:\xb6"N\xc7\x1b+\xd8\x8c_\xec\x01\xdc\xbc\x95\x15\xc0nk\x11s]\xc7?\xf9\xf4', 'freighter': b'\x16\xd6\xf3\x9e\xf9\xadL|\xa0\xf3\xcf\xabT\x82\xbb\x04\xd4\x8e\xce\xe1\x08\xd3\x03\xf8\x81%\x9d\x03\xc8\xfd<]'}

def mount_sd():
    card = None
    try:
        import sdioio
        import storage
        card = sdioio.SDCard(clock=board.SD_CLK, command=board.SD_CMD,
                             data=(board.SD_D0,),
                             frequency=10000000)
        storage.mount(storage.VfsFat(card), "/sd", readonly=True)
        print("SD mounted", card.width, "bits", card.frequency, "Hz")
        print("SD bank size", os.stat("/sd/NEWXIE14/imperial.bin")[6])
        return card
    except Exception as exc:
        print("SD unavailable", type(exc).__name__, str(exc))
        try:
            storage.umount("/sd")
        except Exception:
            pass
        if card is not None:
            card.deinit()
        return None


def read_bank(name):
    import hashlib
    digest = hashlib.new("sha256")
    groups = []
    with open("/sd/NEWXIE14/" + name + ".bin", "rb") as file:
        for phases, top in ((FALL, True), (LAND, False), (REBOUND, False)):
            frames = []
            for height, light, depth in phases:
                palette = displayio.Palette(256)
                paint(palette, light)
                palette.make_transparent(0)
                size = height*STRIDE
                strips = []
                for digit in range(10):
                    data = bytearray(size)
                    if file.readinto(data) != size:
                        raise ValueError("short bank")
                    digest.update(data)
                    strips.append(data)
                offset = SIZE-size if top else 0
                width = min(16, 2 + depth*(1 if top else 2))
                frames.append((palette, strips, offset, offset+size, width))
                gc.collect()
            groups.append(frames)
        if file.read(1) or digest.digest() != DIGESTS[name]:
            raise ValueError("wrong bank")
    return groups


def prepare(name, cards, use_sd):
    start = time.monotonic_ns()
    if use_sd:
        try:
            groups = read_bank(name)
            print("frames SD", name, (time.monotonic_ns()-start)//1000000, "ms")
            return groups
        except Exception as exc:
            print("SD fallback", type(exc).__name__, str(exc))
        gc.collect()
    start = time.monotonic_ns()
    groups = (cache(cards, FALL, True), cache(cards, LAND, False),
              cache(cards, REBOUND, False))
    print("frames CPU", name, (time.monotonic_ns()-start)//1000000, "ms")
    return groups


# RTC stays in UTC. Apply current US rules using the standard-time date.
# Append only. Indices are stored separately from the theme in NVM.
ZONES = (("EASTERN", -5, True), ("CENTRAL", -6, True),
         ("MOUNTAIN", -7, True), ("PACIFIC", -8, True),
         ("ALASKA", -9, True), ("HAWAII", -10, False),
         ("ARIZONA", -7, False), ("UTC", 0, False))
ZONE_MARK = b"NXTZ01"
zone = 0


def saved_zone():
    try:
        import microcontroller
        record = bytes(microcontroller.nvm[8:16])
        if (record[:6] == ZONE_MARK and record[6] ^ record[7] == 255
                and record[6] < len(ZONES)):
            return record[6]
    except Exception as exc:
        print("Timezone memory unavailable", type(exc).__name__)
    return 0


def set_zone(index):
    global zone
    zone = index
    print("Timezone", ZONES[index][0])
    try:
        import microcontroller
        memory = microcontroller.nvm
        old = bytes(memory[8:16])
        record = ZONE_MARK + bytes((index, 255-index))
        if old == record:
            return
        if old[:6] != ZONE_MARK and old not in (bytes(8), b"\xff"*8):
            print("Timezone temporary, memory occupied")
            return
        memory[8:16] = record
        if bytes(memory[8:16]) != record:
            raise OSError("Timezone verification failed")
        print("Timezone saved")
    except Exception as exc:
        print("Timezone temporary", type(exc).__name__)


def local_clock(utc):
    _, offset, observes_dst = ZONES[zone]
    standard = time.localtime(utc + offset*3600)
    if not observes_dst:
        return standard
    month, day, hour = standard[1:4]
    sunday = day - (standard[6]+1) % 7
    dst = 3 < month < 11
    if month == 3:
        dst = sunday >= 15 or (sunday >= 8 and (day != sunday or hour >= 2))
    elif month == 11:
        dst = sunday < 1 or (day == sunday and day <= 7 and hour < 1)
    return time.localtime(utc + (offset+1)*3600) if dst else standard


LABELS = tuple("0123456789:AP-") + ("Н", "У", "Д", "В")


def layout(utc, in14=False):
    if time.localtime(utc)[0] < 2026:
        return (13, 13, 10, 13, 13, 10, 13, 13, 13)
    hour, minute, second = local_clock(utc)[3:6]
    if in14:
        h = hour
        # Local night, morning, day and evening.
        label = 14 if hour < 4 or hour >= 22 else 15 if hour < 12 else 16 if hour < 18 else 17
    else:
        h = hour % 12 or 12
        label = 11 if hour < 12 else 12
    return (h//10, h%10, 10, minute//10, minute%10, 10,
            second//10, second%10, label)


def sync_usb(port, pending):
    if port is None or not port.in_waiting:
        return False
    changed = False
    for char in port.read(min(128, port.in_waiting)):
        if char == 10:
            try:
                fields = bytes(pending).decode().strip().split()
                if fields == ["TZ"]:
                    print("Timezone", ZONES[zone][0])
                elif len(fields) == 2 and fields[0] == "TZ":
                    for i, entry in enumerate(ZONES):
                        if fields[1].upper() == entry[0]:
                            set_zone(i)
                            changed = True
                            break
                    else:
                        print("Unknown timezone")
                if fields == ["EXERCISE"]:
                    pending.clear()
                    return "exercise"
                if fields == ["CPU_THEME"]:
                    pending.clear()
                    return "cpu"
                if fields == ["NEXT_THEME"]:
                    pending.clear()
                    return "next"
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


class StatusLight:
    # Dark inner rim, bevel, colored lens and a small reflection.
    colors = {"red": (0x671415, 0xEE4332, 0xFF8870),
              "amber": (0x75400B, 0xF6A21A, 0xFFDA76),
              "green": (0x0A5230, 0x27CC72, 0x82EFAC)}

    def __init__(self, display):
        self.display = display
        self.state = None
        lens = displayio.Bitmap(17, 17, 8)
        self.palette = displayio.Palette(8)
        self.palette.make_transparent(0)
        self.palette[1] = 0x060708
        self.palette[2] = 0x575A5B
        self.palette[3] = 0x121416
        self.palette[7] = 0xFFF8E2
        for y in range(-8, 9):
            for x in range(-8, 9):
                r = x*x + y*y
                if r > 64:
                    continue
                tone = 2 if y > 1 else 3
                if r <= 49:
                    tone = 1
                if r <= 32:
                    tone = 4 if r > 21 else 5
                if (x+1)**2 + (y+1)**2 <= 8:
                    tone = 6
                if (x+2)**2 + (y+2)**2 <= 1:
                    tone = 7
                lens[x+8, y+8] = tone
        display.root_group.append(displayio.TileGrid(
            lens, pixel_shader=self.palette, x=59, y=199))

    def show(self, state):
        if state == self.state:
            return
        for i, color in enumerate(self.colors[state]):
            self.palette[i+4] = color
        refresh(self.display)
        self.state = state
        print("J9 light", state)


class NetworkClock:
    def __init__(self, light):
        self.light = light
        self.radio = None
        self.check_at = 0
        self.synced = False
        self.next_try = 0
        self.delay = 60
        self.client = None
        self.pool = None
        self.ssid = os.getenv("CIRCUITPY_WIFI_SSID")
        self.password = os.getenv("CIRCUITPY_WIFI_PASSWORD")
        if not self.ssid or not self.password:
            print("Wi-Fi not configured | RTC and USB available")
            self.ssid = None
            light.show("red")

    def poll(self):
        now = time.monotonic()
        if not self.ssid or now < self.check_at:
            return False
        self.check_at = now + 1
        connected = self.radio is not None and self.radio.connected
        if self.synced and not connected:
            self.synced = False
            self.next_try = now + 10
        if now < self.next_try:
            self.light.show(("green" if self.synced else "amber") if connected else "red")
            return False
        self.light.show("amber")
        try:
            import wifi
            self.radio = wifi.radio
            import socketpool
            import adafruit_ntp
            if not wifi.radio.connected:
                wifi.radio.connect(self.ssid, self.password, timeout=5)
            if self.pool is None:
                self.pool = socketpool.SocketPool(wifi.radio)
            if self.client is None:
                self.client = adafruit_ntp.NTP(self.pool, socket_timeout=1)
            utc = self.client.datetime
            if not 2026 <= utc[0] <= 2099:
                raise ValueError("Invalid NTP date")
            rtc.RTC().datetime = utc
        except Exception as error:
            self.synced = False
            self.light.show("amber" if self.radio is not None and self.radio.connected else "red")
            # Keep ticking on the RTC even if DNS, Wi-Fi or NTP fails.
            print("NTP unavailable", type(error).__name__, "retry seconds", self.delay)
            self.next_try = time.monotonic() + self.delay
            self.delay = min(self.delay*2, 900)
            return False
        self.synced = True
        self.light.show("green")
        self.next_try = time.monotonic() + 21600
        self.delay = 60
        print("NTP synced UTC", utc[:6])
        return True


def dim_cathode():
    # Only the discharge dims. Glass, anode mesh and socket keep their light.
    palette = displayio.Palette(256)
    paint(palette, 100)
    for i in range(64, 192):
        r, g, b = colors[i*3:i*3+3]
        palette[i] = ((r//3)<<16) | ((g//5)<<8) | (b//6)
    return palette


TUBES = (0, 1, 3, 4, 6, 7)


class Indicators:
    """Animate the discharge separately from the glass and J9 status lamp."""
    def __init__(self, panels):
        self.panels = panels
        self.off = displayio.Palette(256)
        self.low = displayio.Palette(256)
        paint(self.off, 100)
        paint(self.low, 100)
        for k in range(64, 192):
            self.off[k] = 0x100F15
            r, g, b = colors[3*k:3*k+3]
            self.low[k] = (r*86//100 << 16) | (g*86//100 << 8) | (b*86//100)
        self.dots = []
        # Copy just the luminous regions so ordinary pulses are small redraws.
        for i in (2, 5):
            panel = panels[i]
            for y in (60, 124):
                bitmap = displayio.Bitmap(44, 44, 256)
                dst = memoryview(bitmap)
                for row in range(44):
                    pos = (y+row)*STRIDE+45
                    dst[row*44:(row+1)*44] = panel.data[pos:pos+44]
                grid = displayio.TileGrid(bitmap, pixel_shader=panel.ink, x=45, y=y)
                panel.display.root_group.append(grid)
                self.dots.append(grid)
        self.state = "both"
        self.second = None
        self.deadline = 0

    def set_dots(self, state):
        if self.state == state:
            return
        for j, i in enumerate((2, 5)):
            panel = self.panels[i]
            on = self.low if state == "low" else panel.ink
            upper, lower = self.dots[2*j:2*j+2]
            upper.pixel_shader = self.off if state in ("off", "lower") else on
            lower.pixel_shader = self.off if state in ("off", "upper") else on
            refresh(panel.display)
        self.state = state

    def pulse(self, now, stamp):
        if now != self.second:
            self.second = now
            self.deadline = stamp + 180000000
            self.set_dots("both")
        elif stamp >= self.deadline:
            self.set_dots("low")

    def exercise(self, step):
        if step < 14 and step % 2 == 0:
            self.set_dots("upper" if step % 4 == 0 else "lower")
        elif step == 14:
            self.set_dots("off")
        elif step == 15:
            self.set_dots("both")
            self.second = None

    def letter(self, step, values, cards, symbols, in14):
        # Change only the face layer. The Wi-Fi light has its own palette.
        panel = self.panels[8]
        if step == 13:
            panel.face_grid.pixel_shader = self.off
            refresh(panel.display)
        elif step == 16 or (not in14 and step in (2, 7)):
            value = 11 if step == 2 else 12 if step == 7 else layout(time.time(), in14)[8]
            panel.face_grid.pixel_shader = panel.ink
            panel.set_card(value, cards, symbols)
            values[8] = value


class Nixie:
    """Keep the time source live during the rolling tube exercise."""
    def __init__(self, panels, cards, symbols, in14=False):
        self.in14 = in14
        self.panels = panels
        self.cards = cards
        self.symbols = symbols
        self.indicators = Indicators(panels)
        self.dim = dim_cathode()
        self.fade = {}
        self.step = None
        self.hour = None
        # Show the incoming wire over the faint previous wire. Everything
        # except the discharge is transparent on the temporary top layer.
        ink = displayio.Palette(256)
        paint(ink, 100)
        for k in range(256):
            if not 80 <= k < 192:
                ink.make_transparent(k)
        for i in (TUBES + (8,) if in14 else TUBES):
            panel = panels[i]
            wire = displayio.Bitmap(W, 240, 256)
            panel.wire = wire
            panel.overlay = displayio.TileGrid(wire, pixel_shader=ink)
            panel.overlay.hidden = True
            panel.display.root_group.append(panel.overlay)

    def glow(self, i, value):
        panel = self.panels[i]
        panel.face_grid.pixel_shader = self.dim
        data = memoryview(panel.wire)
        if i == 8:
            data[:] = self.symbols.read(value)
        else:
            data[:SIZE], data[SIZE:] = self.cards[value]
        panel.wire.dirty()
        panel.overlay.hidden = False
        refresh(panel.display)
        self.fade[i] = (time.monotonic_ns()+80000000, value)

    def show(self, i, value):
        panel = self.panels[i]
        panel.overlay.hidden = True
        panel.face_grid.pixel_shader = panel.ink
        panel.set_card(value, self.cards, self.symbols)
        if i in self.fade:
            del self.fade[i]

    def tick(self, now, manual, synced, shown):
        stamp = time.monotonic_ns()
        if self.fade:
            for i in tuple(self.fade):
                deadline, value = self.fade[i]
                if stamp >= deadline or manual or synced:
                    self.show(i, value)

        # Use UTC hour boundaries so both occurrences of 1 AM work in fall.
        hour = now//3600
        hourly = (self.hour is not None and hour == self.hour+1 and
                  now % 3600 < 5 and time.localtime(now)[0] >= 2026)
        self.hour = hour
        if self.step is None and (manual or hourly):
            self.step = 0
            self.start = stamp
            print("Nixie exercise", "manual" if manual else "hourly")
        if self.step is None:
            self.indicators.pulse(now, stamp)
            return None
        if stamp < self.start + self.step*210000000:
            return shown

        # Start each tube one beat later. Each sees 0 through 9 exactly once.
        values = list(shown)
        self.indicators.exercise(self.step)
        if self.in14 and self.step in (1, 4, 7, 10):
            values[8] = 14 + self.step//3
            self.glow(8, values[8])
        else:
            if self.step == 13 and 8 in self.fade:
                self.show(8, self.fade[8][1])
            self.indicators.letter(self.step, values, self.cards, self.symbols, self.in14)
        for offset, i in enumerate(TUBES):
            phase = self.step-offset
            if phase == 0:
                if i in self.fade:
                    self.show(i, self.fade[i][1])
                panel = self.panels[i]
                panel.face_grid.pixel_shader = self.dim
                refresh(panel.display)
            elif 1 <= phase <= 10:
                values[i] = phase-1
                self.show(i, values[i])
            elif phase == 11:
                values[i] = layout(time.time(), self.in14)[i]
                self.show(i, values[i])
        self.step += 1
        if self.step == 17:
            self.step = None
            print("Nixie exercise complete", (time.monotonic_ns()-self.start)//1000000, "ms")
        return tuple(values)


class Comet:
    """One continuous lane across nine screens, clipping at each bezel."""
    def __init__(self, panels):
        self.panels = panels
        self.sprites = []
        self.previous = ()
        self.last = -1
        for panel in panels:
            bitmap = displayio.Bitmap(34, 11, 4)
            ink = displayio.Palette(4)
            ink.make_transparent(0)
            ink[1], ink[2], ink[3] = 0xDB287C, 0xFF7624, 0xFFF79B
            fill_region(bitmap, 0, 3, 11, 8, 1)
            fill_region(bitmap, 11, 3, 23, 8, 2)
            for x in range(11):
                radius = 5-abs(5-x)
                fill_region(bitmap, 23+x, 5-radius, 24+x, 6+radius, 3)
            grid = displayio.TileGrid(bitmap, pixel_shader=ink, x=-34, y=211)
            panel.display.root_group.append(grid)
            self.sprites.append(grid)

    def tick(self):
        frame = time.monotonic_ns()//50000000
        if frame == self.last:
            return
        self.last = frame
        head = (frame*9) % (W*9)
        current = (head//W, ((head-33) % (W*9))//W)
        for i in self.previous:
            if i not in current:
                self.sprites[i].x = -34
                refresh(self.panels[i].display)
        for i in current:
            x = head-33-i*W
            if x < -33:
                x += W*9
            if self.sprites[i].x != x:
                self.sprites[i].x = x
                refresh(self.panels[i].display)
        self.previous = current


def display_theme(index, touch, network, use_sd):
    global colors
    colors = None
    name = THEMES[index]
    in14 = name == "in14"
    tube = in14 or name == "nixie"
    arcade = name == "arcade"
    flat = tube or arcade
    print("Loading", name)
    if len(board.DISPLAYS) != 9:
        raise RuntimeError("Expected nine displays")
    if index:
        symbols = PackedTheme(name)
        cards = symbols.digits()
    else:
        symbols = open("symbols.bin", "rb")
        cards = load_cards()
    panels = []
    for i in ORDER:
        display = board.DISPLAYS[i]
        if (display.width, display.height) != (W, 240):
            raise RuntimeError("Expected portrait display")
        panels.append(Panel(display, not flat and i not in (2, 5, 8), flat))
    if network is None and not flat:
        # Exercise the six numeral positions, separators and registration lamps.
        shown = (8, 8, 10, 8, 8, 10, 8, 8, 13)
        accent = panels[0].ink[67]
        for i, panel in enumerate(panels):
            panel.ink[67] = 0xFFB442
            panel.set_card(shown[i], cards, symbols)
            if i:
                panels[i-1].ink[67] = accent
                refresh(panels[i-1].display)
        light = StatusLight(panels[8].display)
        light.show("amber")
        panels[8].ink[67] = accent
        refresh(panels[8].display)
        print("v22 lamp sweep complete")
        network = NetworkClock(light)
        network.poll()
    else:
        shown = layout(time.time(), in14)
        for i, panel in enumerate(panels):
            panel.set_card(shown[i], cards, symbols)
        light = StatusLight(panels[8].display)
        if network is None:
            # Tube and arcade cards have no split-flap registration lamps.
            network = NetworkClock(light)
            network.poll()
        else:
            light.show(network.light.state)
            network.light = light
    if arcade:
        comet = Comet(panels)
    elif tube:
        nixie = Nixie(panels, cards, symbols, in14)
    else:
        print("v22 preparing frames")
        fall, land, rebound = prepare(name, cards, use_sd)
        # Drop the small rebound only
        # when four or more digits must finish within one second.
        shared = (fall[1::2] + fall[4:], land[1:], rebound)
        compact = (shared[0], shared[1], ())
        motions = (None, (fall, land, rebound), shared, shared, compact)
        target = layout(time.time(), in14)
        moving = [i for i in (0, 1, 3, 4, 6, 7) if target[i] != shown[i] and target[i] < 10]
        if moving:
            carry(panels, moving, shown, target, cards, compact)
        for i in ORDER:
            if shown[i] != target[i] and i not in moving:
                panels[i].set_card(target[i], cards, symbols)
        shown = target
    gc.collect()
    remember(name)
    print("v22 ready", name, gc.mem_free())
    pending = []
    last = None
    while True:
        synced = sync_usb(usb_cdc.console, pending)
        if synced in ("next", "cpu") or touch.held():
            symbols.close()
            return network, synced == "cpu"
        if touch.zone_next:
            set_zone((zone+1) % len(ZONES))
            synced = True
        manual = touch.double or synced == "exercise"
        if synced == "exercise":
            synced = False
        if not synced:
            synced = network.poll()
        now = time.time()
        if tube:
            exercise = nixie.tick(now, manual, synced, shown)
            if exercise is not None:
                shown = exercise
                last = None
                time.sleep(0.01)
                continue
        if arcade:
            comet.tick()
        if now == last and not synced:
            time.sleep(0.01)
            continue
        target = layout(now, in14)
        animate = last is not None and now == last+1 and not synced
        last = now
        changed = [i for i in ORDER if shown[i] != target[i]]
        if not changed:
            continue
        # Start with the seconds units that trigger the carry.
        active = [i for i in (7, 6, 4, 3, 1, 0)
                  if animate and i in changed and shown[i] < 10 and target[i] < 10]
        start = time.monotonic_ns()
        releases = []
        if arcade:
            active = []
        elif tube:
            if animate and len(changed) <= 3:
                for i in active:
                    nixie.glow(i, target[i])
            else:
                active = []
        if active and not tube:
            motion = motions[min(len(active), 4)]
            releases = carry(panels, active, shown, target, cards, motion)
        for i in changed:
            if i not in active:
                panels[i].set_card(target[i], cards, symbols)
        shown = target
        elapsed = (time.monotonic_ns()-start)//1000000
        if usb_cdc.console and usb_cdc.console.connected:
            print("clock", "".join(LABELS[n] for n in shown),
                  "changed", changed, elapsed, "ms | release offsets", releases, "ms")
        if target[7] == 0:
            gc.collect()


def run():
    global zone
    zone = saved_zone()
    print("Timezone", ZONES[zone][0])
    sd = mount_sd()
    force_cpu = False
    touch = Touch()
    network = None
    index = saved_theme()
    while True:
        try:
            network, force_cpu = display_theme(index, touch, network, sd is not None and not force_cpu)
            index = (index+1) % len(THEMES)
        except Exception as exc:
            if index == 0:
                raise
            print("Theme failed", type(exc).__name__)
            index = 0
        # Release all previous frame caches before allocating new ones.
        for display in board.DISPLAYS:
            display.root_group = None
        gc.collect()


run()
