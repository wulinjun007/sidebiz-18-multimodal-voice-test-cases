# T0 合成测试音频：espeak-ng 共振峰合成（不含任何真人录音）+ numpy 生成噪声，16 kHz 单声道
import subprocess, json, os, numpy as np, soundfile as sf, hashlib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); A = os.path.join(ROOT, 'trials', 'audio'); os.makedirs(A, exist_ok=True)
SR = 16000; rng = np.random.default_rng(18)
ZH = ["打开空调", "把温度调到二十二度", "导航到最近的充电站", "打开主驾座椅加热", "播放下一首歌", "关闭车窗", "打电话给妈妈", "音量调小一点", "打开雨刮", "取消导航"]
EN = ["turn on the air conditioning", "set the temperature to twenty two degrees", "navigate to the nearest charging station", "turn on the driver seat heating", "play the next song", "close the windows", "call mom", "turn the volume down a little", "turn on the wipers", "cancel navigation"]
def tts(text, speed=160, pitch=50, voice='cmn'):
    voice = VOICE
    raw = subprocess.run(['espeak-ng', '-v', voice, '-s', str(speed), '-p', str(pitch), '--stdout', text], capture_output=True, check=True).stdout
    tmp = '/tmp/_t18.wav'; open(tmp, 'wb').write(raw); x, sr = sf.read(tmp, dtype='float32')
    if x.ndim > 1: x = x.mean(1)
    if sr != SR:  # 线性重采样到 16 kHz
        n = int(len(x) * SR / sr); x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype('float32')
    return x / (np.abs(x).max() + 1e-9) * 0.5
def pad(x, pre=0.4, post=0.6): return np.concatenate([np.zeros(int(pre * SR), 'float32'), x, np.zeros(int(post * SR), 'float32')])
def road_noise(n):  # 低频为主的"路噪"：白噪声积分（布朗噪声）+ 少量白噪声，纯程序生成
    b = np.cumsum(rng.standard_normal(n)); b -= np.convolve(b, np.ones(400) / 400, 'same'); b /= np.abs(b).max() + 1e-9
    return (0.85 * b + 0.15 * rng.standard_normal(n) / 3).astype('float32')
def mix_snr(sig, noise, snr):
    ps = np.mean(sig[np.abs(sig) > 1e-4] ** 2); pn = np.mean(noise ** 2); k = np.sqrt(ps / (pn * 10 ** (snr / 10)))
    y = sig + k * noise; return (y / max(1.0, np.abs(y).max() / 0.95)).astype('float32')
rows = []
def save(name, x, meta):
    p = os.path.join(A, name + '.wav'); sf.write(p, x, SR, subtype='PCM_16')
    rows.append(dict(file=name + '.wav', sec=round(len(x) / SR, 2), sha=hashlib.sha256(open(p, 'rb').read()).hexdigest()[:12], **meta))
for LANG, CMDS, VOICE in [('en', EN, 'en-us'), ('zh', ZH, 'cmn')]:
  for i, t in enumerate(CMDS):
      base = pad(tts(t)); n = len(base)
      save(f'{LANG}{i:02d}-clean', base, dict(lang=LANG, ref=t, cond='clean'))
      for snr in (20, 10, 5, 0): save(f'{LANG}{i:02d}-snr{snr}', mix_snr(base, road_noise(n), snr), dict(lang=LANG, ref=t, cond=f'snr{snr}'))
      save(f'{LANG}{i:02d}-fast', pad(tts(t, speed=280)), dict(lang=LANG, ref=t, cond='fast'))
      save(f'{LANG}{i:02d}-quiet', (base * 10 ** (-28 / 20)).astype('float32'), dict(lang=LANG, ref=t, cond='quiet'))
      s = tts(t); cut = pad(s[: len(s) // 2], post=0.2); save(f'{LANG}{i:02d}-cut50', cut, dict(lang=LANG, ref=t, cond='cut50', note='只保留前一半，模拟说到一半被打断或断网'))
      other = tts(CMDS[(i + 3) % len(CMDS)], pitch=85, speed=175); m = np.zeros(max(n, int(0.3 * SR) + len(other) + int(0.4 * SR)), 'float32'); m[:n] += base; o0 = int(0.7 * SR); m[o0:o0 + len(other)] += other * 0.7
      save(f'{LANG}{i:02d}-overlap', (m / max(1.0, np.abs(m).max() / 0.95)).astype('float32'), dict(lang=LANG, ref=t, cond='overlap', other=CMDS[(i + 3) % len(CMDS)]))
VOICE = 'cmn'; CMDS = ZH
for j in range(3):
    save(f'n{j}-silence', np.zeros(5 * SR, 'float32') + rng.standard_normal(5 * SR).astype('float32') * 1e-4, dict(lang='-', ref='', cond='silence'))
    save(f'n{j}-road', road_noise(5 * SR) * 0.3, dict(lang='-', ref='', cond='noise-only'))
    bab = np.zeros(5 * SR, 'float32')
    for k in range(4):  # 合成"嘈杂人声"：4 段合成语音倒放叠加（无真人声音、无可懂内容）
        v = tts(CMDS[(j + k * 2) % 10], pitch=30 + 15 * k)[::-1]; o = int(rng.integers(0, SR)); L = min(len(v), 5 * SR - o); bab[o:o + L] += v[:L] * 0.4
    save(f'n{j}-babble', (bab / max(1.0, np.abs(bab).max() / 0.6)).astype('float32'), dict(lang='-', ref='', cond='babble-only'))
json.dump(dict(engine=subprocess.run(['espeak-ng', '--version'], capture_output=True, text=True).stdout.strip(), sr=SR, files=rows), open(os.path.join(ROOT, 'trials', 't0_audio.json'), 'w'), ensure_ascii=False, indent=1)
print(len(rows), 'files', round(sum(r['sec'] for r in rows), 1), 's')
