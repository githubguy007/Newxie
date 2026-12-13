import struct, zlib

def chunk(name,data):
    return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data))
def proof(text,path,cards,palette):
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
