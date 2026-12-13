"""Render the revised 2 and 5 and four Cyrillic cathodes."""
from pathlib import Path
import struct
import sys
import zlib

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from themes.in14 import build as base

tube = base.tube
path = tube.path
ORDER = "НУДВ"
letters = {
    "Н": [path(34, 58, (34, 170)), path(100, 58, (100, 170)),
          path(34, 113, (100, 113))],
    "У": [path(31, 57, (72, 133)),
          path(104, 57, (68, 143), (60, 163, 51, 175, 33, 170))],
    "Д": [path(34, 157, (46, 138, 50, 110, 51, 58), (91, 58), (91, 157)),
          path(26, 179, (26, 157), (108, 157), (108, 179))],
    "В": [path(36, 58, (36, 170), (70, 170),
               (117, 170, 113, 111, 68, 111), (36, 111)),
          path(36, 58, (68, 58), (108, 58, 107, 111, 68, 111))],
}


def build():
    masks = {}
    for i, ch in enumerate(ORDER):
        z = i-1.5
        masks[ch] = tube.distance([[(x+1.8*z, y-z) for x, y in line]
                                   for line in letters[ch]])
    cards = {ch:base.render(ch, masks, ORDER) for ch in ORDER}
    # Preserve all original indices so v21 can also read the upgraded pack.
    original = ROOT.parent/'v21/in14.pak'
    with original.open('rb') as src:
        palette = src.read(1)[0]
        assert src.read(3*palette) == b''.join(map(bytes, base.colors))
        for ch in tube.KEYS:
            cards[ch] = zlib.decompress(src.read(int.from_bytes(src.read(2), 'big')))
    # Keep the old pair for comparison. Redraw the unlit wires on every digit.
    cards['x'], cards['y'] = cards['2'], cards['5']
    base.wires['2'] = [path(32, 67, (44, 43, 82, 41, 97, 64),
                            (111, 88, 101, 119, 72, 125),
                            (48, 130, 33, 143, 33, 159),
                            (33, 174, 47, 180, 66, 180), (103, 180))]
    base.wires['5'] = [path(103, 49, (40, 49), (35, 49, 32, 51, 32, 59),
                            (31, 81, 44, 96, 66, 99), (89, 102, 104, 118, 104, 140),
                            (104, 162, 87, 180, 65, 180), (50, 180, 36, 172, 29, 161))]
    masks = {ch:tube.distance(base.project(ch)) for ch in base.STACK}
    cards.update({ch:base.render(ch, masks) for ch in base.STACK})
    with (ROOT/'in14.pak').open('wb') as out:
        out.write(bytes([palette]) + b''.join(map(bytes, base.colors)))
        for ch in tube.KEYS + ORDER:
            data = zlib.compress(cards[ch], 9)
            out.write(struct.pack('>H', len(data)) + data)
    tube.ROOT, tube.colors = ROOT, base.colors
    tube.preview(cards, 'xy25', 'bends.png')
    tube.preview(cards, ORDER, 'periods.png')
    tube.preview(cards, '19:35:42В', 'preview.png')


if __name__ == '__main__':
    build()
