"""Vita script codec: records of u8 opcode, u8 length in 16-bit words (opcode bit 7 = +256 words), payload."""
import struct
def rlen(b,o): return 2*(b[o+1]+(256 if b[o]&0x80 else 0))
def recs(b):
    o=0;r=[]
    while o<len(b):
        n=rlen(b,o); assert n>=2 and o+n<=len(b),(o,n); r.append((o,b[o:o+n])); o+=n
    return r
def head(op,n):
    """First two bytes for a record of n bytes."""
    w=n//2; assert n%2==0 and w<512,n; return bytes([(op&0x7f)|(0x80 if w>255 else 0),w&255])
def jumps(x):
    """Offsets of the u32 jump targets inside a record."""
    op=x[0]&0x7f
    if op in(0x0b,0x0c): return [2]
    if op in(0x0d,0x0e): return [x.index(0,2)+1]
    if op==0x0f:
        k=x.index(0,2)+1; return list(range(k,len(x)-3,4))
    return []
