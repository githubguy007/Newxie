"""Build the v11 displayio card banks and a static design proof."""
from pathlib import Path
import random, struct, zlib

# Clockwise outlines and cutouts in a 90 x 172 drafting grid.
def box(x,y,w,h,c):
    return [x+c,y,x+w-c,y,x+w,y+c,x+w,y+h-c,x+w-c,y+h,x+c,y+h,x,y+h-c,x,y+c]

outer=box(0,0,90,172,15)
upper=box(22,21,46,54,5)
lower=box(22,97,46,54,5)
glyphs = {
'0':[outer,box(22,21,46,130,5)],
'1':[[6,25,39,0,59,0,59,151,82,151,82,172,8,172,8,151,36,151,36,30,6,51]],
'2':[[0,15,15,0,75,0,90,15,90,80,74,96,28,96,22,102,22,151,90,151,90,172,0,172,0,90,15,75,62,75,68,69,68,27,62,21,28,21,22,27,22,47,0,47]],
'3':[[0,15,15,0,75,0,90,15,90,73,77,86,90,99,90,157,75,172,15,172,0,157,0,130,22,130,22,145,28,151,62,151,68,145,68,103,62,97,30,97,30,75,62,75,68,69,68,27,62,21,28,21,22,27,22,42,0,42]],
'4':[[49,0,77,0,77,106,91,106,91,127,77,127,77,172,55,172,55,127,-2,127,-2,104],[55,37,21,106,55,106]],
'5':[[0,0,88,0,88,21,22,21,22,75,75,75,90,90,90,157,75,172,15,172,0,157,0,130,22,130,22,145,28,151,62,151,68,145,68,102,62,96,0,96]],
'6':[[0,15,15,0,75,0,90,15,90,42,68,42,68,27,62,21,28,21,22,27,22,75,75,75,90,90,90,157,75,172,15,172,0,157],lower],
'7':[[0,0,90,0,90,24,42,130,42,172,19,172,19,124,66,21,0,21]],
'8':[[0,15,15,0,75,0,90,15,90,74,78,86,90,98,90,157,75,172,15,172,0,157,0,98,12,86,0,74],upper,lower],
'A':[[0,16,16,0,74,0,90,16,90,172,68,172,68,104,22,104,22,172,0,172],box(22,22,46,60,5)],
'P':[[0,0,75,0,90,15,90,89,75,104,22,104,22,172,0,172],box(22,22,46,60,5)],
'-':[box(12,68,66,36,3)], ':':[]}
glyphs['9']=[[90-v if i%2==0 else 172-v for i,v in enumerate(p)] for p in glyphs['6']]

def coverage(ch):
    scale=0.73 if ch in 'AP' else 1
    lines=[]
    for p in glyphs[ch]:
        points=[(67.5+(x-45)*scale,120+(y-86)*scale) for x,y in zip(p[::2],p[1::2])]
        lines.extend(zip(points,points[1:]+points[:1]))
    mask=bytearray(240*136)
    for y in range(240):
        for sub in range(4):
            yy=y+(sub+.5)/4
            xs=sorted(round(4*(x+(yy-a)*(z-x)/(b-a))) for (x,a),(z,b) in lines if min(a,b)<=yy<max(a,b))
            for left,right in zip(xs[::2],xs[1::2]):
                for xx in range(left,right):
                    mask[y*136+xx//4]+=1
    return mask

def card(ch):
    rng=random.Random(71)
    data=bytearray(240*136)
    mask=coverage(ch)
    for y in range(240):
        row=y%120
        dy=min(row,119-row)
        grain=rng.choice([0,0,0,1])
        for x in range(135):
            dx=min(x,134-x)
            edge=min(dx-3,dy-2,(dx+dy-13)//2)
            v=1
            if edge>=0:
                v=(9 if y<120 else 7)-row//36+grain
                if edge==0: v=17 if row<60 else 3
                if edge==1: v=3
                if mask[y*136+x]:
                    ink=(62 if y<120 else 59)-row//45
                    v+=round((ink-v)*mask[y*136+x]/16)
                # Captive slotted fasteners with a dark well and machined lip.
                a,b=dx-14,min(y,239-y)-14
                r=a*a+b*b
                if r<=23: v=2 if r>13 else (18 if b<0 else 11)
                if r<=11 and abs(a-b)<=1: v=3
                if dx in (11,12) and 35<=min(y,239-y)<=49: v=14
                if ch==':':
                    u,w=abs(x-67),abs(min(y,239-y)-78)
                    d=max(u-22,w-15,u+w-33)
                    if d<=2: v=14 if d==2 else 2
                    if d<=-3: v=64 if d==-3 else (66 if w<9 else 65)
                    if d<=-4 and u in (6,7): v=65
                    if 39<=x<=95 and min(y,239-y) in (37,38): v=14
                    if 39<=x<=95 and 43<=min(y,239-y)<=48 and (x-39)%8<2: v=18
                if ch in 'AP':
                    if 49<=x<=85 and 27<=y<=34:
                        v=18 if (x+y//2)%10<5 else 5
                    if 203<=y<=210 and 15<=abs(x-67)<=33:
                        v=16 if abs(x-67)%8<3 else 5
                if 51<=x<=83 and 12<=y<=15:
                    v=67 if x<61 else (15 if x>64 else 4)
            data[y*136+x]=v
    return data

root=Path(__file__).resolve().parent
cards={ch:card(ch) for ch in '0123456789:AP-'}
for name,keys in [('cards','0123456789'),('symbols',':AP-')]:
    bank=b''.join(cards[ch] for ch in keys)
    assert len(bank)==len(keys)*32640 and len(set(map(bytes,cards.values())))==14
    (root/(name+'.bin')).write_bytes(bank)

# Use exactly the device palette for the proof.
source=(root/'code.py').read_text()
exec(source[source.index('def paint'):source.index('def layer')])
palette=[0]*256
paint(palette,100)
def chunk(name,data):
    return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data))
def proof(text,path):
    rows=bytearray()
    for y in range(240):
        rows.append(0)
        for ch in text:
            for x in range(143):
                c=palette[cards[ch][y*136+x]] if x<135 else 0
                if 110<=y<130 and (4<=x<11 or 124<=x<131):
                    c=palette[(9,22,38,27,17,9,5,3,12,6)[(y-110)%10]]
                if ch in 'AP' and (x-67)**2+(y-207)**2<33: c=0x27cc72
                rows.extend(c.to_bytes(3,'big'))
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',143*len(text),240,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b''))
proof('12:48:36P',root/'preview.png')
proof('0579A',root/'detail.png')
