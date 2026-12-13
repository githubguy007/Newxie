"""Regenerate SD banks with the clock's actual frame cache."""
from pathlib import Path
from types import SimpleNamespace
import gc, hashlib, os
root=Path(__file__).resolve().parents[1]
os.chdir(root/'firmware/assets')
source=(root/'firmware/code.py').read_text()
exec(source[source.index('W, HALF'):source.index('def paint')])
exec(source[source.index('STRIDE ='):source.index('class Touch')])
exec(source[source.index('def cache'):source.index('def mount_sd')])
displayio=SimpleNamespace(Palette=lambda n:SimpleNamespace(make_transparent=lambda i:None))
def paint(*args): pass
out=root/'sd/NEWXIE14'
out.mkdir(parents=True,exist_ok=True)
for name in DIGESTS:
    if name == 'imperial':
        cards=load_cards()
    else:
        pack=PackedTheme(name)
        cards=pack.digits()
        pack.close()
    frames=cache(cards,FALL,True)+cache(cards,LAND,False)+cache(cards,REBOUND,False)
    payload=b''.join(strip for _,strips,*rest in frames for strip in strips)
    assert len(payload)==10*STRIDE*sum(h for h,l,d in FALL+LAND+REBOUND)
    (out/(name+'.bin')).write_bytes(payload)
    print(name,len(payload),hashlib.sha256(payload).hexdigest())
