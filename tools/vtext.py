"""Vita script text: Shift-JIS, but single bytes A1-DF (half-width katakana) stand for hiragana."""
import unicodedata
def hira(c):
    k=unicodedata.normalize('NFKC',c)
    return chr(ord(k)-0x60) if 'ァ'<=k<='ン' else k
def dec(b):
    return ''.join(hira(c) if '｡'<=c<='ﾟ' else c for c in b.decode('cp932'))
