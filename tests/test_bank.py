from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
import gc
s=(Path(__file__).resolve().parents[1]/"firmware/code.py").read_text()
exec(s[s.index('W, HALF'):s.index('def layer')])
exec(s[s.index('STRIDE ='):s.index('class Touch')])
exec(s[s.index('def cache'):s.index('# RTC stays')])
class Palette(list):
    def __init__(self,n):super().__init__([0]*n)
    def make_transparent(self,n):pass
displayio=NS(Palette=Palette)
import os
root=Path(__file__).resolve().parents[1]
os.chdir(root/'firmware/assets')
for theme in DIGESTS:
    if theme == 'imperial':
        cards=load_cards()
    else:
        pack=PackedTheme(theme)
        cards=pack.digits()
        pack.close()
    op=open
    with patch('builtins.open',lambda path,mode:op(root/path.lstrip('/'),mode)):
        assert read_bank(theme)==[cache(cards,FALL,True), cache(cards,LAND,False), cache(cards,REBOUND,False)]
    print('PASS',theme, '90 matching strips')
