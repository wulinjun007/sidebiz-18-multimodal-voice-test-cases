# -*- coding: utf-8 -*-
import json, html, base64, sys, re
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from _content import R as RAW_REPOS, EXCLUDED
from _sections import S, RISKS, MODELS, EXTRA, NV
import _data
E = html.escape
C = dict(paper="#ffffff", grid="#dfe4ea", grid2="#eef1f4", ink="#111111", muted="#555a60", red="#d02020", blue="#1f4fd1", ok="#1d6b3a", lim="#a2541a")
MONO = "JetBrains Mono,DejaVu Sans Mono,Consolas,ui-monospace,monospace"
SANS = "PingFang SC,Noto Sans SC,Noto Sans CJK SC,Microsoft YaHei,sans-serif"
def J(p):
    f = ROOT/p
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
RAWJ = J("samples/raw-info.json"); RAWI = {x["name"]: x for x in RAWJ["candidates"]}
T0 = J("trials/t0_audio.json"); T1 = J("trials/t1_out.json"); T2 = J("trials/t2_out.json"); T3 = J("trials/t3_out.json"); T4 = J("trials/t4_out.json")
T1S, T2S, T3S, T4S = T1.get("summary", {}), T2.get("summary", {}), T3.get("summary", {}), T4.get("summary", {})
_w = T4S.get("webSpeech") or {}
WS = ("无头 Chrome 里接口存在：识别 " + ("有" if _w.get("recognition") else "无") + "、合成 " + ("有" if _w.get("synthesis") else "无") + f"，可用语音包 {_w.get('voices','-')} 个；本页不开麦克风（getUserMedia / start 调用 {_w.get('micCalls','-')} 次），所以没有用它做识别，记为受限") if _w else "未探测"
ROUNDS = J("iterations/rounds.json") or []
DATA = _data.build()
(ROOT/"cases-data.js").write_text("window.CASES=" + json.dumps(DATA, ensure_ascii=False) + ";\n", encoding="utf-8")
(ROOT/"samples"/"case-templates.json").write_text(json.dumps({k: DATA[k] for k in ("scenes", "mods", "na", "anomalies", "src")}, ensure_ascii=False, indent=1), encoding="utf-8")

repos = []
for r in RAW_REPOS:
    name, fit, collab, track, maint, status, mech, borrow, where, ev, cmd, ctrl, lic_note = r
    ri = RAWI[name]
    repos.append(dict(name=name, sha=ri["sha"][:7], full_sha=ri["sha"], date=ri["commit_date"][:10], stars=ri["stars"], lic=ri["license"] or "见仓库说明", lic_note=lic_note,
                      fit=fit, collab=collab, track=track, maint=maint, score=fit+collab+track+maint, status=status, mech=mech, borrow=borrow, where=where, ev=ev, cmd=cmd, ctrl=ctrl))
repos.sort(key=lambda x: (-x["score"], -x["stars"]))
for i, r in enumerate(repos, 1): r["rank"] = i
(ROOT/"samples"/"ranked-repos.json").write_text(json.dumps(repos, ensure_ascii=False, indent=1), encoding="utf-8")
(ROOT/"samples"/"verified-repos.json").write_text(json.dumps({"queried_from": RAWJ.get("queried_from"), "queried_to": RAWJ.get("queried_to"), "tz": "Asia/Shanghai", "included": [{k: r[k] for k in ("rank", "name", "stars", "lic", "full_sha", "date", "score", "status")} for r in repos], "excluded": EXCLUDED}, ensure_ascii=False, indent=1), encoding="utf-8")

def wrap(t, n):
    toks = re.findall(r'[A-Za-z0-9_.\-/+:()=×]+ ?|.', t); out, cur, w = [], "", 0.0
    for tk in toks:
        tw = sum(0.56 if ord(c) < 128 else 1 for c in tk)
        if w + tw > n and cur: out.append(cur.rstrip()); cur, w = "", 0.0
        cur += tk; w += tw
    if cur: out.append(cur.rstrip())
    return out
GRID = '<defs><pattern id="gs" width="8" height="8" patternUnits="userSpaceOnUse"><path d="M8 0H0V8" fill="none" stroke="%s" stroke-width=".5"/></pattern><pattern id="gl" width="40" height="40" patternUnits="userSpaceOnUse"><rect width="40" height="40" fill="url(#gs)"/><path d="M40 0H0V40" fill="none" stroke="%s" stroke-width=".9"/></pattern></defs>' % (C["grid2"], C["grid"])
def mark(kind, x, y, r=6):
    if kind == "o": return f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{C["red"]}" stroke-width="2"/>'
    if kind == "x": return f'<path d="M{x-r+1} {y-r+1}L{x+r-1} {y+r-1}M{x+r-1} {y-r+1}L{x-r+1} {y+r-1}" stroke="{C["blue"]}" stroke-width="2"/>'
    return f'<path d="M{x} {y-r}L{x+r} {y+r-2}L{x-r} {y+r-2}Z" fill="none" stroke="{C["ink"]}" stroke-width="1.8"/>'
def repo_svg(r):
    lanes = [x.split("：", 1)[-1] for x in r["where"].split(" / ")]; heads = ["测试音频", "识别", "判定", "用例"]
    st_col = C["ok"] if r["status"] == "实测通过" else (C["lim"] if r["status"] == "实测受限" else C["muted"])
    g = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 300" role="img" aria-label="{E(r["name"])} 在用例集流程中的位置" font-family="{SANS}">', GRID,
         f'<rect width="720" height="300" fill="url(#gl)"/><rect x="0" y="0" width="720" height="46" fill="#fff"/><line x1="0" y1="46" x2="720" y2="46" stroke="{C["ink"]}" stroke-width="1.5"/>',
         mark("o" if r["status"] == "实测通过" else ("^" if r["status"] == "实测受限" else "x"), 28, 23, 8),
         f'<text x="46" y="28" fill="{C["ink"]}" font-size="15" font-weight="700" font-family="{MONO}">{r["rank"]:02d}  {E(r["name"])}</text>',
         f'<text x="706" y="28" fill="{C["muted"]}" font-size="12" text-anchor="end" font-family="{MONO}">{r["sha"]} · {r["date"]}</text>']
    for k in range(4):
        x = 18 + k * 176; on = lanes[k] != "—"
        g.append(f'<rect x="{x}" y="62" width="156" height="104" fill="#fff" stroke="{C["ink"] if on else C["grid"]}" stroke-width="{1.4 if on else 1}"/>')
        g.append(f'<text x="{x+10}" y="81" fill="{C["red"] if on else C["muted"]}" font-size="12" font-weight="700" font-family="{MONO}">{k+1}</text><text x="{x+24}" y="81" fill="{C["ink"]}" font-size="12" font-weight="700">{heads[k]}</text>')
        for j, ln in enumerate(wrap(lanes[k], 11)[:4]):
            g.append(f'<text x="{x+10}" y="{103+j*16}" fill="{C["ink"] if on else C["muted"]}" font-size="12">{E(ln)}</text>')
    cx = 18
    for c in r["ctrl"]:
        w = 16 + sum(7.4 if ord(ch) < 128 else 12 for ch in c)
        g.append(f'<rect x="{cx}" y="180" width="{w:.0f}" height="22" fill="#fff" stroke="{C["blue"]}"/><text x="{cx+8}" y="195" fill="{C["blue"]}" font-size="12" font-family="{MONO}">{E(c)}</text>'); cx += w + 8
    bx = 18
    for lab, v, mx in [("适配", r["fit"], 40), ("协同", r["collab"], 30), ("追踪", r["track"], 20), ("维护", r["maint"], 10)]:
        g.append(f'<text x="{bx}" y="230" fill="{C["muted"]}" font-size="11">{lab} {v}/{mx}</text><line x1="{bx}" y1="242" x2="{bx+120}" y2="242" stroke="{C["grid"]}" stroke-width="6"/><line x1="{bx}" y1="242" x2="{bx+120*v/mx:.0f}" y2="242" stroke="{C["ink"]}" stroke-width="6"/>')
        bx += 140
    g.append(f'<text x="588" y="250" fill="{C["ink"]}" font-size="26" font-weight="700" font-family="{MONO}">{r["score"]}</text><rect x="560" y="262" width="142" height="26" fill="{st_col}"/><text x="631" y="280" fill="#fff" font-size="13" font-weight="700" text-anchor="middle">{E(r["status"])}</text>')
    g.append(f'<text x="18" y="282" fill="{C["muted"]}" font-size="11">★{r["stars"]:,} · {E(r["lic"])}</text></svg>')
    return "\n".join(g)
for f in (ROOT/"diagrams").glob("repo-*.svg"): f.unlink()
for r in repos: (ROOT/"diagrams"/f"repo-{r['rank']:02d}.svg").write_text(repo_svg(r), encoding="utf-8")

CONDS = [("clean", "干净"), ("snr20", "20dB"), ("snr10", "10dB"), ("snr5", "5dB"), ("snr0", "0dB"), ("fast", "快语速"), ("quiet", "小声"), ("cut50", "半句"), ("overlap", "两人同说")]
def audiogram(lang="en"):
    W, H, L, T, PW, PH = 760, 380, 70, 50, 640, 260; ymax = 1.2
    yv = lambda v: T + PH * min(v, ymax) / ymax; xv = lambda i: L + 30 + i * (PW - 60) / (len(CONDS) - 1)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="听力图式证据图：{"英文" if lang == "en" else "中文"}合成音频在 9 种条件下的识别错误率，越往下越差" font-family="{SANS}" class="ag">', GRID,
         f'<rect width="{W}" height="{H}" fill="#fff"/><rect x="{L}" y="{T}" width="{PW}" height="{PH}" fill="url(#gl)" stroke="{C["ink"]}" stroke-width="1.2"/>']
    for k in range(0, 7):
        v = k * 0.2; y = yv(v); o.append(f'<line x1="{L-5}" y1="{y}" x2="{L}" y2="{y}" stroke="{C["ink"]}"/><text x="{L-9}" y="{y+4}" font-size="11" text-anchor="end" font-family="{MONO}">{v:.1f}</text>')
    o.append(f'<text x="18" y="{T+PH/2}" font-size="12" transform="rotate(-90 18 {T+PH/2})" text-anchor="middle">错误率（{"WER" if lang == "en" else "CER"}，越往下越差）</text>')
    for i, (k, n) in enumerate(CONDS):
        x = xv(i); o.append(f'<line x1="{x}" y1="{T}" x2="{x}" y2="{T-5}" stroke="{C["ink"]}"/><text x="{x}" y="{T-10}" font-size="11.5" text-anchor="middle">{n}</text>')
    series = [("o", "whisper.cpp 自由识别", lambda k: T1S.get(f"{lang}:{k}", {}).get("errMean")), ("x", "Vosk 自由识别", lambda k: T2S.get(f"{lang}:{k}", {}).get("errMean")), ("^", "Vosk 限定指令语法", lambda k: T2S.get(f"{lang}:{k}", {}).get("gErrMean"))]
    for kind, name, fn in series:
        pts = [(xv(i), yv(fn(k))) for i, (k, _) in enumerate(CONDS) if fn(k) is not None]
        col = C["red"] if kind == "o" else C["blue"] if kind == "x" else C["ink"]
        o.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{col}" stroke-width="1.2"{" stroke-dasharray=\"4 3\"" if kind != "o" else ""}/>')
        o += [mark(kind, x, y) for x, y in pts]
    lx = L
    for kind, name, _ in series:
        o.append(mark(kind, lx + 8, H - 26) + f'<text x="{lx+20}" y="{H-22}" font-size="12">{name}</text>'); lx += 200
    o.append(f'<text x="{W-10}" y="{H-6}" font-size="10.5" text-anchor="end" fill="{C["muted"]}">每个点 10 条合成指令的均值；单条上限按 1.5 截断</text></svg>')
    return "".join(o)
(ROOT/"media"/"audiogram-en.svg").write_text(audiogram("en"), encoding="utf-8"); (ROOT/"media"/"audiogram-zh.svg").write_text(audiogram("zh"), encoding="utf-8")

NODES = {"in":(20,150,"选场景|模态与异常"),"gen":(170,150,"生成用例|前置·步骤·判定"),"aud":(320,150,"合成音频|espeak-ng 无真人"),
         "run":(470,150,"跑工具|ASR + VAD"),"chk":(620,150,"按判定计数|执行次数等"),"out":(800,150,"人审后导出|CSV · JSON"),
         "neg":(470,40,"补负样本|静音·噪声·嘈杂"),"regen":(620,270,"只改这一条|再判一次")}
EDGES = [("in","gen","n t r"),("gen","aud","n t r"),("aud","run","n t r"),("run","chk","n r"),("chk","out","n t r"),
         ("run","neg","t"),("neg","chk","t"),("chk","regen","r"),("regen","out","r")]
NOTE = {"n":"正常执行：选场景、模态和异常 → 生成用例 → 用 espeak-ng 合成测试音频 → 跑识别和 VAD → 按判定条件计数 → 人审后导出 CSV / JSON。",
        "t":"工具结果不可信：发现静音或噪声也被识别出字（t1：9/9），就给每类异常补「应该什么都不做」的负样本用例，再计数；不把识别文字当真。",
        "r":"评审退回：某条用例的判定写得不可测，或依据标错，只改这一条，重新判定后再导出，其他用例不动。"}
def branch_svg():
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 340" role="img" aria-label="正常执行 / 工具结果不可信 / 评审退回 三分支总图" class="branch-svg" font-family="{SANS}">', GRID, f'<rect width="960" height="340" fill="url(#gl)"/>']
    for a, b, cls in EDGES:
        x1, y1, _ = NODES[a]; x2, y2, _ = NODES[b]
        if a == "run" and b == "neg": X1, Y1, X2, Y2 = x1+60, y1, x2+60, y2+40
        elif a == "neg": X1, Y1, X2, Y2 = x1+120, y1+20, x2+60, y2
        elif a == "chk" and b == "regen": X1, Y1, X2, Y2 = x1+60, y1+40, x2+60, y2
        elif a == "regen": X1, Y1, X2, Y2 = x1+120, y1+20, x2+60, y2+40
        else: X1, Y1, X2, Y2 = x1+120, y1+20, x2, y2+20
        o.append(f'<line class="e {cls}" data-a="{a}" data-b="{b}" x1="{X1}" y1="{Y1}" x2="{X2}" y2="{Y2}" stroke="#9aa3ad" stroke-width="2"/>')
    for k, (x, y, t) in NODES.items():
        o.append(f'<g class="nd" data-n="{k}"><rect x="{x}" y="{y}" width="120" height="40" fill="#fff" stroke="{C["ink"]}" stroke-width="1.3"/>')
        for j, ln in enumerate(t.split("|")[:2]):
            o.append(f'<text x="{x+60}" y="{y+17+j*15}" font-size="{11 if j == 0 else 11.5}" text-anchor="middle" fill="{C["ink"]}" font-weight="{700 if j == 0 else 400}">{E(ln)}</text>')
        o.append('</g>')
    o.append('</svg>'); return "".join(o)
def score_chart():
    h = 26 * len(repos) + 36
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 {h}" role="img" aria-label="20 个项目加权得分" font-family="{SANS}">', GRID.replace('gs','sgs').replace('gl','sgl'), f'<rect width="760" height="{h}" fill="url(#sgl)"/>']
    for i, r in enumerate(repos):
        y = 14 + i * 26; k = "o" if r["status"] == "实测通过" else ("^" if r["status"] == "实测受限" else "x")
        o.append(f'<text x="240" y="{y+13}" font-size="12" text-anchor="end" fill="{C["ink"]}" font-family="{MONO}">{E(r["name"])}</text><line x1="250" y1="{y+8}" x2="{250+r["score"]*4.4:.0f}" y2="{y+8}" stroke="{C["ink"]}" stroke-width="1"/>' + mark(k, round(250 + r["score"] * 4.4), y + 8) + f'<text x="{262+r["score"]*4.4:.0f}" y="{y+13}" font-size="12" font-family="{MONO}">{r["score"]}</text>')
    o.append(f'<g font-size="11" fill="{C["muted"]}">' + mark("o", 256, h - 12, 5) + '<text x="266" y="' + str(h - 8) + '">实测通过</text>' + mark("^", 346, h - 12, 5) + '<text x="356" y="' + str(h - 8) + '">实测受限</text>' + mark("x", 436, h - 12, 5) + '<text x="446" y="' + str(h - 8) + '">文档核验</text></g></svg>')
    return "".join(o)
for k, f in [("hero", "assets/hero-sm.jpg"), ("desk", "assets/desk-sm.jpg"), ("cockpit", "assets/cockpit-sm.jpg")]:
    if (ROOT/f).exists():
        b = base64.b64encode((ROOT/f).read_bytes()).decode(); (ROOT/f"assets-data-{k}.js").write_text(f'window.IMG=window.IMG||{{}};window.IMG["{k}"]="data:image/jpeg;base64,{b}";\n')
(ROOT/"branch-note.js").write_text("window.BRANCH_NOTE=" + json.dumps(NOTE, ensure_ascii=False) + ";\n", encoding="utf-8")
def blocks(bs):
    o = []
    for b in bs:
        t = b[0]
        if t == "h3": o.append(f"<h3>{E(b[1])}</h3>")
        elif t == "p": o.append(f"<p>{E(b[1])}</p>")
        elif t == "note": o.append(f'<p class="note">{E(b[1])}</p>')
        elif t in ("ul", "ol"): o.append(f"<{t}>" + "".join(f"<li>{E(x)}</li>" for x in b[1]) + f"</{t}>")
        elif t == "table": o.append('<div class="tw"><table class="ledger"><thead><tr>' + "".join(f"<th>{E(h)}</th>" for h in b[1]) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{E(c)}</td>" for c in row) + "</tr>" for row in b[2]) + "</tbody></table></div>")
    return "".join(o)
def H(s): return f'<header class="sh"><span class="no">{s["no"]}</span><div><h2>{E(s["title"])}</h2><p class="lead">{E(s["lead"])}</p></div></header>'
def stcls(s): return {"实测通过": "ok", "实测受限": "lim"}.get(s, "doc")
def pg(inner, sid): return f'<section class="pg" id="{sid}">{inner}</section>'
UNIFIED = dict(task="给一个语音 + 屏幕功能写出可执行的异常用例：选场景和模态 → 按异常类型展开 → 每条写前置、步骤、预期、可数的判定和优先级 → 用合成音频在开源 ASR / VAD 上找失败形态做依据 → 导出给评审和测试。",
    deliver=["用例表（CSV / JSON）", "覆盖矩阵（异常 × 模态组合）", "测试音频生成脚本（无真人声音）", "识别与 VAD 的失败样本记录", "依据说明（实测 / 引用 / 推断）"],
    passc=["判定条件可数或可计时", "每类异常都有「应该什么都不做」的负样本", "P0 覆盖误执行、驾驶和隐私", "每条用例标依据", "不引用内部规范、不自称标准"])
fmt = lambda n: "{:,}".format(n) if isinstance(n, int) else str(n)
N1 = T1S.get("negatives", {}); N2 = T2S.get("negatives", {}); GC = T2S.get("grammarCompletion", {}).get("en", {})
TH9 = next((x for x in T2S.get("confThreshold_en", []) if x["t"] == 0.9), {})
def verify_html():
    rows = [
        ["GitHub 20 个项目", f"repo: 精确检索 + listCommits，{RAWJ.get('queried_from','')}–{RAWJ.get('queried_to','')[11:]}（上海时间）", "samples/raw-info.json、verified-repos.json"],
        ["测试音频（t0）", f"espeak-ng {(re.search(r'\d+\.\d+\.\d+', T0.get('engine','')) or [''])[0]} 合成 {len(T0.get('files',[]))} 段、共 {sum(f['sec'] for f in T0.get('files',[])):.0f} 秒；中英各 10 条指令 × 9 种条件 + 9 段负样本", "trials/t0_audio.json"],
        ["whisper.cpp（t1）", f"负样本 {N1.get('withText')}/{N1.get('n')} 出字；英文干净 {T1S.get('en:clean',{}).get('errMean')} → 两人同说 {T1S.get('en:overlap',{}).get('errMean')}（WER）", "trials/t1_out.json"],
        ["Vosk（t2）", f"英文 0 dB：自由识别 WER {T2S.get('en:snr0',{}).get('errMean')}、限定语法 {T2S.get('en:snr0',{}).get('gErrMean')}；置信度 ≥0.9 的 {TH9.get('accepted')} 条中 {TH9.get('acceptedWrong')} 条有错；负样本自由识别 {N2.get('freeWithText')}/{N2.get('n')} 出字", "trials/t2_out.json"],
        ["VAD（t3）", f"纯路噪被判成语音：Silero {T3S.get('noise-only',{}).get('sileroDetected')}/3，WebRTC {T3S.get('noise-only',{}).get('webrtcDetected')}/3；干净音频 Silero 起点中位 {T3S.get('clean',{}).get('sileroOnsetMedian')} s", "trials/t3_out.json"],
        ["用例生成器（t4）", f"{T4S.get('passed','-')}/{T4S.get('checks','-')} 项通过；axe：" + "、".join(f"{k} {v}" for k, v in (T4S.get('axe') or {}).items()), "trials/t4_out.json"],
    ]
    return ('<div class="tw"><table class="ledger"><thead><tr><th>检查</th><th>结果</th><th>文件</th></tr></thead><tbody>' + "".join("<tr>" + "".join(f"<td>{E(c)}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table></div>" +
        "<h3>证据口径</h3><ul>" + "".join(f"<li>{E(x)}</li>" for x in [
            "测试音频全部由 espeak-ng 共振峰合成，噪声由 numpy 生成；没有录制或使用任何真人声音。「嘈杂人声」是合成语音倒放叠加，没有可懂内容。",
            "合成音频只用来暴露失败形态（静音出字、置信度失灵、噪声误判），不代表真人或车上的识别率；中文合成可懂度低，中文结论只作参考。",
            "「实测通过」只指开源工具在本机跑过（t0–t4）；每组条件只有 10 条，数字有波动，只看方向。",
            "Web Speech API：页面只探测接口是否存在，不开麦克风；浏览器识别依赖在线服务，本次标为受限。",
            "用例是检查清单，不是行业标准，也不来自任何公司的内部规范；依据为「经验推断」的条目需要按项目验证。",
            "价格、阈值、成功线和止损线是建议值或假设；年薪区间是推断；SOOdesign 199 元 / 6,108 来自任务书，6,108 的口径未核实。",
            "3 张场景图为 AI 生成，无品牌；证据图和仓库图是脚本画的。",
            "没有发帖、上架、私信或联系任何人；没有读取或展示凭据；没有打开小红书。"]) + "</ul>")

def page():
    sec = {s["id"]: s for s in S}
    rows = "".join(f'<tr class="{"hot" if r["rank"]<=3 else ""}"><td class="n">{r["rank"]:02d}</td><td><a href="#r{r["rank"]:02d}">{E(r["name"])}</a><br><span class="small">★{r["stars"]:,} · {E(r["lic"])}</span></td><td class="mono">{r["sha"]}<br><span class="small">{r["date"]}</span></td><td class="mono"><b>{r["score"]}</b></td><td><span class="st st-{stcls(r["status"])}">{E(r["status"])}</span></td><td>{E(r["mech"])}</td></tr>' for r in repos)
    cards = "".join(f'<article class="card" id="r{r["rank"]:02d}"><img src="diagrams/repo-{r["rank"]:02d}.svg" alt="{E(r["name"])} 在用例集流程中的位置：{E(r["where"])}" width="720" height="300" loading="lazy"><dl><dt>仓库</dt><dd><a href="https://github.com/{r["name"]}">github.com/{E(r["name"])}</a> · <a href="https://github.com/{r["name"]}/commit/{r["full_sha"]}">commit {r["sha"]}</a></dd><dt>核心机制</dt><dd>{E(r["mech"])}</dd><dt>能借给用例集什么</dt><dd>{E(r["borrow"])}</dd><dt>证据</dt><dd>{E(r["ev"])}</dd>' + (f'<dt>许可</dt><dd>{E(r["lic_note"])}</dd>' if r["lic_note"] else '') + f'<dt>试跑指令</dt><dd><code>{E(r["cmd"])}</code></dd></dl></article>' for r in repos)
    gh_html = H(sec["github"]) + f'''
<div class="unified"><h3>统一样题</h3><p>{E(UNIFIED["task"])}</p>
<div class="two"><div><h4>交付物</h4><ul>{"".join(f"<li>{E(x)}</li>" for x in UNIFIED["deliver"])}</ul></div>
<div><h4>通过标准</h4><ol>{"".join(f"<li>{E(x)}</li>" for x in UNIFIED["passc"])}</ol></div></div>
<ul class="small"><li>查询方式：按测试音频（espeak-ng / audiomentations / pyroomacoustics）、识别（whisper.cpp / faster-whisper / Vosk / FunASR / sherpa-onnx）、VAD 与唤醒（Silero / WebRTC VAD / openWakeWord / Porcupine）、对话与打断（pipecat / livekit agents / Rasa / TEN）、用例与测试（xstate / Hypothesis / Cucumber / Playwright / axe / Kiwi / Allure）列候选，用 repo: 精确核验 Stars、许可证和归档状态，再用 listCommits 取最新 commit。</li><li>候选 30 个，实纳 20 个。排除 10 个：<ul>{"".join(f"<li>{E(k)}：{E(v)}</li>" for k, v in EXCLUDED.items())}</ul></li><li>评分：业务适配 40 + 协同 30 + 运行追踪恢复 20 + 维护许可 10；Stars 只在同分时排序。「协同」指能不能直接用上一步的产物；「追踪恢复」指能不能重跑、能不能定位到具体样本。</li></ul></div>
<h3>加权得分</h3><div class="chart">{score_chart()}</div>
<h3>排名总表</h3>
<div class="tw"><table class="ledger dense"><thead><tr><th class="n">#</th><th>项目</th><th>commit</th><th>得分</th><th>状态</th><th>核心机制</th></tr></thead><tbody>{rows}</tbody></table></div>
<h3>三分支总图：做一轮异常用例</h3>
<div class="branch" id="branch"><div class="tabs" role="tablist" aria-label="分支">
<button class="on" data-b="n" role="tab" aria-selected="true">正常执行</button><button data-b="t" role="tab" aria-selected="false">工具结果不可信</button><button data-b="r" role="tab" aria-selected="false">评审退回</button></div>
<div class="tabs"><button class="step" id="stepBtn" type="button">逐步播放 ▸</button></div>
<div class="svgwrap">{branch_svg()}</div>
<p id="branchNote" class="note" aria-live="polite"></p></div>
<h3>Top 3 试跑结果（另补测合成器和生成器）</h3>
<div class="tw"><table class="ledger"><thead><tr><th class="n">#</th><th>项目</th><th>做了什么</th><th>结果</th></tr></thead><tbody>
<tr><td class="n">01</td><td>ggml-org/whisper.cpp（{E(T1.get("tool",""))}）</td><td>本机编译 whisper-cli，CPU 8 线程，对 {len(T0.get("files",[]))} 段合成音频逐条识别，记录文字和 token 概率，算 WER / CER</td><td><span class="st st-ok">实测通过</span> 9 段静音 / 路噪 / 合成嘈杂声 {N1.get("withText")}/{N1.get("n")} 输出了文字（如「{E((N1.get("texts") or [""])[0])}」）。英文：干净 {T1S.get("en:clean",{}).get("errMean")}、0 dB {T1S.get("en:snr0",{}).get("errMean")}、两人同说 {T1S.get("en:overlap",{}).get("errMean")}；两人同说时平均 token 概率 {T1S.get("en:overlap",{}).get("pMean")}，比干净音频（{T1S.get("en:clean",{}).get("pMean")}）还高。中位耗时 {T1.get("secMedian")} s / 段。</td></tr>
<tr><td class="n">02</td><td>alphacep/vosk-api（{E(T2.get("tool",""))}）</td><td>中英小模型，每段跑两遍：自由识别（带词级置信度）和限定指令语法；扫描置信度门槛</td><td><span class="st st-ok">实测通过</span> 英文 0 dB 路噪：自由识别 WER {T2S.get("en:snr0",{}).get("errMean")}，限定语法 {T2S.get("en:snr0",{}).get("gErrMean")}（{T2S.get("en:snr0",{}).get("gExact")}/10 完全正确）。置信度 ≥0.9 的 {TH9.get("accepted")} 条中 {TH9.get("acceptedWrong")} 条有错字。半句音频在限定语法下 {GC.get("cutFullCmd")}/{GC.get("cutN")} 被识别成完整指令。负样本：自由识别 {N2.get("freeWithText")}/{N2.get("n")} 出字，限定语法 {N2.get("grammarWithCmd")}/{N2.get("n")} 出了指令词。</td></tr>
<tr><td class="n">03</td><td>snakers4/silero-vad（{E(T3.get("tool",""))}）</td><td>Silero ONNX 模型逐帧判断有没有人说话，对照 WebRTC VAD（mode 3）；记录语音起点和误判</td><td><span class="st st-ok">实测通过</span> 纯路噪：Silero {T3S.get("noise-only",{}).get("sileroDetected")}/3、WebRTC {T3S.get("noise-only",{}).get("webrtcDetected")}/3 判成语音（WebRTC 在路噪里 {T3S.get("noise-only",{}).get("webrtcRatio")} 的帧都算语音）；合成嘈杂人声两者都是 3/3。干净音频起点中位 Silero {T3S.get("clean",{}).get("sileroOnsetMedian")} s、WebRTC {T3S.get("clean",{}).get("webrtcOnsetMedian")} s（真实起点 0.40 s）；静音两者都是 0/3。</td></tr>
<tr><td class="n">+</td><td>espeak-ng · 本页生成器（Playwright + axe-core）</td><td>espeak-ng 合成全部测试音频；生成器：用例数与独立计算对照、CSV / JSON 导出解析、筛选、键盘、手机宽度、Web Speech 接口探测</td><td><span class="st st-ok">实测通过</span> {len(T0.get("files",[]))} 段音频；生成器 {T4S.get("passed","-")}/{T4S.get("checks","-")}；axe 违规：{"、".join(f"{k} {v}" for k, v in (T4S.get("axe") or {}).items())}。Web Speech：{E(WS)}。</td></tr>
</tbody></table></div>
<figure class="agfig"><img src="media/audiogram-en.svg" alt="英文合成音频识别错误率：whisper.cpp 和 Vosk 自由识别在两人同说、快语速、半句时最差；限定语法在噪声下接近 0" width="760" height="380"><figcaption>证据图（英文，听力图画法：越往下越差）。中文版见 media/audiogram-zh.svg。</figcaption></figure>
<p class="note">最值得移植的一项机制：<b>负样本先行</b>。每类异常先写「这时候系统应该什么都不做」的用例，再写正常的识别用例。这次静音和噪声喂给 whisper.cpp 9/9 出了字，Vosk 自由识别 {N2.get("freeWithText")}/{N2.get("n")} 出字，WebRTC VAD 把路噪当人声；只测「说了能不能识别」发现不了这些。座舱语音的待唤醒、聆听超时、旁人聊天，都可以先用空输入测一遍。</p>
<h3>逐项图解与试跑指令</h3><div class="cards">{cards}</div>
'''
    risks_html = H(dict(no="07", title="20 项风险：方向 18 × HMI 主线", lead="每一项写本方向的做法，以及在 HMI 主线工作里的对应。")) + '<div class="tw"><table class="ledger dense"><thead><tr><th class="n">#</th><th>风险</th><th>本方向做法</th><th>HMI 主线对照</th></tr></thead><tbody>' + "".join(f'<tr><td class="n">{i+1:02d}</td><td><b>{E(a)}</b></td><td>{E(b)}</td><td>{E(c)}</td></tr>' for i, (a, b, c) in enumerate(RISKS)) + '</tbody></table></div>'
    models_html = H(dict(no="08", title="20 个思维模型核对", lead="逐项对照网站内容；补充 6 个原清单没有的。")) + '<div class="tw"><table class="ledger dense"><thead><tr><th class="n">#</th><th>模型</th><th>在方向 18 的落点</th><th>在哪里看</th></tr></thead><tbody>' + "".join(f'<tr><td class="n">{i+1:02d}</td><td><b>{E(a)}</b></td><td>{E(b)}</td><td>{E(c)}</td></tr>' for i, (a, b, c) in enumerate(MODELS)) + '</tbody></table></div><h3>补充模型</h3><ul>' + "".join(f"<li><b>{E(a)}</b>：{E(b)}</li>" for a, b in EXTRA) + '</ul>'
    rounds_html = H(dict(no="09", title="去 AI 味：5 轮迭代记录", lead="每轮写发现、改动和检查结果。原始记录见 iterations/ROUND_LOG.md。")) + '<ol class="rounds">' + "".join(f'<li><b>R{x["r"]} · {E(x["title"])}</b><p>发现：{E(x["found"])}</p><p>改动：{E(x["change"])}</p><p class="mono small">检查：{E(x["check"])} → {E(x["result"])}</p></li>' for x in ROUNDS) + '</ol>'
    scen = "".join(f'<label class="opt"><input type="checkbox" name="scene" value="{s["id"]}"{" checked" if s["id"] == "car" else ""}> {E(s["name"])} <span class="small">（{E(s["task"])}）</span></label>' for s in DATA["scenes"])
    mods = '<label class="opt"><input type="checkbox" checked disabled> 语音 <span class="small">（主模态，固定）</span></label>' + "".join(f'<label class="opt"><input type="checkbox" name="mod" value="{m["id"]}"{" checked" if m["id"] == "touch" else ""}> {E(m["name"])}</label>' for m in DATA["mods"] if m["id"] != "voice")
    anoms = "".join(f'<label class="opt"><input type="checkbox" name="anom" value="{a["id"]}" checked> {E(a["name"])}</label>' for a in DATA["anomalies"])
    pri = "".join(f'<label class="opt inline"><input type="radio" name="pri" value="{v}"{" checked" if v == "all" else ""}> {n}</label>' for v, n in [("all", "全部"), ("P0", "P0"), ("P1", "P1"), ("P2", "P2")])
    tool_html = f'''<header class="sh"><span class="no">05</span><div><h2>用例生成器与覆盖矩阵</h2><p class="lead">选场景、模态组合和异常类型，生成结构化测试用例（前置 / 步骤 / 预期 / 判定 / 优先级 / 依据），同时画出覆盖热力图，可导出 CSV 和 JSON。{len(DATA["anomalies"])} 类异常、{NV} 个变体模板；红圈 = 有本页实测依据，蓝叉 = 仅经验推断。判定里的时长和次数（如 5 分钟、3 秒）是建议值，要按项目调整。全部在浏览器本地运行。</p></div></header>
<div class="gen"><form id="gen" onsubmit="return false">
<fieldset><legend>① 场景</legend>{scen}</fieldset>
<fieldset><legend>② 模态组合</legend>{mods}<p class="small">家居不测视线，手机不测手势。</p></fieldset>
<fieldset><legend>③ 异常类型</legend><div class="anoms">{anoms}</div><button type="button" class="btn ghost sm" id="allAnom">全选 / 全不选</button></fieldset>
<fieldset><legend>④ 筛选</legend><div>{pri}</div><label class="opt"><input type="checkbox" id="onlyEv"> 只看有实测或引用依据的</label></fieldset>
</form>
<div class="gen-out"><p class="mono small" id="sum" aria-live="polite"></p>
<div class="heatwrap" id="heat" tabindex="0" role="region" aria-label="覆盖热力图"></div>
<div class="dlbar"><button type="button" class="btn" id="dlCsv">导出 CSV</button><button type="button" class="btn ghost" id="dlJson">导出 JSON</button></div>
<div id="cases"></div><button type="button" class="btn ghost" id="more" hidden></button>
<details class="probe"><summary>Web Speech API 探测（受限说明）</summary><p class="small">只检查浏览器是否提供语音识别 / 合成接口，不开启麦克风、不录音。浏览器的语音识别通常依赖在线服务，本页没有用它做验证。</p><button type="button" class="btn ghost sm" id="probe">检测本浏览器</button><pre id="probeOut" class="probe-out" aria-live="polite"></pre></details>
</div></div>'''
    toc = "".join(f'<a href="#{a}">{b}</a>' for a, b in [("tool","05 生成器"),("brief","01 需求"),("salary","02 年薪"),("github","03 GitHub"),("principles","04 七问"),("scale","06 百倍"),("risks","07 风险"),("models","08 模型"),("rounds","09 迭代"),("verify","10 验证")])
    n_pass = sum(1 for r in repos if r["status"] == "实测通过")
    hero = f'''<section id="top" class="hero"><div class="hero-txt"><p class="kicker"><span>SIDEBIZ · 18</span>VOICE + SCREEN · EDGE CASES</p>
<h1>没人说话的时候，<br>它听见了<span class="hl">什么</span></h1>
<p>一套「语音 + 屏幕」交互的异常用例：误唤醒、打断、噪声、多人同说、低置信、驾驶中限制等 {len(DATA["anomalies"])} 类，每条写清前置、步骤、预期、可数的判定和优先级。一部分依据来自本机实测：用合成音频（无真人声音）跑了 3 个开源识别和 VAD 工具；其余标为引用或经验推断，默认选择下 43 条里 16 条有实测依据。</p>
<ul class="facts"><li><b>{N1.get("withText")}/{N1.get("n")}</b><span>段静音和噪声<br>被 whisper.cpp 识别出字（t1）</span></li><li><b>{TH9.get("acceptedWrong")}/{TH9.get("accepted")}</b><span>条置信度 ≥0.9 的结果<br>仍有错字（t2）</span></li><li><b>{n_pass}</b><span>个开源项目<br>本机实测（共 20）</span></li></ul>
<nav class="toc" aria-label="目录">{toc}</nav></div>
<figure class="hero-img"><img data-img="hero" alt="AI 生成示意图：白色方格坐标纸上的听力图和声波细线" width="1280" height="720"><figcaption>示意图（AI 生成，无品牌）</figcaption></figure></section>'''
    body = [hero, pg(tool_html, "tool"),
            pg(H(sec["brief"]) + blocks(sec["brief"]["blocks"]) + '<figure class="inline"><img data-img="desk" alt="AI 生成示意图：桌上打印的测试用例表格，红笔圈出几行" width="720" height="540" loading="lazy"><figcaption>示意图（AI 生成）：评审时对照用例表</figcaption></figure>', "brief"),
            pg(H(sec["salary"]) + blocks(sec["salary"]["blocks"]), "salary"),
            pg(gh_html, "github"),
            pg(H(sec["principles"]) + blocks(sec["principles"]["blocks"]) + '<figure class="inline"><img data-img="cockpit" alt="AI 生成示意图：无品牌座舱中控屏上显示语音聆听状态的波形" width="720" height="405" loading="lazy"><figcaption>示意图（AI 生成，虚构无品牌座舱）</figcaption></figure>', "principles"),
            pg(H(sec["scale"]) + blocks(sec["scale"]["blocks"]), "scale"),
            pg(risks_html, "risks"), pg(models_html, "models"), pg(rounds_html, "rounds"),
            pg(H(dict(no="10", title="验证与证据口径", lead="本页所有数字的出处和检查方式。")) + verify_html(), "verify")]
    return f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>18 · 多模态语音 + 屏幕交互异常用例集</title>
<meta name="description" content="语音 + 屏幕交互的 11 类异常测试用例：生成器、覆盖热力图、CSV/JSON 导出；用合成音频实测 whisper.cpp、Vosk、Silero VAD；20 个 GitHub 项目核验。">
<link rel="icon" href="data:,"><link rel="stylesheet" href="styles.css"></head><body>
<a class="skip" href="#tool">跳到生成器</a>
<main>
{"".join(body)}
</main>
<footer><span>方向 18 · 2026-12-17 · 测试音频全部合成 · 证据口径见 #verify</span><a href="#top">回到顶部 ↑</a></footer>
<script src="cases-data.js"></script><script src="branch-note.js"></script><script src="assets-data-hero.js"></script><script src="assets-data-desk.js"></script><script src="assets-data-cockpit.js"></script><script src="app.js"></script></body></html>'''
def a11y(h):
    n = iter(range(1, 999))
    h = re.sub(r'<div class="tw">', lambda m: f'<div class="tw" tabindex="0" role="region" aria-label="表格 {next(n)}，可横向滚动">', h)
    return h.replace('<div class="svgwrap">', '<div class="svgwrap" tabindex="0" role="region" aria-label="三分支图，可横向滚动">')
(ROOT/"index.html").write_text(a11y(page()), encoding="utf-8")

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
        md += ["", "### Top 3 试跑", f"- whisper.cpp：负样本 {N1.get('withText')}/{N1.get('n')} 出字；英文 WER 干净 {T1S.get('en:clean',{}).get('errMean')} / 0dB {T1S.get('en:snr0',{}).get('errMean')} / 两人同说 {T1S.get('en:overlap',{}).get('errMean')}；两人同说 token 概率 {T1S.get('en:overlap',{}).get('pMean')} 高于干净 {T1S.get('en:clean',{}).get('pMean')}。",
               f"- Vosk：英文 0dB 自由 {T2S.get('en:snr0',{}).get('errMean')} vs 限定语法 {T2S.get('en:snr0',{}).get('gErrMean')}；置信度 ≥0.9 的 {TH9.get('accepted')} 条中 {TH9.get('acceptedWrong')} 条有错；半句 {GC.get('cutFullCmd')}/{GC.get('cutN')} 被补成完整指令。",
               f"- Silero VAD：路噪 {T3S.get('noise-only',{}).get('sileroDetected')}/3 误判（WebRTC {T3S.get('noise-only',{}).get('webrtcDetected')}/3），合成嘈杂人声 3/3。",
               f"- 生成器：{T4S.get('passed','-')}/{T4S.get('checks','-')}；axe {T4S.get('axe')}。", "", "最值得移植：负样本先行。", ""]
md += ["", "## 05 用例生成器与覆盖矩阵", "见在线页面；模板 samples/case-templates.json，示例导出 samples/sample-car-cases.csv / .json。", "", "## 07 风险", "", "| # | 风险 | 做法 | HMI 对照 |", "|---|---|---|---|"] + [f"| {i+1} | {a} | {b} | {c} |" for i, (a, b, c) in enumerate(RISKS)]
md += ["", "## 08 思维模型", ""] + [f"{i+1}. **{a}**：{b}（{c}）" for i, (a, b, c) in enumerate(MODELS)] + [""] + [f"- 补充 · **{a}**：{b}" for a, b in EXTRA]
md += ["", "## 09 去 AI 味", ""] + [f"- R{x['r']} {x['title']}：{x['found']} → {x['change']}（{x['result']}）" for x in ROUNDS]
md += ["", "## 10 验证", "", "见页面 #verify；所有时间为上海时间。"]
(ROOT/"report.md").write_text("\n".join(md), encoding="utf-8")
print("built", len(repos), "top3", [r["name"] for r in repos[:3]], len((ROOT/"index.html").read_text()), "rounds", len(ROUNDS))
