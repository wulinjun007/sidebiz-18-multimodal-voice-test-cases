# T2 Vosk（Kaldi 小模型，离线）：自由识别 vs 限定指令语法；词级置信度能否区分好坏音频；静音/噪声是否出字
import json, os, wave, statistics as st, time
from vosk import Model, KaldiRecognizer, SetLogLevel
from common import ROOT, err, has_text, audio
import vosk
SetLogLevel(-1)
A = audio(); M = {'en': Model(os.path.join(ROOT, 'trials', 'models', 'vosk-model-small-en-us-0.15')), 'zh': Model(os.path.join(ROOT, 'trials', 'models', 'vosk-model-small-cn-0.22'))}
CM = {lg: sorted({f['ref'] for f in A['files'] if f['lang'] == lg}) for lg in ('en', 'zh')}
def run(path, model, grammar=None):
    wf = wave.open(path, 'rb'); rec = KaldiRecognizer(model, wf.getframerate(), json.dumps(grammar, ensure_ascii=False)) if grammar else KaldiRecognizer(model, wf.getframerate())
    rec.SetWords(True); res = []
    while True:
        d = wf.readframes(4000)
        if not d: break
        if rec.AcceptWaveform(d): res.append(json.loads(rec.Result()))
    res.append(json.loads(rec.FinalResult()))
    words = [w for r in res for w in r.get('result', [])]
    text = ' '.join(r.get('text', '') for r in res).strip()
    return text, [w['conf'] for w in words]
rows = []
for f in A['files']:
    p = os.path.join(ROOT, 'trials', 'audio', f['file'])
    for lg in (['en', 'zh'] if f['lang'] == '-' else [f['lang']]):
        t0 = time.time(); txt, conf = run(p, M[lg])
        g = CM[lg] + ['[unk]'] if lg == 'en' else [c for c in CM[lg]] + ['[unk]']
        if lg == 'zh': g = [' '.join(list(c)) for c in CM[lg]] + ['[unk]']  # 中文小模型按字切分
        gt, gconf = run(p, M[lg], g)
        rows.append(dict(file=f['file'], lang=lg, cond=f['cond'], ref=f['ref'], hyp=txt, err=err(lg, f['ref'], txt), confMean=round(st.mean(conf), 3) if conf else None, confMin=round(min(conf), 3) if conf else None,
                         gHyp=gt, gErr=err(lg, f['ref'], gt), gConfMean=round(st.mean(gconf), 3) if gconf else None, sec=round(time.time() - t0, 2)))
conds = ['clean', 'snr20', 'snr10', 'snr5', 'snr0', 'fast', 'quiet', 'cut50', 'overlap']
S = {}
for lg in ('en', 'zh'):
    for c in conds:
        xs = [r for r in rows if r['lang'] == lg and r['cond'] == c]
        cm = [r['confMean'] for r in xs if r['confMean'] is not None]
        S[lg + ':' + c] = dict(n=len(xs), errMean=round(st.mean(min(1.5, r['err']) for r in xs), 3), exact=sum(1 for r in xs if r['err'] == 0), gErrMean=round(st.mean(min(1.5, r['gErr']) for r in xs), 3), gExact=sum(1 for r in xs if r['gErr'] == 0), confMean=round(st.mean(cm), 3) if cm else None, empty=sum(1 for r in xs if not r['hyp']))
neg = [r for r in rows if r['cond'] in ('silence', 'noise-only', 'babble-only')]
S['negatives'] = dict(n=len(neg), freeWithText=sum(1 for r in neg if r['hyp']), grammarWithCmd=sum(1 for r in neg if r['gHyp'] and r['gHyp'] != '[unk]'), freeTexts=[r['hyp'] for r in neg if r['hyp']][:8], gTexts=[r['gHyp'] for r in neg if r['gHyp']][:8])
# 置信度能否当门槛：英文条件下，按 confMean 阈值把"识别对 / 识别错"分开的效果
en = [r for r in rows if r['lang'] == 'en' and r['cond'] in conds and r['confMean'] is not None]
th = []
for t in (0.5, 0.6, 0.7, 0.8, 0.9):
    acc = [r for r in en if r['confMean'] >= t]
    th.append(dict(t=t, accepted=len(acc), acceptedWrong=sum(1 for r in acc if r['err'] > 0), rejectedRight=sum(1 for r in en if r['confMean'] < t and r['err'] == 0)))
S['confThreshold_en'] = th
json.dump(dict(tool='vosk ' + vosk.__version__ if hasattr(vosk, '__version__') else 'vosk', models=['vosk-model-small-en-us-0.15', 'vosk-model-small-cn-0.22'], summary=S, rows=rows), open(os.path.join(ROOT, 'trials', 't2_out.json'), 'w'), ensure_ascii=False, indent=1)
print(json.dumps(S, ensure_ascii=False))
# 半句（cut50）在限定语法下被补成完整指令的次数；多人同说被识别成另一条完整指令的次数
j = json.load(open(os.path.join(ROOT, 'trials', 't2_out.json'))); rows = j['rows']
cmds = {lg: set(r['ref'] for r in rows if r['lang'] == lg and r['ref']) for lg in ('en', 'zh')}
nz = lambda lg, s: s.replace(' ', '') if lg == 'zh' else s
out = {}
for lg in ('en', 'zh'):
    cut = [r for r in rows if r['lang'] == lg and r['cond'] == 'cut50']; ov = [r for r in rows if r['lang'] == lg and r['cond'] == 'overlap']
    out[lg] = dict(cutN=len(cut), cutFullCmd=sum(1 for r in cut if nz(lg, r['gHyp']) in cmds[lg]), ovOther=sum(1 for r in ov if nz(lg, r['gHyp']) in cmds[lg] and nz(lg, r['gHyp']) != r['ref']), ex=[(r['ref'], r['gHyp']) for r in cut if nz(lg, r['gHyp']) in cmds[lg]][:4])
j['summary']['grammarCompletion'] = out
json.dump(j, open(os.path.join(ROOT, 'trials', 't2_out.json'), 'w'), ensure_ascii=False, indent=1); print(json.dumps(out, ensure_ascii=False))
