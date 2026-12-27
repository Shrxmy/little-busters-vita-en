"""English OTHCG.PAK: captions, panels, dates, song names. Pictures come from the official Switch ones; text the Switch keeps in its program is drawn here."""
import sys,struct
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import cz; from pics import SRC,save,scaled,sw; from vpak import vpak
V=vpak(SRC['OTHCG']); S=sw('OTHCG')
v=lambda i:cz.img(V[i]).convert('RGBA'); s=lambda i:cz.img(S[i]).convert('RGBA'); N=lambda w,h:Image.new('RGBA',(w,h))
CAP={**{138+k:222+2*k for k in range(59)},**{472+k:579+2*k for k in range(95)},**{640+k:790+2*k for k in range(9)},698:861,699:863}
GROUPS=[range(138,147),range(147,152),range(152,164),range(164,197),range(472,487),range(487,506),range(506,545),range(545,548),range(548,567),range(640,649),range(698,700)]
def ink(m,t=8):
    a=np.array(m)[...,3]>t; x=np.where(a.any(0))[0]; y=np.where(a.any(1))[0]; return (x[0],y[0],x[-1]+1,y[-1]+1)
def light(m): a=np.array(m).astype(int); k=a[...,3]>.8*a[...,3].max(); return a[k][:,:3].mean()
def like(m,ref):   # some captions are black on the Switch and white here
    if abs(light(m)-light(ref))>90: a=np.array(m); a[...,:3]=255-a[...,:3]; m=Image.fromarray(a)
    return m
def capw(i): b=ink(s(CAP[i])); return b[2]-b[0]
def caption(i,f):
    o,e=v(i),like(s(CAP[i]),v(i)); b=ink(e); e=e.crop((b[0],0,b[2],e.height)); rows=16 if e.height>1000 else 1; h=e.height//rows; p=66 if rows>1 else o.height
    w=max(o.width,-(-round(e.width*f+24)//16)*16); assert w<=960; r=N(w,o.height)
    for k in range(rows):
        c=e.crop((0,k*h,e.width,k*h+h)); c=scaled(c,f) if f<1 else c; r.paste(c,((w-c.width)//2,k*p+(p-c.height)//2))
    return r
F=lambda z,b=1:ImageFont.truetype('C:/Windows/Fonts/verdana%s.ttf'%('b' if b else ''),z)
def write(m,xy,t,z,fill,line,wide=2,bold=1,anchor='la',limit=None,heavy=0):
    """Outlined text, drawn four times bigger and shrunk."""
    f=F(z*4,bold); L=t.split('\n'); d=ImageDraw.Draw(N(1,1)); b=d.textbbox((0,0),t.replace('○','    '),f); W=b[2]//4+2*wide+6; H=z*2; g=N(W*4,H*4); q=ImageDraw.Draw(g)
    if limit: assert b[2]/4<=limit,(t,b[2]/4,limit)
    p=(wide+2)*4; ring=[]   # Verdana has no circle for the button: leave room and draw one
    while '○' in t: x=f.getlength(t[:t.index('○')]); ring.append((p+x+z*.25,p+z*1.1,p+x+z*.25+z*3.6,p+z*4.7)); t=t.replace('○','    ',1)
    q.text((p,p),t,font=f,fill=line,stroke_width=wide*4,stroke_fill=line)
    for c in ring: q.ellipse(tuple(v+(-wide*4 if n<2 else wide*4) for n,v in enumerate(c)),outline=line,width=wide*8+z//2)
    q.text((p,p),t,font=f,fill=fill,stroke_width=heavy,stroke_fill=fill)
    for c in ring: q.ellipse(c,outline=fill,width=z//2)
    g=scaled(g,.25); x,y=xy; x-={'l':wide+2,'m':g.width//2,'r':g.width-wide-2}[anchor[0]]; m.alpha_composite(g,(max(int(x),0),int(y)-wide-2))
def panel(i,e):
    m=s(e)
    if i==103: a=np.array(m); m=Image.fromarray(np.concatenate([a[:150],a[158:]]))   # 9 lines taller than the Vita's: drop one stripe
    o=N(*v(i).size); o.paste(m.crop((0,0,*o.size)),(0,0)); return o
NAVY=(6,56,106,255); WHITE=(255,)*4; CREAM=(241,244,198,255)
def bands(m,gap=2):
    a=(np.array(m)[...,3]>40).any(1); r=[];on=None
    for y,t in enumerate([*a,False]):
        if t and on is None: on=y
        if not t and on is not None: r.append((on,y)); on=None
    return r
def lines(i,L,z=20,small=16):
    o=v(i); r=N(*o.size); y0=bands(o)[0][0]
    for k,t in enumerate(L):
        lo=t[0]=='('; write(r,(480,y0+2+k*30),t,small if lo else z,CREAM if lo and i!=344 else WHITE,NAVY,3,anchor='m',limit=940)
    return r
def shooting():
    o=v(344); r=N(*o.size); T=[('Tap the screen in the direction Saya points to,','or aim with the left stick.','(You can also aim with the rear touch pad.)'),('Tap the screen in the direction Saya points to,','or aim with the left stick and press ○,','to shoot within the time limit.','(You can also shoot with the rear touch pad.)'),('Shoot twice in the direction indicated by Saya.',),('Tap the Darkness Executives that appear,','or aim with the left stick','and press ○ to shoot.','(You can also shoot with the rear touch pad.)')]
    B=bands(o); blocks=[[B[0]]]
    for b in B[1:]:
        if b[0]-blocks[-1][-1][1]>14: blocks.append([])
        blocks[-1].append(b)
    print('344 blocks',[(b[0][0],b[-1][1]) for b in blocks]); a=np.array(o)[...,3]
    for b,t in zip(blocks,T):
        x=np.where((a[b[0][0]:b[-1][1]]>40).any(0))[0]; y=b[0][0]; st=(b[-1][1]-b[0][0])/len(t); c=(x[0]+x[-1])//2
        for k,l in enumerate(t): write(r,(c,y+st*k+st*.12),l,16 if l[0]=='(' else 20,WHITE,NAVY,3,anchor='m')
    return r
def buttons():
    m=v(345); a=np.array(m)
    for y in(0,66):
        for x0,x1,src in((46,212,216),(284,434,436)): a[y+8:y+40,x0:x1]=a[y+8:y+40,src:src+1]
    m=Image.fromarray(a)
    for y in(0,66):
        for x,t in((134,'Left Stick Mode'),(362,'Touch Mode')): write(m,(x,y+16),t,14,(225,225,225,255) if not y else WHITE,(0,0,0,0),0,anchor='m')
    return m
def gauge():
    """The text sits on a pattern of hearts: patch it with the same pattern from a clean spot, then write."""
    m=v(367); a=np.array(m).astype(int); inner=(slice(14,192),slice(44,756)); p=a[inner]; bad=p[...,3]>90   # the panel is see-through, the text is not
    bad=np.array(Image.fromarray((bad*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7)))>0; ok=~bad
    def shift(dys,dxs):
        best=(1e9,)
        for dy in dys:
            for dx in dxs:
                A,B=p[dy:,dx:,1],p[:p.shape[0]-dy,:p.shape[1]-dx,1]; k=ok[dy:,dx:]&ok[:p.shape[0]-dy,:p.shape[1]-dx]
                if k.sum()>4000: best=min(best,(np.abs(A-B)[k].mean(),dy,dx))
        assert best[0]<4,best; return best[1:]
    (_,ax),(by,bx)=shift([0],range(10,90)),shift(range(10,80),range(0,60)); q=p.copy(); todo=bad.copy()
    for n in range(1,40):
        for i in range(-8,9):
            for j in range(-n,n+1):
                if max(abs(i),abs(j))!=n or not todo.any(): continue
                Y,X=np.where(todo); y,x=Y+i*by,X+i*bx+j*ax; k=(y>=0)&(y<p.shape[0])&(x>=0)&(x<p.shape[1]); Y,X,y,x=Y[k],X[k],y[k],x[k]; k=ok[y,x]; q[Y[k],X[k]]=p[y[k],x[k]]; todo[Y[k],X[k]]=False
    assert not todo.any(),todo.sum(); a[inner]=q; m=Image.fromarray(a.astype(np.uint8))
    for k,t in enumerate(['Saya has acquired the Ecstasy gauge.','The Ecstasy gauge is charged when Saya takes damage.','Once the gauge is fully charged, Saya will enter','Ecstasy mode and her HP will be fully restored.']): write(m,(52,34+k*34),t,20,WHITE,(200,0,110,255),2,limit=700)
    return m
def finish():
    a=np.array(v(395)); x0,x1=352,592; a[:,x0:x1]=a[:,x0-6:x0-5]; m=Image.fromarray(a); e=s(456).crop((500,20,790,108)); q=np.array(e).astype(int); bg=np.array(s(456)).astype(int)[20:108,498:499]; d=np.abs(q-bg)[...,:3].max(-1)
    k=np.array(Image.fromarray(((d>10)*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)))>0; q[...,3]=np.where(k,255,0); e=Image.fromarray(q.astype(np.uint8)); e=scaled(e.crop(ink(e)),.75); m.alpha_composite(e,((960-e.width)//2,(104-e.height)//2)); return m
def menu():
    m=v(397); a=np.array(m); e=s(459); a[178:201,5:293]=a[190,5]; m=Image.fromarray(a); q=np.array(e)
    for x0,x1,c in((4,162,54),(166,296,150),(310,454,245)):
        l=e.crop((x0,257,x1,286)); w=np.array(l).astype(int); panelc=w[0,0]; w[np.abs(w-panelc).max(-1)<14]=0; l=Image.fromarray(w.astype(np.uint8)); l=l.crop(ink(l)); l=scaled(l,min(.7,92/l.width)); m.alpha_composite(l,(c-l.width//2,181+(20-l.height)//2))
    return m
def dates():
    o,e=v(629),s(773); r=N(*o.size); p,q=o.height/18,e.height/18
    for k in range(18):
        c=e.crop((0,round(k*q),e.width,round(k*q+q))); b=ink(c); t=ink(o.crop((0,round(k*p),o.width,round(k*p+p)))); c=c.crop(b); r.paste(c,(int(t[0]),round(k*p)+int(t[1]+t[3]-c.height)//2))
    return r
def fit(i,m,at='m',f=1.):
    o=v(i); b=ink(m); m=m.crop(b); f=min(f,(o.width-4)/m.width,o.height/m.height); m=scaled(m,f) if f<1 else m; t=ink(o); r=N(*o.size)
    x={'m':(t[0]+t[2]-m.width)//2,'l':t[0],'r':t[2]-m.width}[at]; r.paste(m,(int(min(max(x,0),o.width-m.width)),int(min(max((t[1]+t[3]-m.height)//2,0),o.height-m.height)))); return r
def lyric(k):
    o,e=v(80+k),s(147+k); e=scaled(e.crop(ink(e)),.75); w=max(640,-(-(e.width+8)//16)*16); r=N(w,30); r.paste(e,((w-e.width)//2,(30-e.height)//2)); return r
def staff(k):
    e=s(106+2*k); x,y,w,h=struct.unpack_from('<4H',S[106+2*k],16); o=v(68+k); r=N(960,544); m=scaled(e,.75); r.paste(m,(round(x*.75),2+round(y*.75)))
    if k==11:   # the Vita's own logo and copyright line stay
        q=np.array(r); q[np.array(o)[...,3].any(1).nonzero()[0][0]+30:]=0; r=Image.fromarray(q); a=np.array(o); a[:ink(o)[1]+30]=0; r.alpha_composite(Image.fromarray(a))
    return r
def flicker(i,e,cw,ch):
    """A sheet of frames with the word blurred by different amounts: give the English word each frame's own blur."""
    o=v(i); x0=0; E=s(e).crop((0,990,1280,1056)); E=like(E,o); E=E.crop(ink(E)); E=scaled(E,min(1,(cw-8)/E.width)); r=N(*o.size); cells=[(x,y) for y in range(0,o.height-ch+1,ch) for x in range(0,5*cw,cw)]
    A={c:np.array(o.crop((c[0],c[1],c[0]+cw,c[1]+ch)))[...,3].astype(float) for c in cells}; c0=max(A,key=lambda c:np.abs(np.diff(A[c],axis=1)).sum()); sharp=Image.fromarray(A[c0].astype(np.uint8)); B=[np.array(sharp.filter(ImageFilter.GaussianBlur(g/2)) if g else sharp).astype(float) for g in range(13)]
    base=N(cw,ch); base.paste(E,((cw-E.width)//2,(ch-E.height)//2)); rgb=np.array(o)[...,:3][np.array(o)[...,3]>200].mean(0)
    for c in cells:
        if A[c].max()<4: continue
        er=[]
        for g,b in enumerate(B): k=(A[c]*b).sum()/max((b*b).sum(),1); er.append((((A[c]-k*b)**2).sum(),g,k))
        _,g,k=min(er); al=np.array(base.getchannel('A').filter(ImageFilter.GaussianBlur(g/2)) if g else base.getchannel('A'))*min(k,1.1); f=np.zeros((ch,cw,4),np.uint8); f[...,:3]=rgb; f[...,3]=al.clip(0,255); r.paste(Image.fromarray(f),c)
    return r
def bye():
    o,e=v(700),like(s(865),v(700)); r=N(*o.size); b=bands(e); q=e.height/14
    for k,j in enumerate((1,3,4,6,8,9,11,12,13)): c=scaled(e.crop((0,round(j*q),e.width,round(j*q+q))),290/ink(e)[2]); r.paste(c,(8,k*66+(66-c.height)//2))
    return r
P=dict(m='Jun Maeda',o='Shinji Orito',t='Magome Togoshi',z='Ryo Mizutsuki',M='Manack',P='PMMK',J='MintJam')
SONGS='''Little Busters! -ecstasy ver.-|
RING RING RING!|
Magic Ensemble|P P
Melancholy of a Noisy Girl|P P
Exotic Toybox|P P
Heart-colored Capriccio|M M
Approaching the Light|o M
Will&Wish|o M
The Cat, the Glass, and the Round Moon|m M
Run|m moresis, Manack
BOYS DON'T CRY|m M
BOYS DON'T CRY ~intro only~|m M
Up in the Morning|m z
Quiet Hubbub|P P
MY BRAVE SMILE|P P
Slow Curve|m M
Girls at 4:30 PM|o t
Day Game|o o M
Ticktack Routine|P P
Race|P P
Thin Chronicle|P P
Two Sugars|P P
Amenochi Hare ~instrumental~|P P
Mission possible ~but difficult task~|o o
Heroic Battle|t t
Mortal Combat|o o M
Unpleasant Experience|M M
Parhelion|M M
Labyrinth|Shinji Orito + Ishisan;o
Shadow Buster|Shinji Orito + Ishisan;o
Thinking Time|M M
Sha La La Ecstasy|M M
Lamplight|m M
In the Town of Unending Rain|M M
If I Realized in Time|o o
glassware|m M
Let's Return|m M
Incommunicable Message|M M
Untitled “Playing a Capriccio for Your Love”|M M
Saya's Melody|m M
Just One Magic Word|P P
Song for friends ~instrumental~|m m
Haruka Kanata ~instrumental~|m M
Little Melody|m z
The Boys' Farewell ~piano only~|P P
A World Where Nothing Happened|P P
A World is Born|P P
Regret|P P
The Boys' Farewell|P P
Haruka Kanata|
Alicemagic|
Amenochi Hare|
Song for friends|
Alicemagic -Rockstar Ver.-|
Saya's Song|
Little Busters! -Little Jumper Ver.-|'''.split('\n'); assert len(SONGS)==56
CREDITS={0:['Lyrics/Music: Jun Maeda','Arr.: Nakazawa, Ozaki','Mix: MintJam','Vocals: Rita'],1:['Music: Jun Maeda','Arr.: Manack'],31:['Music: Manack','Arr.: Manack','Cho.: H. Shimotsuki'],49:['Lyrics: Jun Maeda','Music: Jun Maeda','Arr.: Manack','Vocals: Rita'],50:['Lyrics: Yuto Tonokawa','Music: Shinji Orito','Arr.: MintJam','Vocals: Rita'],51:['Lyrics: Leo Kashida','Music: PMMK','Arr.: PMMK','Vocals: Rita'],52:['Lyrics: Jun Maeda','Music: Jun Maeda','Arr.: MintJam','Vocals: Rita'],53:['Lyrics: Yuto Tonokawa','Music: Shinji Orito','Arr.: MintJam','Vocals: Rita'],54:['Lyrics: Jun Maeda','Music: Jun Maeda','Arr.: ANANT-GARDE EYES','Vocals: Lia'],55:['Lyrics/Music: Jun Maeda','Arr.: Nakazawa, Ozaki','Mix: Kazuya Takase','Vocals: Rita']}
SPLIT={3:('Melancholy of a','Noisy Girl'),5:('Heart-colored','Capriccio'),8:('The Cat, the Glass,','and the Round Moon'),26:('Unpleasant','Experience'),33:('In the Town of','Unending Rain'),34:('If I Realized','in Time'),37:('Incommunicable','Message'),38:('Untitled “Playing a','Capriccio for Your Love”'),40:('Just One','Magic Word'),45:('A World Where','Nothing Happened')}
def credit(k):
    if k in CREDITS: return CREDITS[k]
    c=SONGS[k].split('|')[1]
    if ';' in c: a,b=c.split(';'); return ['Music: '+a,'Arr.: '+P[b]]
    if 'moresis' in c: return ['Music: Jun Maeda','Arr.: moresis, Manack']
    c=c.split(); return ['Music: '+P[c[0]],'Arr.: '+P[c[1]]]+(['Arr. Help: '+P[c[2]]] if len(c)>2 else [])
def card(k):
    r=N(208,119); t=SONGS[k].split('|')[0]; two=SPLIT.get(k)
    if not two:
        for c in(' ~',' -'):
            if c in t: j=t.index(c); two=(t[:j],t[j+1:])
    I=(252,255,240,255); O=(157,49,0,255)
    if two: write(r,(8,0),two[0],14,I,O,2,limit=198); write(r,(202,16),two[1],12,I,O,2,anchor='r',limit=196)
    else: write(r,(8,8),t,14,I,O,2,limit=198)
    for j,l in enumerate(credit(k)): write(r,(8,46+17.5*j),l,12,I,O,2,limit=198)
    return r
JP=[2,3,4,5,6,8,9,12,13,15,16,17,18,19,20,21,22,24,25,26,27,32,33,34,36,37,38,40,42,44,45,46,47,48,49,51]
def songlist():
    """Rows that were already English stay; the rest keep their number and get the English name."""
    o=v(625); r=o.copy()
    for k in JP:
        y=32*k; r.paste(N(462,32),(58,y)); t=SONGS[k].split('|')[0]; sub=''
        if '~' in t: t,sub=t.split(' ~'); sub='~'+sub
        wide=F(22*4,0); W=lambda x,z:ImageDraw.Draw(N(1,1)).textlength(x,F(z*4,0))/4
        assert W(t,20)+W(sub,17)<452,(t,W(t,20)); g=N(462,32); write(g,(4,1),t,20,(249,247,246,255),(94,50,15,255),2,0,heavy=2)
        if sub: write(g,(8+W(t,20),4),sub,17,(249,247,246,255),(94,50,15,255),2,0,heavy=1)
        r.paste(g,(58,y))
    return r
def make(j):
    m=globals()[j[1]](*j[2:]); b=V[j[0]]
    return cz.encode(b,m) if b[8]==32 else cz.encode(b[:12]+cz.palette(m).tobytes()+b[cz.HEAD0:],m)
OPEN='PROJECT PLANNING|Jun Maeda|ORIGINAL ARTWORK|Itaru Hinoue|Na-Ga|SCENARIO|Jun Maeda|Yuto Tonokawa|Chika Shirokiri|Leo Kashida|MUSIC COMPOSITION|Shinji Orito|Jun Maeda|Magome Togoshi|PMMK|Manack|CG PAINTING|Shinory|Mochisuke|Minimo Tayama|Torino|Makoto Izumi|SaQ:Ra|Na-Ga|Hideyu Tougarashi|Hotaru Shinjo|Komomo Momoame|BACKGROUND ART|Torino|PROGRAM|Namaham|Tona|SCRIPTS|yonie|Tona|Kohei Nakajima'.split('|')
CAST='CAST|Rin Natsume>Tomoe Tamiyasu|Kyousuke Natsume>Hikaru Midorikawa|Masato Inohara>Nobutoshi Canna|Kengo Miyazawa>Yusei Oda|Komari Kamikita>Natsumi Yanase|Yuiko Kurugaya>Ryoko Tanaka|Kudryavka Noumi>Naomi Wakabayashi|Haruka Saigusa>Keiko Suzuki|Mio Nishizono>Shiho Kawaragi|Sasami Sasasegawa>Tomoe Tamiyasu|Kanata Futaki>Keiko Suzuki'.split('|')
CREW='BASEBALL SPRITES|Akira Nakajima|MINIGAME and BATTLE WEAPON ILLUSTRATIONS|ENDING DESIGNS|Yuichi Bessyo|BGM ARRANGEMENT|MintJam|Ryo Mizutsuki|BGM GUITAR|Hikarisyuyo|SCENARIO ASSISTANT|PROJECT MANAGEMENT|Tomotaka Fujii|PUBLIC RELATIONS|toshi5|DTP DESIGN|swingwings|Mashiwaka|OPENING MOVIE|Yashiro Kanzuki (the Imaging Studio [Mju:z])|En (the Imaging Studio [Mju:z])|DORJ ORIGINAL DESIGN|Yuya Sasagiri'.split('|')
OPSONG="OPENING THEME|“Little Busters! -ecstasy ver.-”|Lyrics:Jun Maeda|Music:Jun Maeda|Arr.:Tomoyuki Nakazawa / Takeshi Ozaki (I've)|Remix:MintJam|Vocals:Rita".split('|')
ED=lambda n,l,m,a='Arr.:MintJam':['ENDING THEME',f'“{n}”','Lyrics:'+l,'Music:'+m,a,'Vocals:Rita']
DEBUG='DEBUG|Yuichi Bessyo|Yasuhiro Kouno|VISUAL ARTS All Staff|Converted Edition STAFF'.split('|')
PORT='DEVELOPMENT ASSISTANCE|株式会社サイベル|TECHNICAL PRODUCER|木透基泰|PROGRAM|Akihiro Toya|PRODUCTION ASSISTANT|Hiroo Sugimoto|QUALITY CHECK|鷲尾琴絵|Nao Kuniyoshi|岩崎紀子|島村梨花|DTP DESIGN|Masayuki Taenaka|佐藤沙希|SYSTEM SE|imoimoX|Sylvan|PROMOTION|Haruka Kawamoto'.split('|')   # no official spelling for the names left in Japanese, so no guessing
PROD=['PRODUCER','Yasumasa Tsuchida','Toshio Tabeta']; EXEC=['EXECUTIVE PRODUCER','Takahiro Baba']; OWN=['PRODUCTION and DEVELOPMENT','Key','VISUAL ARTS Co., Ltd.','PROTOTYPE Co., Ltd.']
E1=ED('Song for friends','Jun Maeda','Jun Maeda'); E2=ED('Amenochi Hare','Leo Kashida','PMMK','Arr.:PMMK'); E3=ED('Alicemagic','Yuto Tonokawa','Shinji Orito'); E4=ED('Alicemagic -Rockstar Ver.-','Yuto Tonokawa','Shinji Orito','Arr. Remix:MintJam')
ROLLS={15:OPEN,16:CAST+CREW+OPSONG+E1[:3],17:E1[3:]+DEBUG+PORT+PROD+EXEC,18:OWN,20:OPEN+CAST[:6],21:CAST[6:]+CREW+OPSONG,22:E2+DEBUG+PORT+PROD[:2],23:PROD[2:]+EXEC+OWN,27:OPEN,28:CREW+OPSONG+E3+DEBUG,29:PORT+PROD+EXEC+OWN,37:OPEN,38:CAST+CREW+OPSONG+DEBUG[:2],39:DEBUG[2:]+PORT+PROD+EXEC+OWN}
ROLLS|={41:ROLLS[27],42:CREW+OPSONG+E4+DEBUG,43:ROLLS[29]}
def roll(i):
    """One English line for each line of the Japanese credits, at the same height."""
    o=v(i); L=ROLLS[i]; B=[]
    for a,b in bands(o):
        if B and (a-B[-1][1]<3 and b-B[-1][0]<30 or b-a<12 and a-B[-1][1]<8 and b-B[-1][0]<34): B[-1][1]=b
        elif B and B[-1][1]-B[-1][0]<12 and b-B[-1][0]<34: B[-1][1]=b
        else: B.append([a,b])
    assert len(B)==len(L),(i,len(B),len(L),B); plain=i in(15,16,17,18,37,38,39); r=N(*o.size); big=i in(20,21,22,23); z=20 if big else 18; w=o.width
    A=np.array(o)[...,3]>40; cx=w//2
    f=ImageFont.truetype('C:/Windows/Fonts/'+('verdana' if plain else 'verdanaz')+'.ttf',z*4); jp=ImageFont.truetype('C:/Windows/Fonts/YuGothB.ttc',z*4)
    def put(x,y,t,at):
        g=jp if any(ord(c)>0x3000 for c in t) else f; W=int(g.getlength(t))//4; m=N((W+12)*4,(z+16)*4); q=ImageDraw.Draw(m); p=(24,(z+16)*2)
        if not plain: q.text(p,t,font=g,fill=(0,0,0,255),stroke_width=8,stroke_fill=(0,0,0,255),anchor='lm')
        q.text(p,t,font=g,fill=WHITE,anchor='lm',stroke_width=1 if plain else 0,stroke_fill=WHITE); m=scaled(m,.25); x-={'l':6,'m':m.width//2,'r':W+6}[at]; assert -4<=x and x+W<=w+4,(i,t,x,W,w); r.alpha_composite(m,(max(int(x),0),max(int(y-m.height/2),0)))
    for (a,b),t in zip(B,L):
        y=(a+b)/2
        if '>' in t: n,m=t.split('>'); xs=np.where(A[a:b].any(0))[0]; put(cx-14,y,n,'r'); put(cx+14,y,m,'l')
        elif t.split(':')[0] in('Lyrics','Music','Arr.','Remix','Vocals','Arr. Remix'): n,m=t.split(':'); c=int(w*.3); put(c,y,n+':','r'); put(c+8,y,m,'l')
        else: put(cx,y,t,'m')
    return r
def cast():
    """Big names for the first ending: the official ones, line by line."""
    o,e=v(33),s(42); r=N(*o.size)
    B,E=[[k for k in bands(m)] for m in(o,e)]; assert len(B)==len(E)==22,(len(B),len(E))
    for (a,b),(c,d) in zip(B,E):
        for x0,x1,at in((0,340,'l'),(340,680,'r')):
            m=e.crop((x0,c,x1,d)); m=scaled(m.crop(ink(m)),.75); r.paste(m,(4 if at=='l' else 508-m.width,(a+b-m.height)//2))
    return r
def jobs():
    J=[]
    for g in GROUPS:
        f=max(.75,min(1.,min(932/capw(i) for i in g))); J+=[(i,'caption',f if capw(i)*f<=936 else 936/capw(i)) for i in g]; pass
    J+=[(98+k,'panel',166+2*k) for k in range(6)]+[(106,'s2',180),(107,'s2',182),(344,'shooting'),(345,'buttons'),(367,'gauge'),(382,'s2',430),(395,'finish'),(397,'menu'),(629,'dates'),(625,'songlist'),(700,'bye')]
    J+=[(393,'lines',['Serve the trays that match the menu:','select one, then press ○ or tap the screen.','(Getting a low score will not hinder story progression)']),(401,'lines',['When the two power gauges are sufficiently filled,','press ○ or tap the screen with the right timing.','(Failure will not hinder story progression)']),(469,'shrunk',577)]
    J+=[(131+k,'quote',208+2*k) for k in range(7)]+[(634+k,'shrunk',779+2*k,1.) for k in range(5)]+[(661,'shrunk',819,1.),(35,'shrunk',52),(47,'shrunk',84)]+[(80+k,'lyric',k) for k in range(18)]+[(68+k,'staff',k) for k in range(12)]
    J+=[(692,'flicker',851,128,60),(693,'flicker',853,128,60),(694,'flicker',855,128,60),(695,'flicker',857,128,60)]+[(568+k,'card',k) for k in range(56)]
    J+=[(i,'roll',i) for i in ROLLS]+[(33,'cast')]
    J+=[(422+k,'brush',k) for k in range(46)]
    return J
def s2(e): return s(e)
def shrunk(e,f=.75):
    m=s(e)
    if e in(52,84):   # the official picture says "Orioto": drop the extra o and close the gap from the left
        x=330+(e==84)*28; b=(0,144,x,188); g=m.crop(b); m.paste((0,0,0,0),(0,144,x+17,188)); m.paste(g,(17,144))
    return fit(CUR,m,'m',f)
def quote(e):
    m=scaled(s(e),.75); r=N(960,168); r.paste(m,(0,(168-m.height)//2)); return r
def brush(k):
    m=s(484+2*k); b=ink(m); m=scaled(m.crop((b[0],28,b[2],m.height)),.75); m=m.crop((0,0,m.width,ink(m)[3])); x=360 if k==45 else 0; r=N(-(-(x+m.width)//16)*16,m.height); r.paste(m,(x,0)); return r
CUR=None
FIT={634,635,636,637,638,661,35,47,469}
def run(j,draw=0):
    global CUR; CUR=j[0]
    if j[1] in('caption','panel','flicker','lines'): j=(*j[:2],j[0],*j[2:])
    return globals()[j[1]](*j[2:]) if draw else (j[0],make(j))
if __name__=='__main__':
    J=jobs()
    if sys.argv[1:2]==['see']:   # see <out> <cols> <id>...: draw a few without building
        I=[int(x) for x in sys.argv[4:]]; M=[(j[0],run(j,1)) for j in J if j[0] in I]; c=int(sys.argv[3]); w=max(m.width for _,m in M)+6; H=0; o=N(w*c,sum(m.height+6 for _,m in M)+200); y=h=0
        for n,(i,m) in enumerate(M):
            if n%c==0: y+=h; h=0
            o.paste(m,(n%c*w,y)); h=max(h,m.height+6)
        g=Image.new('RGB',(o.width,y+h),(90,60,110)); g.paste(o,(0,0),o); g.save(sys.argv[2]); sys.exit()
    with ProcessPoolExecutor(8) as X: R=list(X.map(run,J,chunksize=4))
    save('OTHCG',dict(R))
    B={}   # the same two captions once more, as whole backgrounds: black on white with a soft shadow, stored uncompressed
    for i,e in((225,861),(226,863)):
        m=s(e); a=np.zeros((544,960),np.uint8); x=(960-m.width)//2; y=(544-m.height)//2; q=np.array(m)[...,3]; a[y:y+m.height]=q[:,-x:-x+960]; k=Image.fromarray(a); g=np.roll(np.array(k.filter(ImageFilter.GaussianBlur(3))),(4,4),(0,1))*.7
        c=(255-g)*(1-a/255.); B[i]=b'CZ0\0'+struct.pack('<4H',960,544,24,0)+np.repeat(c.clip(0,255).astype(np.uint8)[...,None],3,2).tobytes()
    save('BGCG',B)
