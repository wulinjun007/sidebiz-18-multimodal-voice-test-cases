# -*- coding: utf-8 -*-
# 方向 18 · 站点生成器（Apple keynote / bento 风格重设计版）
import json, html, base64, sys, re
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from _content import R as RAW_REPOS, EXCLUDED
from _sections import S, RISKS, MODELS, EXTRA, NV
from _global import REFS, REF_CATS, GLOBAL_NOTE
import _data

E = html.escape

def J(p):
    f = ROOT / p
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}

RAWJ = J("samples/raw-info.json"); RAWI = {x["name"]: x for x in RAWJ["candidates"]}
T0 = J("trials/t0_audio.json"); T1 = J("trials/t1_out.json"); T2 = J("trials/t2_out.json"); T3 = J("trials/t3_out.json"); T4 = J("trials/t4_out.json")
T1S, T2S, T3S, T4S = T1.get("summary", {}), T2.get("summary", {}), T3.get("summary", {}), T4.get("summary", {})
_w = T4S.get("webSpeech") or {}
WS = ("无头 Chrome 里接口存在：识别 " + ("有" if _w.get("recognition") else "无") + "、合成 " + ("有" if _w.get("synthesis") else "无") + f"，可用语音包 {_w.get('voices','-')} 个；本页不开麦克风（getUserMedia / start 调用 {_w.get('micCalls','-')} 次），所以没有用它做识别，记为受限") if _w else "未探测"
ROUNDS = J("iterations/rounds.json") or []
DATA = _data.build()
(ROOT / "cases-data.js").write_text("window.CASES=" + json.dumps(DATA, ensure_ascii=False) + ";\n", encoding="utf-8")
(ROOT / "samples" / "case-templates.json").write_text(json.dumps({k: DATA[k] for k in ("scenes", "mods", "na", "anomalies", "src")}, ensure_ascii=False, indent=1), encoding="utf-8")

# ---------- 仓库数据 ----------
repos = []
for r in RAW_REPOS:
    name, fit, collab, track, maint, status, mech, borrow, where, ev, cmd, ctrl, lic_note = r
    ri = RAWI[name]
    repos.append(dict(name=name, sha=ri["sha"][:7], full_sha=ri["sha"], date=ri["commit_date"][:10], stars=ri["stars"], lic=ri["license"] or "见仓库说明", lic_note=lic_note,
                      fit=fit, collab=collab, track=track, maint=maint, score=fit + collab + track + maint, status=status, mech=mech, borrow=borrow, where=where, ev=ev, cmd=cmd, ctrl=ctrl))
repos.sort(key=lambda x: (-x["score"], -x["stars"]))
for i, r in enumerate(repos, 1):
    r["rank"] = i
(ROOT / "samples" / "ranked-repos.json").write_text(json.dumps(repos, ensure_ascii=False, indent=1), encoding="utf-8")
(ROOT / "samples" / "verified-repos.json").write_text(json.dumps({"queried_from": RAWJ.get("queried_from"), "queried_to": RAWJ.get("queried_to"), "tz": "Asia/Shanghai",
    "included": [{k: r[k] for k in ("rank", "name", "stars", "lic", "full_sha", "date", "score", "status")} for r in repos], "excluded": EXCLUDED}, ensure_ascii=False, indent=1), encoding="utf-8")

def num(x):
    if isinstance(x, float):
        s = f"{x:.3f}".rstrip("0").rstrip(".")
        return s if s else "0"
    return str(x)

def fi(n):
    return f"{n:,}" if isinstance(n, int) else str(n)

def wrap(t, n):
    toks = re.findall(r'[A-Za-z0-9_.\-/+:()=×]+ ?|.', t); out, cur, w = [], "", 0.0
    for tk in toks:
        tw = sum(0.56 if ord(c) < 128 else 1 for c in tk)
        if w + tw > n and cur:
            out.append(cur.rstrip()); cur, w = "", 0.0
        cur += tk; w += tw
    if cur:
        out.append(cur.rstrip())
    return out

# ---------- 配色（SVG 用） ----------
SANS = "-apple-system,BlinkMacSystemFont,PingFang SC,Helvetica Neue,Arial,sans-serif"
MONO = "SF Mono,Menlo,Consolas,monospace"
INK = "#1d1d1f"; MUTED = "#6e6e73"; RED = "#e0352b"; BLUE = "#1f4fd1"; GREEN = "#1d7a3a"

# ---------- GitHub 项目图解（深色 bento 版） ----------
def mark(kind, x, y, r=6, fg=INK):
    if kind == "o":
        return f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="#e0352b" stroke-width="2"/>'
    if kind == "x":
        return f'<path d="M{x-r+1} {y-r+1}L{x+r-1} {y+r-1}M{x+r-1} {y-r+1}L{x-r+1} {y+r-1}" stroke="#1f4fd1" stroke-width="2" fill="none"/>'
    return f'<path d="M{x} {y-r}L{x+r} {y+r-2}L{x-r} {y+r-2}Z" fill="none" stroke="{fg}" stroke-width="1.8"/>'

def repo_svg(r):
    lanes = [x.split("：", 1)[-1] for x in r["where"].split(" / ")]
    heads = ["测试音频", "识别", "判定", "用例"]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 300" role="img" aria-label="{E(r["name"])} 在用例集流程中的位置" font-family="{SANS}">',
         '<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#15151a"/><stop offset="1" stop-color="#0b0b0e"/></linearGradient>'
         '<radialGradient id="glow" cx="82%" cy="0%" r="70%"><stop offset="0" stop-color="#2997ff" stop-opacity=".22"/><stop offset="1" stop-color="#2997ff" stop-opacity="0"/></radialGradient></defs>',
         '<rect width="720" height="300" fill="url(#bg)"/><rect width="720" height="300" fill="url(#glow)"/>']
    # header
    o.append(f'<rect x="20" y="15" width="34" height="23" rx="11.5" fill="rgba(255,255,255,.08)" stroke="rgba(255,255,255,.16)"/>'
             f'<text x="37" y="31" fill="#f5f5f7" font-size="11.5" font-weight="700" text-anchor="middle" font-family="{MONO}">{r["rank"]:02d}</text>'
             f'<text x="64" y="32" fill="#f5f5f7" font-size="15.5" font-weight="700" font-family="{MONO}">{E(r["name"])}</text>'
             f'<text x="700" y="31" fill="#8e8e93" font-size="11.5" text-anchor="end" font-family="{MONO}">{r["sha"]} · {r["date"]}</text>')
    # 4 stages
    for k in range(4):
        x = 20 + k * 172; on = lanes[k] != "—"
        fill = "rgba(41,151,255,.10)" if on else "rgba(255,255,255,.03)"
        stroke = "rgba(41,151,255,.45)" if on else "rgba(255,255,255,.10)"
        tcol = "#f5f5f7" if on else "#7c7c82"
        o.append(f'<rect x="{x}" y="56" width="158" height="104" rx="14" fill="{fill}" stroke="{stroke}"/>'
                 f'<text x="{x+14}" y="78" fill="#64d2ff" font-size="10.5" font-weight="700" font-family="{MONO}">0{k+1}</text>'
                 f'<text x="{x+32}" y="78" fill="{tcol}" font-size="12.5" font-weight="600">{heads[k]}</text>')
        for j, ln in enumerate(wrap(lanes[k], 12)[:4]):
            o.append(f'<text x="{x+14}" y="{100+j*16}" fill="{tcol}" font-size="11.5">{E(ln)}</text>')
    # tags
    cx = 20
    for c in r["ctrl"]:
        w = 18 + sum(7.2 if ord(ch) < 128 else 12 for ch in c)
        o.append(f'<rect x="{cx}" y="176" width="{w:.0f}" height="24" rx="12" fill="rgba(100,210,255,.08)" stroke="rgba(100,210,255,.35)"/>'
                 f'<text x="{cx+9}" y="192" fill="#64d2ff" font-size="11.5" font-family="{MONO}">{E(c)}</text>'); cx += w + 8
    # metric bars
    bx = 20
    for lab, v, mx in [("适配", r["fit"], 40), ("协同", r["collab"], 30), ("追踪", r["track"], 20), ("维护", r["maint"], 10)]:
        o.append(f'<text x="{bx}" y="226" fill="#8e8e93" font-size="10.5">{lab} <tspan font-family="{MONO}" fill="#c7c7cc">{v}/{mx}</tspan></text>'
                 f'<rect x="{bx}" y="235" width="112" height="5" rx="2.5" fill="rgba(255,255,255,.12)"/>'
                 f'<rect x="{bx}" y="235" width="{112*v/mx:.0f}" height="5" rx="2.5" fill="#f5f5f7"/>')
        bx += 126
    # score + status
    st_fill = "rgba(48,209,88,.16)" if r["status"] == "实测通过" else ("rgba(255,159,10,.16)" if r["status"] == "实测受限" else "rgba(255,255,255,.10)")
    st_col = "#30d158" if r["status"] == "实测通过" else ("#ff9f0a" if r["status"] == "实测受限" else "#d1d1d6")
    o.append(f'<text x="700" y="196" fill="#f5f5f7" font-size="30" font-weight="700" text-anchor="end" font-family="{MONO}">{r["score"]}</text>'
             f'<text x="700" y="211" fill="#8e8e93" font-size="10" text-anchor="end">加权得分 / 100</text>'
             f'<rect x="584" y="224" width="116" height="26" rx="13" fill="{st_fill}" stroke="{st_col}" stroke-opacity=".45"/>'
             f'<text x="642" y="241" fill="{st_col}" font-size="12" font-weight="700" text-anchor="middle">{E(r["status"])}</text>')
    o.append(f'<text x="20" y="282" fill="#8e8e93" font-size="10.5" font-family="{MONO}">★ {fi(r["stars"])} · {E(r["lic"])}</text>'
             f'<text x="700" y="282" fill="#5e5e63" font-size="10" text-anchor="end" font-family="{MONO}">repo-diagram · {r["rank"]:02d}/20</text></svg>')
    return "\n".join(o)

for f in (ROOT / "diagrams").glob("repo-*.svg"):
    f.unlink()
for r in repos:
    (ROOT / "diagrams" / f"repo-{r['rank']:02d}.svg").write_text(repo_svg(r), encoding="utf-8")

# ---------- 听力图（Apple 图表版） ----------
CONDS = [("clean", "干净"), ("snr20", "20dB"), ("snr10", "10dB"), ("snr5", "5dB"), ("snr0", "0dB"), ("fast", "快语速"), ("quiet", "小声"), ("cut50", "半句"), ("overlap", "两人同说")]

def audiogram(lang="en"):
    W, H, L, R, T, B = 880, 440, 86, 38, 58, 106
    PW, PH = W - L - R, H - T - B; ymax = 1.2
    yv = lambda v: T + PH * min(v, ymax) / ymax
    xv = lambda i: L + 44 + i * (PW - 88) / (len(CONDS) - 1)
    label = "英文" if lang == "en" else "中文"
    metric = "WER" if lang == "en" else "CER"
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="听力图式证据图：{label}合成音频在 9 种条件下的识别错误率，越往下越差" font-family="{SANS}" class="ag">',
         '<rect width="880" height="440" fill="#ffffff"/>',
         f'<text x="{L}" y="30" fill="{MUTED}" font-size="12.5" font-weight="600">{label}合成音频 · 9 种条件 · 识别错误率</text>']
    # horizontal grid
    for k in range(0, 7):
        v = k * 0.2; y = yv(v)
        o.append(f'<line x1="{L}" y1="{y:.1f}" x2="{L+PW}" y2="{y:.1f}" stroke="{"#d2d2d7" if k == 0 else "#ececf1"}" stroke-width="1"/>'
                 f'<text x="{L-12}" y="{y+4:.1f}" font-size="11" text-anchor="end" fill="{MUTED}" font-family="{MONO}">{v:.1f}</text>')
    o.append(f'<text x="24" y="{T+PH/2:.0f}" font-size="12" fill="{MUTED}" transform="rotate(-90 24 {T+PH/2:.0f})" text-anchor="middle">错误率（{metric}，越往下越差）</text>')
    for i, (k, n) in enumerate(CONDS):
        x = xv(i)
        o.append(f'<line x1="{x:.1f}" y1="{T}" x2="{x:.1f}" y2="{T+PH}" stroke="#f4f4f7" stroke-width="1"/>'
                 f'<text x="{x:.1f}" y="{T+PH+26}" font-size="12" text-anchor="middle" fill="{INK}">{n}</text>')
    series = [("whisper.cpp 自由识别", "#e0352b", "o", lambda k: T1S.get(f"{lang}:{k}", {}).get("errMean"), ""),
              ("Vosk 自由识别", "#1f4fd1", "x", lambda k: T2S.get(f"{lang}:{k}", {}).get("errMean"), ""),
              ("Vosk 限定指令语法", "#1d1d1f", "^", lambda k: T2S.get(f"{lang}:{k}", {}).get("gErrMean"), ' stroke-dasharray="6 5"')]
    for name, col, mk, fn, dash in series:
        pts = [(xv(i), yv(fn(k))) for i, (k, _) in enumerate(CONDS) if fn(k) is not None]
        # clip y at plot bottom to avoid overflow
        pts = [(x, min(y, T + PH)) for x, y in pts]
        o.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{col}" stroke-width="{2.6 if mk == "o" else 2.2}"{dash} stroke-linejoin="round" stroke-linecap="round"/>')
        for x, y in pts:
            if mk == "o":
                o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.6" fill="#ffffff" stroke="{col}" stroke-width="2.4"/>')
            elif mk == "x":
                o.append(f'<path d="M{x-5:.1f} {y-5:.1f}L{x+5:.1f} {y+5:.1f}M{x+5:.1f} {y-5:.1f}L{x-5:.1f} {y+5:.1f}" stroke="{col}" stroke-width="2.4" fill="none"/>')
            else:
                o.append(f'<path d="M{x:.1f} {y-6:.1f}L{x+6:.1f} {y+5:.1f}L{x-6:.1f} {y+5:.1f}Z" fill="#ffffff" stroke="{col}" stroke-width="2"/>')
    # key annotations
    wc = T1S.get(f"{lang}:clean", {}).get("errMean"); wo = T1S.get(f"{lang}:overlap", {}).get("errMean")
    g0 = T2S.get(f"{lang}:snr0", {}).get("gErrMean")
    if wc is not None:
        o.append(f'<text x="{xv(0)+8:.1f}" y="{yv(wc)-12:.1f}" font-size="12" font-weight="600" fill="#e0352b">干净 {num(wc)}</text>')
    if wo is not None:
        o.append(f'<text x="{xv(8):.1f}" y="{yv(wo)-14:.1f}" font-size="12" font-weight="600" fill="#e0352b" text-anchor="end">两人同说 {num(wo)}</text>')
    if g0 is not None:
        o.append(f'<text x="{xv(4):.1f}" y="{yv(g0)-14:.1f}" font-size="12" font-weight="600" fill="{INK}" text-anchor="middle">限定语法 0 dB：{num(g0)}</text>')
    # legend
    lx = L; ly = H - 50
    for name, col, mk, _, _ in series:
        if mk == "o":
            o.append(f'<circle cx="{lx+7}" cy="{ly-4}" r="4.6" fill="#ffffff" stroke="{col}" stroke-width="2.4"/>')
        elif mk == "x":
            o.append(f'<path d="M{lx+2} {ly-9}l10 10m0 -10l-10 10" stroke="{col}" stroke-width="2.4" fill="none"/>')
        else:
            o.append(f'<path d="M{lx+7} {ly-10}l6 11h-12z" fill="#ffffff" stroke="{col}" stroke-width="2"/>')
        o.append(f'<text x="{lx+20}" y="{ly}" font-size="12" fill="{INK}">{name}</text>'); lx += 196
    o.append(f'<text x="{W-38}" y="{H-18}" font-size="10.5" text-anchor="end" fill="{MUTED}">每个点 = 10 条合成指令的均值；单条上限按 1.5 截断</text></svg>')
    return "".join(o)

(ROOT / "media" / "audiogram-en.svg").write_text(audiogram("en"), encoding="utf-8")
(ROOT / "media" / "audiogram-zh.svg").write_text(audiogram("zh"), encoding="utf-8")

# ---------- 三分支总图（Apple 流程版） ----------
BR_NODES = {
    "in": (16, 158, 128, 62, "选场景 / 模态", "与异常类型"),
    "gen": (166, 158, 132, 62, "生成用例", "前置 · 步骤 · 判定"),
    "aud": (320, 158, 132, 62, "合成音频", "espeak-ng · 无真人"),
    "run": (474, 158, 132, 62, "跑工具", "ASR + VAD"),
    "chk": (632, 158, 132, 62, "按判定计数", "执行次数 = 0 …"),
    "out": (810, 158, 150, 62, "人审后导出", "CSV · JSON"),
    "neg": (474, 40, 132, 56, "补负样本", "静音 · 噪声 · 嘈杂"),
    "regen": (632, 280, 132, 56, "只改这一条", "重判一次"),
}
BR_EDGES = [
    ("in", "gen", "n t r", "M144 189 H166"),
    ("gen", "aud", "n t r", "M298 189 H320"),
    ("aud", "run", "n t r", "M452 189 H474"),
    ("run", "chk", "n r", "M606 189 H632"),
    ("chk", "out", "n t r", "M764 189 H810"),
    ("run", "neg", "t", "M540 158 V96"),
    ("neg", "chk", "t", "M606 68 H678 Q698 68 698 88 V158"),
    ("chk", "regen", "r", "M698 220 V280"),
    ("regen", "out", "r", "M764 308 H866 Q886 308 886 288 V220"),
]
BR_NOTE = {"n": "正常执行：选场景、模态和异常 → 生成用例 → 用 espeak-ng 合成测试音频 → 跑识别和 VAD → 按判定条件计数 → 人审后导出 CSV / JSON。",
           "t": "工具结果不可信：发现静音或噪声也被识别出字（t1：9/9），就给每类异常补「应该什么都不做」的负样本用例，再计数；不把识别文字当真。",
           "r": "评审退回：某条用例的判定写得不可测，或依据标错，只改这一条，重新判定后再导出，其他用例不动。"}

def branch_svg():
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 380" role="img" aria-label="正常执行 / 工具结果不可信 / 评审退回 三分支总图" class="branch-svg" font-family="{SANS}">',
         '<defs><pattern id="bdots" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="1.2" cy="1.2" r="1" fill="rgba(255,255,255,.07)"/></pattern></defs>',
         '<rect width="1040" height="380" fill="none"/>']
    for a, b, cls, d in BR_EDGES:
        o.append(f'<path class="e {cls}" data-a="{a}" data-b="{b}" d="{d}"/>')
    for k, (x, y, w, h, t1, t2) in BR_NODES.items():
        cx = x + w / 2
        o.append(f'<g class="nd" data-n="{k}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="15"/>'
                 f'<text class="t1" x="{cx}" y="{y+27}" text-anchor="middle">{E(t1)}</text>'
                 f'<text class="t2" x="{cx}" y="{y+45}" text-anchor="middle">{E(t2)}</text></g>')
    o.append('</svg>')
    return "".join(o)

(ROOT / "branch-note.js").write_text("window.BRANCH_NOTE=" + json.dumps(BR_NOTE, ensure_ascii=False) + ";\n", encoding="utf-8")

# 保留 3 张 AI 示意图的内嵌数据
for k, f in [("hero", "assets/hero-sm.jpg"), ("desk", "assets/desk-sm.jpg"), ("cockpit", "assets/cockpit-sm.jpg")]:
    if (ROOT / f).exists():
        b = base64.b64encode((ROOT / f).read_bytes()).decode()
        (ROOT / f"assets-data-{k}.js").write_text(f'window.IMG=window.IMG||{{}};window.IMG["{k}"]="data:image/jpeg;base64,{b}";\n')

# ---------- 通用组件 ----------
def eyebrow(idx, text):
    return f'<p class="eyebrow"><span class="eyebrow-idx">{E(idx)}</span>{E(text)}</p>'

def head(idx, kicker, title, lead="", dark=False):
    lead_html = f'<p class="lead">{lead}</p>' if lead else ""
    return f'<header class="section-head" data-reveal>{eyebrow(idx, kicker)}<h2 class="display">{title}</h2>{lead_html}</header>'

def table_card(headers, rows, cls=""):
    th = "".join(f"<th>{E(h)}</th>" for h in headers)
    tr = "".join("<tr>" + "".join(f"<td>{E(c)}</td>" for c in row) + "</tr>" for row in rows)
    return f'<div class="table-card"><div class="tw"><table class="table {cls}"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div></div>'

def meter(label, val, maxv=1.0, tone="blue", delay=0):
    pct = max(0, min(100, val / maxv * 100))
    return (f'<div class="meter meter--{tone}"><span class="m-l">{E(label)}</span>'
            f'<span class="m-track"><i class="m-fill" style="--w:{pct:.0f}%;--d:{delay}s"></i></span>'
            f'<span class="m-v">{E(num(val) if isinstance(val, float) else str(val))}</span></div>')

# ---------- 各区块 ----------
def hero_html():
    toc_items = [("evidence", "实测"), ("tool", "05 生成器"), ("flow", "流程"), ("github", "03 GitHub"), ("global", "全球坐标"),
                 ("brief", "01 方案"), ("salary", "02 年薪"), ("principles", "04 七问"), ("scale", "06 百倍"),
                 ("risks", "07 风险"), ("models", "08 模型"), ("rounds", "09 迭代"), ("verify", "10 验证")]
    toc = "".join(f'<a href="#{i}">{E(t)}</a>' for i, t in toc_items)
    return f'''<section id="top" class="hero">
<div class="wrap hero-grid">
  <div class="hero-copy">
    <p class="hero-kicker"><span class="dot" aria-hidden="true"></span>SIDEBIZ · 18<span class="sep" aria-hidden="true">/</span>多模态语音 + 屏幕交互</p>
    <h1 class="hero-title"><span class="line"><span>没人说话的时候，</span></span><span class="line"><span>它听见了<em>什么</em></span></span></h1>
    <p class="hero-sub">一套「语音 + 屏幕」交互的异常用例集：<b>11 类异常</b>、<b>23 个变体模板</b>，每条写清前置、步骤、预期、可数的判定和优先级。部分依据来自本机实测——用合成音频（没有真人声音）跑了 whisper.cpp、Vosk、Silero VAD 和 WebRTC VAD；其余标为引用或经验推断。</p>
    <div class="hero-cta">
      <a class="btn btn-primary btn-lg" href="#tool">打开用例生成器<span aria-hidden="true">→</span></a>
      <a class="btn btn-outline-dark btn-lg" href="#evidence">看三个反常识实测</a>
    </div>
  </div>
  <div class="hero-visual">
    <div class="monitor">
      <div class="monitor-head"><i class="live" aria-hidden="true"></i><span>聆听中 · 没有人说话</span><span class="mono">t1 / t2 实测</span></div>
      <div class="wave-wrap"><canvas id="heroWave" width="1120" height="500" role="img" aria-label="示意图：静音、路噪和合成嘈杂声三段波形，播放头扫过，系统仍然输出文字">三段波形：静音、路噪、合成嘈杂声。</canvas></div>
      <div class="monitor-rows">
        <div class="monitor-row"><span class="lbl">静音 5 分钟</span><span class="out">→ 「你不想要我」</span><span class="src">whisper.cpp 9/9</span></div>
        <div class="monitor-row"><span class="lbl">纯路噪</span><span class="out">→ 「huh」</span><span class="src">Vosk 10/18</span></div>
        <div class="monitor-row"><span class="lbl">合成嘈杂</span><span class="out">→ 「(水)」</span><span class="src">whisper.cpp 出字</span></div>
      </div>
      <p class="monitor-note">示意图：波形由脚本绘制；文字为 t1 / t2 的实际输出。espeak-ng 合成 189 段，无真人声音。</p>
    </div>
  </div>
  <ul class="hero-stats" aria-label="关键数字">
    <li><b>9/9</b><span>段静音与噪声被 whisper.cpp 识别出字 <em>t1</em></span></li>
    <li><b>16/21</b><span>条置信度 ≥0.9 的结果仍有错字 <em>t2</em></span></li>
    <li><b>0/3</b><span>纯路噪判成语音：Silero 0/3，WebRTC 3/3 <em>t3</em></span></li>
  </ul>
</div>
<div class="wrap hero-index"><nav class="toc" aria-label="章节索引">{toc}</nav></div>
</section>'''

def evidence_html():
    N1 = T1S.get("negatives", {}); N2 = T2S.get("negatives", {})
    TH9 = next((x for x in T2S.get("confThreshold_en", []) if x["t"] == 0.9), {})
    GC = T2S.get("grammarCompletion", {}).get("en", {})
    bad = TH9.get("acceptedWrong", 16); acc = TH9.get("accepted", 21); good = max(0, acc - bad)
    dots = '<span class="dot bad" title="有错字"></span>' * bad + '<span class="dot good" title="完全正确"></span>' * good
    tbl_rows = []
    for k, n in CONDS:
        tbl_rows.append([n,
                         num(T1S.get(f"en:{k}", {}).get("errMean", 0)), num(T2S.get(f"en:{k}", {}).get("errMean", 0)), num(T2S.get(f"en:{k}", {}).get("gErrMean", 0)),
                         num(T1S.get(f"zh:{k}", {}).get("errMean", 0)), num(T2S.get(f"zh:{k}", {}).get("errMean", 0)), num(T2S.get(f"zh:{k}", {}).get("gErrMean", 0))])
    audio_tbl = table_card(["条件", "whisper 英文", "Vosk 英文 · 自由", "Vosk 英文 · 语法", "whisper 中文", "Vosk 中文 · 自由", "Vosk 中文 · 语法"], tbl_rows, "table--dense table--num")
    secs_total = sum(f["sec"] for f in T0.get("files", []))
    t4_axe = "、".join(f"{k} {v}" for k, v in (T4S.get("axe") or {}).items())
    return f'''<section id="evidence" class="section section--dark evidence">
<div class="wrap">
  {head("实测", "t0–t3 · 2026-12-17 · 合成音频", "安静，不等于没有输入。", "用 espeak-ng 共振峰合成 189 段音频（约 535 秒，没有真人声音），在本机跑了 whisper.cpp、Vosk、Silero VAD 和 WebRTC VAD。三个结果指向同一件事：系统在「没有内容」的时候，也会自己制造内容。")}
  <div class="exp-grid">
    <article class="exp exp--full" data-reveal>
      <div class="exp-top"><span class="exp-num">t1</span><span class="exp-src">whisper.cpp · commit c331e9c · ggml-base · CPU 8 线程</span></div>
      <div class="exp-body">
        <div class="exp-copy">
          <h3>9 段静音、路噪和嘈杂声，9 段都识别出了文字。</h3>
          <p>负样本里没有人声，模型仍然输出了句子，例如「你不想要我」「(水)」。两人同时说话时，英文词错误率升到 <b>0.86</b>，平均 token 概率 <b>0.722</b>，反而高于干净音频的 <b>0.707</b>。</p>
          <p class="exp-detail">189 段合成音频 · 中位耗时 0.62 s/段 · 英文 9 种条件各 10 条</p>
        </div>
        <div class="exp-visual">
          <div class="ratio-row"><span class="big-ratio"><span class="num">9</span><span class="den">/9</span></span><span class="ratio-cap">段负样本<br>全部出字</span></div>
          <div class="out-chips"><span>「你不想要我」</span><span>「(水)」</span><span>「那些人啊…」</span></div>
          <div class="meter-list" aria-label="英文词错误率对比：干净 0.29，0 dB 路噪 0.46，两人同说 0.86">
            {meter("干净", T1S.get("en:clean", {}).get("errMean", 0), 1.0, "blue", 0.05)}
            {meter("0 dB 路噪", T1S.get("en:snr0", {}).get("errMean", 0), 1.0, "blue", 0.15)}
            {meter("两人同说", T1S.get("en:overlap", {}).get("errMean", 0), 1.0, "red", 0.25)}
          </div>
        </div>
      </div>
    </article>
    <article class="exp exp--half" data-reveal>
      <div class="exp-top"><span class="exp-num">t2</span><span class="exp-src">Vosk · small 模型 · 自由识别 vs 限定语法</span></div>
      <h3>置信度 ≥0.9 的 21 条里，16 条仍有错字。</h3>
      <p>把置信度当执行门槛，会放过大部分错字。限定指令语法把英文 0 dB 路噪下的 WER 从 <b>0.944</b> 降到 <b>0.042</b>（8/10 完全正确）；半句音频仍有 1/10 被补成完整指令。</p>
      <div class="dot-block">
        <div class="dot-copy"><span class="big-inline">16/21</span><small>条高置信结果有错字</small></div>
        <div class="dots" role="img" aria-label="{acc} 个高置信结果中 {bad} 个有错字，{good} 个完全正确">{dots}</div>
        <div class="dots-legend"><span><i class="dot bad" aria-hidden="true"></i>有错字 {bad}</span><span><i class="dot good" aria-hidden="true"></i>完全正确 {good}</span></div>
      </div>
      <div class="meter-list" aria-label="Vosk 英文 0 dB 路噪词错误率：自由识别 0.94，限定语法 0.04">
        {meter("自由识别", T2S.get("en:snr0", {}).get("errMean", 0), 1.0, "red", 0.1)}
        {meter("限定语法", T2S.get("en:snr0", {}).get("gErrMean", 0), 1.0, "green", 0.2)}
      </div>
      <div class="fact-pills"><span>负样本出字：自由 {N2.get("freeWithText", 10)}/{N2.get("n", 18)} · 语法 {N2.get("grammarWithCmd", 2)}/{N2.get("n", 18)}</span><span>半句补全：{GC.get("cutFullCmd", 1)}/{GC.get("cutN", 10)}</span></div>
    </article>
    <article class="exp exp--half" data-reveal>
      <div class="exp-top"><span class="exp-num">t3</span><span class="exp-src">Silero VAD (ONNX) vs WebRTC VAD (mode 3)</span></div>
      <h3>纯路噪：Silero 0/3 判成语音，WebRTC 3/3。</h3>
      <p>WebRTC VAD 把 <b>91.8%</b> 的路噪帧标成语音。合成嘈杂人声两者都判成语音（3/3），静音两者都是 0/3。干净音频语音起点中位：Silero 0.48 s、WebRTC 0.45 s，真实起点 0.40 s。</p>
      <div class="vad-board" role="img" aria-label="VAD 判定对比：纯路噪 Silero 0/3、WebRTC 3/3；合成嘈杂人声两者 3/3；静音两者 0/3">
        <div class="vad-row vad-head"><span>条件</span><span>Silero</span><span>WebRTC</span></div>
        <div class="vad-row"><span class="vad-lane">纯路噪</span><span class="vad-val good">0/3</span><span class="vad-val bad">3/3</span></div>
        <div class="vad-row"><span class="vad-lane">合成嘈杂人声</span><span class="vad-val warn">3/3</span><span class="vad-val warn">3/3</span></div>
        <div class="vad-row"><span class="vad-lane">纯静音</span><span class="vad-val good">0/3</span><span class="vad-val good">0/3</span></div>
      </div>
      <div class="vad-foot"><span>WebRTC 把路噪帧判为语音</span><span class="inline-meter"><i style="--w:91.8%"></i></span><b>91.8%</b></div>
    </article>
  </div>
  <figure class="agfig" data-reveal>
    <div class="ag-head">
      <div><h3>九种条件下，错误率怎么变</h3><p>英文合成音频，纵轴是 WER，越往下越差。限定语法在噪声下接近 0，两人同说时三种方式都明显变差。</p></div>
      <div class="lang-toggle" role="group" aria-label="证据图语言"><button type="button" data-lang="en" aria-pressed="true">English</button><button type="button" data-lang="zh" aria-pressed="false">中文</button></div>
    </div>
    <img id="audiogramImg" src="media/audiogram-en.svg" data-en="media/audiogram-en.svg" data-zh="media/audiogram-zh.svg" alt="英文合成音频在 9 种条件下的识别错误率折线图：whisper.cpp 与 Vosk 自由识别在两人同说、快语速、半句时最差，Vosk 限定语法在噪声下接近 0" width="880" height="440" loading="lazy">
    <figcaption>证据图（听力图画法：越往下越差）。中文合成可懂度低，中文图只作参考。</figcaption>
    <details class="data-table"><summary>查看数据表（英文 / 中文）</summary>{audio_tbl}</details>
  </figure>
  <div class="evidence-foot">
    <div class="mini-stack">
      <article class="mini-card" data-reveal>
        <div class="mini-top"><span class="mini-tag">t0</span><h4>espeak-ng · 合成音频</h4></div>
        <p>生成 {len(T0.get("files", []))} 段音频、共 {secs_total:.0f} 秒；中英各 10 条指令 × 9 种条件 + 9 段负样本。只用命令行生成，不分发它的代码（GPL-3.0）。</p>
        <p class="mono small">trials/t0_audio.json</p>
      </article>
      <article class="mini-card" data-reveal>
        <div class="mini-top"><span class="mini-tag">t4</span><h4>生成器 · Playwright + axe-core</h4></div>
        <p>{T4S.get("passed", "-")}/{T4S.get("checks", "-")} 项检查通过；axe 违规：{E(t4_axe)}。Web Speech 接口探测：{E(WS)}。</p>
        <p class="mono small">trials/t4_out.json</p>
      </article>
    </div>
    <figure class="ai-fig" data-reveal>
      <img data-img="hero" alt="AI 生成示意图：白色方格坐标纸上的听力图草稿与红蓝两支笔" width="1280" height="720" loading="lazy">
      <figcaption>示意图（AI 生成，无品牌）：从纸面原型到可复现实验</figcaption>
    </figure>
  </div>
  <blockquote class="mechanism" data-reveal>
    <p class="mechanism-label">最值得移植的机制</p>
    <h3>负样本先行</h3>
    <p>每类异常先写「这时候系统应该什么都不做」的用例，再写正常识别。这次静音和噪声喂给 whisper.cpp 9/9 出字，Vosk 自由识别 {N2.get("freeWithText", 10)}/{N2.get("n", 18)} 出字，WebRTC VAD 把路噪当人声；只测「说了能不能识别」发现不了这些。座舱语音的待唤醒、聆听超时、旁人聊天，都可以先用空输入测一遍。</p>
  </blockquote>
</div>
</section>'''

def flow_html():
    return f'''<section id="flow" class="section section--white flow">
<div class="wrap">
  {head("流程", "方法 · 一轮用例的工作流", "一轮用例，怎么跑。", "从选场景和异常，到合成音频、跑工具、按判定计数、人审后导出。三条分支覆盖正常执行、工具结果不可信、评审退回三种情况。")}
  <div class="branch" id="branch" data-reveal>
    <div class="branch-bar">
      <div class="tabs segmented" role="tablist" aria-label="分支">
        <button class="on" data-b="n" role="tab" aria-selected="true" type="button">正常执行</button>
        <button data-b="t" role="tab" aria-selected="false" type="button">工具结果不可信</button>
        <button data-b="r" role="tab" aria-selected="false" type="button">评审退回</button>
      </div>
      <button class="step-btn" id="stepBtn" type="button"><span aria-hidden="true">▶</span> 逐步播放</button>
    </div>
    <p class="scroll-hint">左右滑动查看完整流程图</p>
    <div class="svgwrap">{branch_svg()}</div>
    <p id="branchNote" class="branch-note" aria-live="polite"></p>
  </div>
</div>
</section>'''

ICONS = {
    "car": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4.6 15.5l1.2-4.1A2 2 0 0 1 7.7 10h8.6a2 2 0 0 1 1.9 1.4l1.2 4.1"/><rect x="3" y="14.5" width="18" height="4.6" rx="2"/><circle cx="7.4" cy="19.1" r="1.5"/><circle cx="16.6" cy="19.1" r="1.5"/></svg>',
    "home": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 11.6L12 5l8 6.6"/><path d="M6.4 10.6V19h11.2v-8.4"/><path d="M10 19v-5h4v5"/></svg>',
    "phone": '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="7" y="3" width="10" height="18" rx="2.6"/><path d="M10.4 6.2h3.2"/><circle cx="12" cy="17.2" r=".9"/></svg>',
}

def tool_html():
    scen = "".join(f'<label class="pick pick-scene"><input type="checkbox" name="scene" value="{s["id"]}"{" checked" if s["id"] == "car" else ""}><span class="pick-ui"><span class="pick-ico">{ICONS[s["id"]]}</span><span class="pick-txt"><b>{E(s["name"])}</b><small>{E(s["task"])}</small></span><span class="pick-check" aria-hidden="true"></span></span></label>' for s in DATA["scenes"])
    mods = ('<label class="pick pick-mod pick-fixed"><input type="checkbox" checked disabled><span class="pick-ui"><span class="pick-txt"><b>语音</b><small>主模态 · 固定</small></span></span></label>'
            + "".join(f'<label class="pick pick-mod"><input type="checkbox" name="mod" value="{m["id"]}"{" checked" if m["id"] == "touch" else ""}><span class="pick-ui"><span class="pick-txt"><b>{E(m["name"])}</b></span><span class="pick-check" aria-hidden="true"></span></span></label>' for m in DATA["mods"] if m["id"] != "voice"))
    anoms = "".join(f'<label class="chip-check"><input type="checkbox" name="anom" value="{a["id"]}" checked><span>{E(a["name"])}</span></label>' for a in DATA["anomalies"])
    pri = "".join(f'<label class="seg-opt"><input type="radio" name="pri" value="{v}"{" checked" if v == "all" else ""}><span>{E(n)}</span></label>' for v, n in [("all", "全部"), ("P0", "P0"), ("P1", "P1"), ("P2", "P2")])
    return f'''<section id="tool" class="section section--gray tool">
<div class="wrap">
  {head("05", "用例生成器", "把异常，变成可以逐条判定的用例。", f"选场景、模态组合和异常类型，生成结构化测试用例（前置 / 步骤 / 预期 / 判定 / 优先级 / 依据），同时画出覆盖热力图，可导出 CSV 和 JSON。{len(DATA["anomalies"])} 类异常、{NV} 个变体模板；红圈 = 有本页实测依据，蓝叉 = 仅经验推断。判定里的时长和次数（如 5 分钟、3 秒）是建议值，要按项目调整。全部在浏览器本地运行。")}
  <div class="gen-shell" data-reveal>
    <div class="gen">
      <form id="gen" class="gen-form" onsubmit="return false" aria-label="用例生成条件">
        <fieldset class="fset"><legend>① 场景</legend><div class="picks picks-scene">{scen}</div></fieldset>
        <fieldset class="fset"><legend>② 模态组合</legend><div class="picks picks-mod">{mods}</div><p class="fnote">家居不测视线，手机不测手势。</p></fieldset>
        <fieldset class="fset"><legend>③ 异常类型</legend><div class="anoms">{anoms}</div><button type="button" class="linkbtn" id="allAnom">全选 / 全不选</button></fieldset>
        <fieldset class="fset"><legend>④ 筛选</legend><div class="seg-radio">{pri}</div><label class="switch"><input type="checkbox" id="onlyEv"><span class="switch-ui" aria-hidden="true"></span><span class="switch-txt">只看有实测或引用依据的</span></label></fieldset>
      </form>
      <div class="gen-out">
        <div class="out-top">
          <p class="sum-line" id="sum" aria-live="polite"></p>
          <div class="dlbar"><button type="button" class="btn btn-primary btn-sm" id="dlCsv">导出 CSV</button><button type="button" class="btn btn-outline btn-sm" id="dlJson">导出 JSON</button></div>
        </div>
        <div class="heat-card">
          <div class="heat-head"><h3>覆盖矩阵</h3><span>11 类异常 × 4 种模态组合 · 数字是用例条数</span></div>
          <div class="heatwrap" id="heat" tabindex="0" role="region" aria-label="覆盖热力图"></div>
        </div>
        <div id="cases"></div>
        <button type="button" class="btn btn-outline btn-more" id="more" hidden></button>
        <details class="probe"><summary>Web Speech API 探测（受限说明）</summary><p>只检查浏览器是否提供语音识别 / 合成接口，不开启麦克风、不录音。浏览器的语音识别通常依赖在线服务，本页没有用它做验证。</p><button type="button" class="btn btn-outline btn-sm" id="probe">检测本浏览器</button><pre id="probeOut" class="probe-out" aria-live="polite"></pre></details>
      </div>
    </div>
  </div>
</div>
</section>'''

def github_html():
    sec = next(s for s in S if s["id"] == "github")
    rows = []
    for r in repos:
        st = {"实测通过": "ok", "实测受限": "lim"}.get(r["status"], "doc")
        rows.append(f'''<a class="score-row" href="#r{r["rank"]:02d}" data-status="{E(r["status"])}">
  <span class="sr-rank">{r["rank"]:02d}</span>
  <span class="sr-name"><b>{E(r["name"])}</b><small>★ {fi(r["stars"])} · {E(r["lic"])} · {r["sha"]}</small></span>
  <span class="sr-bar"><i style="--w:{r["score"]}%"></i></span>
  <span class="sr-score">{r["score"]}</span>
  <span class="sr-status st st-{st}">{E(r["status"])}</span>
  <span class="sr-mech">{E(r["mech"])}</span>
</a>''')
    cards = []
    for r in repos:
        st = {"实测通过": "ok", "实测受限": "lim"}.get(r["status"], "doc")
        note = f'<dt>许可</dt><dd>{E(r["lic_note"])}</dd>' if r["lic_note"] else ""
        cards.append(f'''<article class="card repo-card" id="r{r["rank"]:02d}" data-reveal>
  <img src="diagrams/repo-{r["rank"]:02d}.svg" alt="{E(r["name"])} 在用例集流程中的位置：{E(r["where"])}" width="720" height="300" loading="lazy">
  <div class="repo-body">
    <div class="repo-head"><span class="repo-rank">{r["rank"]:02d}</span><h4><a href="https://github.com/{E(r["name"])}">{E(r["name"])}</a></h4><span class="st st-{st}">{E(r["status"])}</span></div>
    <dl>
      <dt>核心机制</dt><dd>{E(r["mech"])}</dd>
      <dt>能借给用例集什么</dt><dd>{E(r["borrow"])}</dd>
      <dt>证据</dt><dd>{E(r["ev"])}</dd>
      {note}
      <dt>试跑指令</dt><dd><code>{E(r["cmd"])}</code></dd>
    </dl>
    <div class="repo-foot"><a href="https://github.com/{E(r["name"])}/commit/{r["full_sha"]}">commit {r["sha"]} ↗</a><span>★ {fi(r["stars"])} · {E(r["lic"])} · {r["date"]}</span></div>
  </div>
</article>''')
    excluded = "".join(f'<li><b>{E(k)}</b>：{E(v)}</li>' for k, v in EXCLUDED.items())
    return f'''<section id="github" class="section section--dark github">
<div class="wrap">
  {head("03", "GitHub 项目 · 2026-12-17 核验", "20 个开源项目，谁能接进用例集。", "候选 30 个，按测试音频、识别、判定、用例四段筛选；每个都用工具核验了 Stars、许可和最新 commit。三组试跑的数字与图表见上方实测。")}
  <div class="unified" data-reveal>
    <div class="unified-main">
      <p class="unified-k">统一样题</p>
      <p class="unified-task">给一个语音 + 屏幕功能写出可执行的异常用例：选场景和模态 → 按异常类型展开 → 每条写前置、步骤、预期、可数的判定和优先级 → 用合成音频在开源 ASR / VAD 上找失败形态做依据 → 导出给评审和测试。</p>
    </div>
    <div class="unified-cols">
      <div><h3>交付物</h3><ul><li>用例表（CSV / JSON）</li><li>覆盖矩阵（异常 × 模态组合）</li><li>测试音频生成脚本（无真人声音）</li><li>识别与 VAD 的失败样本记录</li><li>依据说明（实测 / 引用 / 推断）</li></ul></div>
      <div><h3>通过标准</h3><ol><li>判定条件可数或可计时</li><li>每类异常都有「应该什么都不做」的负样本</li><li>P0 覆盖误执行、驾驶和隐私</li><li>每条用例标依据</li><li>不引用内部规范、不自称标准</li></ol></div>
    </div>
    <p class="unified-method">查询方式：按测试音频（espeak-ng / audiomentations / pyroomacoustics）、识别（whisper.cpp / faster-whisper / Vosk / FunASR / sherpa-onnx）、VAD 与唤醒（Silero / WebRTC VAD / openWakeWord / Porcupine）、对话与打断（pipecat / livekit agents / Rasa / TEN）、用例与测试（xstate / Hypothesis / Cucumber / Playwright / axe / Kiwi / Allure）列候选，用 repo: 精确核验 Stars、许可证和归档状态，再用 listCommits 取最新 commit。评分：业务适配 40 + 协同 30 + 运行追踪恢复 20 + 维护许可 10；Stars 只在同分时排序。</p>
  </div>
  <h3 class="subhead">加权得分</h3>
  <div class="scoreboard" data-reveal>{''.join(rows)}</div>
  <div class="board-legend"><span><i class="lg ok"></i>实测通过</span><span><i class="lg lim"></i>实测受限</span><span><i class="lg doc"></i>文档核验</span><span class="lg-note">候选 30 个，实纳 20 个；排除 10 个的原因见下。</span></div>
  <details class="excluded"><summary>排除的 10 个候选与原因</summary><ul>{excluded}</ul></details>
  <h3 class="subhead">逐项图解与试跑指令</h3>
  <div class="cards">{''.join(cards)}</div>
</div>
</section>'''

def global_html():
    filters = "".join(f'<button type="button" class="filter-btn" data-cat="{k}" aria-pressed="{"true" if k == "all" else "false"}">{E(n)}</button>' for k, n in REF_CATS)
    cards = []
    feature = None
    catnames = dict(REF_CATS)
    for x in REFS:
        inner_body = f'''<div class="ref-top"><span class="ref-org">{E(x["org"])}</span><span class="ref-year">{E(x["year"])}</span></div>
<h3>{E(x["title"])}</h3>
<p>{E(x["text"])}</p>
<a class="ref-link" href="{E(x["link"])}" target="_blank" rel="noopener noreferrer">{E(x["linklabel"])} ↗</a>'''
        if x.get("feature"):
            feature = f'''<article class="refcard refcard--feature" data-cat="{x["cat"]}" data-reveal>
  <div class="ref-feature-fig"><span class="ref-cat-pill">{E(catnames[x["cat"]])}</span><span class="ref-fig ref-fig--xl">{E(x["fig"])}</span><span class="ref-figcap">单次视线离路 / 累计离路</span></div>
  <div class="ref-feature-body">{inner_body}</div>
</article>'''
        else:
            cards.append(f'<article class="refcard" data-cat="{x["cat"]}" data-reveal><span class="ref-cat">{E(catnames[x["cat"]])}</span><div class="ref-top"><span class="ref-org">{E(x["org"])}</span><span class="ref-year">{E(x["year"])}</span></div><span class="ref-fig">{E(x["fig"])}</span><h3>{E(x["title"])}</h3><p>{E(x["text"])}</p><a class="ref-link" href="{E(x["link"])}" target="_blank" rel="noopener noreferrer">{E(x["linklabel"])} ↗</a></article>')
    return f'''<section id="global" class="section section--white global">
<div class="wrap">
  {head("WORLD", "全球坐标 · 2026-12-17 查阅", "把用例放回世界的坐标系。", "13 份公开标准、设计指南、研究与产品文档，用来校准边界、术语和判定口径。它们不给现成答案，也不代表相关组织认可本站。")}
  <div class="ref-filters" role="group" aria-label="按类别筛选全球参照">{filters}</div>
  <div class="ref-grid" id="refGrid">{feature}{''.join(cards)}</div>
  <p class="global-note">{E(GLOBAL_NOTE)}</p>
</div>
</section>'''

def brief_html():
    sec = next(s for s in S if s["id"] == "brief")
    b = sec["blocks"]
    rel_rows = b[1][2]
    rel = "".join(f'<article class="rel-card" data-reveal><div class="rel-top"><h4><span class="rel-no">{E(r[0].split(" ", 1)[0])}</span> {E(r[0].split(" ", 1)[1] if " " in r[0] else r[0])}</h4></div><p class="rel-scope">{E(r[1])}</p>' + "".join(f'<p class="{"rel-borrow" if i == 0 else "rel-avoid"}">{E(p)}</p>' for i, p in enumerate(r[2].split("；", 1))) + '</article>' for r in rel_rows)
    dec = []
    for i, item in enumerate(b[3][1], 1):
        parts = item.split("。", 1)
        dec.append(f'<article class="decision-card" data-reveal><span class="decision-no">{i:02d}</span><h4>{E(parts[0])}</h4><p>{E(parts[1] if len(parts) > 1 else "")}</p></article>')
    buyers = "".join(f'<article class="buyer-card" data-reveal><h4>{E(r[0])}</h4><p class="buyer-stage">{E(r[1])}</p><p class="buyer-need">{E(r[2])}</p><div class="buyer-trigger"><span>付费触发点（推断）</span><p>{E(r[3])}</p></div></article>' for r in b[6][2])
    price = []
    for i, r in enumerate(b[15][2]):
        price.append(f'<article class="price-card{" price-card--hot" if i == 1 else ""}" data-reveal><div class="price-head"><span class="price-tier">{E(r[0])}</span><span class="price-tag">假设价</span></div><p class="price-num">{E(r[2])}</p><p class="price-body">{E(r[1])}</p><p class="price-check"><b>怎么验证</b>{E(r[3])}</p></article>')
    days = "".join(f'<article class="day-card" data-reveal><span class="day-d">{E(r[0])}</span><p class="day-do">{E(r[1])}</p><p class="day-out"><span>产出</span>{E(r[2])}</p></article>' for r in b[18][2])
    lines = "".join(f'<article class="line-card line-{ "ok" if i == 0 else "stop" }" data-reveal><span class="line-k">{E(r[0])}</span><p class="line-v">{E(r[1])}</p><p class="line-n">{E(r[2])}</p></article>' for i, r in enumerate(b[20][2]))
    titles = "".join(f'<li><span>{i:02d}</span><p>{E(t)}</p></li>' for i, t in enumerate(b[22][1], 1))
    risks = "".join(f'<li><span aria-hidden="true">✓</span><p>{E(t)}</p></li>' for t in b[24][1])
    confirms = "".join(f'<li><span>{i:02d}</span><p>{E(t)}</p></li>' for i, t in enumerate(b[26][1], 1))
    return f'''<section id="brief" class="section section--gray brief">
<div class="wrap">
  {head("01", "产品方案", "从一条用例，<br>到一个能卖的产品。", E(sec["lead"]))}
  <div class="bhead" data-reveal><h3>和前几个方向的关系</h3><p>借结构，不重复内容。</p></div>
  <div class="rel-grid">{rel}</div>
  <div class="bhead" data-reveal><h3>原需求没提、但要先定的 6 件事</h3><p>做用例集之前必须先有答案。</p></div>
  <div class="decision-grid">{''.join(dec)}</div>
  <div class="bhead" data-reveal><h3>① 三类买家：在哪个阶段、要什么</h3></div>
  <p class="callout" data-reveal>{E(b[5][1])}</p>
  <div class="buyer-grid">{buyers}</div>
  <div class="bhead" data-reveal><h3>② MVP 结构与交付清单</h3><p>{E(b[8][1])}</p></div>
  {table_card(b[9][1], b[9][2], "table--dense")}
  <div class="bhead" data-reveal><h3>首批覆盖的 6 个场景</h3><p>{E(b[11][1])}</p></div>
  <div class="scenario-grid">{"".join(f'<article class="scenario-card" data-reveal><span class="sc-no">{i:02d}</span><h4>{E(r[0].split(" · ")[0])}</h4><p class="sc-task">{E(r[0].split(" · ")[1] if " · " in r[0] else r[0])}：{E(r[1])}</p><div class="sc-tags">{"".join(f"<span>{E(t)}</span>" for t in r[2].split("、"))}</div></article>' for i, r in enumerate(b[12][2], 1))}</div>
  <div class="bhead" data-reveal><h3>③ 定价阶梯（全部是假设）与更新、售后边界</h3></div>
  <p class="callout" data-reveal>{E(b[14][1])}</p>
  <div class="price-grid">{''.join(price)}</div>
  <ul class="boundary-list" data-reveal>{''.join(f"<li>{E(t)}</li>" for t in b[16][1])}</ul>
  <div class="bhead" data-reveal><h3>④ 7 天最小验证</h3><p>{E(b[19][1])}</p></div>
  <div class="day-grid">{days}</div>
  <div class="line-grid">{lines}</div>
  <div class="bhead" data-reveal><h3>⑤ 3 条标题、样例结构、风险清单</h3></div>
  <ol class="titles-list" data-reveal>{titles}</ol>
  {table_card(b[23][1], b[23][2], "table--dense")}
  <ul class="risk-list" data-reveal>{risks}</ul>
  <figure class="ai-fig ai-fig--brief" data-reveal>
    <img data-img="desk" alt="AI 生成示意图：桌上打印的测试用例表格，红笔圈出几行" width="720" height="540" loading="lazy">
    <figcaption>示意图（AI 生成）：评审时对照用例表</figcaption>
  </figure>
  <div class="bhead" data-reveal><h3>需要你本人确认或提供</h3></div>
  <ol class="confirm-list" data-reveal>{confirms}</ol>
  <p class="next-step" data-reveal>{E(b[27][1])}</p>
</div>
</section>'''

def salary_html():
    sec = next(s for s in S if s["id"] == "salary")
    rows = sec["blocks"][0][2]; note = sec["blocks"][1][1]
    widths = [34, 58, 80, 100]
    cards = "".join(f'<article class="salary-card" data-reveal><div class="sal-top"><span class="sal-tier">{E(r[0])}</span><span class="sal-bar"><i style="--w:{widths[i]}%"></i></span></div><h3>{E(r[1])}</h3><p class="sal-range">{E(r[2])}</p><p class="sal-ev">{E(r[3])}</p></article>' for i, r in enumerate(rows))
    return f'''<section id="salary" class="section section--white salary">
<div class="wrap">
  {head("02", "岗位价格 · 推断", "这套能力在 HMI 求职里<br>值多少。", E(sec["lead"]))}
  <div class="salary-grid">{cards}</div>
  <p class="callout" data-reveal>{E(note)}</p>
</div>
</section>'''

def principles_html():
    sec = next(s for s in S if s["id"] == "principles")
    rows = sec["blocks"][0][2]
    q = "".join(f'<article class="qcard" data-reveal><span class="q-no">{i:02d}</span><p class="q-q">{E(r[0])}</p><h3 class="q-a">{E(r[1])}</h3><p class="q-ev">{E(r[2])}</p></article>' for i, r in enumerate(rows, 1))
    return f'''<section id="principles" class="section section--dark principles">
<div class="wrap">
  {head("04", "第一性原理", "七个问题，先写结论。", E(sec["lead"]))}
  <div class="q-grid">{q}</div>
  <figure class="ai-fig ai-fig--wide" data-reveal>
    <img data-img="cockpit" alt="AI 生成示意图：无品牌座舱中控屏上显示语音聆听状态的波形" width="720" height="405" loading="lazy">
    <figcaption>示意图（AI 生成，虚构无品牌座舱）：屏幕与语音需要一起定义异常反馈</figcaption>
  </figure>
</div>
</section>'''

def scale_html():
    sec = next(s for s in S if s["id"] == "scale")
    rows = sec["blocks"][0][2]; concl = sec["blocks"][1][1]
    cards = "".join(f'<article class="scale-card" data-reveal><h3>{E(r[0])}</h3><div class="scale-flow"><div><span>现在</span><p>{E(r[1])}</p></div><span class="scale-arrow" aria-hidden="true">→</span><div><span>放大 100 倍后</span><p>{E(r[2])}</p></div></div><p class="scale-break"><b>先坏在哪</b>{E(r[3])}</p></article>' for r in rows)
    return f'''<section id="scale" class="section section--gray scale">
<div class="wrap">
  {head("06", "规模思维", "放大 100 倍，先坏在哪。", E(sec["lead"]))}
  <div class="scale-grid">{cards}</div>
  <p class="next-step" data-reveal>{E(concl)}</p>
</div>
</section>'''

def risks_html():
    rows = "".join(f'<tr><td class="n">{i + 1:02d}</td><td class="risk-name">{E(a)}</td><td>{E(b)}</td><td>{E(c)}</td></tr>' for i, (a, b, c) in enumerate(RISKS))
    return f'''<section id="risks" class="section section--white risks">
<div class="wrap">
  {head("07", "风险清单", "20 项风险：方向 18 × HMI 主线", "每一项写本方向的做法，以及在 HMI 主线工作里的对应。")}
  <div class="table-card"><div class="tw"><table class="table table--dense risk-table"><thead><tr><th class="n">#</th><th>风险</th><th>本方向做法</th><th>HMI 主线对照</th></tr></thead><tbody>{rows}</tbody></table></div></div>
</div>
</section>'''

def models_html():
    cards = "".join(f'<article class="model-card" data-reveal><span class="model-no">{i:02d}</span><h3>{E(a)}</h3><p>{E(b)}</p><span class="model-where">{E(c)}</span></article>' for i, (a, b, c) in enumerate(MODELS, 1))
    extra = "".join(f'<article class="model-card model-card--extra" data-reveal><h3>{E(a)}</h3><p>{E(b)}</p></article>' for a, b in EXTRA)
    return f'''<section id="models" class="section section--gray models">
<div class="wrap">
  {head("08", "思维模型", "20 个思维模型，逐项核对。", "每一个模型在方向 18 里的落点，以及在哪里可以看到；补充 6 个原清单没有的。")}
  <div class="model-grid">{cards}</div>
  <h3 class="subhead subhead--light">补充模型</h3>
  <div class="model-grid model-grid--extra">{extra}</div>
</div>
</section>'''

def rounds_html():
    items = "".join(f'<li class="round-item" data-reveal><span class="round-badge">R{x["r"]}</span><div class="round-body"><h3>{E(x["title"])}</h3><p><b>发现</b>{E(x["found"])}</p><p><b>改动</b>{E(x["change"])}</p><p class="round-check"><span>检查</span>{E(x["check"])} <i aria-hidden="true">→</i> <b>{E(x["result"])}</b></p></div></li>' for x in ROUNDS)
    return f'''<section id="rounds" class="section section--white rounds-sec">
<div class="wrap">
  {head("09", "去 AI 味", "5 轮迭代记录。", "每轮写发现、改动和检查结果。原始记录见 iterations/ROUND_LOG.md。")}
  <ol class="rounds">{items}</ol>
</div>
</section>'''

def verify_html():
    rows = [
        ["GitHub 20 个项目", f"repo: 精确检索 + listCommits，{RAWJ.get('queried_from','')}–{RAWJ.get('queried_to','')[11:]}（上海时间）", "samples/raw-info.json、verified-repos.json"],
        ["全球参照 13 条", "公开标准 / 指南 / 论文 / 产品文档，2026-12-17 核对链接与公开摘要；仅引用公开页面，不替代原文", "本页 #global"],
        ["测试音频（t0）", f"espeak-ng {(re.search(r'[0-9]+[.][0-9]+[.][0-9]+', T0.get('engine','')) or [''])[0]} 合成 {len(T0.get('files',[]))} 段、共 {sum(f['sec'] for f in T0.get('files',[])):.0f} 秒；中英各 10 条指令 × 9 种条件 + 9 段负样本", "trials/t0_audio.json"],
        ["whisper.cpp（t1）", f"负样本 {T1S.get('negatives',{}).get('withText')}/{T1S.get('negatives',{}).get('n')} 出字；英文干净 {T1S.get('en:clean',{}).get('errMean')} → 两人同说 {T1S.get('en:overlap',{}).get('errMean')}（WER）", "trials/t1_out.json"],
        ["Vosk（t2）", f"英文 0 dB：自由识别 WER {T2S.get('en:snr0',{}).get('errMean')}、限定语法 {T2S.get('en:snr0',{}).get('gErrMean')}；置信度 ≥0.9 的 {next((x for x in T2S.get('confThreshold_en',[]) if x['t']==0.9),{}).get('accepted')} 条中 {next((x for x in T2S.get('confThreshold_en',[]) if x['t']==0.9),{}).get('acceptedWrong')} 条有错；负样本自由识别 {T2S.get('negatives',{}).get('freeWithText')}/{T2S.get('negatives',{}).get('n')} 出字", "trials/t2_out.json"],
        ["VAD（t3）", f"纯路噪被判成语音：Silero {T3S.get('noise-only',{}).get('sileroDetected')}/3，WebRTC {T3S.get('noise-only',{}).get('webrtcDetected')}/3；干净音频 Silero 起点中位 {T3S.get('clean',{}).get('sileroOnsetMedian')} s", "trials/t3_out.json"],
        ["用例生成器（t4）", f"{T4S.get('passed','-')}/{T4S.get('checks','-')} 项通过；axe：" + "、".join(f"{k} {v}" for k, v in (T4S.get('axe') or {}).items()), "trials/t4_out.json"],
    ]
    table = table_card(["检查", "结果", "文件"], rows, "table--dense")
    bullets = [
        "测试音频全部由 espeak-ng 共振峰合成，噪声由 numpy 生成；没有录制或使用任何真人声音。「嘈杂人声」是合成语音倒放叠加，没有可懂内容。",
        "合成音频只用来暴露失败形态（静音出字、置信度失灵、噪声误判），不代表真人或车上的识别率；中文合成可懂度低，中文结论只作参考。",
        "「实测通过」只指开源工具在本机跑过（t0–t4）；每组条件只有 10 条，数字有波动，只看方向。",
        "Web Speech API：页面只探测接口是否存在，不开麦克风；浏览器识别依赖在线服务，本次标为受限。",
        "用例是检查清单，不是行业标准，也不来自任何公司的内部规范；依据为「经验推断」的条目需要按项目验证。",
        "价格、阈值、成功线和止损线是建议值或假设；年薪区间是推断；SOOdesign 199 元 / 6,108 来自任务书，6,108 的口径未核实。",
        "3 张场景图为 AI 生成，无品牌；证据图、仓库图和数据可视化由脚本绘制。",
        "全球参照只引用公开可访问的标准摘要、设计指南、论文与产品文档；链接核对日期 2026-12-17。",
        "没有发帖、上架、私信或联系任何人；没有读取或展示凭据；没有打开小红书。",
    ]
    return table + '<div class="notes-card" data-reveal><h3>证据口径</h3><ul>' + "".join(f"<li>{E(x)}</li>" for x in bullets) + "</ul></div>"

def page():
    body = [hero_html(), evidence_html(), flow_html(), tool_html(), github_html(), global_html(), brief_html(), salary_html(), principles_html(), scale_html(), risks_html(), models_html(), rounds_html(),
            f'''<section id="verify" class="section section--gray verify">
<div class="wrap">
  {head("10", "验证与证据口径", "每个数字，都能查到底。", "本页所有数字的出处和检查方式。")}
  {verify_html()}
</div>
</section>''']
    favicon = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%23000'/%3E%3Cpath d='M14 34v-4M22 40V24M30 44V20M38 40V24M46 34v-4' stroke='%232997ff' stroke-width='4' stroke-linecap='round'/%3E%3C/svg%3E"
    return f'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>18 · 多模态语音 + 屏幕交互异常用例集</title>
<meta name="description" content="语音 + 屏幕交互的 11 类异常测试用例：生成器、覆盖热力图、CSV/JSON 导出；用合成音频实测 whisper.cpp、Vosk、Silero VAD；20 个 GitHub 项目核验与 13 条全球公开参照。">
<meta name="theme-color" content="#000000">
<meta property="og:title" content="没人说话的时候，它听见了什么 — 方向 18 异常用例集">
<meta property="og:description" content="11 类语音 + 屏幕交互异常用例，可导出 CSV/JSON；合成音频实测与 20 个 GitHub 项目核验。">
<link rel="icon" href="{favicon}">
<script>document.documentElement.classList.add('js');</script>
<link rel="stylesheet" href="styles.css">
</head>
<body>
<a class="skip" href="#tool">跳到生成器</a>
<header class="nav" id="nav">
  <div class="nav-inner">
    <a class="brand" href="#top" ><span class="brand-glyph" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M4 13v-2M8 16V8M12 18V6M16 16V8M20 13v-2"/></svg></span><span class="brand-name">18 · 语音 × 屏幕</span></a>
    <nav class="nav-links" aria-label="主导航">
      <a href="#evidence">实测</a><a href="#tool">生成器</a><a href="#github">GitHub</a><a href="#global">全球坐标</a><a href="#brief">方案</a>
    </nav>
    <div class="nav-actions">
      <button class="nav-menu-btn" id="menuBtn" type="button" aria-expanded="false" aria-controls="menuSheet">目录</button>
      <a class="btn btn-primary btn-sm nav-cta" href="#tool">生成器</a>
    </div>
  </div>
  <div class="progress" aria-hidden="true"><span id="scrollProgress"></span></div>
</header>
<div class="menu-sheet" id="menuSheet" hidden>
  <div class="menu-inner">
    <p class="menu-kicker">章节索引</p>
    <nav class="menu-links" aria-label="完整目录">
      <a href="#evidence"><span>实测</span><small>t0–t3 三个反常识结果</small></a>
      <a href="#tool"><span>05 用例生成器</span><small>11 类异常 · 覆盖矩阵 · 导出</small></a>
      <a href="#flow"><span>工作流</span><small>三分支总图与逐步播放</small></a>
      <a href="#github"><span>03 GitHub 20 项目</span><small>核验、评分与试跑指令</small></a>
      <a href="#global"><span>全球坐标</span><small>13 份公开标准与指南</small></a>
      <a href="#brief"><span>01 产品方案</span><small>买家、MVP、定价、7 天验证</small></a>
      <a href="#salary"><span>02 年薪区间</span><small>四档推断</small></a>
      <a href="#principles"><span>04 第一性原理 7 问</span><small>先写结论</small></a>
      <a href="#scale"><span>06 放大 100 倍</span><small>先坏在哪</small></a>
      <a href="#risks"><span>07 风险清单</span><small>20 项对照</small></a>
      <a href="#models"><span>08 思维模型</span><small>20 + 6</small></a>
      <a href="#rounds"><span>09 去 AI 味</span><small>5 轮迭代记录</small></a>
      <a href="#verify"><span>10 验证与证据口径</span><small>数字出处</small></a>
    </nav>
  </div>
</div>
<main>
{''.join(body)}
</main>
<footer class="site-foot">
  <div class="wrap foot-inner">
    <div class="foot-brand"><span class="brand-glyph" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M4 13v-2M8 16V8M12 18V6M16 16V8M20 13v-2"/></svg></span><div><b>方向 18</b><span>多模态语音 + 屏幕交互异常用例集</span></div></div>
    <p class="foot-note">2026-12-17 · 测试音频全部合成 · 证据口径见 <a href="#verify">#verify</a></p>
    <div class="foot-links"><a href="https://github.com/wulinjun007/sidebiz-18-multimodal-voice-test-cases">GitHub 仓库 ↗</a><a href="#top">回到顶部 ↑</a></div>
  </div>
</footer>
<script src="cases-data.js"></script>
<script src="branch-note.js"></script>
<script src="assets-data-hero.js"></script>
<script src="assets-data-desk.js"></script>
<script src="assets-data-cockpit.js"></script>
<script src="app.js"></script>
<script src="site.js"></script>
</body>
</html>'''

def a11y(h):
    n = iter(range(1, 999))
    h = re.sub(r'<div class="tw">', lambda m: f'<div class="tw" tabindex="0" role="region" aria-label="表格 {next(n)}，可横向滚动">', h)
    return h.replace('<div class="svgwrap">', '<div class="svgwrap" tabindex="0" role="region" aria-label="三分支图，可横向滚动">')

(ROOT / "index.html").write_text(a11y(page()), encoding="utf-8")

# ---------- report.md（延续旧版结构） ----------
md = ["# 方向 18｜多模态 AI 语音 + 屏幕交互规范与异常边界测试用例集 — 完整报告", "", "在线：https://wulinjun007.github.io/sidebiz-18-multimodal-voice-test-cases/", "", "> 测试音频全部由 espeak-ng 合成，无真人声音。「实测通过」只指开源工具在本机跑过。价格与阈值为建议值或假设。", ""]
def md_blocks(bs):
    o = []
    for b in bs:
        t = b[0]
        if t == "h3": o += ["", "### " + b[1]]
        elif t == "p": o += ["", b[1]]
        elif t == "note": o += ["", "> " + b[1]]
        elif t == "ul": o += [""] + ["- " + x for x in b[1]]
        elif t == "ol": o += [""] + [f"{i+1}. {x}" for i, x in enumerate(b[1])]
        elif t == "table": o += ["", "| " + " | ".join(b[1]) + " |", "|" + "---|" * len(b[1])] + ["| " + " | ".join(str(c).replace("|", "/") for c in row) + " |" for row in b[2]]
    return o
for s in S:
    md += ["", f"## {s['no']} {s['title']}", "", s["lead"]] + md_blocks(s["blocks"])
    if s["id"] == "github":
        md += ["", "| # | 项目 | Stars | 许可 | commit | 日期 | 得分 | 状态 |", "|---|---|---|---|---|---|---|---|"] + [f"| {r['rank']} | {r['name']} | {r['stars']} | {r['lic']} | {r['sha']} | {r['date']} | {r['score']} | {r['status']} |" for r in repos]
        md += ["", "排除：", ""] + [f"- {k}：{v}" for k, v in EXCLUDED.items()]
md += ["", "## 全球公开参照（13 条）", ""] + [f"- **{x['org']} · {x['title']}（{x['year']}）**：{x['text']} [{x['linklabel']}]({x['link']})" for x in REFS] + ["", GLOBAL_NOTE]
md += ["", "## 05 用例生成器与覆盖矩阵", "见在线页面；模板 samples/case-templates.json，示例导出 samples/sample-car-cases.csv / .json。", "", "## 07 风险", "", "| # | 风险 | 做法 | HMI 对照 |", "|---|---|---|---|"] + [f"| {i+1} | {a} | {b} | {c} |" for i, (a, b, c) in enumerate(RISKS)]
md += ["", "## 08 思维模型", ""] + [f"{i+1}. **{a}**：{b}（{c}）" for i, (a, b, c) in enumerate(MODELS)] + [""] + [f"- 补充 · **{a}**：{b}" for a, b in EXTRA]
md += ["", "## 09 去 AI 味", ""] + [f"- R{x['r']} {x['title']}：{x['found']} → {x['change']}（{x['result']}）" for x in ROUNDS]
md += ["", "## 10 验证", "", "见页面 #verify；所有时间为上海时间。"]
(ROOT / "report.md").write_text("\n".join(md), encoding="utf-8")
print("built", len(repos), "top3", [r["name"] for r in repos[:3]], len((ROOT / "index.html").read_text()), "rounds", len(ROUNDS), "refs", len(REFS))
