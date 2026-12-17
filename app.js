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
  var W = 150, CW = 108, RH = 30, top = 52, cols = COMBO_COLS.map(function(c){ return c.join('+'); }), rows = C.anomalies;
  var w = W + CW * cols.length + 20, h = top + RH * rows.length + 46, max = 1, M = {};
  cases.forEach(function(c){ var k = c.anomalyId + '|' + c.comboId; M[k] = M[k] || { n: 0, ev: 0, ref: 0 }; M[k].n++; if (c.basisId === '实测') M[k].ev++; if (c.basisId === '引用') M[k].ref++; max = Math.max(max, M[k].n); });
  var o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + w + ' ' + h + '" role="img" aria-label="覆盖热力图：' + rows.length + ' 类异常 × ' + cols.length + ' 种模态组合，共 ' + cases.length + ' 条用例" class="heat">'];
  o.push('<defs><pattern id="g5" width="10" height="10" patternUnits="userSpaceOnUse"><path d="M10 0H0V10" fill="none" stroke="#e3e6ea" stroke-width=".6"/></pattern></defs><rect width="' + w + '" height="' + h + '" fill="#fff"/><rect x="' + W + '" y="' + top + '" width="' + CW * cols.length + '" height="' + RH * rows.length + '" fill="url(#g5)"/>');
  cols.forEach(function(c, j){ o.push('<text x="' + (W + CW * j + CW / 2) + '" y="' + (top - 22) + '" text-anchor="middle" font-size="12" font-weight="700">' + esc(c.split('+').map(function(m){ return MODN[m]; }).join('+')) + '</text>'); });
  rows.forEach(function(a, i){
    var y = top + RH * i;
    o.push('<text x="' + (W - 10) + '" y="' + (y + 19) + '" text-anchor="end" font-size="12.5">' + esc(a.name) + '</text><line x1="' + W + '" y1="' + y + '" x2="' + (W + CW * cols.length) + '" y2="' + y + '" stroke="#9aa3ad" stroke-width=".8"/>');
    cols.forEach(function(c, j){
      var m = M[a.id + '|' + c], x = W + CW * j;
      if (!m){ o.push('<text x="' + (x + CW / 2) + '" y="' + (y + 19) + '" text-anchor="middle" font-size="11" fill="#9aa3ad">—</text>'); return; }
      var t = m.n / max; o.push('<rect x="' + (x + 3) + '" y="' + (y + 3) + '" width="' + (CW - 6) + '" height="' + (RH - 6) + '" fill="rgba(208,32,32,' + (0.08 + 0.5 * t).toFixed(2) + ')"/>');
      var cx = x + 22, cy = y + RH / 2;
      if (m.ev) o.push('<circle cx="' + cx + '" cy="' + cy + '" r="6" fill="none" stroke="#d02020" stroke-width="2"><title>含本页实测依据</title></circle>');
      else if (m.ref) o.push('<path d="M' + cx + ' ' + (cy - 7) + 'L' + (cx + 7) + ' ' + (cy + 5) + 'L' + (cx - 7) + ' ' + (cy + 5) + 'Z" fill="none" stroke="#111" stroke-width="1.8"><title>引用方向 16</title></path>');
      else o.push('<path d="M' + (cx - 5) + ' ' + (cy - 5) + 'L' + (cx + 5) + ' ' + (cy + 5) + 'M' + (cx + 5) + ' ' + (cy - 5) + 'L' + (cx - 5) + ' ' + (cy + 5) + '" stroke="#1f4fd1" stroke-width="2"><title>仅经验推断</title></path>');
      o.push('<text x="' + (x + CW - 14) + '" y="' + (y + 20) + '" text-anchor="end" font-size="13" font-weight="700" font-family="monospace">' + m.n + '</text>');
    });
  });
  o.push('<line x1="' + W + '" y1="' + (top + RH * rows.length) + '" x2="' + (W + CW * cols.length) + '" y2="' + (top + RH * rows.length) + '" stroke="#111"/><line x1="' + W + '" y1="' + top + '" x2="' + W + '" y2="' + (top + RH * rows.length) + '" stroke="#111"/>');
  var ly = top + RH * rows.length + 28;
  o.push('<circle cx="' + (W + 8) + '" cy="' + (ly - 4) + '" r="6" fill="none" stroke="#d02020" stroke-width="2"/><text x="' + (W + 20) + '" y="' + ly + '" font-size="12">含本页实测依据</text>');
  o.push('<path d="M' + (W + 140) + ' ' + (ly - 11) + 'L' + (W + 147) + ' ' + (ly + 1) + 'L' + (W + 133) + ' ' + (ly + 1) + 'Z" fill="none" stroke="#111" stroke-width="1.8"/><text x="' + (W + 154) + '" y="' + ly + '" font-size="12">引用方向 16</text>');
  o.push('<path d="M' + (W + 245) + ' ' + (ly - 9) + 'l10 10m0 -10l-10 10" stroke="#1f4fd1" stroke-width="2"/><text x="' + (W + 262) + '" y="' + ly + '" font-size="12">仅经验推断</text><text x="' + (W + 360) + '" y="' + ly + '" font-size="12" fill="#555">数字 = 用例条数（所选场景合计）</text>');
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
  $('#sum').textContent = '共 ' + CUR.length + ' 条：P0 ' + cnt.P0 + ' · P1 ' + cnt.P1 + ' · P2 ' + cnt.P2 + '｜依据：实测 ' + (bas['实测'] || 0) + ' · 引用 ' + (bas['引用'] || 0) + ' · 推断 ' + (bas['推断'] || 0);
  $('#heat').innerHTML = heat(CUR, S);
  var list = showAll ? CUR : CUR.slice(0, LIMIT);
  $('#cases').innerHTML = list.length ? list.map(function(c){
    return '<article class="case p-' + c.priority + '"><header><span class="pri">' + c.priority + '</span><code>' + esc(c.id) + '</code><b>' + esc(c.anomaly) + ' · ' + esc(c.title) + '</b><span class="tagx">' + esc(c.scene) + ' / ' + esc(c.combo) + '</span></header>' +
      '<dl><dt>前置</dt><dd>' + esc(c.pre) + '</dd><dt>步骤</dt><dd><ol>' + c.steps.map(function(s){ return '<li>' + esc(s) + '</li>'; }).join('') + '</ol></dd><dt>预期</dt><dd><ul>' + c.expect.map(function(s){ return '<li>' + esc(s) + '</li>'; }).join('') + '</ul></dd><dt>判定</dt><dd>' + esc(c.judge) + '</dd><dt>依据</dt><dd class="b-' + c.basisId + '">' + esc(c.basis) + (c.evidence ? '：' + esc(c.evidence) : '') + '</dd></dl></article>';
  }).join('') : '<p class="empty">没有符合条件的用例：至少选一个场景和一种异常。</p>';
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
