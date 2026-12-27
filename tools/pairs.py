"""Pull JP/EN pairs from the Switch script. JP: u16 chars, UTF-16, 0000. EN: i16 -bytes + UTF-8 + 00, or u16 chars + UTF-16 + 0000."""
import struct,json,re
from pathlib import Path
SANE=re.compile(r'[\n\x20-\x7e\u00a0-\u00ff\u0370-\u045f\u2010-\u2312\u2460-\u2473\u2500-\u266f\u2700-\u27bf\u3000-\u30ff\u4e00-\u9fff\uff00-\uffef]+\Z')
JP=re.compile('[ぁ-んァ-ヴ一-龥…！？!?ー～―]')
def scan(b):
    o=0;r=[]
    while o<len(b)-6:
        n=struct.unpack_from('<H',b,o)[0]; e=o+2+2*n
        if 0<n<2000 and e+4<=len(b) and b[e:e+2]==b'\0\0':
            m=struct.unpack_from('<h',b,e+2)[0]; big=m>0; t=e+4+(2*m if big else -m); z=2 if big else 1
            if m and t+z<=len(b) and b[t:t+z]==bytes(z):
                try: jp=b[o+2:e].decode('utf-16-le'); en=b[e+4:t].decode('utf-16-le' if big else 'utf-8')
                except UnicodeDecodeError: jp=en=''
                if jp and SANE.match(jp) and JP.search(jp) and SANE.match(en) and (not big or not re.search('[ぁ-んァ-ヴ一-龥]',en)):
                    r.append((o,jp,en)); o=t+z; continue
        o+=1
    return r
if __name__=='__main__':
    P={f.name:scan(f.read_bytes()) for f in sorted(Path('switch/script').iterdir())}; P={k:v for k,v in P.items() if v}
    json.dump(P,open('switch/pairs.json','w',encoding='utf-8'),ensure_ascii=False); print(sum(map(len,P.values())))
    odd=[(k,x) for k,r in P.items() for x in r if '@' in x[1][1:] and not x[1].startswith('@')]; print('junk-looking',len(odd),odd[:5])
