"""Checks of the text and script helpers that need no game files."""
import sys; from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/'tools'))
from lsb import head,jumps,recs; from vtext import dec; from align import norm,split

short=head(0x18,8)+b'abcdef'; long=head(0x18,600)+bytes(598)   # records over 255 words use the opcode's top bit
assert [(o,len(x)) for o,x in recs(short+long)]==[(0,8),(8,600)]
assert jumps(b'\x0b\x03'+bytes(4))==[2] and jumps(b'\x0d\x06(1)\0'+bytes(6))==[6]
assert dec('ｱ三'.encode('cp932'))=='あ三'   # half-width katakana stand for hiragana
assert split('`2「これだっ！」')==('`2','「これだっ！」') and norm('`2「これだっ！」')==norm('@鈴@「これだっ！」')=='これだっ'
for f in('manual','short','eboot'):
    for n,l in enumerate(Path(__file__).parents[1].joinpath(f'translation/{f}.tsv').read_text(encoding='utf-8').splitlines(),1): assert l.count('\t')==1 and l.split('\t')[1],(f,n,l)
print('ok')
