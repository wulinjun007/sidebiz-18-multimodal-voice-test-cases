/* 方向 18 · 多模态语音 + 屏幕异常用例生成器（纯前端，无依赖） */
(function(){
'use strict';
var C = window.CASES, $ = function(s, r){ return (r||document).querySelector(s); }, $$ = function(s, r){ return [].slice.call((r||document).querySelectorAll(s)); };
var esc = function(s){ return String(s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); };
var MODN = {}; C.mods.forEach(function(m){ MODN[m.id] = m.name; });
var EXTRA = { touch: '可在{screen}上点按完成、撤销或改正', gesture: '挥手等取消手势被识别为「取消」，不触发其他操作', gaze: '视线落点只用于确认对象，不作为执行的唯一依据' };
var PRI_ORDER = { P0: 0, P1: 1, P2: 2 };
function fill(t, sc){ return String(t).replace(/\{(\w+)\}/g, function(_, k){ return ({ task: sc.task, task2: sc.task2, screen: sc.screen, ctx: sc.ctx, env: C.env[sc.id], ctx2: C.ctx2[sc.id], half: C.half[sc.id], over: C.over[sc.id] })[k] || ''; }); }
function combos(mods, scene){
  var na = C.na[scene] || [], extra = mods.filter(function(m){ return m !== 'voice' && na.indexOf(m) < 0; });
  return [['voice']].concat(extra.map(function(m){ return ['voice', m]; }));
}
function state(){
  return { scenes: $$('input[name=scene]:checked').map(function(x){ return x.value; }), mods: ['voice'].concat($$('input[name=mod]:checked').map(function(x){ return x.value; })),
    anoms: $$('input[name=anom]:checked').map(function(x){ return x.value; }), pri: ($('input[name=pri]:checked')||{}).value || 'all', onlyEv: $('#onlyEv').checked };
}
function generate(S){
  var out = [];
  C.scenes.filter(function(s){ return S.scenes.indexOf(s.id) >= 0; }).forEach(function(sc){
    combos(S.mods, sc.id).forEach(function(cb){
      C.anomalies.filter(function(a){ return S.anoms.indexOf(a.id) >= 0; }).forEach(function(a){
        if (a.id === 'driving' && sc.id !== 'car') return;
        if (a.id === 'conflict' && cb.length < 2) return;
        a.variants.forEach(function(v, vi){
          if (a.id === 'conflict' && vi === 0 && cb.indexOf('touch') < 0) return;
          if (a.id === 'conflict' && vi === 1 && cb.indexOf('gesture') < 0 && cb.indexOf('gaze') < 0) return;
          var pri = v.pri; if (sc.id === 'car' && pri === 'P2') pri = 'P1';
          var exp = v.expect.map(function(e){ return fill(e[1], sc); });
          cb.slice(1).forEach(function(m){ if (EXTRA[m] && a.id !== 'conflict' && a.id !== 'falsewake') exp.push(fill(EXTRA[m], sc)); });
          out.push({ id: [sc.id, a.id, cb.join('+'), vi + 1].join('-'), scene: sc.name, sceneId: sc.id, combo: cb.map(function(m){ return MODN[m]; }).join('+'), comboId: cb.join('+'), anomaly: a.name, anomalyId: a.id, title: v.name,
            pre: fill(v.pre, sc), steps: v.steps.map(function(s){ return fill(s, sc); }), expect: exp, judge: fill(v.judge, sc), priority: pri, basis: C.src[v.basis], basisId: v.basis, evidence: v.ev || '' });
        });
      });
    });
  });
  if (S.pri !== 'all') out = out.filter(function(c){ return c.priority === S.pri; });
  if (S.onlyEv) out = out.filter(function(c){ return c.basisId !== '推断'; });
  out.sort(function(a, b){ return PRI_ORDER[a.priority] - PRI_ORDER[b.priority] || a.id.localeCompare(b.id); });
  return out;
}
var COMBO_COLS = [['voice'], ['voice', 'touch'], ['voice', 'gesture'], ['voice', 'gaze']];
function heat(cases, S){
  var W = 132, CW = 118, RH = 40, top = 68, rows = C.anomalies, cols = COMBO_COLS.map(function(c){ return c.join('+'); });
  var w = W + CW * cols.length + 22, h = top + RH * rows.length + 88, max = 1, M = {};
  cases.forEach(function(c){ var k = c.anomalyId + '|' + c.comboId; M[k] = M[k] || { n: 0, ev: 0, ref: 0 }; M[k].n++; if (c.basisId === '实测') M[k].ev++; if (c.basisId === '引用') M[k].ref++; max = Math.max(max, M[k].n); });
  var o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + w + ' ' + h + '" role="img" aria-label="覆盖热力图：' + rows.length + ' 类异常 × ' + cols.length + ' 种模态组合，共 ' + cases.length + ' 条用例" class="heat">'];
  o.push('<defs><linearGradient id="heatBg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#fafafc"/></linearGradient></defs><rect width="' + w + '" height="' + h + '" rx="18" fill="url(#heatBg)"/>');
  cols.forEach(function(c, j){
    var label = c.split('+').map(function(m){ return MODN[m]; }).join('+');
    o.push('<text x="' + (W + CW * j + CW / 2) + '" y="' + (top - 24) + '" text-anchor="middle" font-size="12.5" font-weight="600" fill="#6e6e73">' + esc(label) + '</text>');
  });
  rows.forEach(function(a, i){
    var y = top + RH * i;
    o.push('<text x="' + (W - 14) + '" y="' + (y + 25) + '" text-anchor="end" font-size="13" fill="#1d1d1f">' + esc(a.name) + '</text>');
    cols.forEach(function(c, j){
      var m = M[a.id + '|' + c], x = W + CW * j;
      if (!m){ o.push('<text x="' + (x + CW / 2) + '" y="' + (y + 25) + '" text-anchor="middle" font-size="12" fill="#a1a1a6">—</text>'); return; }
      var t = m.n / max;
      o.push('<rect x="' + (x + 4) + '" y="' + (y + 4) + '" width="' + (CW - 8) + '" height="' + (RH - 8) + '" rx="10" fill="rgba(29,29,31,' + (0.035 + 0.11 * t).toFixed(3) + ')"/>');
      var cx = x + 23, cy = y + RH / 2;
      if (m.ev) o.push('<circle cx="' + cx + '" cy="' + cy + '" r="6" fill="none" stroke="#e0352b" stroke-width="2"><title>含本页实测依据</title></circle>');
      else if (m.ref) o.push('<path d="M' + cx + ' ' + (cy - 7) + 'L' + (cx + 7) + ' ' + (cy + 5) + 'L' + (cx - 7) + ' ' + (cy + 5) + 'Z" fill="none" stroke="#1d1d1f" stroke-width="1.8"><title>引用方向 16</title></path>');
      else o.push('<path d="M' + (cx - 5) + ' ' + (cy - 5) + 'L' + (cx + 5) + ' ' + (cy + 5) + 'M' + (cx + 5) + ' ' + (cy - 5) + 'L' + (cx - 5) + ' ' + (cy + 5) + '" stroke="#1f4fd1" stroke-width="2" fill="none"><title>仅经验推断</title></path>');
      o.push('<text x="' + (x + CW - 16) + '" y="' + (y + 25) + '" text-anchor="end" font-size="14" font-weight="700" font-family="monospace" fill="#1d1d1f">' + m.n + '</text>');
    });
  });
  var ly = top + RH * rows.length + 34;
  o.push('<circle cx="' + (W + 9) + '" cy="' + (ly - 4) + '" r="6" fill="none" stroke="#e0352b" stroke-width="2"/><text x="' + (W + 22) + '" y="' + ly + '" font-size="12" fill="#424245">含本页实测依据</text>');
  o.push('<path d="M' + (W + 140) + ' ' + (ly - 11) + 'L' + (W + 147) + ' ' + (ly + 1) + 'L' + (W + 133) + ' ' + (ly + 1) + 'Z" fill="none" stroke="#1d1d1f" stroke-width="1.8"/><text x="' + (W + 155) + '" y="' + ly + '" font-size="12" fill="#424245">引用方向 16</text>');
  o.push('<path d="M' + (W + 250) + ' ' + (ly - 9) + 'l10 10m0 -10l-10 10" stroke="#1f4fd1" stroke-width="2" fill="none"/><text x="' + (W + 268) + '" y="' + ly + '" font-size="12" fill="#424245">仅经验推断</text>');
  o.push('<text x="' + W + '" y="' + (ly + 28) + '" font-size="11.5" fill="#6e6e73">数字 = 用例条数（所选场景合计）· — = 该组合下没有这类用例 · 红圈 / 三角 / 蓝叉标出依据</text>');
  o.push('</svg>'); return o.join('');
}
var FIELDS = [['id', '用例 ID'], ['scene', '场景'], ['combo', '模态组合'], ['anomaly', '异常类型'], ['title', '用例'], ['pre', '前置条件'], ['steps', '步骤'], ['expect', '预期反馈'], ['judge', '判定标准'], ['priority', '优先级'], ['basis', '依据'], ['evidence', '证据']];
function csv(cases){
  var q = function(v){ v = Array.isArray(v) ? v.map(function(x, i){ return (i + 1) + '. ' + x; }).join('\n') : String(v); return '"' + v.replace(/"/g, '""') + '"'; };
  return '\ufeff' + [FIELDS.map(function(f){ return q(f[1]); }).join(',')].concat(cases.map(function(c){ return FIELDS.map(function(f){ return q(c[f[0]]); }).join(','); })).join('\r\n');
}
function json(cases, S){ return JSON.stringify({ generated: new Date().toISOString(), selection: S, fields: FIELDS, count: cases.length, cases: cases, note: '用例由模板生成；依据为「经验推断」的条目需按项目验证；不代表任何公司内部规范或行业标准。' }, null, 2); }
var LIMIT = 30, showAll = false, CUR = [], CS = null;
function render(){
  var S = state(); CS = S; CUR = generate(S);
  var cnt = { P0: 0, P1: 0, P2: 0 }, bas = {}; CUR.forEach(function(c){ cnt[c.priority]++; bas[c.basisId] = (bas[c.basisId] || 0) + 1; });
  $('#sum').textContent = '共 ' + CUR.length + ' 条 · P0 ' + cnt.P0 + ' · P1 ' + cnt.P1 + ' · P2 ' + cnt.P2 + ' ｜ 依据：实测 ' + (bas['实测'] || 0) + ' · 引用 ' + (bas['引用'] || 0) + ' · 推断 ' + (bas['推断'] || 0);
  $('#heat').innerHTML = heat(CUR, S);
  var list = showAll ? CUR : CUR.slice(0, LIMIT);
  $('#cases').innerHTML = list.length ? list.map(function(c){
    return '<article class="case p-' + c.priority + '"><header class="case-head"><span class="pri">' + c.priority + '</span><div class="case-titles"><h4>' + esc(c.anomaly) + ' · ' + esc(c.title) + '</h4><code>' + esc(c.id) + '</code></div><span class="case-meta">' + esc(c.scene) + ' / ' + esc(c.combo) + '</span></header>' +
      '<dl class="case-grid"><dt>前置</dt><dd>' + esc(c.pre) + '</dd><dt>步骤</dt><dd><ol>' + c.steps.map(function(s){ return '<li>' + esc(s) + '</li>'; }).join('') + '</ol></dd><dt>预期</dt><dd><ul class="expect">' + c.expect.map(function(s){ return '<li>' + esc(s) + '</li>'; }).join('') + '</ul></dd><dt>判定</dt><dd class="judge">' + esc(c.judge) + '</dd><dt>依据</dt><dd class="basis b-' + c.basisId + '"><span class="basis-badge">' + esc(c.basisId) + '</span>' + esc(c.basis) + (c.evidence ? '<span class="evi">' + esc(c.evidence) + '</span>' : '') + '</dd></dl></article>';
  }).join('') : '<div class="empty"><b>没有符合条件的用例</b><span>至少选一个场景和一种异常。</span></div>';
  $('#more').hidden = CUR.length <= LIMIT; $('#more').textContent = showAll ? '只看前 ' + LIMIT + ' 条' : '显示全部 ' + CUR.length + ' 条';
}
function dl(name, text, type){ var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type: type })); a.download = name; document.body.appendChild(a); a.click(); setTimeout(function(){ URL.revokeObjectURL(a.href); a.remove(); }, 500); }
function bind(){
  $$('#gen input').forEach(function(x){ x.addEventListener('change', function(){ showAll = false; render(); }); });
  $('#more').addEventListener('click', function(){ showAll = !showAll; render(); });
  $('#allAnom').addEventListener('click', function(){ var on = $$('input[name=anom]').some(function(x){ return !x.checked; }); $$('input[name=anom]').forEach(function(x){ x.checked = on; }); render(); });
  $('#dlCsv').addEventListener('click', function(){ dl('voice-screen-cases-' + CS.scenes.join('-') + '.csv', csv(CUR), 'text/csv;charset=utf-8'); });
  $('#dlJson').addEventListener('click', function(){ dl('voice-screen-cases-' + CS.scenes.join('-') + '.json', json(CUR, CS), 'application/json'); });
  $('#probe').addEventListener('click', function(){
    var SR = window.SpeechRecognition || window.webkitSpeechRecognition, syn = window.speechSynthesis, v = syn ? syn.getVoices() : [];
    var lines = ['SpeechRecognition：' + (SR ? '浏览器提供了接口（是否可用还取决于麦克风权限和浏览器的识别服务；本页不会开启麦克风）' : '本浏览器没有这个接口'), 'speechSynthesis：' + (syn ? '有接口，当前可用声音 ' + v.length + ' 个' + (v.length ? '（如 ' + v.slice(0, 3).map(function(x){ return x.name; }).join('、') + '）' : '') : '没有接口')];
    $('#probeOut').textContent = lines.join('\n'); window.VT.probe = { recognition: !!SR, synthesis: !!syn, voices: v.length };
  });
}
var bn = function(){
  var root = $('#branch'); if (!root) return; var NOTE = window.BRANCH_NOTE || {}, btns = $$('.tabs button[data-b]', root), cur = 'n', timer = null;
  function show(b){ cur = b; btns.forEach(function(x){ var on = x.dataset.b === b; x.classList.toggle('on', on); x.setAttribute('aria-selected', on ? 'true' : 'false'); });
    $$('.e', root).forEach(function(e){ e.classList.toggle('on', e.classList.contains(b)); }); $$('.nd', root).forEach(function(n){ var k = n.dataset.n; n.classList.toggle('on', $$('.e.' + b, root).some(function(e){ return e.dataset.a === k || e.dataset.b === k; })); }); $('#branchNote').textContent = NOTE[b] || ''; }
  btns.forEach(function(x){ x.addEventListener('click', function(){ show(x.dataset.b); }); });
  $('#stepBtn').addEventListener('click', function(){ var es = $$('.e.' + cur, root), i = 0; clearInterval(timer); $$('.e', root).forEach(function(e){ e.classList.remove('on'); }); timer = setInterval(function(){ if (i >= es.length) return clearInterval(timer); es[i++].classList.add('on'); }, 450); });
  show('n');
};
$$('img[data-img]').forEach(function(im){ var d = (window.IMG || {})[im.dataset.img]; if (d) im.src = d; });
window.VT = { generate: generate, state: state, csv: csv, json: json, render: render, current: function(){ return CUR; }, combos: combos };
bind(); bn(); render();
})();
