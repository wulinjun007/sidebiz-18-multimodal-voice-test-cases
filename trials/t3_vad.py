# T3 语音活动检测（VAD）：Silero VAD（ONNX）vs WebRTC VAD。静音 / 路噪 / 合成嘈杂声会不会被当成"有人说话"；语音起点检测延迟；能否支撑超时与打断判定
import json, os, numpy as np, soundfile as sf, onnxruntime as ort, webrtcvad, statistics as st
from common import ROOT, audio
A = audio(); SR = 16000
sess = ort.InferenceSession(os.path.join(ROOT, 'trials', 'models', 'silero_vad.onnx'), providers=['CPUExecutionProvider'])
def silero(x, th=0.5):
    state = np.zeros((2, 1, 128), 'float32'); ctx = np.zeros(64, 'float32'); probs = []
    for i in range(0, len(x) - 511, 512):
        ch = x[i:i + 512]; inp = np.concatenate([ctx, ch])[None, :].astype('float32')
        out, state = sess.run(None, {'input': inp, 'state': state, 'sr': np.array(SR, dtype='int64')}); ctx = ch[-64:]; probs.append(float(out[0][0]))
    p = np.array(probs); return p, 512 / SR
web = webrtcvad.Vad(3)
def webrtc(x):
    pcm = (np.clip(x, -1, 1) * 32767).astype('<i2').tobytes(); n = 480 * 2; fl = []
    for i in range(0, len(pcm) - n + 1, n): fl.append(1.0 if web.is_speech(pcm[i:i + n], SR) else 0.0)
    return np.array(fl), 0.03
def onset(flags, hop, need=0.25):  # 连续 need 秒判为语音才算开始说话
    k = max(1, int(round(need / hop))); run = 0
    for i, f in enumerate(flags):
        run = run + 1 if f else 0
        if run >= k: return round((i - k + 1) * hop, 3)
    return None
rows = []
for f in A['files']:
    x, _ = sf.read(os.path.join(ROOT, 'trials', 'audio', f['file']), dtype='float32')
    ps, hs = silero(x); fw, hw = webrtc(x)
    rows.append(dict(file=f['file'], cond=f['cond'], lang=f['lang'], sileroSpeechRatio=round(float((ps > 0.5).mean()), 3), sileroOnset=onset(ps > 0.5, hs), webrtcSpeechRatio=round(float(fw.mean()), 3), webrtcOnset=onset(fw > 0.5, hw)))
S = {}
for c in ['clean', 'snr20', 'snr10', 'snr5', 'snr0', 'fast', 'quiet', 'cut50', 'overlap', 'silence', 'noise-only', 'babble-only']:
    xs = [r for r in rows if r['cond'] == c]
    so = [r['sileroOnset'] for r in xs if r['sileroOnset'] is not None]; wo = [r['webrtcOnset'] for r in xs if r['webrtcOnset'] is not None]
    S[c] = dict(n=len(xs), sileroDetected=len(so), sileroOnsetMedian=round(st.median(so), 3) if so else None, sileroRatio=round(st.mean(r['sileroSpeechRatio'] for r in xs), 3), webrtcDetected=len(wo), webrtcOnsetMedian=round(st.median(wo), 3) if wo else None, webrtcRatio=round(st.mean(r['webrtcSpeechRatio'] for r in xs), 3))
S['note'] = '合成音频的真实语音起点在 0.40 s（前置静音）；onset 为连续 0.25 s 判为语音的起点；negatives 期望"未检测到"'
json.dump(dict(tool='silero-vad (ONNX, onnxruntime ' + ort.__version__ + ') + webrtcvad-wheels mode 3', summary=S, rows=rows), open(os.path.join(ROOT, 'trials', 't3_out.json'), 'w'), ensure_ascii=False, indent=1)
for k, v in S.items(): print(k, v)
