"""English pictures for the Vita, made from the official Switch ones. Writes build/<name>.PAK."""
import json,struct
from pathlib import Path
from PIL import Image
import numpy as np
import cz,pak
from vpak import vpak
SRC={n:Path(f'vita/{n}.PAK') for n in('PARTS','BATTLE','PT','GM','OTHCG','BGCG')}
sw=lambda n:[b for _,b in pak.pak(f'switch/{n}.PAK')[1]]
def save(name,new):
    """Same archive with some entries replaced; every other byte range keeps its content."""
    d=SRC[name].read_bytes(); n=struct.unpack_from('<I',d)[0]; T=[struct.unpack_from('<2I',d,8+8*i) for i in range(n)]
    out=bytearray(d[:min(o for o,_ in T)])
    for i,(o,l) in sorted(enumerate(T),key=lambda x:x[1][0]):
        b=new.get(i,d[o:o+l]); out+=bytes(-len(out)%0x800); struct.pack_into('<2I',out,8+8*i,len(out),len(b)); out+=b
    out+=bytes(-len(out)%0x800) if len(d)%0x800==0 else b''
    struct.pack_into('<I',out,4,len(out)); p=Path(f'build/{name}.PAK'); p.write_bytes(out)
    old,got=vpak(SRC[name]),vpak(p); assert len(old)==len(got) and all(g==new.get(i,o) for i,(o,g) in enumerate(zip(old,got)))
    print(name,len(new),'pictures',len(d),'->',len(out))
def scaled(m,f):  # shrink with see-through pixels weighted properly, or edges go dark
    a=np.array(m.convert('RGBA')).astype(np.float32); a[...,:3]*=a[...,3:]/255; w,h=round(m.width*f),round(m.height*f) if not isinstance(f,tuple) else 0
    c=np.stack([np.array(Image.fromarray(a[...,i]).resize((w,h),Image.LANCZOS)) for i in range(4)],-1).clip(0,255)
    c[...,:3]=np.where(c[...,3:]>0,c[...,:3]*255/np.maximum(c[...,3:],1),0).clip(0,255); return Image.fromarray(c.astype(np.uint8),'RGBA')
def names(vita,m,sp,vp,f):
    """14 names, one per row of sp pixels in m -> rows of vp pixels, left aligned."""
    o=Image.new('RGBA',vita.size)
    for r in range(14):
        c=m.crop((0,r*sp,m.width,(r+1)*sp)); c=c.crop((c.getbbox()[0],0,c.getbbox()[2],sp)); c=scaled(c,f)
        if c.width>vita.width-4: c=c.resize((vita.width-4,c.height),Image.LANCZOS)
        o.paste(c,(2,r*vp+(vp-c.height)//2))
    return o
def labels(v,x0,x1,line,right,S):
    """Seven stat labels: wipe the Japanese with the panel's own stripes, then lay the official text over it.
    `line` is the first separator; rows are 22 px here and 30 on the Switch. Panels are see-through, text and outline are not."""
    a=np.array(v); clear=x0-4 if right else x1+4; a[line-20:line+134,x0:x1]=a[line-20:line+134,clear:clear+1]; v=Image.fromarray(a)
    for r in range(7):
        x=(70,(152,157)[r]) if r<2 else (400,604) if right else (70,240)   # the numbers need the room: only "Arm Str", "Body Str"
        c=np.pad(S[347+30*r:375+30*r,x[0]:x[1]],((0,0),(0,8 if r<2 else 0),(0,0)))
        if r<2: c[18:25,-8:-1]=(0,0,0,255); c[20:23,-6:-3]=255   # and a full stop
        base=int(np.median(S[347:375,250:290,3])); c[...,3]=((c[...,3].astype(int)-base-4).clip(0)*255//(251-base)); on=np.where((c[...,:3].min(-1)>150).any(0)&(c[...,3]>0).any(0))[0]; m=Image.fromarray(c).crop((max(on[0]-2,0),0,on[-1]+3,28))
        m=scaled(m,.75)
        if m.width>88: m=m.resize((88,m.height),Image.LANCZOS)   # Concentration only
        v.alpha_composite(m,(x1-m.width if right else x0,line-21+22*r))
    return v
def battle():
    V=vpak(SRC['BATTLE']); S=sw('BATTLE'); im=lambda i:cz.img(S[i]); v=lambda i:cz.img(V[i]); new={}
    U=np.array(im(46)); m=labels(v(142),22,130,193,False,U); m=labels(m,232,331,193,True,U); new[142]=m
    new[263]=names(v(263),im(225),40,35,.875); new[264]=names(v(264),im(173+1),30,23,.6); new[314]=names(v(314),im(227),23,23,1.)
    m=v(257); e=Image.new('RGBA',m.size); q=m.crop((235,0,272,32)); g=m.crop((0,0,136,32)); e.paste(g,(50,0)); e.paste(q,(188,0)); new[257]=e
    for k in range(14):
        t=im(259+2*k); t=t.crop(t.getbbox()); t=scaled(t,min(.75,464/t.width))   # each fighter gets half the screen
        o=Image.new('RGBA',((t.width+15)//8*8,72)); o.paste(t,(4,(66-t.height)//2)); new[340+k]=o
    return V,new
def parts():
    """The status screen: stat labels, and the ten names under their capital-letter versions."""
    V=vpak(SRC['PARTS']); S=sw('BATTLE'); new={49:labels(cz.img(V[49]),504,606,215,False,np.array(cz.img(S[46])))}
    m=np.array(cz.img(V[64])); names=cz.img(S[172])
    for r in range(10):
        m[24+60*r:min(60+60*r,600)]=0
    m=Image.fromarray(m)
    for r in range(10):
        c=names.crop((0,40*r,400,40*r+40)); c=scaled(c.crop((c.getbbox()[0],0,c.getbbox()[2],40)),.7); m.alpha_composite(c,((256-c.width)//2,29+60*r))
    new[64]=m; return V,new
if __name__=='__main__':
    V,new=battle()
    row=lambda m,p:[(m.crop((0,r*p,m.width,(r+1)*p)).getbbox() or (0,0,0))[2]+1 for r in range(14)]; old=lambda i:cz.img(V[i])
    w=[(row(old(263),35),row(new[263],35)),(row(old(264),23),[max(z) for z in zip(row(new[264],23),row(new[314],23))])]
    Path('build/widths.json').write_text(json.dumps(w)); save('BATTLE',{i:cz.encode(V[i],m) for i,m in new.items()})
    V,new=parts(); save('PARTS',{i:cz.encode(V[i],m) for i,m in new.items()})
