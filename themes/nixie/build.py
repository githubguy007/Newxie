"""Rasterize original bent-wire cathodes into an indexed theme."""
from math import cos, sin, pi, hypot, exp, sqrt
from pathlib import Path
import struct
import zlib

ROOT = Path(__file__).resolve().parent
W, H, STRIDE = 135, 240, 136
KEYS = '0123456789:AP-'

def ellipse(x, y, rx, ry):
    return [(x+rx*cos(t*pi/96), y+ry*sin(t*pi/96)) for t in range(193)]

def path(x,y,*parts):
    pts=[(x,y)]
    for part in parts:
        a,b=pts[-1]
        if len(part)==2:
            pts.append(part)
            continue
        c,d,e,f,g,h=part
        for j in range(1,49):
            t=j/48
            u=1-t
            pts.append((u**3*a+3*u*u*t*c+3*u*t*t*e+t**3*g,
                        u**3*b+3*u*u*t*d+3*u*t*t*f+t**3*h))
    return pts

six=path(94,41,(63,64,29,99,30,148),(31,204,105,202,105,147),
         (105,97,43,91,30,140))
wires={
 '0':[ellipse(67,114,38,74)],
 '1':[path(39,69,(72,40),(72,188)),path(43,188,(100,188))],
 '2':[path(29,78,(30,23,108,29,105,81),(104,110,60,138,29,188),(107,188))],
 '3':[path(33,41,(102,41),(61,103),(114,92,121,175,79,186),(55,194,34,180,29,161))],
 '4':[path(85,188,(85,40),(23,147),(111,147))],
 '5':[path(102,41,(39,41),(33,108),(75,78,105,110,105,143),(105,195,45,205,28,165))],
 '6':[six], '7':[path(28,42,(106,42),(68,110,54,152,50,188))],
 '8':[ellipse(67,73,32,33),ellipse(67,147,39,41)],
 '9':[[(134-x,228-y) for x,y in six]],
 ':':[ellipse(67,y,3,3) for y in (82,146)],
 'A':[path(32,168,(67,60),(102,168)),path(44,133,(90,133))],
 'P':[path(40,168,(40,61),(71,61),(112,61,112,120,71,120),(40,120))],
 '-':[path(39,114,(95,114))]
}

def ramp(stops):
    result=[]
    for (i,a),(j,b) in zip(stops,stops[1:]):
        for k in range(j-i):
            result.append(tuple(round(x+(y-x)*k/(j-i)) for x,y in zip(a,b)))
    return result+[stops[-1][1]]

# Separate glass and metal from the luminous palette so the tube stays
# visible while the outgoing cathode extinguishes.
colors = ramp([(0,(1,1,3)),(14,(24,23,28)),(32,(66,69,76)),(63,(182,196,206))])
colors += ramp([(0,(13,8,9)),(22,(65,19,9)),(47,(156,34,3)),
                (72,(249,63,4)),(97,(255,126,15)),(116,(255,201,88)),(127,(255,237,176))])
colors += ramp([(0,(12,6,4)),(31,(149,95,51))])

def distance(lines):
    out=[400.0]*(STRIDE*H)
    for pts in lines:
        for (x,y),(u,v) in zip(pts,pts[1:]):
            dx,dy=u-x,v-y
            length=dx*dx+dy*dy or 1
            for j in range(max(0,int(min(y,v))-19),min(H,int(max(y,v))+21)):
                b=j-y
                for i in range(max(0,int(min(x,u))-19),min(W,int(max(x,u))+21)):
                    a=i-x
                    t=min(1,max(0,(a*dx+b*dy)/length))
                    k=j*STRIDE+i
                    out[k]=min(out[k],(a-t*dx)**2+(b-t*dy)**2)
    return [sqrt(v) for v in out]

def mesh(x,y):
    # Hexagonal anode screen, with staggered joints.
    a=x%12
    b=(y+5*(x//12%2))%10
    return (a<5 and b==0) or (a>=5 and min(b,10-b)==round((a-5)*5/7))

def envelope(x,y):
    d=abs(x-67)
    curve=hypot(d,max(0,52-y,y-182))-60
    if 211<=y<235 and d<54:
        if y in (211,213,232,234):return 26 if y in (211,232) else 4
        if y in (214,230):return 192+int(29-d*.38)
        return 5+(x%6==0)*6+int((54-d)/13)
    if y>=235:
        return 209 if d<46 and x%15 in (5,6,7,8) else 0
    if curve>0 or y<5:return 0
    if y<29:
        q=hypot(d/61,(y-30)/25)
        if q>1:return 0
        if q>.94:return 26 if x<70 else 16
        if .73<q<.82 and x<54:return 37
    if curve>-2:return 26 if x<67 else 17
    if curve>-4:return 7
    if 27<y<207 and d in (49,50,51):return 202+(d-49)*5
    if y in (26,27,198,199) and d<53:return 213 if y%2 else 199
    if y>=200 and d<44 and x%11<3:return 207
    if 32<y<201 and x in (13,14,119):return 30 if x==14 else 17
    if 45<y<123 and x==16:return 41
    if 20<y<210 and d<49:return 5
    return 9

def render(ch,dist,ghost):
    data=bytearray(STRIDE*H)
    for y in range(H):
        for x in range(W):
            k=y*STRIDE+x
            value=envelope(x,y)
            if 19<y<199 and abs(x-67)<49:
                r=dist[k]
                grid=mesh(x,y)
                value=6+int(4*(1-abs(x-67)/50))
                if ghost[k]<.8:value=16
                if grid:value+=5
                if r<18:
                    glow=67*exp(-r*r/13)+33*exp(-r*r/96)+26*exp(-r*r/1.9)
                    if grid:glow*=.84
                    value=64+round(glow)
                    if r>10 and grid:value=16
            data[k]=value
    return data

def chunk(name,data):
    return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data))

def preview(cards, text, name):
    data=bytearray()
    for y in range(H):
        data.append(0)
        for ch in text:
            for x in range(W):
                rgb=colors[cards[ch][y*STRIDE+x]]
                if ch in 'APНУДВ' and hypot(x-67,y-207)<6:rgb=(39,204,114)
                data.extend(rgb)
    header=struct.pack('>IIBBBBB',len(text)*W,H,8,2,0,0,0)
    (ROOT/name).write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',header)+
                            chunk(b'IDAT',zlib.compress(data))+chunk(b'IEND',b''))

if __name__=='__main__':
    masks={key:distance(wires[key]) for key in KEYS}
    ghost=list(map(min,*(masks[c] for c in '02845')))
    cards={c:render(c,masks[c],ghost if c.isdigit() else masks[c]) for c in KEYS}
    with (ROOT.parents[1]/'firmware/assets/nixie.pak').open('wb') as f:
        f.write(bytes([len(colors)]))
        for rgb in colors:f.write(bytes(rgb))
        for key in KEYS:
            data=zlib.compress(cards[key],9)
            f.write(struct.pack('>H',len(data))+data)
    preview(cards,'12:48:36P','preview.png')
    preview(cards,'0579A','detail.png')
