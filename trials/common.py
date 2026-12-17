# 共用：文本归一化与 CER
import re, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try:
    from opencc import OpenCC; _cc = OpenCC('t2s')
except Exception: _cc = None
D = '零一二三四五六七八九'
def num2zh(m):
    n = int(m.group()); 
    if n < 10: return D[n]
    if n < 100: return ('' if n // 10 == 1 else D[n // 10]) + '十' + (D[n % 10] if n % 10 else '')
    return m.group()
def norm(s):
    s = _cc.convert(s) if _cc else s
    s = re.sub(r'\d+', num2zh, s)
    return re.sub(r'[\s，。！？、,.!?:;：；"“”‘’\'\-—…（）()\[\]【】<>《》*·~]+', '', s)
def cer(ref, hyp):
    r, h = norm(ref), norm(hyp)
    if not r: return None
    d = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        p, d[0] = d[0], i
        for j in range(1, len(h) + 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (r[i - 1] != h[j - 1]))
    return d[len(h)] / len(r)
def audio(): return json.load(open(os.path.join(ROOT, 'trials', 't0_audio.json')))
EN_NUM = {'22': 'twenty two', '2': 'two', '1': 'one'}
def norm_en(s):
    s = s.lower().replace('-', ' ')
    s = re.sub(r'\d+', lambda m: EN_NUM.get(m.group(), m.group()), s)
    s = re.sub(r"[^a-z' ]+", ' ', s); return ' '.join(s.split())
def wer(ref, hyp):
    r, h = norm_en(ref).split(), norm_en(hyp).split()
    if not r: return None
    d = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        p, d[0] = d[0], i
        for j in range(1, len(h) + 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (r[i - 1] != h[j - 1]))
    return d[len(h)] / len(r)
def err(lang, ref, hyp): return wer(ref, hyp) if lang == 'en' else cer(ref, hyp)
def has_text(s): return bool(norm(s)) and bool(re.sub(r'[\W_]+', '', norm(s)))
