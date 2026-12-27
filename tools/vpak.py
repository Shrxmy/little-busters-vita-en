"""Vita LucaSystem PAK: u32 count, u32 file size, then (u32 offset, u32 length) per entry; no names."""
import struct,sys
from pathlib import Path
def vpak(path):
    d=Path(path).read_bytes(); n,t=struct.unpack_from('<2I',d); assert t==len(d)
    return [d[o:o+l] for o,l in (struct.unpack_from('<2I',d,8+8*i) for i in range(n))]
if __name__=='__main__':
    out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True); e=vpak(sys.argv[1])
    for i,b in enumerate(e): (out/f'{i:04}').write_bytes(b)
    print(len(e),sum(map(len,e)))
