"""Check IN-14 cards with the actual firmware reader and palette logic."""
from pathlib import Path
from types import SimpleNamespace
import gc
import os

os.chdir(Path(__file__).resolve().parent)
source = Path("code.py").read_text()
compile(source, "code.py", "exec")
displayio = SimpleNamespace(Palette=lambda n: [0]*n)
exec(source[source.index("W, HALF"):source.index("def layer")])
exec(source[source.index("STRIDE ="):source.index("class Touch")])
exec(source[source.index("def dim_cathode"):source.index("def display_theme")])
assert [THEME_IDS[t] for t in THEMES] == [1, 2, 3, 4, 6, 5]
pack = PackedTheme("in14")
cards = [bytes(pack.read(i)) for i in range(14)]
pack.close()
assert len(set(cards)) == 14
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
print("PASS 14 IN-14 cards, glow, separators and stable theme IDs")
