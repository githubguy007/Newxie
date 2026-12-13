"""Generate the same strips as v13, grouped by angle then digit."""
from pathlib import Path
from types import SimpleNamespace
import gc, hashlib
root=Path(__file__).resolve().parent
source=(root.parent/'v13/code.py').read_text()
exec(source[source.index('W, HALF'):source.index('def paint')])
exec(source[source.index('STRIDE ='):source.index('def load_cards')])
exec(source[source.index('def cache'):source.index('# RTC stays')])
displayio=SimpleNamespace(Palette=lambda n:SimpleNamespace(make_transparent=lambda i:None))
def paint(*args): pass
out=root/'NEWXIE14'
out.mkdir(exist_ok=True)
for name in THEMES:
    raw=(root.parent/'themes'/name/'cards.bin').read_bytes()
    assert len(raw)==20*SIZE
    halves=[raw[i:i+SIZE] for i in range(0,len(raw),SIZE)]
    cards=list(zip(halves[::2],halves[1::2]))
    frames=cache(cards,FALL,True)+cache(cards,LAND,False)+cache(cards,REBOUND,False)
    payload=b''.join(strip for _,strips,*rest in frames for strip in strips)
    assert len(payload)==10*STRIDE*sum(h for h,l,d in FALL+LAND+REBOUND)
    (out/(name+'.bin')).write_bytes(payload)
    print(name,len(payload),hashlib.sha256(payload).hexdigest())
