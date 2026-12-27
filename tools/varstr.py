"""Switch _varstr: each Japanese string is followed by its English one (a few have no partner)."""
import json,re,struct,unicodedata as U
from pathlib import Path
JP=re.compile('[ぁ-んァ-ヴ一-龥Ａ-Ｚ０-９]'); nk=lambda s:re.sub(r'\s','',U.normalize('NFKC',s))
def table():
    b=Path('switch/script/_varstr').read_bytes(); o=0;S=[]
    while o+8<=len(b):
        L=struct.unpack_from('<H',b,o)[0]
        if L<4: break
        n=struct.unpack_from('<H',b,o+8)[0]; S.append(b[o+10:o+10+2*n].decode('utf-16-le')); o+=(L+1)&~1
    T={};i=0
    while i+1<len(S):
        if JP.search(S[i]) and S[i+1] and not re.search('[ぁ-んァ-ヴ一-龥]',S[i+1]): T.setdefault(nk(S[i]),S[i+1]); i+=2
        else: i+=1
    return T
if __name__=='__main__':
    from vpak import vpak; from vtext import dec; from lsb import recs
    T=table(); v=[dec(x[4:].rstrip(b'\0')) for o,x in recs(vpak('vita/SCRIPT.PAK')[535])]
    print('missing',[s for s in v if s and nk(s) not in T]); print({s:T[nk(s)] for s in v if nk(s) in T})
