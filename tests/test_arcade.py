"""Check the artwork and every position of the comet, including wraparound."""
import os
from pathlib import Path
from types import SimpleNamespace as NS
os.chdir(Path(__file__).resolve().parents[1]/"firmware/assets")
s=(Path(__file__).resolve().parents[1]/"firmware/code.py").read_text()
exec(s[s.index('W, HALF'):s.index('def layer')])
exec(s[s.index('STRIDE ='):s.index('class Touch')])
exec(s[s.index('class Comet:'):s.index('def display_theme')])
pak=PackedTheme('arcade')
cards=[bytes(pak.read(i)) for i in range(14)]
pak.close()
assert THEMES[-1]=='arcade' and len(set(cards))==14
assert all(max(c)<len(colors)//3 and not any(c[135::136]) for c in cards)

class Palette(list):
    def __init__(self,n):super().__init__([0]*n)
    def make_transparent(self,n):pass

def fill_region(b,x,y,r,t,c):
    assert 0<=x<r<=34 and 0<=y<t<=11

def refresh(d):
    calls.append(d)

displayio=NS(Bitmap=lambda *a:None,Palette=Palette,TileGrid=lambda b,**kw:NS(**kw))
time=NS(monotonic_ns=lambda:step*50000000)
panels=[NS(display=NS(root_group=[])) for i in range(9)]
comet=Comet(panels)
for step in range(271):
    calls=[]
    comet.tick()
    visible=[i*W+g.x+j for i,g in enumerate(comet.sprites) for j in range(34) if 0<=g.x+j<W]
    assert sorted(visible)==sorted((step*9-j)%(9*W) for j in range(34))
    assert len(calls)<=2
    calls=[]
    comet.tick()
    assert not calls
print('PASS 14 cards, two laps, bezel clipping and refresh bounds')
