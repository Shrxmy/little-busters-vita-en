"""tcheck.py <eboot.bin.elf>: patch the program in memory and make sure every English text reads back whole at the address the game uses, with no plain ~."""
import struct,io,contextlib,re,sys; from pathlib import Path; import eboot
d=Path(sys.argv[1]).read_bytes(); po=struct.unpack_from('<I',d,28)[0]; seg=[struct.unpack_from('<5I',d,po+32*k) for k in(0,1)]; A=eboot.A
im=bytearray(seg[1][2]-A+seg[1][4])
for _,o,va,_,n in seg: im[va-A:va-A+n]=d[o:o+n]
old=bytes(im); lo=im.index('理樹'.encode('cp932')+b'\0')-0x1000; hi=seg[0][2]-A+seg[0][4]
with contextlib.redirect_stdout(io.StringIO()): eboot.patch(im,lo,hi)
T=eboot.table(); at=lambda b,o:b[o:b.index(b'\0',o)]; n=0; bad=[]
P=[(k*4,v-A) for k,v in enumerate(struct.unpack(f'<{len(old)//4}I',old[:len(old)&~3])) if lo<=v-A<hi]
def want(o):
    for enc in('utf-8','cp932'):
        try: t=at(old,o).decode(enc)
        except UnicodeDecodeError: continue
        if t in T: return T[t].encode(enc)
moved=set()
for q,o in P:   # by table pointer
    if o%4 or old[o-1] or not(w:=want(o)): continue
    a=struct.unpack_from('<I',im,q)[0]-A; n+=1; moved.add(o)
    if at(im,a)!=w: bad.append((hex(o),w,bytes(at(im,a))[:40]))
for m in re.finditer(rb'(?<=\0)[\x0a\x20-\xfe]+(?=\0)',old[lo:hi]):   # in place
    o=lo+m.start()
    if o%4 or o in moved or not(w:=want(o)): continue
    n+=1
    if at(im,o)!=w: bad.append((hex(o),w,bytes(at(im,o))[:40]))
print('texts read back',n,'wrong',len(bad),bad[:5],'plain ~:',sum('~' in v for v in T.values()))
