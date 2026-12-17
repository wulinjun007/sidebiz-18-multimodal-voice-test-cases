// T4 用例生成器：用例数独立对照、规则、筛选、CSV/JSON 导出解析、热力图标记、键盘、Web Speech 探测（不开麦克风）、分支、手机宽度、axe
import { chromium } from 'playwright-core';
import fs from 'node:fs'; import path from 'node:path'; import vm from 'node:vm'; import { fileURLToPath } from 'node:url'; import { createRequire } from 'node:module';
const HERE = path.dirname(fileURLToPath(import.meta.url)); const require = createRequire(import.meta.url);
const BASE = (process.env.URLX || 'http://127.0.0.1:8918/').replace(/index\.html$/, '');
const OUT = process.env.T4OUT || path.join(HERE, 't4_out.json'); const LIVE = !!process.env.URLX;
const AXE = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');
// 独立计算：Node 里直接读 cases-data.js，按页面文字说明的规则另写一遍
const sb = { window: {} }; vm.runInNewContext(fs.readFileSync(path.join(HERE, '../cases-data.js'), 'utf8'), sb); const C = sb.window.CASES;
function indep(scenes, mods, anoms, pri = 'all', onlyEv = false) {
  let n = 0, rows = [];
  for (const sc of scenes) { const na = C.na[sc] || []; const cbs = [['voice'], ...mods.filter(m => m !== 'voice' && !na.includes(m)).map(m => ['voice', m])];
    for (const cb of cbs) for (const a of C.anomalies) { if (!anoms.includes(a.id)) continue; if (a.id === 'driving' && sc !== 'car') continue; if (a.id === 'conflict' && cb.length < 2) continue;
      a.variants.forEach((v, vi) => { if (a.id === 'conflict' && vi === 0 && !cb.includes('touch')) return; if (a.id === 'conflict' && vi === 1 && !cb.includes('gesture') && !cb.includes('gaze')) return;
        const p = sc === 'car' && v.pri === 'P2' ? 'P1' : v.pri; if (pri !== 'all' && p !== pri) return; if (onlyEv && v.basis === '推断') return; rows.push({ sc, cb: cb.join('+'), a: a.id, basis: v.basis }); }); } }
  return rows;
}
const ALLA = C.anomalies.map(a => a.id), ALLM = ['voice', 'touch', 'gesture', 'gaze'];
function parseCSV(t) { const rows = []; let row = [], f = '', q = false; for (let i = 0; i < t.length; i++) { const c = t[i]; if (q) { if (c === '"') { if (t[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c; } else if (c === '"') q = true; else if (c === ',') { row.push(f); f = ''; } else if (c === '\r') {} else if (c === '\n') { row.push(f); rows.push(row); row = []; f = ''; } else f += c; } row.push(f); rows.push(row); return rows; }
const checks = []; const ok = (name, pass, info = '') => { checks.push({ name, pass: !!pass, info: String(info).slice(0, 400) }); };
const CHROME = process.env.CHROME_PATH || (fs.existsSync('/usr/bin/google-chrome') ? '/usr/bin/google-chrome' : undefined); const b = await chromium.launch(CHROME ? { executablePath: CHROME, args: ['--no-sandbox'] } : { channel: 'chrome', args: ['--no-sandbox'] });
const ctx = await b.newContext({ viewport: { width: 1280, height: 900 }, acceptDownloads: true });
await ctx.addInitScript(() => { window.__mic = { gum: 0, start: 0 }; try { const md = navigator.mediaDevices; if (md && md.getUserMedia) md.getUserMedia = function(){ window.__mic.gum++; return Promise.reject(new Error('blocked by test')); }; } catch (e) {} const SR = window.SpeechRecognition || window.webkitSpeechRecognition; if (SR) SR.prototype.start = function(){ window.__mic.start++; }; });
const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(String(e))); p.on('console', m => { if (m.type() === 'error') errs.push('console: ' + m.text()); });
await p.goto(BASE + 'index.html'); await p.waitForFunction(() => window.VT);
const setSel = (S) => p.evaluate((S) => { const set = (n, vals) => document.querySelectorAll('input[name=' + n + ']').forEach(x => { x.checked = vals.includes(x.value); }); set('scene', S.scenes); set('mod', S.mods); set('anom', S.anoms); set('pri', [S.pri || 'all']); document.getElementById('onlyEv').checked = !!S.onlyEv; window.VT.render(); return { n: window.VT.current().length, sum: document.getElementById('sum').textContent, shown: document.querySelectorAll('#cases .case').length }; }, S);
const def = await p.evaluate(() => ({ s: window.VT.state(), n: window.VT.current().length }));
const dI = indep(def.s.scenes, def.s.mods, def.s.anoms);
ok('默认选择（座舱 · 语音+触屏 · 11 类异常）用例数与独立计算一致', def.n === dI.length, def.n + ' vs ' + dI.length);
const grid = []; for (const sc of [['car'], ['home'], ['phone'], ['car', 'home', 'phone']]) for (const mods of [['voice'], ['voice', 'touch'], ALLM]) { const r = await setSel({ scenes: sc, mods: mods.slice(1), anoms: ALLA }); grid.push({ sc: sc.join('+'), mods: mods.join('+'), page: r.n, indep: indep(sc, mods, ALLA).length }); }
ok('12 种场景 × 模态组合：页面用例数全部等于独立计算', grid.every(g => g.page === g.indep), JSON.stringify(grid.map(g => g.sc + '/' + g.mods + ':' + g.page + '=' + g.indep)));
const full = await setSel({ scenes: ['car', 'home', 'phone'], mods: ['touch', 'gesture', 'gaze'], anoms: ALLA });
const rules = await p.evaluate(() => { const c = window.VT.current(); return { drvNonCar: c.filter(x => x.anomalyId === 'driving' && x.sceneId !== 'car').length, drv: c.filter(x => x.anomalyId === 'driving').length, conf1: c.filter(x => x.anomalyId === 'conflict' && x.comboId === 'voice').length, conf: c.filter(x => x.anomalyId === 'conflict').length, carP2: c.filter(x => x.sceneId === 'car' && x.priority === 'P2').length, homeGaze: c.filter(x => x.sceneId === 'home' && /gaze/.test(x.comboId)).length, phoneGesture: c.filter(x => x.sceneId === 'phone' && /gesture/.test(x.comboId)).length, ids: new Set(c.map(x => x.id)).size, n: c.length, sorted: c.every((x, i) => !i || 'P0P1P2'.indexOf(c[i - 1].priority) <= 'P0P1P2'.indexOf(x.priority)) }; });
ok('规则：驾驶限制只出在座舱、跨模态冲突只出在双模态组合、座舱无 P2、家居无视线、手机无手势', rules.drvNonCar === 0 && rules.drv > 0 && rules.conf1 === 0 && rules.conf > 0 && rules.carP2 === 0 && rules.homeGaze === 0 && rules.phoneGesture === 0, JSON.stringify(rules));
ok('全量用例 ID 不重复，按 P0→P1→P2 排序', rules.ids === rules.n && rules.sorted, rules.ids + '/' + rules.n);
const p0 = await setSel({ scenes: ['car', 'home', 'phone'], mods: ['touch', 'gesture', 'gaze'], anoms: ALLA, pri: 'P0' }); const p0ok = await p.evaluate(() => window.VT.current().every(x => x.priority === 'P0'));
ok('优先级筛选 P0：只剩 P0，条数与独立计算一致', p0ok && p0.n === indep(['car', 'home', 'phone'], ALLM, ALLA, 'P0').length, p0.n);
const ev = await setSel({ scenes: ['car', 'home', 'phone'], mods: ['touch', 'gesture', 'gaze'], anoms: ALLA, onlyEv: true }); const evok = await p.evaluate(() => window.VT.current().every(x => x.basisId !== '推断'));
ok('「只看有依据」：去掉经验推断条目，条数一致', evok && ev.n === indep(['car', 'home', 'phone'], ALLM, ALLA, 'all', true).length && ev.n > 0, ev.n);
await setSel({ scenes: ['car', 'home', 'phone'], mods: ['touch', 'gesture', 'gaze'], anoms: ALLA });
const hm = await p.evaluate(() => { const s = document.querySelector('#heat svg'); const c = window.VT.current(); const M = {}; c.forEach(x => { const k = x.anomalyId + '|' + x.comboId; M[k] = M[k] || { ev: 0, ref: 0, n: 0 }; M[k].n++; if (x.basisId === '实测') M[k].ev++; else if (x.basisId === '引用') M[k].ref++; }); const cells = Object.values(M); return { circles: s.querySelectorAll('circle').length - 1, wantCircles: cells.filter(m => m.ev).length, tri: s.querySelectorAll('path[stroke-width="1.8"]').length - 1, wantTri: cells.filter(m => !m.ev && m.ref).length, cross: s.querySelectorAll('path[stroke="#1f4fd1"]').length - 1, wantCross: cells.filter(m => !m.ev && !m.ref).length, sumN: [...s.querySelectorAll('text[font-family=monospace]')].reduce((a, t) => a + +t.textContent, 0), n: c.length }; });
ok('热力图：红圈 / 三角 / 蓝叉数量与格内依据一致，格内数字合计 = 用例数', hm.circles === hm.wantCircles && hm.tri === hm.wantTri && hm.cross === hm.wantCross && hm.sumN === hm.n, JSON.stringify(hm));
const shown = await p.evaluate(() => document.querySelectorAll('#cases .case').length); await p.click('#more'); const shownAll = await p.evaluate(() => document.querySelectorAll('#cases .case').length);
ok('列表先显示 30 条，「显示全部」后显示全部', shown === 30 && shownAll === full.n, shown + ' → ' + shownAll);
const carAll = await setSel({ scenes: ['car'], mods: ['touch', 'gesture', 'gaze'], anoms: ALLA });
const [d1] = await Promise.all([p.waitForEvent('download'), p.click('#dlCsv')]); const csvT = fs.readFileSync(await d1.path(), 'utf8');
const rows = parseCSV(csvT.replace(/^\ufeff/, '')); const head = rows[0];
ok('CSV：UTF-8 BOM、12 个表头、行数 = 用例数、每行 12 列', csvT.charCodeAt(0) === 0xfeff && head.length === 12 && head[0] === '用例 ID' && rows.length - 1 === carAll.n && rows.slice(1).every(r => r.length === 12), d1.suggestedFilename() + ' ' + (rows.length - 1) + ' 行');
const [d2] = await Promise.all([p.waitForEvent('download'), p.click('#dlJson')]); const jT = fs.readFileSync(await d2.path(), 'utf8'); const jj = JSON.parse(jT);
ok('JSON：可解析，count = cases.length = 用例数，含 selection 与 fields', jj.count === carAll.n && jj.cases.length === carAll.n && jj.selection.scenes.join() === 'car' && jj.fields.length === 12, d2.suggestedFilename());
if (!LIVE) { fs.writeFileSync(path.join(HERE, '../samples/sample-car-cases.csv'), csvT); fs.writeFileSync(path.join(HERE, '../samples/sample-car-cases.json'), JSON.stringify({ ...jj, generated: '（示例导出，生成时间见 trials/t4_out.json）' }, null, 2)); }
const emp = await setSel({ scenes: ['car'], mods: ['touch'], anoms: [] }); const empTxt = await p.evaluate(() => document.querySelector('#cases .empty') ? 1 : 0);
ok('不选异常：0 条并给出空状态提示', emp.n === 0 && empTxt === 1);
await p.click('#allAnom'); const allOn = await p.evaluate(() => [...document.querySelectorAll('input[name=anom]')].every(x => x.checked));
ok('「全选 / 全不选」按钮恢复 11 类', allOn);
await setSel({ scenes: ['car'], mods: ['touch'], anoms: ALLA }); const before = await p.evaluate(() => window.VT.current().length);
await p.focus('input[name=scene][value=home]'); await p.keyboard.press('Space'); const afterK = await p.evaluate(() => ({ n: window.VT.current().length, s: window.VT.state().scenes }));
await p.keyboard.press('Tab'); const tabTo = await p.evaluate(() => document.activeElement && (document.activeElement.name + ':' + document.activeElement.value));
ok('键盘：空格勾选「家居」后用例重新生成，Tab 移到下一项', afterK.s.includes('home') && afterK.n > before && tabTo === 'scene:phone', before + '→' + afterK.n + ' tab→' + tabTo);
await p.click('#probe summary').catch(() => {}); await p.evaluate(() => { const d = document.querySelector('details.probe'); if (d) d.open = true; });
const probeBtn = await p.evaluate(() => { const b = document.getElementById('probe'); return b.tagName; });
await p.evaluate(() => document.getElementById('probe').click()); await p.waitForTimeout(300);
const probe = await p.evaluate(() => ({ probe: window.VT.probe, text: document.getElementById('probeOut').textContent, mic: window.__mic }));
ok('Web Speech 探测只读接口：有输出，getUserMedia 与 recognition.start 调用次数均为 0', probe.probe && probe.text.length > 10 && probe.mic.gum === 0 && probe.mic.start === 0, JSON.stringify({ tag: probeBtn, ...probe.probe, mic: probe.mic }));
const br = await p.evaluate(async () => { const r = []; for (const x of document.querySelectorAll('#branch .tabs button[data-b]')) { x.click(); await new Promise(z => setTimeout(z, 50)); r.push({ b: x.dataset.b, sel: x.getAttribute('aria-selected'), on: document.querySelectorAll('#branch .e.on').length, nd: document.querySelectorAll('#branch .nd.on').length, note: (document.getElementById('branchNote') || {}).textContent || '' }); } return r; });
ok('三分支：每个分支按钮点亮各自的连线与节点', br.length === 3 && br.every(x => x.sel === 'true' && x.on > 0 && x.nd > 0), JSON.stringify(br.map(x => x.b + ':' + x.on + '/' + x.nd)));
const imgs = await p.evaluate(async () => { const a = [...document.images]; for (const im of a) { im.loading = 'eager'; } await Promise.all(a.map(im => im.complete ? 0 : new Promise(r => { im.onload = im.onerror = r; setTimeout(r, 8000); }))); return { n: a.length, bad: a.filter(im => !im.naturalWidth).map(im => im.getAttribute('src') ? im.getAttribute('src').slice(0, 60) : im.dataset.img), noAlt: a.filter(im => !im.hasAttribute('alt')).length }; });
ok('页面图片全部加载、都有 alt', imgs.bad.length === 0 && imgs.noAlt === 0, JSON.stringify(imgs));
ok('页面无脚本错误', errs.length === 0, errs.join(' | '));
await p.addScriptTag({ content: AXE }); const ax = await p.evaluate(async () => { const r = await axe.run(document, { resultTypes: ['violations'] }); const c = { critical: 0, serious: 0, moderate: 0, minor: 0 }; r.violations.forEach(v => c[v.impact] = (c[v.impact] || 0) + v.nodes.length); return { c, ids: r.violations.map(v => v.id + ':' + v.nodes.length) }; });
ok('axe 无 critical / serious 违规', ax.c.critical === 0 && ax.c.serious === 0, JSON.stringify(ax));
const neg = await p.evaluate(async () => { const im = document.createElement('input'); im.type = 'checkbox'; document.querySelector('main').appendChild(im); const r = await axe.run(im, { runOnly: ['label'] }); im.remove(); return r.violations.length; });
ok('axe 反向对照：插入无标签复选框会被报出', neg === 1);
const m = await ctx.newPage(); await m.setViewportSize({ width: 390, height: 844 }); await m.goto(BASE + 'index.html'); await m.waitForFunction(() => window.VT);
const mob = await m.evaluate(() => { const bad = [...document.querySelectorAll('main *')].filter(e => { const r = e.getBoundingClientRect(); if (!r.width) return false; let q = e.parentElement; while (q && q !== document.body) { const o = getComputedStyle(q).overflowX; if (o === 'auto' || o === 'scroll') return false; q = q.parentElement; } return r.right > 392; }).slice(0, 5).map(e => e.tagName + '.' + e.className); return { sw: document.documentElement.scrollWidth, bad, form: document.querySelector('#gen').getBoundingClientRect().width }; });
ok('手机 390 px：无横向溢出，表单占满宽度', mob.sw <= 390 && mob.bad.length === 0 && mob.form >= 300, JSON.stringify(mob));
const summary = { checks: checks.length, passed: checks.filter(c => c.pass).length, axe: ax.c, defaultCases: def.n, fullCases: full.n, carCases: carAll.n, p0Full: p0.n, evFull: ev.n, webSpeech: probe.probe ? { recognition: probe.probe.recognition, synthesis: probe.probe.synthesis, voices: probe.probe.voices, micCalls: probe.mic.gum + probe.mic.start } : null };
fs.writeFileSync(OUT, JSON.stringify({ at: new Date().toISOString(), base: BASE, summary, checks, grid, heat: hm, axeIds: ax.ids, probeText: probe.text }, null, 1));
console.log(JSON.stringify(summary)); for (const c of checks) if (!c.pass) console.log('FAIL', c.name, c.info);
await b.close();
