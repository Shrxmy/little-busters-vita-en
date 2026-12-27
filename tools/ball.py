"""English pictures for batting practice (PT) and the baseball match (GM). Official Switch lettering where it exists."""
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import cz,pics
from pics import scaled,labels,sw
from vpak import vpak
FONT='C:/Windows/Fonts/ARLRDBD.TTF'
def text(t,size,fill,edge,w=2):
    f=ImageFont.truetype(FONT,size); x0,y0,x1,y1=f.getbbox(t,stroke_width=w); a=f.getbbox('Ay',stroke_width=w)
    m=Image.new('RGBA',(x1-x0,a[3]-a[1])); ImageDraw.Draw(m).text((-x0,-a[1]),t,fill,f,stroke_width=w,stroke_fill=edge); return m
def trim(m): b=m.getbbox(); return m.crop((b[0],0,b[2],m.height))
def noclub(m,gap=5):
    """'Soccer Club Captain' -> 'Soccer Captain': drop the second to last word."""
    on=(np.array(m)[...,:3].min(-1)>150)&(np.array(m)[...,3]>150); on=on.any(0); w=[];s=None;e=0
    for x in np.where(on)[0]:
        if s is None: s=x
        elif x-e>gap: w.append((s,e)); s=x
        e=x
    w.append((s,e)); a,b=w[-2][0],w[-1][0]; o=Image.new('RGBA',(m.width-(b-a),m.height)); o.paste(m.crop((0,0,a-2,m.height)),(0,0)); o.paste(m.crop((b-2,0,m.width,m.height)),(a-2,0)); return o
def rows(v,s,n,f,cap,align='l',club=False,x=0):
    o=Image.new('RGBA',v.size); vp,sp=v.height/n,s.height/n
    for r in range(n):
        c=s.crop((0,round(r*sp),s.width,round((r+1)*sp)))
        if not c.getbbox(): continue
        c=trim(c); c=trim(noclub(c)) if club and r>9 else c; c=scaled(c,f)
        if c.width>cap: c=c.resize((cap,c.height),Image.LANCZOS)
        px=x if align=='l' else (v.width-c.width)//2
        b=c.getbbox(); c=c.crop((0,b[1],c.width,b[3])); o.alpha_composite(c,(px,min(v.height-c.height,max(0,round(r*vp+(vp-c.height)/2)))))
    return o
def white(m,floor=110):
    """Only the bright lettering of an opaque picture."""
    a=np.array(m.convert('RGBA')); g=a[...,:3].min(-1).astype(int); a[...,3]=((g-floor).clip(0)*255//(255-floor)); a[...,:3]=255; return Image.fromarray(a)
def wipe(m,x0,y0,x1,y1,col): a=np.array(m); a[y0:y1,x0:x1]=a[y0:y1,col:col+1]; return Image.fromarray(a)
def vfill(m,x0,y0,x1,y1):
    """Replace a box by blending the rows just above and below it."""
    a=np.array(m).astype(float); t=np.linspace(0,1,y1-y0)[:,None,None]; a[y0:y1,x0:x1]=a[y0-1:y0,x0:x1]*(1-t)+a[y1:y1+1,x0:x1]*t; return Image.fromarray(a.round().astype(np.uint8))
def card(v,jp,en):
    """Take the kanji off a player card and put the name there in the same face as the one at the bottom."""
    J,E=np.array(jp).astype(int)[...,:3],np.array(en).astype(int)[...,:3]
    k=(np.abs(J-E).max(-1)>60)&(J.min(-1)>200); k[:10]=k[52:]=False; ys,xs=np.where(k)   # where the kanji sit on the Switch card
    x0,x1,y0,y1=max(int(xs.min()*.786)-8,11),min(int(xs.max()*.786)+8,152),max(int(ys.min()*.811)-8,13),int(ys.max()*.811)+9
    a=np.array(v).astype(float); box=a[y0:y1,x0:x1]; g=box[...,:3]; w=g.min(-1)>205; m=w.copy()
    for _ in range(5): m=m|np.roll(m,1,0)|np.roll(m,-1,0)|np.roll(m,1,1)|np.roll(m,-1,1)
    m[[0,-1]]=False; m[:,[0,-1]]=False; f=g.copy(); f[m]=g[~m].mean(0)
    for _ in range(600):
        n=(np.roll(f,1,0)+np.roll(f,-1,0)+np.roll(f,1,1)+np.roll(f,-1,1))/4; f[m]=n[m]
    box[...,:3]=f; v=Image.fromarray(a.round().astype(np.uint8)); return v
def named(v,jp,en,name):
    v=card(v,jp,en); f=ImageFont.truetype('C:/Windows/Fonts/impact.ttf',21); b=f.getbbox(name,stroke_width=2); m=Image.new('RGBA',(b[2]-b[0],b[3]-b[1]))
    ImageDraw.Draw(m).text((-b[0],-b[1]),name,(255,255,255,255),f,stroke_width=2,stroke_fill=(0,0,0,255)); m=m if m.width<=140 else m.resize((140,m.height),Image.LANCZOS)
    v.alpha_composite(m,(153-m.width,18)); return v
CARDS=['RIN NATSUME','KOMARI KAMIKITA','YUIKO KURUGAYA','KUDRYAVKA NOUMI','HARUKA SAIGUSA','MIO NISHIZONO','RIKI NAOE','MASATO INOHARA','KENGO MIYAZAWA','KENGO MIYAZAWA','KYOUSUKE NATSUME']
TIPS=[('Press Circle in time, or touch','and let go, to hit','the balls Rin throws.'),('Move Riki with the directional','buttons or by dragging.'),('Hold L with the directional','buttons, or use the left stick,','to move faster.'),('The radar at the top shows','where everyone is.'),('The red dot on the radar','is Kyousuke.'),('Press Triangle or flick up','to open the menu.'),('Hit the ball again when it','comes back to build a combo.'),('Longer combos help','everyone grow even more.'),('Hold Up while hitting','to roll the ball gently.'),('Hold Down while hitting','to send the ball far.')]
def practice():
    V=vpak(pics.SRC['PT']); S=sw('PT'); v=lambda i:cz.img(V[i]).convert('RGBA'); s=lambda i:cz.img(S[i]).convert('RGBA'); n={}
    m=v(0)
    for r,t in enumerate(TIPS):
        y=114*r; m=vfill(m,54,y+13,384,y+104)
        for i,l in enumerate(t): m.alpha_composite(text(l,20,(10,40,90,255),(255,255,255,255)),(57,y+13+30*i))
    n[0]=m; o=Image.new('RGBA',(200,176))
    for r in range(5): c=scaled(s(6).crop((0,48*r,256,48*r+48)),.72); o.alpha_composite(c,(8,34*r))
    n[5]=o
    m=vfill(v(27),28,28,376,60); t=text('End practice?',24,(255,255,255,255),(20,60,90,255)); m.alpha_composite(t,((410-t.width)//2,30)); n[27]=m
    m=v(28)
    for c in range(2):
        for r in range(2):
            x,y=128*c,40*r; m=wipe(m,x+16,y+5,x+112,y+34,x+13); t=text(('Yes','No')[c],20,((255,255,255,255),(240,255,130,255))[r],(20,60,80,255)); m.alpha_composite(t,(x+(128-t.width)//2,y+8))
    n[28]=m; n[127]=labels(wipe(v(127),0,26,93,36,97),5,93,54,False,np.array(cz.img(sw('BATTLE')[46])))
    W=v(132); K=[133,134,135,136,137,138,139,140,141,142,143]
    for k,i in enumerate(K):
        n[i]=named(v(i),s(136+2*k),s(137+2*k),CARDS[k]); x,y=172*(k%4),240*(k//4); W.paste(named(W.crop((x,y,x+172,y+240)),s(136+2*k),s(137+2*k),CARDS[k]),(x,y))
    n[132]=W
    o=Image.new('RGBA',(64,24)); t=text('Left',18,(255,255,255,255),(15,25,60,255)); o.alpha_composite(t,(6,1)); n[147]=o; n[148]=Image.new('RGBA',(32,32))
    o=v(151); e=s(168); a=np.array(o); a[...]=0; o=Image.fromarray(a)
    for r in range(3):
        for c in range(3):
            g=e.crop((152*c,84*r,152*c+152,84*r+80)); g=g.crop(g.getbbox()); o.paste(g.resize((127,62),Image.LANCZOS),(128*c,64*r))
    n[151]=o; n[159]=rows(v(159),s(175),10,.68,210,x=2); n[160]=s(177).resize((288,40),Image.LANCZOS); return V,n
def match():
    V=vpak(pics.SRC['GM']); S=sw('GM'); v=lambda i:cz.img(V[i]).convert('RGBA'); s=lambda i:cz.img(S[i]).convert('RGBA'); n={}
    n[3]=rows(v(3),s(4),18,1,388,'c'); m=v(109); L=cz.img(sw('BATTLE')[46]).convert('RGBA'); L=white(L)
    for r in range(7):
        y=132+27*r; m=wipe(m,18,y+3,96,y+18,96); t=L.crop((70,347+30*r,(152,157)[r] if r<2 else 240,375+30*r)); t=trim(t)
        t=scaled(t,.7); t=t if t.width<76 else t.resize((76,t.height),Image.LANCZOS); m.alpha_composite(t,(20,y+1)); r<2 and m.paste((255,255,255,255),(21+t.width,y+15,23+t.width,y+17))
    n[109]=m; n[112]=rows(v(112),s(117),19,.7,108,club=True); n[143]=rows(v(143),s(159),19,.5,104,club=True)
    n[114]=rows(v(114),s(120),9,.62,32); n[145]=rows(v(145),s(162),9,.52,32)
    o=Image.new('RGBA',v(115).size)
    for r,t in enumerate(('P','C','1B','2B','SS','3B','RF','CF','LF')): t=text(t,15,(170,255,235,255),(10,40,60,255)); o.alpha_composite(t,(47-t.width,19*r))
    n[115]=o; o=Image.new('RGBA',(88,92)); e=s(139)
    for r in range(2): c=scaled(e.crop((0,60*r,120,60*r+60)),.72); o.alpha_composite(c,(0,46*r+1))
    n[131]=o; n[133]=s(142).crop((0,0,164,66)).resize((136,66),Image.LANCZOS)
    for i,j in((136,147),(139,152)): b=v(i).getbbox(); o=Image.new('RGBA',v(i).size); e=s(j); o.paste(e.crop(e.getbbox()).resize((b[2]-b[0],b[3]-b[1]),Image.LANCZOS),b[:2]); n[i]=o
    m=v(137); e=scaled(s(149).crop((3,2,277,28)),.7); m.paste(e,(2,2)); n[137]=m
    for i,j,x in((140,154,150),(141,156,150)):
        m=wipe(v(i),26,3,66,20,x); m.alpha_composite(scaled(white(s(j).crop((32,4,206,30)),90),.68),(26,3)); n[i]=m
    m=s(169); m=scaled(m,.5); o=Image.new('RGBA',(384,143)); o.paste(m,(0,0)); n[147]=o; return V,n
if __name__=='__main__':
    import json
    wid=lambda m:[(m.crop((0,27*r,m.width,27*r+27)).getbbox() or (0,0,0))[2] for r in range(19)]
    for name,f in(('PT',practice),('GM',match)):
        V,n=f(); pics.save(name,{i:cz.encode(V[i],m) for i,m in n.items()})
        if name=='GM': pics.Path('build/widths-gm.json').write_text(json.dumps([(wid(cz.img(V[112])),[min(112,w+1) for w in wid(n[112])])]))
