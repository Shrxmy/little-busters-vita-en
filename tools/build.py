"""Build the English SCRIPT.PAK from align.py's result (official Switch text) plus manual.tsv and short.tsv (lines written for this patch)."""
import collections,json,re,struct,sys
import battle
from pathlib import Path
from vpak import vpak; from vtext import dec; from lsb import *; from align import split,norm,field,JP
from varstr import table,nk
TOK_S=re.compile(r'\$S\d+'); Q=str.maketrans({'❝':'"','❞':'"','“':'"','”':'"','❛':"'",'❜':"'",'‘':"'",'’':"'",'—':'―','–':'-','é':'e','\u00a0':' ','∑':'Σ'})
def tsv(f): return {k:v for k,v in(l.rstrip('\n').split('\t') for l in open(f,encoding='utf-8') if '\t' in l)}
def plain(s):
    """Symbol-only bodies (「………」) in ASCII."""
    for a,b in(('…','...'),('「','"'),('」','"'),('『',"'"),('』',"'"),('！','!'),('？','?'),('。',''),('、',''),('（','('),('）',')')): s=s.replace(a,b)
    return s
def conv(jp,sj,en):
    """Switch English body -> Vita codes, taking variables and sizes from the Vita line itself."""
    body=split(jp)[1]; pre=split(jp)[0]; en=split(en)[1].strip(' ')
    en=en.replace('$S(8)＿$S()','').replace('$C[ff4040]','$C2').replace('$C[60ff40]','$C3').replace('$C[]','$C0')
    en=re.sub(r'\$K\(\d*\)|\$C\([^)]*\)|\$A\(\d+\)|\{\d+\}','',en); en=re.sub(r'\$\[(?:\$b)?(.*?)(?:\$/.*?)?\$\]',r'\1',en)
    vs=TOK_S.findall(body); it=iter([t for t in vs if t!='$S000'])
    en=re.sub(r'\$S\(\d*(?:,\d+)?\)',lambda m:'$S000' if m[0]=='$S()' and '$S000' in vs else '' if m[0]=='$S()' else next(it,''),en)
    vv=re.findall(r'\$V\((?:[^()]|\([^()]*\))*\)',body); i=iter(vv); en=re.sub(r'\$v\((?:[^()]|\([^()]*\))*\)',lambda m:next(i),en)
    sw=re.findall(r'\$\((\d+)\)',split(sj)[1]); vn=re.findall(r'\$\d(?!\d)',body); mp=dict(zip(sw,vn)); en=re.sub(r'\$\((\d+)\)',lambda m:mp[m[1]],en)
    en=re.sub(r'\$w|\$S(?!\d)','',en); en=re.sub(r'\n +','\n',en); en=re.sub(r' {2,}',' ',en)
    if body.startswith('\n\n') and not en.startswith('\n\n'): en='\n\n'+en.lstrip('\n')
    return en.strip(' ').translate(Q)
def speakers(al):
    """`N -> English name, by majority of confidently matched lines."""
    C=collections.defaultdict(collections.Counter)
    for i,o,op,s,j,e,h in al:
        m=re.match(r'`(\d+)|`([^$]+)\$d',s)
        if m and h==1:
            a,b=split(j)[0].strip('@'),split(e)[0].strip('@')
            if a and b: C[m[1] or m[2]][(a,b)]+=1
    return {k:(a,SHORT.get(b,b)) for k,((a,b),_) in((k,v.most_common(1)[0]) for k,v in C.items())}
# 28 px message font widths; the space/hyphen/limit values reproduce 20 line breaks read off the running game
FONT=vpak('vita/FONT.PAK')[2]; W=lambda c:{' ':8,'-':28}.get(c) or (FONT[7+3*(ord(c)-0x20)] if 0x20<=ord(c)<0x7f else 28)
def lines(t,size=32):
    """Lines the message window needs, breaking at spaces like the game does."""
    n=0; width=781*32/size
    for p in re.sub(r'\$[A-Z]\d+|\$V\([^)]*\)','',re.sub(r'\$\d','Tokido-san',t)).split('\n'):
        x=0;n+=1
        for w in p.split(' '):
            l=sum(map(W,w))
            if x and x+l>width: n+=1;x=0
            x+=l+W(' ')
    return n
# table names the Vita stores differently
SHORT={'Darkness Executive':'Executive','Homeroom Teacher':'Teacher','Female Dorm Head':'Girls\' Head','Male Dorm Head':'Boys\' Head','Assembly Member':'Councilor','Library Assistant':'Librarian','Female Teacher':'Teacher','Female Student':'Girl Student','Female Captain':'Captain','Superintendent':'Director','Council Officer':'Officer','Mask the Saito':'Mask Saito'}  # the name box holds about 200 units
for c in 'ABC': SHORT['Club Member '+c]='Member '+c
for c in '123': SHORT['Male Student '+c]='Student '+c; SHORT['3rd Year Girl '+c]='3rd-Year '+c
WHO={'伊藤':'Itou','母':'Mother'}
NAMES={'リプレイ':'Replay','『はたく』':"'swat'",'田中ダメージ！':'Tanaka-damage! '}
def main():
    RAW=Path('vita/SCRIPT.PAK').read_bytes(); src=vpak('vita/SCRIPT.PAK'); al=json.load(open('build/align.json',encoding='utf-8'))
    man={k.replace('\\n','\n'):v.replace('\\n','\n') for k,v in tsv('translation/manual.tsv').items()}; short={k.replace('\\n','\n'):v.replace('\\n','\n') for k,v in tsv('translation/short.tsv').items()}; who=speakers(al); st=collections.Counter(); log=[]; over=[]
    T=collections.defaultdict(dict); nameless=collections.Counter()
    for i,o,op,s,j,e,h in al:
        pre,body=split(s)
        if op==0x1c:
            if e is None: st['choice kept']+=1; continue
            conds=re.findall(r'\[!?\([^)]*\),\]',s); opts=e.split('$d')
            if len(opts)!=len(body.split('$d')): log.append(('choice count',i,o,s,e)); continue
            jo=body.split('$d'); eo=[]
            for a,b in zip(jo,opts):
                c=re.match(r'\[!?\([^)]*\),\]',a); q=re.sub(r'^\[.*?\),\]|^\$\[.*?\$\]|\$S\(\d*\)','',b).strip().translate(Q); eo.append((c[0] if c else '')+short.get(q,q))
            t='$d'.join(eo).translate(Q)
        else:
            m=re.match(r'`(\d+)(\$S\d+)?$|`(.*)\$d$',pre); np=''
            if m:
                n=who.get(m[1] or m[3]); 
                if m[1]: np='`'+n[1]+'$d'+(m[2] or '')
                elif re.fullmatch(r'\$\d',m[3]): np=pre
                elif n and n[0]==m[3]: np='`'+n[1]+'$d'
                elif j and split(j)[0].strip('@')==m[3]: np='`'+split(e)[0].strip('@')+'$d'
                elif m[3] in WHO: np='`'+WHO[m[3]]+'$d'
                else: nameless[m[3]]+=1; np=pre
            if s in man:
                t=man[s]
                if body[:1]=='「': t='"'+t+'"'
                elif body[:1]=='『' and m: t="'"+t+"'"
                st['manual']+=1
            elif e is None:
                if h=='none': st['kept jp']+=1; log.append((h,i,o,s,None)); continue
                t=plain(body)
            else:
                try: t=conv(s,j,e)
                except (KeyError,StopIteration): log.append(('vars',i,o,s,e)); st['vars']+=1; continue
            t0=t.strip('\n')
            if i!=34:   # script 34 is the full-page mail reader
                sz=re.search(r'\$S0(2[48])',np+t[:5]); sz=int(sz[1]) if sz else 32; room=3 if sz==32 else 4
                if lines(t.strip('\n'),sz)>room:
                    t=short.get(t0,t)
                    L=lines(t.strip('\n'),sz)
                    if L>room: over.append((L,i,o,t))
            else: t=short.get(t,t)
            t=np+t
        if not t.strip() and s.strip(): log.append(('empty',i,o,s,e))
        try:
            T[i][o]=t.encode('cp932'); assert len(T[i][o])<=496,(i,o,'longest text seen working is 496 bytes and the original never passes 354; longer is untested')
        except UnicodeEncodeError as z: log.append(('char '+t[z.start],i,o,s,t)); st['char']+=1
    vt=table(); tr=battle.Tr(lambda e:e.translate(Q))
    def var(s):
        k=nk(s); r=vt.get(k) or NAMES.get(s)
        if not r and s.startswith('リプレイ'): r='Replay '+k[-3:]
        return r.translate(Q) if r else s
    out=[]
    for i,b in enumerate(src):
        try: rs=recs(b)
        except AssertionError: out.append(bytes((battle.items if i==394 else battle.titles)(b,tr))); st['tables']+=1; continue
        new=[];
        for o,x in rs:
            if i==535 and x[0]==0x16: k=4; t=var(dec(x[4:].rstrip(b'\0'))).encode('cp932')
            elif o in T.get(i,()): k=field(x); t=T[i][o]
            else:
                y=battle.message(x,tr); st['messages']+=y!=x; new.append(y); continue
            tail=x[x.index(0,k):] if x[0]==0x1c else b'\0'; n=x[2:k]+t+tail; n+=bytes(len(n)&1); new.append(head(x[0],len(n)+2)+n); st['english']+=1
        at={};p=0
        for (o,_),n in zip(rs,new): at[o]=p; p+=len(n)
        at[len(b)]=p; r=bytearray()
        for (o,x),n in zip(rs,new):
            n=bytearray(n)
            for k in jumps(x): struct.pack_into('<I',n,k,at[struct.unpack_from('<I',x,k)[0]])
            r+=n
        out.append(bytes(r))
    al_=lambda n:(n+0x7ff)&~0x7ff; body=bytearray(RAW[:struct.unpack_from('<I',RAW,8)[0]]); hd=[]
    for e in out: hd+=[len(body),len(e)]; body+=e; body+=bytes(al_(len(body))-len(body))
    body[4:8]=struct.pack('<I',len(body)); body[8:8+4*len(hd)]=struct.pack(f'<{len(hd)}I',*hd)
    Path('build').mkdir(exist_ok=True); Path('build/SCRIPT.PAK').write_bytes(body)
    print(dict(st),'size',len(body)); print('untranslated names',dict(nameless)); print('log',collections.Counter(l[0] for l in log)); [print(l) for l in log[:25]]
    print('not translated',len(set(tr.miss)),sorted(set(tr.miss)))
    over.sort(reverse=True); print('over 3 lines',len(over),len({t for *_,t in over}),collections.Counter(l for l,*_ in over))
    json.dump([list(x) for x in over],open('build/over.json','w',encoding='utf-8'),ensure_ascii=False); return who
if __name__=='__main__':
    who=main(); print({k:v[1] for k,v in who.items()})
    print('widths',[(sum(map(W,t)),t) for t in('However, a voice quivering with joy woke me up fully.','With rushed breath, the owner of the voice jumped','A distant voice roused me from my slumber.')])
