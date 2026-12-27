"""LucaSystem PAK reader. Layout notes from wetor/LuckSystem (github.com/wetor/LuckSystem)."""
import struct,sys
from pathlib import Path
def pak(path):
    d=Path(path).read_bytes(); hl,n,first,bs=struct.unpack_from('<4I',d)
    p=0x20
    while struct.unpack_from('<I',d,p)[0]*bs!=hl: p+=4   # the entry table starts where the first offset equals the header length
    ents=[struct.unpack_from('<2I',d,p+8*i) for i in range(n)]
    q=p+8*n; raw=d[q:hl].split(b'\0'); names=[x.decode('utf-8','replace') for x in raw if x]
    if len(names)!=n:
        so=struct.unpack_from('<I',d,p-8)[0]; names=[x.decode('utf-8','replace') for x in d[so:hl].split(b'\0')[:n]]
    return d,[(names[i] if i<len(names) else str(first+i),d[o*bs:o*bs+l]) for i,(o,l) in enumerate(ents)]
if __name__=='__main__':
    d,e=pak(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
    for n,b in e: (out/n).write_bytes(b)
    print(len(e),sum(len(b) for _,b in e),[(n,len(b)) for n,b in e])
