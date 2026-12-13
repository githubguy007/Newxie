"""Exercise the device theme reader and confirm that only the gas dims."""
from pathlib import Path
from types import SimpleNamespace as NS
import gc
import os

class Palette(list):
    def __init__(self,n):
        super().__init__([0]*n)

os.chdir(Path(__file__).resolve().parents[1]/"firmware/assets")
s=(Path(__file__).resolve().parents[1]/"firmware/code.py").read_text()
displayio=NS(Palette=Palette)
exec(s[s.index('W, HALF'):s.index('def layer')])
exec(s[s.index('STRIDE ='):s.index('class Touch')])
exec(s[s.index('def dim_cathode'):s.index('def display_theme')])
pak=PackedTheme("nixie")
cards=[bytes(pak.read(i)) for i in range(14)]
pak.close()
assert len(set(cards))==14 and all(len(c)==32640 for c in cards)
assert all(max(c)<len(colors)//3 and not any(c[135::136]) for c in cards)
bright=Palette(256)
paint(bright,100)
dim=dim_cathode()
assert dim[:64]==bright[:64] and dim[192:]==bright[192:]
assert all(dim[i]<bright[i] for i in range(64,192))
print("PASS 14 unique Nixie cards and selective glow")
