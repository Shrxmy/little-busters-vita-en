"""echeck.py <eboot.bin.elf> <built eboot.bin>: independent check of a patched program: unpack the FSELF and follow every table entry / movw+movt from the original to its new text."""
import struct,sys,zlib,eboot,re
def image(d,po,offs=None):
    im=bytearray(0x81300000-0x81000000)
    for k in(0,1):
        t,o,va,_,n,_,_,_=struct.unpack_from('<8I',d,po+32*k)
        if offs: so,sl=struct.unpack_from('<2Q',d,offs+32*k); s=zlib.decompress(d[so:so+sl]); assert len(s)==n
        else: s=d[o:o+n]
        im[va-0x81000000:va-0x81000000+n]=s
    return bytes(im)
e=open(sys.argv[1],'rb').read(); b=open(sys.argv[2],'rb').read(); ph,_,si=struct.unpack_from('<3Q',b,0x48)
a=image(e,struct.unpack_from('<I',e,28)[0]); n=image(b,ph,si); T=eboot.table(); T2={v:k for k,v in T.items()}
z=lambda d,p:d[p:d.index(0,p)]; first=a.index('理樹'.encode('cp932')+b'\0')-0x1000; end=struct.unpack_from('<I',e,struct.unpack_from('<I',e,28)[0]+16)[0]
def want(p):
    r=z(a,p)
    for c in('utf-8','cp932'):
        try: t=r.decode(c)
        except UnicodeDecodeError: continue
        return T[t].encode(c) if t in T and p%4==0 and a[p-1]==0 else r
    return r
bad=ok=tr=0
def cmp(p,q,w):
    global bad,ok,tr
    x,y=want(p),z(n,q)
    if x==y: ok+=1; tr+=x!=z(a,p)
    else:
        bad+=1
        if bad<12: print('BAD',w,hex(p),hex(q),z(a,p)[:40],x[:40],y[:40])
for k in range(0,len(a),4):
    v,w=struct.unpack_from('<I',a,k)[0]-eboot.A,struct.unpack_from('<I',n,k)[0]-eboot.A
    if first<=v<end and not first<=k<end: cmp(v,w,'table')
H,N=(struct.unpack(f'<{first//2}H',i[:first]) for i in(a,n))
for k in range(len(H)-5):
    if H[k]&0xfbf0==0xf240 and not H[k+1]&0x8000:
        for m in range(k+2,k+7):
            if m+1<len(H) and H[m]&0xfbf0==0xf2c0 and not H[m+1]&0x8000 and (H[m+1]^H[k+1])&0xf00==0:
                g=lambda X:(eboot.IMM(X[m],X[m+1])<<16|eboot.IMM(X[k],X[k+1]))-eboot.A
                if first<=g(H)<end: cmp(g(H),g(N),'code')
                break
diff=sum(H[k]!=N[k] for k in range(len(H))); print(sys.argv[2],'pointers ok',ok,'of them English',tr,'bad',bad,'code halfwords changed',diff)
