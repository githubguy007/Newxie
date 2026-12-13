"""Simulate MPR121 events and a full hourly and manual Nixie cycle."""
import os
import sys
import time as wall
from pathlib import Path
from types import SimpleNamespace as NS

os.environ["TZ"]="UTC"
wall.tzset()
s=Path(__file__).with_name("code.py").read_text()
exec(s[s.index("class Touch:"):s.index("class Panel:")])
exec(s[s.index("def eastern"):s.index("def sync_usb")])
exec(s[s.index("TUBES ="):s.index("class Comet:")])
time=NS(monotonic=lambda:t, monotonic_ns=lambda:int(t*1e9),
        time=lambda:1797119999+int(t), localtime=wall.localtime)
board=NS(I2C=lambda:None)
mask=0
sys.modules["adafruit_mpr121"]=NS(MPR121=lambda bus:NS(touched=lambda:mask))
touch=Touch()
for t,mask,held,double in [(0,0,0,0),(.1,1,0,0),(.2,0,0,0),(.4,1,0,0),
        (.5,0,0,1),(.6,0,0,0),(1,1,0,0),(1.1,0,0,0),(1.2,2,0,0),
        (1.3,0,0,0),(2,4,0,0),(3.1,4,1,0),(3.5,4,0,0),(4,0,0,0)]:
    assert touch.held()==held and touch.double==double

def refresh(display): pass
def dim_cathode(): return 'dim'
class Panel:
    def __init__(self):
        self.display=NS(root_group=[])
        self.face_grid=NS(pixel_shader='normal')
        self.ink='normal'
        self.values=[]
    def set_card(self,value,*args):self.values.append(value)

class Palette(list):
    def __init__(self,n):super().__init__([0]*n)
    def make_transparent(self,i):pass

class Bitmap(bytearray):
    def dirty(self):pass

displayio=NS(Palette=Palette,Bitmap=lambda *a:Bitmap(32640),TileGrid=lambda *a,**kw:NS())
def paint(*args):pass
W,SIZE=135,16320
panels=[Panel() for _ in range(9)]
n=Nixie(panels,[(bytes(SIZE),bytes(SIZE))]*10,None)
t=0
shown=layout(time.time())
assert n.tick(time.time(),False,False,shown) is None
n.glow(7,2)
t=.079
assert n.tick(time.time(),False,False,shown) is None and not panels[7].overlay.hidden
t=.081
assert n.tick(time.time(),False,False,shown) is None and panels[7].overlay.hidden
panels[7].values.clear()
for start,manual in [(1,False),(12,True)]:
    for k in range(17):
        t=start+.211*k
        shown=n.tick(time.time(),manual and k==0,False,shown)
        assert shown is not None
    assert n.step is None
    for i,panel in enumerate(panels):
        if i in TUBES:
            assert panel.values[:10]==list(range(10)) and len(panel.values)==11
            assert panel.face_grid.pixel_shader=='normal' and panel.overlay.hidden
            panel.values.clear()
        else:assert not panel.values
    assert n.tick(time.time(),False,False,shown) is None
print("PASS tap, hold, afterglow, hourly and manual 0-9 on all six tubes")
