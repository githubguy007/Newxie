"""Build the Neon Run clock cards and a nine-panel proof, standard library only."""
from pathlib import Path
import struct
import zlib

ROOT = Path(__file__).resolve().parent
COLORS = (0x020316,0x0D1465,0x2442EC,0x457CFF,0x739FFF,0xFFE2BB,
          0x6C270B,0xE88908,0xFFCF14,0xFFEA46,0xFFF8AC,0xEC348D,
          0xFF92CF,0x26E8F7,0xA3FFFF,0x471658,0xBD52FA,0xFFFFFF)
GLYPHS = {
 '0':[62,127,99,99,99,99,99,127,62],
 '1':[12,28,60,12,12,12,12,63,63],
 '2':[62,127,99,7,30,60,112,127,127],
 '3':[62,127,3,6,28,6,3,127,62],
 '4':[6,14,30,54,102,127,127,6,6],
 '5':[127,127,96,126,127,3,99,127,62],
 '6':[30,62,96,126,127,99,99,127,62],
 '7':[127,127,3,6,12,24,48,48,48],
 '8':[62,127,99,99,62,99,99,127,62],
 '9':[62,127,99,99,127,63,3,62,60],
 'A':[28,62,119,99,99,127,127,99,99],
 'P':[126,127,99,99,127,126,96,96,96],
 '-':[0,0,0,0,127,0,0,0,0]
}
KEYS='0123456789:AP-'

def card(ch):
    data=bytearray(136*240)
    def rect(x,y,w,h,c):
        assert 0<=x<x+w<=135 and 0<=y<y+h<=240
        for j in range(y,y+h):
            data[j*136+x:j*136+x+w]=bytes([c])*w

    def rail(x,y,w,h):
        for inset,cut,c in [(0,4,1),(1,3,3),(3,2,2),(4,1,0)]:
            a,b=x+inset,y+inset
            u,v=w-2*inset,h-2*inset
            rect(a+cut,b,u-2*cut,v,c)
            rect(a,b+cut,u,v-2*cut,c)
            if cut>1:rect(a+1,b+1,u-2,v-2,c)

    for x in (3,80):
        rail(x,4,52,16)
        rail(x,188,52,15)
    for x in (4,118):
        rail(x,32,13,53)
        rail(x,120,13,55)
    for x in (0,120):
        for y in (24,91,101,111,180):
            rect(x+5,y,4,4,5)
    for y in (9,192):
        rect(63,y,9,9,11)
        rect(65,y+2,5,5,12)
    rail(2,227,131,12)
    for x in range(5,135,15):
        rect(x,214,4,4,5)

    if ch==':':
        for cy in (60,148):
            for r,c in [(18,15),(14,11),(11,12),(8,17)]:
                for y in range(-r,r+1):
                    dx=int((r*r-y*y)**.5)
                    rect(67-dx,cy+y,2*dx+1,1,c)
        # Twin antennae and side thrusters on a miniature hovercraft.
        for y,bits in enumerate(('00100000100','00010001000','00111111100',
                                 '01111111110','11000100011','11010101011',
                                 '11000100011','01111111110','00110001100')):
            for x,b in enumerate(bits):
                if b=='1':rect(40+5*x,82+5*y,5,5,14 if y<4 else 13)
        for x in (25,95):
            rect(x,98,15,14,16)
            rect(x+4,101,7,8,12)
    else:
        small=ch in 'AP'
        w,h=(10,12) if small else (12,15)
        left,top=(135-7*w)//2,(207-9*h)//2
        for shift,tone in [(5,15 if small else 6),(3,16 if small else 7),(0,None)]:
            for row,mask in enumerate(GLYPHS[ch]):
                for col in range(7):
                    if mask & (64>>col):
                        x,y=left+col*w,top+row*h+shift
                        c=tone or ((14 if row<4 else 13) if small else (9 if row<5 else 8))
                        rect(x,y,w,h,c)
                        if not shift and (row==0 or not GLYPHS[ch][row-1] & (64>>col)):
                            rect(x,y,w,2,17 if small else 10)
        if small:
            rect(55,187,25,36,0)
    return data

def chunk(name,data):
    return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data))

def proof(cards,text,name):
    rows=bytearray()
    for y in range(240):
        rows.append(0)
        for i,ch in enumerate(text):
            for x in range(135):
                c=COLORS[cards[ch][136*y+x]]
                if ch in 'AP' and (x-67)**2+(y-207)**2<33:c=0x27CC72
                dx=2*135+82-(135*i+x)
                if 0<=dx<10 and abs(y-216)<=5-abs(5-dx):c=0xFFF79B
                if 11<=dx<=33 and abs(y-216)<3:c=0xFF7624 if dx<23 else 0xDB287C
                rows.extend(c.to_bytes(3,'big'))
    header=struct.pack('>IIBBBBB',135*len(text),240,8,2,0,0,0)
    (ROOT/name).write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',header)+
                             chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b''))

if __name__=='__main__':
    cards={ch:card(ch) for ch in KEYS}
    assert len(set(map(bytes,cards.values())))==14
    with (ROOT.parents[1]/'firmware/assets/arcade.pak').open('wb') as out:
        out.write(bytes([len(COLORS)]))
        for rgb in COLORS:out.write(rgb.to_bytes(3,'big'))
        for key in KEYS:
            data=zlib.compress(cards[key],9)
            out.write(struct.pack('>H',len(data))+data)
    proof(cards,'12:48:36P','preview.png')
    proof(cards,'0579A','detail.png')
