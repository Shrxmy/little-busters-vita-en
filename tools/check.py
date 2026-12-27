"""Independent check of build/SCRIPT.PAK against the original: same records in the same order, jumps to the same records, leftovers."""
import struct,re,collections,json
from vpak import vpak; from lsb import *; from vtext import dec
A,B=vpak('vita/SCRIPT.PAK'),vpak('build/SCRIPT.PAK'); a0,b0=open('vita/SCRIPT.PAK','rb').read(),open('build/SCRIPT.PAK','rb').read()
h=struct.unpack_from('<I',a0,8)[0]; assert a0[8+8*len(A):h]==b0[8+8*len(A):h] and len(A)==len(B)
J=re.compile('[ぁ-んァ-ヴ一-龥]'); left=collections.defaultdict(list); nj=nr=0; codes=collections.Counter()
for i,(a,b) in enumerate(zip(A,B)):
    if i in(394,395): assert a.count(b'\0')==b.count(b'\0'),i; continue
    ra,rb=recs(a),recs(b); assert len(ra)==len(rb); ia={o:n for n,(o,_) in enumerate(ra)}; ib={o:n for n,(o,_) in enumerate(rb)}; ia[len(a)]=ib[len(b)]=len(ra)
    for (oa,x),(ob,y) in zip(ra,rb):
        nr+=1; assert x[0]&127==y[0]&127
        ja,jb=jumps(x),jumps(y); assert ja==jb
        for k in ja: nj+=1; assert ia[struct.unpack_from('<I',x,k)[0]]==ib[struct.unpack_from('<I',y,k)[0]],(i,oa)
        if x[0]&127 in(0x18,0x1c):
            k=6 if x[0]&127==0x18 else 8; assert x[2:k]==y[2:k]; s,t=dec(x[k:x.index(0,k)]),y[k:y.index(0,k)].decode('cp932')
            if x[0]&127==0x1c: assert s.count('$d')==t.count('$d') and re.findall(r'\[!?\([^)]*\),\]',s)==re.findall(r'\[!?\([^)]*\),\]',t),(s,t)
            va,vb=(sorted(re.findall(r'\$V\((?:[^()]|\([^()]*\))*\)|\$\d',q)) for q in(s,t))
            if set(vb)-set(va): codes['foreign var']+=1; print('VAR',i,oa,s,'|',t)
            if set(va)-set(vb): codes['var dropped']+=1; left['dropped'].append((s,t))
            if re.search(r'\$(?![\dVSCI]|d)',t) or '@' in t and '@' not in s: codes['odd code']+=1; left['odd'].append(t)
            if J.search(t): left['jp'].append((i,oa,t))
        else:
            try: t=y[4:].decode('cp932')
            except UnicodeDecodeError: continue
            if y[0]&127 in(0x2c,0x2d,0x37) and re.search('[一-龥ァ-ヴ]{2}',t): left['msg'].append((i,oa,t))
print('records',nr,'jumps',nj,'all fine',dict(codes)); [print(k,len(v),v[:14]) for k,v in left.items()]
