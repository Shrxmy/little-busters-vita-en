"""Pair every Vita line with its Switch line: in scene order first, then close matches in the gaps, then anywhere."""
import json,re,collections,difflib,struct
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from vpak import vpak; from vtext import dec; from lsb import *
JP=re.compile('[ぁ-んァ-ヴ一-龥]')
def split(s):
    """-> (name prefix, body) for either version"""
    m=re.match(r'`\d+(?:\$S\d+)?|`[^`「『]*?\$d|@[^@]*@',s); return (m[0],s[m.end():]) if m else ('',s)
def norm(s):
    s=split(s)[1]; s=re.sub(r'\$\[(.*?)\$/.*?\$\]',r'\1',s)
    s=re.sub(r'\[!?\([^)]*\),\]|\$[A-Za-z]+(?:\[[^\]]*\]|\((?:[^()]|\([^()]*\))*\)|\d+)?|\$\d+|\$\(\d+\)|\{\d+\}|\\.','',s)
    return ''.join(c for c in s if re.match('[ぁ-んァ-ヴ一-龥々0-9A-Za-z０-９]',c))
def field(x):
    """Offset of the translatable text in a record, or None."""
    return {0x18:6,0x1c:8}.get(x[0]&0x7f)
def scene(a):
    vit,sw=a; vk=[k for *_,k in vit]; sk=[r[0] for r in sw]; out={}
    if not sw: return out
    prev=(0,0)
    for i,j,n in difflib.SequenceMatcher(None,vk,sk,False).get_matching_blocks():
        gv,gs=range(prev[0],i),list(range(prev[1],j)); lo=0
        for v in gv:   # close matches, never crossing each other
            if not vk[v]: continue
            best=max(((difflib.SequenceMatcher(None,vk[v],sk[s],False).ratio(),-s) for s in gs[lo:lo+60]),default=(0,0))
            if best[0]>=.6: out[v]=(-best[1],round(best[0],2)); lo=gs.index(-best[1])+1
        for d in range(n):
            if vk[i+d]: out[i+d]=(j+d,1)
        prev=(i+n,j+n)
    return out
def scenes(b):
    """Scene names (S051300 is the Switch's seen0513), stored after the entry table."""
    n=struct.unpack_from('<I',b)[0]; return [x.decode('ascii','replace') for x in b[8+8*n:struct.unpack_from('<I',b,8)[0]].split(b'\0') if x][:n]
def load():
    src=vpak('vita/SCRIPT.PAK'); names=scenes(Path('vita/SCRIPT.PAK').read_bytes())
    S={}
    for n,r in json.load(open('switch/pairs.json',encoding='utf-8')).items(): S.setdefault(n,[]).extend(r)
    for r in S.values(): r.sort()
    V=collections.defaultdict(list)
    for i,b in enumerate(src):
        try: rs=recs(b)
        except AssertionError: continue
        for o,x in rs:
            f=field(x)
            if f is None: continue
            s=dec(x[f:x.index(0,f)]); V['seen'+names[i][1:5]].append((i,o,x[0],s,norm(s)))
    return names,src,V,S
def main():
    names,src,V,S=load(); ks=list(V); G={}
    for r in S.values():
        for _,j,e in r: G.setdefault(norm(j),(j,e))
    G.pop('',None); keyed={k:[(norm(j),j,e) for _,j,e in S.get(k,[])] for k in ks}
    with ProcessPoolExecutor(6) as p: res=list(p.map(scene,[(V[k],keyed[k]) for k in ks]))
    out=[];c=collections.Counter()
    for k,r in zip(ks,res):
        for n,(i,o,op,s,key) in enumerate(V[k]):
            h=r.get(n)
            if h: _,j,e=keyed[k][h[0]]; how=h[1]; c['scene' if how==1 else 'close']+=1
            elif key and key in G: j,e=G[key]; how='global'; c[how]+=1
            else: j=e=None; how='symbols' if not JP.search(split(s)[1]) else 'none'; c[how]+=1
            out.append((i,o,op,s,j,e,how))
    json.dump(out,open('build/align.json','w',encoding='utf-8'),ensure_ascii=False); print(dict(c),len(out)); return out
if __name__=='__main__':
    out=main(); import random; random.seed(5)
    cl=[r for r in out if isinstance(r[6],float) and r[6]<1]; cl.sort(key=lambda r:r[6])
    print('--weakest close'); [print(r[6],r[3][:70],'|',r[4][:70],'|',r[5][:70]) for r in cl[:25]]
    print('--none'); no=[r for r in out if r[6]=='none']; [print(r[0],r[1],r[2],r[3][:110]) for r in random.sample(no,min(30,len(no)))]
    v=[r for r in out if re.search(r'\$\d',split(r[3])[1])]; print('--vars',len(v)); [print(r[3][:80],'|',r[4] and r[4][:60],'|',r[5] and r[5][:90]) for r in random.sample(v,14)]
