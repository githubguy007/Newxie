"""Pack each theme as independent zlib streams, one per display card."""
import ast,struct,zlib
from pathlib import Path
for name in ('rebel','freighter'):
    src=Path('../themes')/name
    palette=ast.literal_eval((src/'code.py').read_text().split('COLORS = ')[1].splitlines()[0])
    raw=(src/'cards.bin').read_bytes()+(src/'symbols.bin').read_bytes()
    with open(name+'.pak','wb') as f:
        f.write(bytes([len(palette)]))
        for rgb in palette:f.write(bytes(rgb))
        for i in range(14):
            data=raw[i*32640:(i+1)*32640]
            blob=zlib.compress(data,9)
            assert len(data)==32640 and zlib.decompress(blob)==data
            f.write(struct.pack('>H',len(blob))+blob)
