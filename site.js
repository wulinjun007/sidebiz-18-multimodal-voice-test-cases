/* 方向 18 · 站点交互与动效（无依赖，尊重 prefers-reduced-motion） */
(function(){
'use strict';
var $ = function(s, r){ return (r||document).querySelector(s); }, $$ = function(s, r){ return [].slice.call((r||document).querySelectorAll(s)); };
var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

/* ---------- 顶部导航：目录抽屉、滚动进度、当前章节 ---------- */
function initNav(){
  var btn = $('#menuBtn'), sheet = $('#menuSheet'), nav = $('#nav'), bar = $('#scrollProgress');
  function setMenu(open){
    if (!btn || !sheet) return;
    sheet.hidden = !open; btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    document.body.classList.toggle('menu-open', open);
    if (open) { var first = sheet.querySelector('a'); if (first) first.focus(); }
  }
  if (btn && sheet) {
    btn.addEventListener('click', function(){ setMenu(sheet.hidden); });
    sheet.addEventListener('click', function(e){ if (e.target === sheet || e.target.closest('a')) setMenu(false); });
    document.addEventListener('keydown', function(e){ if (e.key === 'Escape' && !sheet.hidden) { setMenu(false); btn.focus(); } });
  }
  var ticking = false;
  function onScroll(){
    ticking = false;
    var doc = document.documentElement, max = doc.scrollHeight - window.innerHeight;
    var y = window.scrollY || doc.scrollTop || 0, p = max > 0 ? Math.min(1, y / max) : 0;
    if (bar) bar.style.transform = 'scaleX(' + p.toFixed(4) + ')';
    if (nav) nav.classList.toggle('is-scrolled', y > 24);
  }
  window.addEventListener('scroll', function(){ if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });
  onScroll();
  var links = $$('.nav-links a');
  if ('IntersectionObserver' in window && links.length) {
    var map = {}; links.forEach(function(a){ map[a.getAttribute('href').slice(1)] = a; });
    var io = new IntersectionObserver(function(entries){
      entries.forEach(function(en){
        if (!en.isIntersecting) return;
        links.forEach(function(a){ a.classList.remove('is-active'); a.removeAttribute('aria-current'); });
        var a = map[en.target.id];
        if (a) { a.classList.add('is-active'); a.setAttribute('aria-current', 'true'); }
      });
    }, { rootMargin: '-45% 0px -50% 0px', threshold: 0 });
    Object.keys(map).forEach(function(id){ var s = document.getElementById(id); if (s) io.observe(s); });
  }
}

/* ---------- 滚动出现动效（带错峰） ---------- */
function initReveal(){
  var els = $$('[data-reveal]');
  if (!els.length) return;
  if (reduce || !('IntersectionObserver' in window)) { els.forEach(function(el){ el.classList.add('in'); }); return; }
  els.forEach(function(el){
    var sibs = el.parentElement ? $$('[data-reveal]', el.parentElement).filter(function(x){ return x.parentElement === el.parentElement; }) : [el];
    var i = sibs.indexOf(el);
    if (i > 0) el.style.setProperty('--d', Math.min(i, 5) * 70 + 'ms');
  });
  var io = new IntersectionObserver(function(entries){
    entries.forEach(function(en){ if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); } });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
  els.forEach(function(el){ io.observe(el); });
}

/* ---------- 主视觉：三段波形的“无人说话”监听示意 ---------- */
function initHeroWave(){
  var canvas = $('#heroWave'); if (!canvas) return;
  var ctx = canvas.getContext && canvas.getContext('2d'); if (!ctx) return;
  var dpr = Math.min(2, window.devicePixelRatio || 1);
  var lanes = [
    { key: '静音 5 分钟', color: '#2997ff', amp: 0.10 },
    { key: '纯路噪', color: '#ff9f0a', amp: 0.46 },
    { key: '合成嘈杂', color: '#ff375f', amp: 0.62 }
  ];
  var N = 200, waves = [];
  function rng(seed){ return function(){ seed |= 0; seed = seed + 0x6D2B79F5 | 0; var t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  function makeWave(seed, rough){
    var r = rng(seed), a = [], v = 0;
    for (var i = 0; i < N; i++){ var n = r() * 2 - 1; v = v * 0.55 + n * (rough ? 0.95 : 0.35); a.push(v); }
    return a;
  }
  waves = [makeWave(11, false), makeWave(23, true), makeWave(47, true)];
  function size(){
    var r = canvas.getBoundingClientRect(); if (!r.width) return false;
    var W = Math.max(280, Math.round(r.width * dpr)), H = Math.max(140, Math.round(r.height * dpr));
    if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }
    return true;
  }
  function draw(ts){
    if (!size()) return;
    var W = canvas.width, H = canvas.height, x0 = 16 * dpr, x1 = W - 16 * dpr, laneH = H / 3;
    ctx.clearRect(0, 0, W, H);
    for (var li = 0; li < 3; li++) {
      var lane = lanes[li], cy = laneH * li + laneH / 2 + 4 * dpr;
      ctx.fillStyle = 'rgba(255,255,255,.02)';
      ctx.fillRect(0, laneH * li, W, laneH);
      ctx.strokeStyle = 'rgba(255,255,255,.07)'; ctx.lineWidth = 1 * dpr;
      ctx.beginPath(); ctx.moveTo(x0, cy); ctx.lineTo(x1, cy); ctx.stroke();
      // lane label
      ctx.fillStyle = 'rgba(255,255,255,.55)';
      ctx.font = (11.5 * dpr) + 'px -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif';
      ctx.textBaseline = 'top';
      ctx.fillText(lane.key, x0 + 2 * dpr, laneH * li + 12 * dpr);
      // waveform
      ctx.beginPath();
      for (var i = 0; i < N; i++) {
        var u = i / (N - 1), x = x0 + u * (x1 - x0), y;
        if (li === 0) {
          y = Math.sin(u * 19 + ts * 0.00045) * 0.055 + Math.sin(u * 6.2 - ts * 0.0003) * 0.04;
        } else {
          var shift = Math.floor(ts * 0.000011 * (li === 1 ? 85 : 120));
          var wv = waves[li][(i + shift + N) % N];
          var env = 0.5 + 0.5 * Math.pow(Math.sin(u * Math.PI), 0.6);
          y = wv * env * lane.amp;
        }
        var py = cy + y * laneH * 0.62;
        if (i === 0) ctx.moveTo(x, py); else ctx.lineTo(x, py);
      }
      ctx.strokeStyle = lane.color; ctx.lineWidth = 1.7 * dpr; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.stroke();
    }
    // playhead
    var ph = x0 + (((ts * 0.000075) % 1) * (x1 - x0));
    var grd = ctx.createLinearGradient(0, 0, 0, H);
    grd.addColorStop(0, 'rgba(255,255,255,.55)'); grd.addColorStop(1, 'rgba(255,255,255,.05)');
    ctx.strokeStyle = grd; ctx.lineWidth = 1 * dpr;
    ctx.beginPath(); ctx.moveTo(ph, 8 * dpr); ctx.lineTo(ph, H - 8 * dpr); ctx.stroke();
    ctx.fillStyle = '#ffffff';
    ctx.beginPath(); ctx.arc(ph, 8 * dpr, 2.4 * dpr, 0, Math.PI * 2); ctx.fill();
  }
  if (reduce) { draw(1200); window.addEventListener('resize', function(){ draw(1200); }); return; }
  var running = false, visible = true, raf = 0;
  function loop(ts){
    if (!running) return;
    if (visible && !document.hidden) draw(ts);
    raf = requestAnimationFrame(loop);
  }
  function start(){ if (!running) { running = true; raf = requestAnimationFrame(loop); } }
  function stop(){ running = false; cancelAnimationFrame(raf); }
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function(es){ visible = es[0].isIntersecting; if (visible) start(); }, { threshold: 0.02 }).observe(canvas);
  } else { start(); }
  document.addEventListener('visibilitychange', function(){ if (!document.hidden && visible) start(); });
  window.addEventListener('resize', function(){ draw(performance.now()); });
  draw(1200);
}

/* ---------- 听力图：英文 / 中文切换 ---------- */
function initAudiogram(){
  var img = $('#audiogramImg'); if (!img) return;
  var btns = $$('.lang-toggle button');
  btns.forEach(function(b){
    b.addEventListener('click', function(){
      var lang = b.dataset.lang === 'zh' ? 'zh' : 'en';
      img.src = img.dataset[lang];
      btns.forEach(function(x){ x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
    });
  });
}

/* ---------- 全球坐标：按类别筛选 ---------- */
function initGlobalFilter(){
  var btns = $$('.filter-btn'); if (!btns.length) return;
  var cards = $$('#refGrid [data-cat]');
  btns.forEach(function(b){
    b.addEventListener('click', function(){
      var cat = b.dataset.cat;
      btns.forEach(function(x){ x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
      cards.forEach(function(c){
        var show = cat === 'all' || c.dataset.cat === cat;
        c.classList.toggle('is-hidden', !show);
        if (show) c.classList.add('in');
      });
    });
  });
}

/* ---------- 图片兜底：data-img 由 app.js 注入；若缺失则隐藏 -------- */
function initMisc(){
  // 目录抽屉中的锚点被点击后，允许默认跳转并收起（防止 hash 跳转后 body 仍锁滚动）
  window.addEventListener('hashchange', function(){ document.body.classList.remove('menu-open'); var s = $('#menuSheet'); if (s) s.hidden = true; var b = $('#menuBtn'); if (b) b.setAttribute('aria-expanded', 'false'); });
}

initNav(); initReveal(); initHeroWave(); initAudiogram(); initGlobalFilter(); initMisc();
})();
