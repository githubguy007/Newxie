"""Build three interchangeable v12 clock skins and full-size panel proofs."""
from pathlib import Path
import random, struct, zlib
here=Path(__file__).resolve().parent
project=here.parent
base=(project/'v12/code.py').read_text()
tools=(project/'v11/build.py').read_text()
exec(tools[tools.index('def chunk'):tools.index("proof('12:")])
keys='0123456789:AP-'
def readbank(folder,symbols):
    data=(project/folder/'cards.bin').read_bytes()+(project/symbols/'symbols.bin').read_bytes()
    assert len(data)==32640*14
    return {c:data[k*32640:(k+1)*32640] for k,c in enumerate(keys)}
imperial=readbank('v11','v11')
din=readbank('v02','v06')
def skin(ch, rebel):
    data=bytearray(imperial[ch] if rebel else din[ch])
    rng=random.Random(ord(ch)+23)
    for y in range(240):
        h=min(y,239-y)
        for x in range(135):
            i=y*136+x
            d=min(x,134-x)
            v=data[i]
            if v<=1: continue
            if rebel:
                # Bridges in the cut stencil. Faded paint along the bevels.
                if ch in '0689AP' and 65<=x<=69 and v>30: v=8
                if ch in '2345' and 65<=x<=69 and v>30 and h<61: v=8
                if h<=20 and 33<=x<=101: v=8
                if 8<=y<=17 and 36<=x<=98:
                    v=67 if (x+y//2)%13<8 else 6
                if 221<=y<=224 and 43<=x<=91: v=19
                if 226<=y<=230 and 43<=x<=91 and x%8<2: v=23
                if d in (4,5,6) and rng.random()<.26: v=rng.randrange(10,32)
                if v>35 and v<64 and rng.random()<.045:v-=rng.randrange(3,18)
                if ch==':':
                    if 30<h<108 and 25<=x<110: v=7
                    r=(x-67)**2+(h-77)**2
                    if r<24**2:v=22 if h>77 else 4
                    if r<21**2:v=2
                    if r<17**2:v=64
                    if r<15**2:v=65
                    if r<12**2:v=66
                    if (x-63)**2+(h-72)**2<14:v=61
                    if 40<=h<=46 and 43<=x<=91:v=67 if x%18<12 else 5
            else:
                # Restored ship panel. Nickel edge rails, paired meter lamps.
                if d in (5,6) and 25<h<100: v=69 if d==5 else 3
                if 9<=h<=17 and 10<=d<=18:
                    r=(d-14)**2+(h-13)**2
                    if r<17:v=3 if r>=10 or h==13 else 25
                if 10<=y<=15 and 36<=x<=98:
                    v=3
                    if 38<=x<61 and x%8<5:v=68 if ch in '13579P' else 67
                    if 69<=x<97 and x%4==0:v=22
                if 224<=y<=227 and 44<=x<=90:v=15 if x%5<3 else 4
                if ch==':':
                    if 32<=x<=102 and 36<=h<=101:
                        v=20 if h==101 else 2
                        if 35<=x<=99 and 39<=h<=98:v=9
                        if 39<=x<=95 and 44<=h<=52:v=3 if x%6<4 else 15
                        if 41<=x<=93 and 60<=h<=91:v=2
                        if 45<=x<=89 and 64<=h<=87:
                            v=64 if x%9==0 else (66 if h<77 else 65)
                    if 50<=x<=84 and 105<=h<=107:v=68
            data[i]=v
    return data

for theme in ('imperial','rebel','freighter'):
    out=here/theme
    out.mkdir(exist_ok=True)
    code=base
    if theme=='imperial':
        cards=imperial
    else:
        rebel=theme=='rebel'
        cards={ch:skin(ch,rebel) for ch in keys}
        tones=((120,48,8),(255,139,29),(255,199,84),(211,77,33)) if rebel else ((20,72,85),(64,172,179),(142,233,212),(236,139,56),(76,188,184),(115,117,106))
        ramp=((0,0,0),(48,47,37),(133,119,88),(255,231,180)) if rebel else ((0,0,0),(27,44,51),(140,133,113),(255,189,96))
        colors=[]
        for i in range(64):
            a,b=(0,12) if i<12 else ((12,32) if i<32 else (32,63))
            j=(0,12,32).index(a)
            colors.append(tuple(round(x+(y-x)*(i-a)/(b-a)) for x,y in zip(ramp[j],ramp[j+1])))
        colors.extend(tones)
        palette_code='COLORS = '+repr(tuple(colors))+'''

def paint(palette, light):
    for i, (r,g,b) in enumerate(COLORS):
        palette[i] = (min(255,r*light//100)<<16) | (min(255,g*light//100)<<8) | min(255,b*light//100)


'''
        code=code[:code.index('def paint')]+palette_code+code[code.index('def layer'):]
        code=code.replace('0xB73623','0xD34D21' if rebel else '0xEC8B38')
    compile(code,'code.py','exec')
    (out/'code.py').write_text(code)
    for name,chars in [('cards',keys[:10]),('symbols',keys[10:])]:
        bank=b''.join(cards[c] for c in chars)
        assert len(bank)==len(chars)*32640
        (out/(name+'.bin')).write_bytes(bank)
    exec(code[code.index('W, HALF'):code.index('def layer')])
    palette=[0]*256
    paint(palette,100)
    assert max(map(max,cards.values()))<70
    proof('12:48:36P',out/'preview.png')
    print(theme, len(set(bytes(v) for v in cards.values())), 'unique cards')
