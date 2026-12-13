from pathlib import Path
from types import SimpleNamespace as NS
import sys
s=(Path(__file__).resolve().parents[1]/"firmware/code.py").read_text()
exec(s[s.index('class Touch:'):s.index('class Panel:')])
board=NS(I2C=lambda:None)
time=NS(monotonic=lambda:t)
mask=0
sys.modules['adafruit_mpr121']=NS(MPR121=lambda bus:NS(touched=lambda:mask))
touch=Touch()
for t,mask,expected in [(0,0,0),(.1,1,0),(.6,0,0),(1,4,0),(2.1,4,1),(4,4,0),(5,0,0),(6,2,0),(7.1,2,1)]:
    assert touch.held()==expected
print('PASS short tap, hold, latch, release and second hold')
