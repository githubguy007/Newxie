"""Draw the IN-14 theme with the original Nixie geometry and PNG helpers."""
from math import exp, hypot
from pathlib import Path
import struct
import sys
import zlib

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1]))
from themes.nixie import build as tube

path, ellipse = tube.path, tube.ellipse
# Hand-plotted centerlines from the lit IN-14 variants at
# https://omnixie.cn/museum/in-14/ . Coordinates are in display pixels.
# The curl at the foot of 2 is the top of 5, including the return bend.
two = path(32, 67, (39, 55, 49, 48, 65, 48),
           (86, 48, 104, 65, 104, 85),
           (104, 108, 89, 122, 68, 124),
           (47, 126, 34, 139, 34, 157),
           (34, 171, 41, 180, 54, 180), (103, 180))
six = path(80, 47, (35, 123),
           (21, 147, 38, 181, 67, 181),
           (88, 181, 105, 164, 105, 143),
           (105, 122, 88, 105, 67, 105),
           (52, 105, 41, 113, 35, 123))
wires = {
    '0': [ellipse(67, 114, 36, 66)],
    '1': [path(67, 50, (67, 178))],
    '2': [two],
    '3': [path(32, 48, (102, 48), (76, 99),
               (94, 104, 105, 119, 105, 139),
               (105, 162, 88, 180, 65, 180),
               (49, 180, 37, 172, 30, 160))],
    '4': [path(85, 180, (85, 48), (26, 145), (105, 145))],
    '5': [[(x, 228-y) for x, y in two]],
    '6': [six],
    '7': [path(30, 49, (103, 49), (57, 179))],
    '8': [ellipse(67, 79, 32, 31), ellipse(67, 145, 37, 35)],
    '9': [[(134-x, 228-y) for x, y in six]],
    ':': [ellipse(67, y, 5, 5) for y in (82, 146)],
    'A': [path(33, 166, (67, 62), (101, 166)), path(46, 129, (88, 129))],
    'P': [path(40, 168, (40, 61), (68, 61), (113, 61, 113, 122, 68, 122), (40, 122))],
    '-': [path(42, 114, (92, 114))]
}

# The animation dims only entries 64 through 191.
colors = tube.ramp([(0,(2,3,4)), (12,(23,25,24)), (32,(69,78,74)), (63,(206,216,197))])
colors += tube.ramp([(0,(23,10,5)), (24,(98,18,4)), (55,(204,45,3)),
                     (81,(255,86,5)), (106,(255,152,37)), (127,(255,235,157))])
colors += tube.ramp([(0,(17,11,9)), (17,(77,51,33)), (38,(161,126,78)), (62,(241,212,157))])

# Five-by-seven Cyrillic type stamped on the socket.
letters = {'И':(17,17,19,21,25,17,17), 'Н':(17,17,17,31,17,17,17),
           '-':(0,0,0,14,0,0,0), '1':(4,12,20,4,4,4,14),
           '4':(2,6,10,18,31,2,2), 'С':(14,17,16,16,16,17,14),
           'Р':(30,17,17,30,16,16,16)}


def housing(x, y, label):
    d = abs(x-67)
    if y >= 232:
        return 212 + x%12 if d < 48 and x%12 < 4 else 0
    if y >= 211:
        if d > 54:
            return 0
        if y in (211, 212, 229, 231):
            return 194 + int((54-d)*(.55 if y in (212,229) else .08))
        if 218 <= y < 225:
            i, bit = divmod(x-67+4*len(label), 8)
            if 0 <= i < len(label) and bit < 5 and letters[label[i]][y-218] & (16 >> bit):
                return 245
        if 36 < d < 46:
            r = hypot(d-41, y-221)
            return 226 if 2 < r < 3.8 else 5
        return 7 + (54-d)//9
    if y < 5 or (y < 9 and d > y-4):
        return 0
    if y < 16 and d < 5 + max(0,y-9):
        return 44 if x == 65 else 13 + d*2
    edge = hypot(d, max(0, 44-y, y-187)*1.84)
    if edge > 61:
        return 0
    if edge > 58:
        return 33 if x < 67 else 23
    if y < 32:
        if 49 < edge < 53 and x < 59:
            return 50
        return 9 + int(edge/5)
    if y in (32, 34, 193, 195, 196) and d < 54:
        return (211 if y%2 else 231) - d//3
    if y > 196:
        return 201+x%11*2 if d < 44 and x%11 < 4 else 10
    if d in (49, 50, 51):
        return (208, 230, 203)[d-49]
    if d >= 48:
        if x in (12,13) and 40 < y < 163:
            return 48 if y < 101 else 29
        return 24 if d == 55 else 8
    return None


# Fixed front-to-back order. Open shapes sit nearest the glass.
STACK = "1742536908"


def project(ch):
    """View the same fixed bank of cathodes slightly from above and left."""
    if ch not in STACK:
        return wires[ch]
    z = STACK.index(ch) - 4.5
    size = 1 - .012*z
    return [[(67+(x-67)*size + 0.78*z, 114+(y-114)*size - .78*z)
             for x, y in line] for line in wires[ch]]


def cathode(ch, masks, k, mesh, stack):
    depth = stack.index(ch)
    r = masks[ch][k]
    shade = 194
    # Resolve solid wire crossings before adding light. A fine highlight
    # above the centerline and a dark underside give each wire a round edge.
    front = 0
    for plane, digit in enumerate(stack):
        if digit == ch:
            continue
        wire = masks[digit]
        d = wire[k]
        if d >= 1.35:
            continue
        edge = wire[k+tube.STRIDE+1] - wire[k-tube.STRIDE-1]
        coverage = min(1, max(0, 1.35-d))
        metal = (20-1.35*plane) + 4*edge
        metal += (16 if plane < depth else 8)*exp(-r*r/150)
        shade = 192 + round(max(0, metal)*coverage)
        if plane < depth:
            front = coverage
        break
    if mesh:
        shade = max(200, shade-4)
    if r < 17:
        # A foreground cathode eclipses the hot core, with some scattered
        # light still visible around it. Rear wires disappear in the glow.
        core = 60*exp(-r*r/6.6) + 40*exp(-r*r/1.65)
        halo = 29*exp(-r*r/105)
        glow = min(127, core*(1-.56*front) + halo*(1-.27*front))
        if mesh:
            glow *= .88
        if glow > 7 and (front < .45 or glow > 30):
            return 64 + round(glow)
    return shade


def render(ch, masks, letters="AP"):
    dist = masks[ch]
    stack = STACK if ch.isdigit() else letters
    data = bytearray(tube.STRIDE*tube.H)
    for y in range(tube.H):
        for x in range(tube.W):
            k = y*tube.STRIDE+x
            metal = housing(x, y, 'СССР' if ch == ':' else 'ИН-14')
            if metal is not None:
                data[k] = metal
                continue
            mesh = tube.mesh(x*2, y*2)
            if ch in stack:
                data[k] = cathode(ch, masks, k, mesh, stack)
                continue
            shade = 194 + (5 if mesh else 0)
            r = dist[k]
            if r < 16:
                glow = 64*exp(-r*r/10) + 34*exp(-r*r/87) + 29*exp(-r*r/1.75)
                if mesh:
                    glow *= .86
                if glow > 7 or not mesh:
                    shade = 64 + round(glow)
            data[k] = shade
    return data


def build():
    masks = {ch:tube.distance(project(ch)) for ch in tube.KEYS}
    cards = {c:render(c, masks) for c in tube.KEYS}
    with (ROOT.parents[1]/'v21/in14.pak').open('wb') as out:
        out.write(bytes([len(colors)]))
        for rgb in colors:
            out.write(bytes(rgb))
        for key in tube.KEYS:
            data = zlib.compress(cards[key], 9)
            out.write(struct.pack('>H',len(data))+data)
    tube.ROOT, tube.colors = ROOT, colors
    tube.preview(cards, '02:35:49P', 'preview.png')
    tube.preview(cards, '0679A', 'detail.png')


if __name__ == '__main__':
    build()
