"""Check IN-14 cards with the actual firmware reader and palette logic."""
from pathlib import Path
from types import SimpleNamespace
import gc
import os

os.chdir(Path(__file__).resolve().parents[1]/"firmware/assets")
source = (Path(__file__).resolve().parents[1]/"firmware/code.py").read_text()
compile(source, "code.py", "exec")
displayio = SimpleNamespace(Palette=lambda n: [0]*n)
exec(source[source.index("W, HALF"):source.index("def layer")])
exec(source[source.index("STRIDE ="):source.index("class Touch")])
exec(source[source.index("def dim_cathode"):source.index("def display_theme")])
assert [THEME_IDS[t] for t in THEMES] == [1, 2, 3, 4, 6, 5]
pack = PackedTheme("in14")
cards = [bytes(pack.read(i)) for i in range(18)]
pack.close()
assert len(set(cards)) == 18
for card in cards:
    assert len(card) == 32640 and not any(card[135::136])
    assert max(card) < len(colors)//3
    assert any(180 <= v < 192 for v in card)
# Both glowing dots must fit inside the existing pulsing overlays.
for k, value in enumerate(cards[10]):
    if 64 <= value < 192:
        y, x = divmod(k, STRIDE)
        assert 45 <= x < 89 and (60 <= y < 104 or 124 <= y < 168)
bright = displayio.Palette(256)
paint(bright, 100)
dim = dim_cathode()
assert dim[:64] == bright[:64] and dim[192:] == bright[192:]
assert all(dim[i] < bright[i] for i in range(64, 192))
print("PASS 18 IN-14 cards, glow, separators and stable theme IDs")

import time
os.environ["TZ"] = "UTC"
time.tzset()
exec(source[source.index("ZONES ="):source.index("def sync_usb")])
# Check the actual pixel data independently of the zlib version.
from hashlib import sha256
for i, digest in {
    2: '881e7fda6a4100dafef0f86742aa6313434ff818a72e58138ee0dc78fffc0fb5',
    5: 'd56e4ab8f3279ccad62c5aa332e382c215a71281eeba9555ee06b3ca396787fe',
    10: 'c3a410622363f0f2c80bed6e314cfd7170ac2a105235c264e8e469fa09d1e399',
    11: '90db5de90d514011556db227ba9ae2b1129264c1c05a5361da00a2392b0280fe',
    12: '73d420f6bb2af73abad4508d96bdad2b619dd5c992efcd4b8ff465adfb54b79b',
    13: 'b9537520e1b587e1e3a7babc965096c874807cdd6b382c1d3129d379ca2cafa4',
    14: '5989672fd7e5f77a849894357159e65331c076ce256b0a9be48846ed43ca1e95',
    15: 'c5af01ca32a16ec67627c74a36f789167a41da206039e672f73d35935cc4a5a2',
    16: 'f79d13ac2a494645583ae9dfed80809e38cd25f2f91741d97a523dfdfbc1863d',
    17: 'f807ab90680c96829546c101ed1b1d555bf401992d3744382291d4eece29e7e5',
}.items():
    assert sha256(cards[i]).hexdigest() == digest, i
for zone, (_, offset, _) in enumerate(ZONES):
    # January, local midnight through 23:59:59 in each supported zone.
    start = 1798761600 - offset*3600
    for h, letter in enumerate("Н"*4 + "У"*8 + "Д"*6 + "В"*4 + "Н"*2):
        for delta in (0, 3599):
            now = start+h*3600+delta
            for use24 in (True, False):
                values = layout(now, use24)
                hour = h if use24 else h%12 or 12
                label = letter if use24 else "AP"[h//12]
                assert "".join(LABELS[n] for n in values) == (
                    f"{hour:02d}:{delta//60:02d}:{delta%60:02d}{label}")
assert layout(0, True)[8] == 13
print("PASS all timezones, 24-hour periods, A/P, revised 2 and 5")
