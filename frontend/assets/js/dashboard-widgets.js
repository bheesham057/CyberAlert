/* assets/js/dashboard-widgets.js
   Status ring, 7-day trend chart, recent results filter. Load AFTER main.js. */
(function () {
  'use strict';

  var $ = function (id) { return document.getElementById(id); };
  var BASE = (typeof API_BASE !== 'undefined') ? API_BASE : 'http://127.0.0.1:5000/api';

  /* ---------- 1. STATUS RING (follows the rating text set by main.js) ---------- */
  var RING = {
    'High Risk':          '#ff6378',
    'Needs Attention':    '#ffb454',
    'No Alerts Recorded': '#36d99a'
  };
  function updateRing() {
    var ring = $('scoreRing'), rating = $('securityRating');
    if (!ring || !rating) return;
    var color = RING[rating.textContent.trim()];
    ring.style.stroke = color || '#8292af';
    ring.style.strokeDashoffset = color ? 0 : 175.93;
  }

  /* ---------- 2. 7-DAY TREND CHART (from Flask /api/history) ---------- */
  function bucket(risk) {
    var r = String(risk || '').toLowerCase();
    if (r === 'high') return 'high';
    if (r === 'medium') return 'sus';
    if (r === 'low' || r.indexOf('no obvious') === 0) return 'safe';
    return null;
  }
  function parseDate(s) {
    if (!s) return new Date(NaN);
    return new Date(String(s).replace(' ', 'T'));   // "2026-11-14 10:30:00" works in all browsers
  }
  function drawTrend(scans) {
    var box = $('trendChart'); if (!box) return;
    var days = [], map = {}, now = new Date();
    for (var d = 6; d >= 0; d--) {
      var dt = new Date(now.getFullYear(), now.getMonth(), now.getDate() - d);
      var k = dt.toDateString();
      map[k] = { label: dt.toLocaleDateString('en', { weekday: 'short' }), safe: 0, sus: 0, high: 0 };
      days.push(k);
    }
    var any = false;
    scans.forEach(function (s) {
      var t = parseDate(s.created_at), b = bucket(s.risk_level);
      if (isNaN(t) || !b) return;
      var day = map[new Date(t.getFullYear(), t.getMonth(), t.getDate()).toDateString()];
      if (day) { day[b]++; any = true; }
    });
    var empty = $('trendEmpty');
    box.querySelectorAll('[data-col]').forEach(function (n) { n.remove(); });
    if (empty) empty.style.display = any ? 'none' : '';
    if (!any) return;
    var max = Math.max.apply(null, days.map(function (k) { var v = map[k]; return v.safe + v.sus + v.high; })) || 1;
    days.forEach(function (k) {
      var v = map[k], t = v.safe + v.sus + v.high;
      var seg = function (n, c) { return n ? '<div class="w-full ' + c + '" style="height:' + (n / max * 100) + '%"></div>' : ''; };
      var col = document.createElement('div');
      col.setAttribute('data-col', '');
      col.className = 'flex h-full min-w-0 flex-1 flex-col items-center justify-end gap-1.5';
      col.title = v.label + ': ' + t + ' scans';
      col.innerHTML =
        '<div class="flex w-full max-w-[38px] flex-1 flex-col-reverse items-stretch overflow-hidden rounded-t-md" style="min-height:0">' +
        seg(v.safe, 'bg-[#36d99a]') + seg(v.sus, 'bg-[#ffb454]') + seg(v.high, 'bg-[#ff6378]') + '</div>' +
        '<span class="text-[9px] text-[#8993aa]">' + v.label + '</span>';
      box.appendChild(col);
    });
  }
  function loadTrend() {
    var empty = $('trendEmpty');
    fetch(BASE + '/history')
      .then(function (r) { if (!r.ok) throw new Error('history'); return r.json(); })
      .then(function (data) { drawTrend(data.scans || data.history || []); })
      .catch(function () { if (empty) empty.textContent = 'Unable to load trend data.'; });
  }

  /* ---------- 3. RECENT RESULTS FILTER ---------- */
  var current = 'all';
  function applyFilter() {
    var list = $('recentScans'); if (!list) return;
    var items = list.querySelectorAll('.recent-item'), shown = 0;
    items.forEach(function (item) {
      var b = item.querySelector('.result-badge');
      var ok = current === 'all' || (b && b.classList.contains(current));
      item.style.display = ok ? '' : 'none';
      if (ok) shown++;
    });
    var e = $('recentEmpty');
    if (e) e.classList.toggle('hidden', !(items.length && shown === 0));
  }
  function initTabs() {
    var tabs = $('recentTabs'); if (!tabs) return;
    tabs.addEventListener('click', function (ev) {
      var btn = ev.target.closest('button[data-filter]'); if (!btn) return;
      current = btn.dataset.filter;
      tabs.querySelectorAll('button').forEach(function (b) { b.dataset.active = String(b === btn); });
      applyFilter();
    });
    var list = $('recentScans');
    if (list) new MutationObserver(applyFilter).observe(list, { childList: true });
  }

  /* ---------- INIT ---------- */
  function init() {
    var rating = $('securityRating');
    if (rating) new MutationObserver(updateRing).observe(rating, { childList: true, characterData: true, subtree: true });
    updateRing(); initTabs(); applyFilter(); loadTrend();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();