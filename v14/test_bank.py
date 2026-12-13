from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
import gc
s=Path('code.py').read_text()
exec(s[s.index('W, HALF'):s.index('def layer')])
exec(s[s.index('STRIDE ='):s.index('def load_cards')])
exec(s[s.index('def cache'):s.index('# RTC stays')])
class Palette(list):
    def __init__(self,n):super().__init__([0]*n)
    def make_transparent(self,n):pass
displayio=NS(Palette=Palette)
for theme in THEMES:
    data=(Path('../themes')/theme/'cards.bin').read_bytes()
    cards=[(data[i:i+SIZE],data[i+SIZE:i+2*SIZE]) for i in range(0,len(data),2*SIZE)]
    op=open
    with patch('builtins.open',lambda path,mode:op(path[4:],mode)):
        assert read_bank(theme)==[cache(cards,FALL,True), cache(cards,LAND,False), cache(cards,REBOUND,False)]
    print('PASS',theme, '90 matching strips')
