"""Translate the menus, names and weapons inside the decrypted program (FAGDec's eboot.bin.elf) and pack it for rePatch.
usage: eboot.py <eboot.bin.elf> <out eboot.bin> <libult.suprx>   (any of the game's own 1.03 modules works: only its program id is used)"""
import collections,json,re,struct,sys
from pathlib import Path
from fself import make_fself
J=re.compile('[ぁ-んァ-ヴ一-龥]')
A=0x81000000; WIPE=2
EXTRA={'佐々美':'Sasami','美鳥':'Midori','佳奈多':'Kanata','小次郎':'Kojirou','美魚':'Mio','理樹':'Riki','鈴':'Rin','クド':'Kud','真人':'Masato','恭介':'Kyousuke','小毬':'Komari','謙吾':'Kengo','マスクザ斉藤':'Mask Saito','クラスの女子':'Classmate','女子':'Girl','男子':'Boy'}
def table():
    from build import tsv,speakers
    un=lambda s:s.replace('\\n','\n'); who=speakers(json.load(open('build/align.json',encoding='utf-8')))
    return {a:b for a,b in who.values()}|EXTRA|{un(k):un(v) for k,v in tsv('translation/eboot.tsv').items()}
IMM=lambda a,b:(a&15)<<12|(a>>10&1)<<11|(b>>12&7)<<8|b&255   # Thumb movw/movt immediate
def patch(d,lo,hi):
    """d: code and data as laid out in memory from A; texts sit in lo..hi. Texts that outgrow their slot move, and the
    table entries or movw instructions that point at them are updated. Returns the Japanese left over."""
    T=table(); orig={}; S={}; left=[]; long=[]; ref=collections.defaultdict(list); mov=collections.defaultdict(list)
    for m in re.finditer(rb'(?<=\0)[\x0a\x20-\xfe]+(?=\0)',bytes(d[lo:hi])):
        o=lo+m.start()
        if o%4: continue
        for enc in('utf-8','cp932'):
            try: t=m[0].decode(enc)
            except UnicodeDecodeError: continue
            if t in T: orig[o]=t; S[o]=((len(m[0])+4)&~3,T[t].encode(enc))   # zeros past the 4-byte boundary are empty texts the program uses
            elif J.search(t) and len(t)>2: left.append(t)
            break
    for k,v in enumerate(struct.unpack(f'<{len(d)//4}I',d[:len(d)&~3])):
        if v-A in S: ref[v-A].append(k*4)
    H=struct.unpack(f'<{lo//2}H',d[:lo&~1]); low={o&0xffff for o in S}; unsure=set()
    for k in range(len(H)-7):   # an address is loaded as movw (low half) + movt (high half) into one register
        if H[k]&0xfbf0==0xf240 and not H[k+1]&0x8000 and IMM(H[k],H[k+1]) in low:
            v=IMM(H[k],H[k+1]); n=next((n for n in range(k+2,k+7) if H[n]&0xfbf0==0xf2c0 and not H[n+1]&0x8000 and (H[n+1]^H[k+1])&0xf00==0),None)
            if n is None: unsure|={v|p<<16 for p in range(lo>>16,(hi>>16)+1)}   # the other half is far away or elsewhere: may or may not be ours
            elif (IMM(H[n],H[n+1])<<16|v)-A in S: mov[(IMM(H[n],H[n+1])<<16|v)-A].append(k*2)
    # Code loads one text's address and reaches its neighbours by distance, so anything code points at must stay put:
    # menus turned to soup and practice lines lost their first words when they moved. Only table entries may move.
    free=[]; late=[]
    for o,(room,e) in S.items():
        if o not in unsure and not mov[o] and (mov[o] and not ref[o] or len(e)>=room and ref[o]): late.append(o); free.append([o,room]); d[o:o+room]=bytes(room)
        elif len(e)>=room and ref[o]: late.append(o)   # moves, but the old text stays in case something else reads it
        elif len(e)<room: d[o:o+room]=e+bytes(room-len(e)); a=(o+len(e)+4)&~3; free.append([a,o+room-a])
        else: long.append(f'{len(e)} of {room-1}: {T[orig[o]]}')
    if long: raise SystemExit('too long to stay, and not safe to move\n'+'\n'.join(long))
    free.sort(); pool=[]
    for a,n in free:
        if pool and sum(pool[-1])==a: pool[-1][1]+=n
        else: pool.append([a,n])
    for o in sorted(late,key=lambda o:-len(S[o][1])):
        e=S[o][1]; f=min((f for f in pool if f[1]>len(e) and (not mov[o] or f[0]>>16==o>>16==f[0]+len(e)>>16)),key=lambda f:f[1],default=None)
        if not f: raise SystemExit(f'no room left for {len(e)}: {e}')
        a=f[0]; d[a:a+len(e)+1]=e+b'\0'; n=(len(e)+4)&~3; f[0]+=n; f[1]-=n
        for q in ref[o]: struct.pack_into('<I',d,q,A+a)
        for q in mov[o]:
            x,y=struct.unpack_from('<2H',d,q); v=a&0xffff
            struct.pack_into('<2H',d,q,x&0xfbf0|v>>12|(v>>11&1)<<10,y&0x8f00|(v>>8&7)<<12|v&255)
            assert IMM(*struct.unpack_from('<2H',d,q))==v
    if '-v' in sys.argv: print('moved:',[S[o][1].decode('utf-8','replace') for o in late])
    print('translated',len(S),'moved',len(late),'spare bytes',sum(f[1] for f in pool)); return left
if __name__=='__main__':
    d=bytearray(Path(sys.argv[1]).read_bytes()); po=struct.unpack_from('<I',d,28)[0]; seg=[struct.unpack_from('<5I',d,po+32*k) for k in(0,1)]
    im=bytearray(seg[1][2]-A+seg[1][4])   # code and data laid out as in memory
    for _,o,va,_,n in seg: im[va-A:va-A+n]=d[o:o+n]
    first=im.index('理樹'.encode('cp932')+b'\0'); left=patch(im,first-0x1000,seg[0][2]-A+seg[0][4])
    print('left',[t for t in left if len(re.findall('[ぁ-んァ-ヶ。、！？…]',t))>1 and not re.search('キャッシュ|変数|PreLoad|スタック|エラー!',t)])
    for _,o,va,_,n in seg: d[o:o+n]=im[va-A:va-A+n]
    # name pictures are cut to widths stored here, one (width, height, ...) in 16-bit pairs per row; an empty row (0) is skipped
    for old,new in [w for f in Path('build').glob('widths*.json') for w in json.loads(f.read_text())]:
        rows=[r for r in range(len(old)) if old[r]>3]; w=lambda i,r:struct.unpack_from('<H',d,i+8*r)[0]
        hit=[i for i in range(0,len(d)-8*len(old),4) if abs(d[i]-old[0])<2 and all(abs(w(i,r)-old[r])<2 for r in rows)]
        assert len(hit)==(1 if old[0]>60 else 2),hit
        for i in hit:
            for r in rows: struct.pack_into('<H',d,i+8*r,new[r])
        print('name widths at',[hex(i) for i in hit])
    # Mio's poems were columns stepping left from the right edge; English lines start at x=110 and step down: x=110, y=40+72*line, wiped sideways
    c=seg[0][1]-seg[0][2]
    for at,old,new in((0x810d1516,'7ff08f01','4ff06e05'),(0x810d151a,'03fb01f1','4822 5a43'),(0x810d151e,'052b 4ff00602 a1eb0005 05f54f75','2832 052b 00bf 00bf 00bf 00bf 00bf'),(0x810d1580,'4900','0900'),(0x810d1584,'0322','%02x22'%WIPE)):
        old,new=bytes.fromhex(old),bytes.fromhex(new); assert len(old)==len(new) and d[c+at:c+at+len(old)]==old,(hex(at),d[c+at:c+at+len(old)].hex()); d[c+at:c+at+len(new)]=new
    if d[c+0x810d1570:c+0x810d1574]!=bytes.fromhex('44f7cffb'): raise SystemExit(d[c+0x810d1570:c+0x810d1574].hex())
    o=(0x81015d36-0x810d1574)>>1; struct.pack_into('<2H',d,c+0x810d1570,0xf000|o>>11&0x7ff|0,0xf800|o&0x7ff)   # its speed goes by width now
    for p in Path('build').glob('*.PAK'):   # the program keeps its own copy of most archives' index and crashes on a stale one
        if not (o:=Path('vita')/p.name).exists() or p.name in('SCRIPT.PAK','PARTS.PAK'): continue
        n=8+8*struct.unpack('<I',o.read_bytes()[:4])[0]; k=o.read_bytes()[:n]; assert d.count(k)==1,p.name
        i=d.index(k); d[i:i+n]=p.read_bytes()[:n]; print('index of',p.name,'updated')
    src=Path(sys.argv[3]).read_bytes(); ai=struct.unpack_from('<Q',src,0x38)[0] if src[:4]==b'SCE\0' else 0
    # an encrypted file here made the packer fall back to the homebrew id: fine in Vita3K, but a real Vita then refuses to load libult and the game crashes at boot
    if not ai or struct.unpack_from('<Q',src,ai)[0]!=0x210000101cce0007: raise SystemExit(sys.argv[3]+' does not carry the id of PCSG00007 (use a file of the same version that starts with SCE)')
    Path(sys.argv[2]).write_bytes(make_fself(bytes(d),src))
