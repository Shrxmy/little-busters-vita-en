"""LucaSystem pictures (CZ0/CZ1/CZ3/CZ4), Vita and Switch. Format notes from wetor/LuckSystem."""
import struct
from PIL import Image
import numpy as np
HEAD0=12+1024
def unlzw(codes):
    D=[bytes([i]) for i in range(256)]+[b'']; w=b''; out=[]
    for c in codes:
        e=D[c] if c<len(D) else w+w[:1]
        out.append(e)
        if w: D.append(w+e[:1])
        w=e
    return b''.join(out)
def blocks(d,p):
    n=struct.unpack_from('<I',d,p)[0]; T=[struct.unpack_from('<2I',d,p+4+8*i) for i in range(n)]; p+=4+8*n; out=[]
    for c,r in T:
        b=unlzw(struct.unpack_from(f'<{c}H',d,p)); assert len(b)==r,(len(b),r); out.append(b); p+=2*c
    return b''.join(out)
def decode(b):
    k=b[2]-48; vita=struct.unpack_from('<I',b,4)[0]>0xffff   # Switch: header length; Vita: width and height
    h,w,H,bpp=(12,*struct.unpack_from('<3H',b,4)) if vita else struct.unpack_from('<I3H',b,4)
    if not vita: bpp&=0xff
    if bpp==248: bpp=8   # the Switch's way of saying 'palette'
    p=h; pal=None
    if bpp==8 : pal=np.frombuffer(b,np.uint8,1024,p).reshape(256,4); p+=1024
    raw=b[p:] if k==0 else blocks(b,p); n={8:1,24:3,32:4}[bpp]
    if k==4: a=np.concatenate([np.frombuffer(raw,np.uint8,w*H*3).reshape(H,w,3),np.frombuffer(raw,np.uint8,w*H,w*H*3).reshape(H,w,1)],-1)   # colour first, then transparency
    else: a=np.frombuffer(raw,np.uint8,w*H*n).reshape(H,w,n).copy()
    if k in(3,4):
        bh=(H+2)//3
        for y in range(H):
            if y%bh: a[y]+=a[y-1]
    if pal is not None: a=pal[a[:,:,0]]
    return a,vita,pal
def img(b):
    a,v,_=decode(b)
    if v: a=a[:,:,[2,1,0]+[3]*(a.shape[2]==4)]   # the Vita keeps blue first
    return Image.fromarray(a,'RGBA' if a.shape[2]==4 else 'RGB')
def lzw(raw,limit):
    """One table of 16-bit codes per block, starting over after `limit` codes, like the game's own files."""
    T=[];C=[];p=0
    while p<len(raw):
        D={bytes([i]):i for i in range(256)}; n=257; w=b''; c=[]; s=p
        while p<len(raw):
            k=w+raw[p:p+1]
            if k in D: w=k;p+=1;continue
            c.append(D[w]); D[k]=n; n+=1; w=b''
            if len(c)==limit: break
        if w: c.append(D[w])
        T.append((len(c),p-s)); C+=c
    return struct.pack('<I',len(T))+b''.join(struct.pack('<2I',*t) for t in T)+struct.pack(f'<{len(C)}H',*C)
def index(rgba,pal):
    """Nearest palette entry; colours weigh as much as they show."""
    f=lambda a:np.concatenate([a[...,:3].astype(np.int32)*a[...,3:].astype(np.int32)//255,a[...,3:].astype(np.int32)],-1)
    u,inv=np.unique(rgba.reshape(-1,4),axis=0,return_inverse=True); P=f(pal); U=f(u)
    near=np.concatenate([((U[i:i+4096,None]-P[None])**2).sum(-1).argmin(1) for i in range(0,len(U),4096)])
    return near[inv.ravel()].astype(np.uint8).tobytes()
def encode(orig,im,limit=65277,pal=None):
    """Vita CZ1 (256 colours) with orig's header and palette, or a new palette (blue first)."""
    if orig[8]==32: return orig[:4]+struct.pack('<2H',im.width,im.height)+orig[8:12]+lzw(np.array(im.convert('RGBA')).tobytes(),limit)   # full colour: no palette, red first
    assert orig[:3] in(b'CZ0',b'CZ1') and orig[8]==8
    pal=np.frombuffer(orig,np.uint8,1024,12).reshape(256,4) if pal is None else pal
    a=np.array(im.convert('RGBA'))[:,:,[2,1,0,3]]
    if orig[2]==48:   # CZ0: plain indexes; its header is longer, so the size and palette spots stay as they were
        assert im.size==struct.unpack_from('<2H',orig,4); return orig[:HEAD0]+index(a,pal)
    return orig[:4]+struct.pack('<2H',im.width,im.height)+orig[8:12]+pal.tobytes()+lzw(index(a,pal),limit)
def palette(im):
    """256 colours for a picture (blue first): the ones that show most, then a few rounds of averaging."""
    a=np.array(im.convert('RGBA')).reshape(-1,4)[:,[2,1,0,3]]; u,n=np.unique(a,axis=0,return_counts=True)
    if len(u)<=256: return np.concatenate([u,np.zeros((256-len(u),4),np.uint8)]).astype(np.uint8)
    f=lambda c:np.concatenate([c[...,:3].astype(np.float32)*c[...,3:]/255,c[...,3:].astype(np.float32)],-1); U=f(u); w=np.minimum(n,2000)**.5
    q=im.convert('RGBA').quantize(256,method=2); P=np.array(q.palette.getdata()[1] and list(q.palette.getdata()[1]),np.uint8).reshape(-1,4)[:,[2,1,0,3]]; P=np.concatenate([P,np.zeros((256-len(P),4),np.uint8)]); C=f(P)
    rng=np.random.default_rng(1)
    for _ in range(12):
        near=np.concatenate([((U[i:i+4096,None]-C[None])**2).sum(-1).argmin(1) for i in range(0,len(U),4096)]); W=np.bincount(near,w,256)
        for k in range(4): C[:,k]=np.where(W>0,np.bincount(near,w*U[:,k],256)/np.maximum(W,1e-9),C[:,k])
        far=((U-C[near])**2).sum(-1)*w; dead=np.where(W==0)[0]
        if len(dead): C[dead]=U[np.argsort(-far)[:len(dead)]]
    C[0]=0; o=C.copy(); o[:,:3]=np.where(C[:,3:]>0,C[:,:3]*255/np.maximum(C[:,3:],1e-3),0); return o.round().clip(0,255).astype(np.uint8)
