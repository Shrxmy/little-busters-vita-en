"""Everything that isn't dialogue: battle/system messages (2c sub 15, 2d sub 65/66/67: NUL-separated pieces the game joins),
the cancel option (37), and the item and title tables (scripts S850000 / S850100)."""
import json,re,unicodedata as U
from lsb import *; from vtext import dec; from align import JP
VAR=re.compile(r'\$[Vv]\((?:[^()]|\([^()]*\))*\)|\$\(\d+\)|\$\d')
kind=lambda v:'V' if v[1] in 'Vv' else 'N'
def nk(s): return re.sub(r'\s|\$C\([^)]*\)','',VAR.sub(lambda m:'\x01'+kind(m[0]),U.normalize('NFKC',s))).replace('2020','2012').replace('2021','2013')
HAND={'のもがいている様子を眺めている！':' struggle! ','は':' threw away ','を捨てた':'.','に':' was given ','をあげた':'.','から':' gave you ','をもらった':'!',
 'やっぱりやめる':'Never mind','…鈴は『%s%s』を捕まえた！':'...Rin caught [%s%s]!','しかし':'But ','ヒトラーはすかさず反撃！")':'Hitler immediately counterattacks!','はそれを$6で華麗に受け止めてみせた！':' uses the $6 to block the attack! ',
 'に$V(#18196)の斉藤ダメージ！':' takes $V(#18196) Saito damage!','に$V(#18009)斉藤ダメージ！':' takes $V(#18009) Saito damage!','に$V(#18197)$7':' takes $V(#18197)$7','に$V(#18198)$7':' takes $V(#18198)$7',
 'は『＃Ａ００???のブラジャー』を使った！':" uses the ＃Ａ００ ???'s Bra!",'は『＃Ａ００???のぱんつ』を使った！':" uses the ＃Ａ００ ???'s Panties!",'このミステリーを読め！２０１３選考員':'Read This Mystery! 2013 Judge','㈱オネーション社長':"President of O'Nation Inc.",'$3ＶＳ$4\u3000バトル中\u3000\u3000\u3000':'$3 VS $4. Battle rages on   ','$3ＶＳ$4\u3000バトル中…\u3000\u3000':'$3 VS $4. Battle rages on.  ','$3ＶＳ$4\u3000バトル中……\u3000':'$3 VS $4. Battle rages on.. ','$3ＶＳ$4\u3000バトル中………':'$3 VS $4. Battle rages on...','名作劇場シリーズ':'Masterpiece Theater',
 'しかし$6の攻撃は外れた！':"But $6's attack misses! ",'$6はごろごろと転がって遊んでいる！':'$6 is rolling around and playing! ','$6は鈴のほうを見ている！':'$6 is looking at Rin! ','$6は遊んでほしそうに鈴を見つめている！':'$6 stares at Rin, wanting to play! ','$6は鈴の足にまとわりついている！':"$6 is clinging to Rin's legs! ",'$6は脱力してお腹を見せている！':'$6 relaxes and shows its belly! ','$6はあくびをしている！':'$6 is yawning! ','$6は眠っている！':'$6 is sleeping! ','$6はそわそわしている！':'$6 is fidgeting! '}
for a,b in(('腕力','arm strength'),('体力','body strength'),('敏捷性','agility'),('反射神経','reflex'),('集中力','concentration'),('判断力','judgement'),('運','luck')): HAND[f'の{a}が$V(#18311)ＤＯＷＮした！']=f"'s {b} decreased by $V(#18311) points!"
class Tr:
    def __init__(s,ascii):
        s.a=ascii; s.G={}; s.miss=[]; P=json.load(open('switch/pairs.json',encoding='utf-8'))
        for n in sorted(P,key=lambda n:(not re.match('seen8|ミニ',n),n)):   # battle scripts win over dialogue
            for _,j,e in P[n]:
                if '@' not in j+e: s.G.setdefault(nk(j),e)
        s.H={nk(k):v for k,v in HAND.items()}
    def __call__(s,j):
        if not JP.search(U.normalize('NFKC',j)): return j
        if j in HAND: return s.a(HAND[j])
        e=s.H.get(nk(j)) or s.G.get(nk(j))
        if e is None: s.miss.append(j); return j
        e=re.sub(r'\$C\([^)]*\)','',e); q={'V':[],'N':[]}
        for v in VAR.findall(j): q[kind(v)].append(v)
        e=VAR.sub(lambda m:q[kind(m[0])].pop(0) if len(q[kind(m[0])])>1 else q[kind(m[0])][0],e)
        return s.a(e.replace('2020','2012').replace('2021','2013'))
def start(x):
    """Offset of the first piece, or None if the record holds no text."""
    op=x[0]&127
    if op==0x37: return 10
    if op==0x2c and x[2:4]==b'\x15\0' and len(x)>9: return 10 if x[4]==6 else 12 if x[4:8]==b'\1\0\0\0' else 8
    if op==0x2d and x[3]==0: return {0x66:4,0x67:4,0x65:6}.get(x[2])
def message(x,tr):
    k=start(x)
    if k is None: return x
    try: p=[dec(q) for q in x[k:].split(b'\0')]
    except UnicodeDecodeError: tr.miss.append(x.hex()); return x
    if not any(JP.search(q) for q in p): return x
    n=x[2:k]+b'\0'.join(tr(q).encode('cp932') for q in p); n+=bytes(len(n)&1); return head(x[0],len(n)+2)+n
def items(b,tr):
    o=12;out=bytearray(b[:12])
    while (e:=b.find(b'\0',o+3))>0: out+=b[o:o+3]+tr(dec(b[o+3:e])).encode('cp932')+b'\0'; o=e+1
    return out+b[o:]
def titles(b,tr):
    p=b[12:].split(b'\0'); return b[:12]+b'\0'.join(tr(dec(q)).encode('cp932') if i<len(p)-1 else q for i,q in enumerate(p))
