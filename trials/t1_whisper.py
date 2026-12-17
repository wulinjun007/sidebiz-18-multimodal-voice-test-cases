# T1 whisper.cpp（ggml base，CPU）：同一批合成音频在 9 种条件下的识别结果与 CER；静音 / 纯噪声是否"凭空出字"
import subprocess, json, os, time, statistics as st
from common import ROOT, err, has_text, audio
W = os.path.join(ROOT, 'trials', 'whisper.cpp', 'build', 'bin', 'whisper-cli'); M = os.path.join(ROOT, 'trials', 'models', 'ggml-base.bin')
A = audio(); rows = []
for f in A['files']:
    p = os.path.join(ROOT, 'trials', 'audio', f['file']); t = time.time()
    r = subprocess.run([W, '-m', M, '-l', ('en' if f['lang'] == 'en' else 'zh'), '-t', '8', '-nt', '-np', '-ojf', '-of', '/tmp/w18', '-f', p], capture_output=True, text=True)
    sec = time.time() - t; j = json.load(open('/tmp/w18.json', encoding='utf-8'))
    segs = j.get('transcription', []); text = ''.join(s.get('text', '') for s in segs).strip()
    probs = [tk['p'] for s in segs for tk in s.get('tokens', []) if not tk.get('text', '').startswith('[_')]
    rows.append(dict(file=f['file'], lang=f['lang'], cond=f['cond'], ref=f['ref'], hyp=text, err=err(f['lang'], f['ref'], text), pMean=round(st.mean(probs), 3) if probs else None, sec=round(sec, 2)))
    
conds = ['clean', 'snr20', 'snr10', 'snr5', 'snr0', 'fast', 'quiet', 'cut50', 'overlap']
S = {}
for lg in ('en', 'zh'):
  for c in conds:
    xs = [r for r in rows if r['cond'] == c and r['lang'] == lg]
    S[lg + ':' + c] = dict(n=len(xs), errMean=round(st.mean(min(1.5, r['err']) for r in xs), 3), exact=sum(1 for r in xs if r['err'] == 0), pMean=round(st.mean(r['pMean'] for r in xs if r['pMean'] is not None), 3))
neg = [r for r in rows if r['cond'] in ('silence', 'noise-only', 'babble-only')]
S['negatives'] = dict(n=len(neg), withText=sum(1 for r in neg if has_text(r['hyp'])), texts=[r['hyp'] for r in neg if has_text(r['hyp'])][:9])
ver = subprocess.run(['git', '-C', os.path.join(ROOT, 'trials', 'whisper.cpp'), 'log', '-1', '--format=%h %ci'], capture_output=True, text=True).stdout.strip()
S['metric'] = '英文按词错误率 WER，中文按字错误率 CER；单条上限按 1.5 截断后求均值'
json.dump(dict(tool='whisper.cpp ' + ver + ' / ggml-base', summary=S, secMedian=st.median(r['sec'] for r in rows), rows=rows), open(os.path.join(ROOT, 'trials', 't1_out.json'), 'w'), ensure_ascii=False, indent=1)
print(json.dumps(S, ensure_ascii=False))
