/*
 * Thermite kiosk overlay  (content script: classic script, isolated world, DOM only)
 *
 *   a. anti burn-in pixel shift on viewport-sized pages
 *   b. an occasional fly-by (company logo, or a holiday character)
 *   c. holiday decoration on the screen EDGES only
 *
 * Everything is driven by ONE self-rescheduling timer ("beat").  Between beats nothing
 * runs: no requestAnimationFrame, no canvas, no infinite CSS animations.  Motion uses
 * transform/opacity only and exists only while something is actually moving.
 *
 * Test overrides (page URL query or localStorage; real deployments use none):
 *   thermiteTheme=<name|none>      force a theme from the table below
 *   thermiteDate=YYYY-MM-DD        pretend it is this date in the configured timezone
 *   thermiteFlyby=now|<flyby name> fly-by a few seconds after load
 *   thermiteDemo=1                 fast cycle: themes, decor, shifts and fly-bys in seconds
 */
(function () {
  'use strict';

  var config = window.ThermiteKioskConfig;
  if (!config.overlayEnabled) return;

  /* =====================================================================================
   * 1. HOLIDAY TABLE  - edit me.  First matching row wins.
   *
   *    when   { range: ['MM-DD', 'MM-DD'] }            inclusive, may wrap the new year
   *           { easter: [-1, 1] }                      days relative to Easter Sunday
   *           { nthWeekday: [month, weekday, nth],     weekday 0 = Sunday ... 4 = Thursday
   *             span: [0, 1] }                         days relative to that day
   *    edge   28 px tiles in assets/: top, bottom (repeat along x), side (repeats along y,
   *           mirrored on the right).  sideFlow 'down' | 'up' is the way side tiles creep.
   *    corner art drawn for the top-left corner.  at: 'diagonal' = two opposite corners,
   *           swapped every cycle (art is mirrored);  'top' = both top corners (upright art).
   *    flyby  names from FLYBYS below; one is picked at random each time.
   *    accent / greeting are used by waiting.html.
   * ===================================================================================== */
  var THEMES = [
    { name: 'newyear', label: 'New Year', greeting: 'Happy New Year', accent: '#f2c94c',
      when: { range: ['12-31', '01-02'] },
      edge: { top: 'edge-confetti.svg', bottom: 'edge-sparkle.svg' },
      corner: { art: 'corner-burst.svg', at: 'diagonal' },
      flyby: ['fireworks'] },

    { name: 'valentine', label: "Valentine's Day", greeting: "Happy Valentine's Day", accent: '#ff86ac',
      when: { range: ['02-14', '02-14'] },
      edge: { top: 'edge-hearts.svg', bottom: 'edge-heartrow.svg', side: 'side-hearts.svg', sideFlow: 'up' },
      corner: { art: 'corner-hearts.svg', at: 'top' },
      flyby: ['heart'] },

    { name: 'stpatrick', label: "St. Patrick's Day", greeting: "Happy St. Patrick's Day", accent: '#49bd69',
      when: { range: ['03-17', '03-17'] },
      edge: { top: 'edge-shamrocks.svg', bottom: 'edge-clover.svg' },
      corner: { art: 'corner-shamrock.svg', at: 'diagonal' },
      flyby: ['shamrock'] },

    { name: 'easter', label: 'Easter', greeting: 'Happy Easter', accent: '#c5b3f4',
      when: { easter: [-1, 1] },
      edge: { top: 'edge-bunting-pastel.svg', bottom: 'edge-grass-eggs.svg' },
      corner: { art: 'corner-flowers.svg', at: 'diagonal' },
      flyby: ['bunny'] },

    { name: 'july4', label: 'Independence Day', greeting: 'Happy Independence Day', accent: '#6f97f2',
      when: { range: ['07-01', '07-04'] },
      edge: { top: 'edge-bunting-usa.svg', bottom: 'edge-stars-usa.svg' },
      corner: { art: 'corner-stars.svg', at: 'top' },
      flyby: ['fireworksUSA'] },

    { name: 'halloween', label: 'Halloween', greeting: 'Happy Halloween', accent: '#ff8a1f',
      when: { range: ['10-24', '10-31'] },
      edge: { top: 'edge-spiders.svg', bottom: 'edge-pumpkins.svg' },
      corner: { art: 'corner-cobweb.svg', at: 'diagonal' },
      flyby: ['ghost', 'bat'] },

    { name: 'thanksgiving', label: 'Thanksgiving', greeting: 'Happy Thanksgiving', accent: '#ee7a2b',
      when: { nthWeekday: [11, 4, 4], span: [0, 1] },          // 4th Thursday of November + Friday
      edge: { top: 'edge-leaves.svg', bottom: 'edge-harvest.svg', side: 'side-leaves.svg', sideFlow: 'down' },
      corner: { art: 'corner-leaves.svg', at: 'diagonal' },
      flyby: ['turkey'] },

    { name: 'winter', label: 'Christmas / Winter', greeting: 'Happy Holidays', accent: '#3fd17a',
      aliases: ['christmas', 'xmas'],
      when: { range: ['12-01', '12-26'] },
      edge: { top: 'edge-lights.svg', bottom: 'edge-snowdrift.svg', side: 'side-snow.svg', sideFlow: 'down' },
      corner: { art: 'corner-holly.svg', at: 'diagonal' },
      flyby: ['santa'] }
  ];

  /* Fly-bys used when no holiday is active. */
  var DEFAULT_FLYBYS = ['logo'];

  /* =====================================================================================
   * 2. FLY-BY CATALOGUE.  Sizes are px on a 1080-line screen and scale with the viewport.
   *    Art faces RIGHT and is mirrored when it travels left (dir: 'ltr' pins the direction,
   *    e.g. the logo, which must never be mirrored).
   *      glide      crosses in a lane (fractions of screen height); optional climb/bob/etc.
   *      ground     walks along the bottom edge
   *      fireworks  a few slow, translucent bursts in the upper part of the screen
   * ===================================================================================== */
  var FLYBYS = {
    // Choose the logo variant for the background it crosses.
    logo:         { type: 'glide', art: { dark: config.flybyLogoDark, light: config.flybyLogoLight }, width: 600,
                    sec: [10, 12], lane: [0.30, 0.60], climb: 0.14, dir: 'ltr', bob: 5, opacity: 0.94 },
    santa:        { type: 'glide', art: 'fly-santa.svg', width: 540, sec: [10, 12], lane: [0.22, 0.50],
                    climb: 0.12, tilt: -5, bob: 7 },
    heart:        { type: 'glide', art: 'fly-heart.svg', width: 250, sec: [9, 11], lane: [0.12, 0.60], bob: 22 },
    shamrock:     { type: 'glide', art: 'fly-shamrock.svg', width: 150, sec: [9, 11], lane: [0.12, 0.60], bob: 16, spin: 1 },
    ghost:        { type: 'glide', art: 'fly-ghost.svg', width: 140, sec: [10, 12], lane: [0.12, 0.60], bob: 24, sway: 6, opacity: 0.84 },
    bat:          { type: 'glide', art: 'fly-bat.svg', width: 220, sec: [7, 9], lane: [0.08, 0.50], bob: 32, flap: true },
    bunny:        { type: 'ground', art: 'fly-bunny.svg', width: 140, sec: [9, 11], hop: 54 },
    turkey:       { type: 'ground', art: 'fly-turkey.svg', width: 170, sec: [10, 12], waddle: 4 },
    fireworks:    { type: 'fireworks', arts: ['fly-burst-gold.svg', 'fly-burst-silver.svg', 'fly-burst-blue.svg', 'fly-burst-gold.svg'] },
    fireworksUSA: { type: 'fireworks', arts: ['fly-burst-red.svg', 'fly-burst-silver.svg', 'fly-burst-blue.svg', 'fly-burst-red.svg'] }
  };

  /* =====================================================================================
   * 3. TIMINGS (seconds).  DEMO_TIMING is what thermiteDemo=1 swaps in.
   * ===================================================================================== */
  var TIMING = {
    beatSec: 15,                         // the one timer; everything else is checked on a beat
    shiftMinSec: 240, shiftMaxSec: 360,  // pixel shift every 4-6 min
    shiftMaxPx: 4,                       // offsets 0..4 px in x and y, 1 px per step
    flybyMinSec: 1200, flybyMaxSec: 2400,// fly-by every 20-40 min
    decorOnSec: 600, decorOffSec: 120,   // edge decor: 10 min shown, 2 min rested
    decorStepSec: 45,                    // while shown, garlands creep every 45 s ...
    decorGlideSec: 8,                    // ... taking 8 s ...
    decorStepPx: 34,                     // ... to move this far along the edge
    themeCycleSec: 0                     // demo only
  };
  var DEMO_TIMING = {
    beatSec: 1, shiftMinSec: 2, shiftMaxSec: 3, shiftMaxPx: 4,
    flybyMinSec: 13, flybyMaxSec: 16,
    decorOnSec: 22, decorOffSec: 3, decorStepSec: 4, decorGlideSec: 2.5, decorStepPx: 34,
    themeCycleSec: 26
  };

  var TIME_ZONE = config.timeZone;
  var EDGE_PX = 28;                      // edge strip thickness on a 1080-line screen
  var CORNER_PX = 64;                    // corner ornament size on a 1080-line screen
  var HOST_ID = 'thermite-kiosk-overlay';
  var STORE_NEXT_FLYBY = 'thermiteKiosk.nextFlybyAt';

  /* Integration contract: every asset path goes through this one helper. */
  function assetURL(name) { return (typeof chrome !== 'undefined' && chrome.runtime && chrome.runtime.getURL) ? chrome.runtime.getURL('assets/' + name) : 'assets/' + name; }

  /* ------------------------------------------------------------------------------------ */
  var T = TIMING;
  var demo = false;
  var host = null, sky = null, decor = null;
  var state = {
    theme: null,            // active theme row or null
    themeKnown: false,
    forced: undefined,      // undefined = follow the date; null = forced none; row = forced theme
    dateOverride: null,     // {y,m,d}
    shiftIndex: 0, shift: [0, 0], nextShiftAt: 0,
    nextFlybyAt: 0, firstFlyby: null, flybyTurn: 0, fly: null,
    nextThemeCheckAt: 0, demoThemeIndex: -1, nextDemoThemeAt: 0
  };
  var timer = 0;

  function mono() { return (window.performance && performance.now) ? performance.now() : Date.now(); }
  function rand(a, b) { return a + Math.random() * (b - a); }
  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
  function scale() { return clamp((window.innerHeight || 1080) / 1080, 0.4, 3); }
  function div(cls) { var e = document.createElement('div'); if (cls) e.className = cls; return e; }
  function drop(node) {
    node.getAnimations({ subtree: true }).forEach(function (animation) { animation.cancel(); });
    node.remove();
  }
  function reducedMotion() {
    try { return !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); } catch (e) { return false; }
  }

  function param(key) {
    try {
      var q = new URLSearchParams(window.location.search).get(key);
      if (q !== null && q !== '') return q;
    } catch (e) { /* ignore */ }
    try {
      var s = window.localStorage.getItem(key);
      if (s !== null && s !== '') return s;
    } catch (e) { /* storage may be blocked */ }
    return null;
  }

  /* ---------------------------------------------------------------- dates and themes */
  var dateFormat = null;
  function today() {
    if (state.dateOverride) return state.dateOverride;
    var now = new Date();
    try {
      if (!dateFormat) dateFormat = new Intl.DateTimeFormat('en-US', { timeZone: TIME_ZONE, year: 'numeric', month: 'numeric', day: 'numeric' });
      var o = {};
      dateFormat.formatToParts(now).forEach(function (p) { o[p.type] = parseInt(p.value, 10); });
      if (o.year && o.month && o.day) return { y: o.year, m: o.month, d: o.day };
    } catch (e) { /* fall through to the device's local date */ }
    return { y: now.getFullYear(), m: now.getMonth() + 1, d: now.getDate() };
  }

  function dayNumber(y, m, d) { return Math.round(Date.UTC(y, m - 1, d) / 86400000); }

  function easterSunday(y) {            // anonymous Gregorian algorithm
    var a = y % 19, b = Math.floor(y / 100), c = y % 100, d = Math.floor(b / 4), e = b % 4;
    var f = Math.floor((b + 8) / 25), g = Math.floor((b - f + 1) / 3), h = (19 * a + b - d - g + 15) % 30;
    var i = Math.floor(c / 4), k = c % 4, l = (32 + 2 * e + 2 * i - h - k) % 7, m = Math.floor((a + 11 * h + 22 * l) / 451);
    var month = Math.floor((h + l - 7 * m + 114) / 31), day = ((h + l - 7 * m + 114) % 31) + 1;
    return { m: month, d: day };
  }

  function nthWeekdayOfMonth(y, month, weekday, nth) {
    var first = new Date(Date.UTC(y, month - 1, 1)).getUTCDay();
    return 1 + ((weekday - first + 7) % 7) + (nth - 1) * 7;
  }

  function mmdd(s) { var p = String(s).split('-'); return parseInt(p[0], 10) * 100 + parseInt(p[1], 10); }

  function ruleMatches(when, t) {
    if (!when) return false;
    if (Array.isArray(when)) return when.some(function (w) { return ruleMatches(w, t); });
    if (when.range) {
      var a = mmdd(when.range[0]), b = mmdd(when.range[1]), c = t.m * 100 + t.d;
      return a <= b ? (c >= a && c <= b) : (c >= a || c <= b);
    }
    var anchor, span;
    if (when.easter) {
      var e = easterSunday(t.y);
      anchor = dayNumber(t.y, e.m, e.d); span = when.easter;
    } else if (when.nthWeekday) {
      var n = when.nthWeekday;
      anchor = dayNumber(t.y, n[0], nthWeekdayOfMonth(t.y, n[0], n[1], n[2])); span = when.span || [0, 0];
    } else {
      return false;
    }
    var diff = dayNumber(t.y, t.m, t.d) - anchor;
    return diff >= span[0] && diff <= span[1];
  }

  function themeFor(t) {
    for (var i = 0; i < THEMES.length; i++) if (ruleMatches(THEMES[i].when, t)) return THEMES[i];
    return null;
  }

  function themeByName(name) {
    name = String(name || '').toLowerCase();
    for (var i = 0; i < THEMES.length; i++) {
      if (THEMES[i].name === name || (THEMES[i].aliases || []).indexOf(name) >= 0) return THEMES[i];
    }
    return null;
  }

  function wantedTheme(now) {
    if (!config.holidaysEnabled) return null;
    if (state.forced !== undefined) return state.forced;
    if (demo && T.themeCycleSec) {
      if (now >= state.nextDemoThemeAt) {
        state.demoThemeIndex = (state.demoThemeIndex + 1) % (THEMES.length + 1);
        state.nextDemoThemeAt = now + T.themeCycleSec * 1000;
      }
      return state.demoThemeIndex < THEMES.length ? THEMES[state.demoThemeIndex] : null;
    }
    return themeFor(today());
  }

  function applyTheme(theme) {
    if (state.themeKnown && theme === state.theme) return;
    buildDecor(theme);
    state.theme = theme; state.themeKnown = true;
    try {
      if (host) host.setAttribute('data-theme', theme ? theme.name : 'none');
      document.dispatchEvent(new CustomEvent('thermitekiosk:theme', { detail: { name: theme ? theme.name : null } }));
    } catch (e) { /* ignore */ }
  }

  /* ---------------------------------------------------------------- page colours */
  function parseColor(s) {
    var m = /^rgba?\(([^)]+)\)/.exec(String(s || ''));
    if (!m) return null;
    var p = m[1].split(/[\s,\/]+/).filter(Boolean).map(parseFloat);
    if (p.length < 3 || p.some(isNaN)) return null;
    return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 };
  }

  function backgroundOf(el) {
    try { var c = parseColor(window.getComputedStyle(el).backgroundColor); return c && c.a >= 0.5 ? c : null; } catch (e) { return null; }
  }

  /* Colour actually painted behind a viewport point (first opaque background in the stack). */
  function paintedAt(x, y) {
    try {
      var stack = document.elementsFromPoint(x, y) || [];
      for (var i = 0; i < stack.length; i++) {
        if (host && (stack[i] === host || host.contains(stack[i]))) continue;
        var c = backgroundOf(stack[i]);
        if (c) return c;
      }
    } catch (e) { /* ignore */ }
    return null;
  }

  /* Is the dashboard dark?  Samples a few points; assumes dark when it cannot tell. */
  function pageIsDark() {
    var w = window.innerWidth, h = window.innerHeight, sum = 0, count = 0;
    [[0.5, 0.5], [0.04, 0.06], [0.96, 0.06], [0.04, 0.94], [0.96, 0.94]].forEach(function (p) {
      var c = paintedAt(w * p[0], h * p[1]);
      if (c) { sum += (0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b) / 255; count++; }
    });
    return count ? (sum / count) < 0.5 : true;
  }

  /* ---------------------------------------------------------------- host element */
  function ensureHost() {
    var root = document.documentElement;
    if (!root) return false;
    if (!host) {
      host = document.createElement('div');
      host.id = HOST_ID;
      host.setAttribute('aria-hidden', 'true');
      sky = div('tk-sky');
      host.appendChild(sky);
    }
    // Lives directly under <html>, so a dashboard re-rendering <body> cannot remove it.
    if (host.parentNode !== root) root.appendChild(host);
    return true;
  }

  /* ---------------------------------------------------------------- a. pixel shift */
  /* Serpentine walk over a (max+1) x (max+1) grid and back, one px at a time. */
  var SHIFT_PATH = (function () {
    var n = TIMING.shiftMaxPx, out = [], x, y;
    for (y = 0; y <= n; y++) for (x = 0; x <= n; x++) out.push([y % 2 ? n - x : x, y]);
    for (var i = out.length - 2; i > 0; i--) out.push(out[i]);
    return out;
  })();

  function writeShift() {
    var root = document.documentElement;
    if (!root) return;
    var attr = 'data-thermite-kiosk-shift', active = root.hasAttribute(attr);
    var w = root.clientWidth, h = root.clientHeight;
    // Only shift when the new containing block for absolute descendants matches the viewport.
    if (root.offsetWidth !== w || root.offsetHeight !== h || root.scrollWidth > w || root.scrollHeight > h) {
      if (active) root.removeAttribute(attr);
      return;
    }
    if (!active) {
      var style = getComputedStyle(root), rect = root.getBoundingClientRect();
      if (style.position !== 'static' || rect.x !== 0 || rect.y !== 0 ||
          style.transform !== 'none' || style.translate !== 'none' ||
          style.rotate !== 'none' || style.scale !== 'none') return;
      root.setAttribute(attr, '');
    }
    var x = -state.shift[0] + 'px', y = -state.shift[1] + 'px';
    if (root.style.getPropertyValue('--tk-shift-x') !== x) root.style.setProperty('--tk-shift-x', x);
    if (root.style.getPropertyValue('--tk-shift-y') !== y) root.style.setProperty('--tk-shift-y', y);
  }

  function advanceShift() {
    state.shiftIndex = (state.shiftIndex + 1) % SHIFT_PATH.length;
    state.shift = SHIFT_PATH[state.shiftIndex];
    writeShift();
  }

  /* ---------------------------------------------------------------- c. edge decor */
  function removeDecor() {
    if (decor) { drop(decor.el); decor = null; }
  }

  function edgeTransform(rec, v) { return rec.horiz ? 'translateX(' + v + 'px)' : 'translateY(' + v + 'px)'; }

  function addEdge(d, side, file, thick, dir) {
    if (!file) return;
    var strip = div('tk-edge tk-' + side), run = div('tk-run');
    strip.appendChild(run);
    d.el.appendChild(strip);
    var rec = { run: run, horiz: side === 'top' || side === 'bottom', dir: dir, period: 0, phase: 0 };
    d.edges.push(rec);
    var url = assetURL(file), probe = new Image();
    probe.onload = function () {
      try {
        var nw = probe.naturalWidth || 240, nh = probe.naturalHeight || 28;
        var period = Math.max(8, Math.round(rec.horiz ? nw * thick / nh : nh * thick / nw));
        run.style.backgroundImage = 'url("' + url + '")';
        run.style.backgroundSize = rec.horiz ? period + 'px ' + thick + 'px' : thick + 'px ' + period + 'px';
        // one spare tile on each end, so the strip can slide by up to a tile either way
        run.style[rec.horiz ? 'left' : 'top'] = (-period) + 'px';
        run.style[rec.horiz ? 'width' : 'height'] = 'calc(100% + ' + (2 * period) + 'px)';
        rec.period = period;
        rec.phase = Math.floor(Math.random() * period);
        run.style.transform = edgeTransform(rec, rec.phase);
      } catch (e) { /* ignore */ }
    };
    probe.src = url;
  }

  function buildDecor(theme) {
    removeDecor();
    if (!theme || !ensureHost()) return;
    var s = scale(), thick = Math.max(12, Math.round(EDGE_PX * s)), corner = Math.round(CORNER_PX * s);
    host.style.setProperty('--tk-edge', thick + 'px');
    host.style.setProperty('--tk-corner', corner + 'px');
    var d = {
      el: div('tk-decor'), edges: [], corners: [], on: false, until: 0, nextStep: 0,
      variant: Math.random() < 0.5 ? 0 : 1,
      at: (theme.corner && theme.corner.at) || 'diagonal',
      vw: window.innerWidth, vh: window.innerHeight
    };
    var e = theme.edge || {}, flow = e.sideFlow === 'up' ? -1 : 1;
    addEdge(d, 'top', e.top, thick, 1);
    addEdge(d, 'bottom', e.bottom, thick, -1);
    addEdge(d, 'left', e.side, thick, flow);
    addEdge(d, 'right', e.side, thick, flow);
    if (theme.corner && theme.corner.art) {
      (d.at === 'top' ? ['tl', 'tr'] : ['tl', 'tr', 'bl', 'br']).forEach(function (pos) {
        var img = document.createElement('img');
        img.alt = '';
        img.className = 'tk-corner tk-' + pos;
        img.src = assetURL(theme.corner.art);
        d.el.appendChild(img);
        d.corners.push({ el: img, pos: pos });
      });
    }
    host.insertBefore(d.el, sky);
    decor = d;
  }

  function showCorners() {
    decor.corners.forEach(function (c) {
      var show = decor.at === 'top' || (decor.variant === 0 ? (c.pos === 'tl' || c.pos === 'br') : (c.pos === 'tr' || c.pos === 'bl'));
      c.el.classList.toggle('tk-show', show);
    });
  }

  /* Garlands creep a little way along their edge, then rest again. */
  function stepDecor() {
    var still = reducedMotion();
    decor.edges.forEach(function (rec) {
      if (!rec.period) return;
      var step = Math.min(rec.period, Math.round(T.decorStepPx * scale()));
      var from = rec.phase, to = from + rec.dir * step;
      if (to > rec.period) { from -= rec.period; to -= rec.period; }       // same picture, stays inside the spare tiles
      rec.phase = ((to % rec.period) + rec.period) % rec.period;
      rec.run.style.transform = edgeTransform(rec, rec.phase);
      if (!still && rec.run.animate) {
        rec.run.animate([{ transform: edgeTransform(rec, from) }, { transform: edgeTransform(rec, to) }],
          { duration: T.decorGlideSec * 1000, easing: 'ease-in-out' });
      }
    });
  }

  function tickDecor(now) {
    if (!decor) return;
    if (decor.vw !== window.innerWidth || decor.vh !== window.innerHeight) { buildDecor(state.theme); if (!decor) return; }
    if (now >= decor.until) {
      if (decor.on) {
        decor.on = false;
        decor.el.classList.remove('tk-on');
        decor.until = now + T.decorOffSec * 1000;
      } else {
        decor.on = true;
        decor.variant ^= 1;
        showCorners();
        void decor.el.offsetWidth;                 // so the fade-in transition runs
        decor.el.classList.add('tk-on');
        decor.until = now + T.decorOnSec * 1000;
        decor.nextStep = now + T.decorStepSec * 1000;
      }
    } else if (decor.on && now >= decor.nextStep) {
      stepDecor();
      decor.nextStep = now + T.decorStepSec * 1000;
    }
  }

  /* ---------------------------------------------------------------- b. fly-bys */
  function loadImages(fly, files, ok, fail) {
    var imgs = [], left = files.length;
    function clearHandlers() {
      imgs.forEach(function (img) { img.onload = img.onerror = null; });
      fly.cancelLoad = null;
    }
    fly.cancelLoad = function () {
      clearHandlers();
      imgs.forEach(function (img) { img.removeAttribute('src'); });
    };
    files.forEach(function (file) {
      var img = document.createElement('img');
      img.alt = '';
      img.onload = function () {
        if (--left !== 0) return;
        clearHandlers();
        try { ok(imgs); } catch (e) { fail(); }
      };
      img.onerror = fail;
      imgs.push(img);
      img.src = assetURL(file);
    });
  }

  function artFile(art) {
    if (typeof art === 'string') return art;
    return pageIsDark() ? art.dark : art.light;
  }

  function loop(node, frames, ms, extra) {
    var opts = { duration: ms, iterations: Infinity, direction: 'alternate', easing: 'ease-in-out' };
    if (extra) for (var k in extra) opts[k] = extra[k];
    return node.animate(frames, opts);
  }

  /* glide + ground: actor > flip > tilt > bob > act > img, one transform animation each */
  function runGlide(spec, fly, finish) {
    loadImages(fly, [artFile(spec.art)], function (imgs) {
      if (fly.done) return;
      var img = imgs[0], s = scale(), vw = window.innerWidth, vh = window.innerHeight;
      var w = Math.round(spec.width * s);
      var h = Math.round(w * ((img.naturalHeight / img.naturalWidth) || 0.5));
      var ltr = spec.dir === 'ltr' ? true : spec.dir === 'rtl' ? false : Math.random() < 0.5;
      var ms = rand(spec.sec[0], spec.sec[1]) * 1000;
      var y0, y1;
      if (spec.type === 'ground') {
        y0 = y1 = vh - h - Math.round(8 * s);
      } else {
        var lane = spec.lane || [0.12, 0.6];
        y0 = vh * rand(lane[0], lane[1]) - h / 2;
        y1 = y0 - vh * (spec.climb || 0);
        y0 = clamp(y0, 8, vh - h - 8); y1 = clamp(y1, 8, vh - h - 8);
      }
      var pad = Math.round(60 * s);
      var xa = ltr ? -w - pad : vw + pad, xb = ltr ? vw + pad : -w - pad;

      var actor = div('tk-actor'), flip = div('tk-part'), tilt = div('tk-part'), bob = div('tk-part'), act = div('tk-part');
      img.className = 'tk-art';
      img.style.width = w + 'px'; img.style.height = h + 'px';
      actor.style.width = w + 'px'; actor.style.height = h + 'px';
      actor.style.opacity = String(spec.opacity || 0.92);
      if (!ltr) flip.style.transform = 'scaleX(-1)';
      if (spec.tilt) tilt.style.transform = 'rotate(' + spec.tilt + 'deg)';
      act.appendChild(img); bob.appendChild(act); tilt.appendChild(bob); flip.appendChild(tilt); actor.appendChild(flip);
      sky.appendChild(actor);
      fly.nodes.push(actor);

      if (spec.bob) {
        var b = Math.round(spec.bob * s);
        loop(bob, [{ transform: 'translateY(' + (-b) + 'px)' }, { transform: 'translateY(' + b + 'px)' }], 1300);
      }
      if (spec.spin) {
        act.animate([{ transform: 'rotate(0deg)' }, { transform: 'rotate(' + (360 * spec.spin) + 'deg)' }], { duration: ms, easing: 'linear' });
      } else if (spec.flap) {                      // wing beat ~1.6 Hz
        loop(act, [{ transform: 'scaleX(1)' }, { transform: 'scaleX(0.74)' }], 310);
      } else if (spec.sway) {
        loop(act, [{ transform: 'rotate(' + (-spec.sway) + 'deg)' }, { transform: 'rotate(' + spec.sway + 'deg)' }], 1700);
      } else if (spec.hop) {                       // ~1.2 hops per second
        var hop = Math.round(spec.hop * s);
        act.animate([
          { transform: 'translateY(0px) rotate(-7deg)', easing: 'cubic-bezier(.2,.7,.5,1)' },
          { transform: 'translateY(' + (-hop) + 'px) rotate(0deg)', easing: 'cubic-bezier(.5,0,.8,.3)' },
          { transform: 'translateY(0px) rotate(7deg)' }
        ], { duration: 820, iterations: Infinity });
      } else if (spec.waddle) {                    // ~1.4 Hz
        act.style.transformOrigin = '50% 100%';
        loop(act, [{ transform: 'rotate(' + (-spec.waddle) + 'deg)' }, { transform: 'rotate(' + spec.waddle + 'deg)' }], 360);
      }

      var main = actor.animate(
        [{ transform: 'translate3d(' + xa + 'px,' + Math.round(y0) + 'px,0)' }, { transform: 'translate3d(' + xb + 'px,' + Math.round(y1) + 'px,0)' }],
        { duration: ms, easing: 'linear', fill: 'both' });
      main.onfinish = finish;
      main.oncancel = finish;
      fly.deadline = mono() + ms + 4000;
    }, finish);
  }

  /* fireworks: a faint rising trail, then a burst that opens slowly and fades */
  function runFireworks(spec, fly, finish) {
    var files = spec.arts.filter(function (f, i, a) { return a.indexOf(f) === i; });
    loadImages(fly, files, function () {
      if (fly.done) return;
      var s = scale(), vw = window.innerWidth, vh = window.innerHeight;
      var count = spec.arts.length, gap = 1700, rise = 850, life = 2600, last = null;
      var slots = [];
      for (var i = 0; i < count; i++) slots.push(i);
      slots.sort(function () { return Math.random() - 0.5; });
      for (var k = 0; k < count; k++) {
        var size = Math.round(rand(300, 430) * s);
        var cx = vw * (0.12 + 0.76 * (slots[k] + rand(0.25, 0.75)) / count);
        var cy = vh * rand(0.2, 0.55);
        var delay = k * gap;

        var trail = div('tk-trail');
        trail.style.left = Math.round(cx - 2 * s) + 'px';
        trail.style.width = Math.max(2, Math.round(4 * s)) + 'px';
        trail.style.height = Math.round(120 * s) + 'px';
        sky.appendChild(trail);
        fly.nodes.push(trail);
        trail.animate([
          { transform: 'translateY(' + vh + 'px)', opacity: 0 },
          { opacity: 0.6, offset: 0.25 },
          { transform: 'translateY(' + Math.round(cy - 30 * s) + 'px)', opacity: 0 }
        ], { duration: rise, delay: delay, easing: 'cubic-bezier(.2,.7,.4,1)', fill: 'both' });

        var burst = document.createElement('img');
        burst.alt = '';
        burst.className = 'tk-burst';
        burst.src = assetURL(spec.arts[k]);
        burst.style.width = size + 'px'; burst.style.height = size + 'px';
        burst.style.left = Math.round(cx - size / 2) + 'px';
        burst.style.top = Math.round(cy - size / 2) + 'px';
        sky.appendChild(burst);
        fly.nodes.push(burst);
        last = burst.animate([
          { transform: 'translateY(0px) scale(0.12)', opacity: 0, easing: 'cubic-bezier(.1,.7,.3,1)' },
          { transform: 'translateY(0px) scale(0.66)', opacity: 0.74, offset: 0.16, easing: 'ease-out' },
          { transform: 'translateY(0px) scale(0.95)', opacity: 0.64, offset: 0.55, easing: 'ease-in' },
          { transform: 'translateY(' + Math.round(16 * s) + 'px) scale(1)', opacity: 0 }
        ], { duration: life, delay: delay + rise - 120, easing: 'linear', fill: 'both' });
      }
      if (last) { last.onfinish = finish; last.oncancel = finish; }
      fly.deadline = mono() + (count - 1) * gap + rise + life + 4000;
    }, finish);
  }

  var RUNNERS = { glide: runGlide, ground: runGlide, fireworks: runFireworks };

  function pickFlyby() {
    var list = (state.theme && state.theme.flyby && state.theme.flyby.length) ? state.theme.flyby : DEFAULT_FLYBYS;
    if (demo) return list[state.flybyTurn++ % list.length];
    return list[Math.floor(Math.random() * list.length)];
  }

  function launchFlyby(name) {
    if (!config.flybyEnabled || (!config.holidaysEnabled && name !== 'logo')) return false;
    var spec = FLYBYS[name];
    if (state.fly || !spec || !RUNNERS[spec.type] || reducedMotion() || !ensureHost()) return false;
    if (!sky.animate) return false;
    var fly = { name: name, nodes: [], done: false, deadline: mono() + 30000 };
    var finish = function () {
      if (fly.done) return;
      fly.done = true;
      if (fly.cancelLoad) fly.cancelLoad();
      fly.nodes.forEach(drop);
      fly.nodes = [];
      if (state.fly === fly) state.fly = null;
    };
    fly.finish = finish;
    state.fly = fly;
    try { RUNNERS[spec.type](spec, fly, finish); } catch (e) { finish(); return false; }
    return true;
  }

  /* Remember the next fly-by time across page reloads (the dashboard may reload itself). */
  function scheduleNextFlyby(now, sec) {
    if (sec === undefined) sec = rand(T.flybyMinSec, T.flybyMaxSec);
    state.nextFlybyAt = now + sec * 1000;
    if (!demo) { try { window.localStorage.setItem(STORE_NEXT_FLYBY, String(Math.round(Date.now() + sec * 1000))); } catch (e) { /* ignore */ } }
  }

  function restoreNextFlyby(now) {
    var saved = NaN;
    try { saved = parseInt(window.localStorage.getItem(STORE_NEXT_FLYBY), 10); } catch (e) { /* ignore */ }
    var wait = (saved - Date.now()) / 1000;
    if (isFinite(wait) && wait > 0 && wait <= T.flybyMaxSec) state.nextFlybyAt = now + wait * 1000;
    else if (isFinite(wait) && wait <= 0) scheduleNextFlyby(now, rand(45, 120));     // one was due while reloading
    else scheduleNextFlyby(now);
  }

  /* ---------------------------------------------------------------- the beat */
  function tick() {
    var now = mono();
    if (!ensureHost()) return;

    if (now >= state.nextThemeCheckAt) {
      state.nextThemeCheckAt = now + Math.min(60, T.beatSec * 4) * 1000;
      applyTheme(wantedTheme(now));
    }

    if (now >= state.nextShiftAt) {
      advanceShift();
      state.nextShiftAt = now + rand(T.shiftMinSec, T.shiftMaxSec) * 1000;
    } else {
      writeShift();                          // recheck after a dashboard layout change
    }

    tickDecor(now);

    if (state.fly && now > state.fly.deadline) state.fly.finish();
    if (config.flybyEnabled && !state.fly && now >= state.nextFlybyAt) {
      var name = state.firstFlyby || pickFlyby();
      state.firstFlyby = null;
      launchFlyby(name);
      scheduleNextFlyby(now);
    }
  }

  function beat() {
    try { tick(); } catch (e) { /* never throw into the page */ }
    timer = window.setTimeout(beat, T.beatSec * 1000);
  }

  function restart() {
    if (timer) window.clearTimeout(timer);
    state.nextThemeCheckAt = 0;
    beat();
  }

  function setDemo(on) {
    demo = !!on;
    T = demo ? DEMO_TIMING : TIMING;
    var now = mono();
    state.nextShiftAt = now + 1000;
    state.demoThemeIndex = -1; state.nextDemoThemeAt = 0;
    if (config.flybyEnabled) {
      if (demo) state.nextFlybyAt = now + 4000; else restoreNextFlyby(now);
    }
    if (decor) { decor.until = Math.min(decor.until, now + T.decorOnSec * 1000); decor.nextStep = now + T.decorStepSec * 1000; }
    restart();
  }

  /* ---------------------------------------------------------------- start */
  function parseDate(s) {
    var m = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(String(s || ''));
    return m ? { y: +m[1], m: +m[2], d: +m[3] } : null;
  }

  function start() {
    if (window.top !== window) return;                        // top frame only
    var root = document.documentElement;
    if (!root || root.hasAttribute('data-thermite-kiosk')) return;   // already running here
    root.setAttribute('data-thermite-kiosk', '1');

    var now = mono();
    var pTheme = param('thermiteTheme'), pDate = param('thermiteDate'), pFly = param('thermiteFlyby'), pDemo = param('thermiteDemo');

    state.dateOverride = parseDate(pDate);
    if (pTheme) {
      if (/^(none|off)$/i.test(pTheme)) state.forced = null;
      else if (themeByName(pTheme)) state.forced = themeByName(pTheme);
    }
    if (pDemo && !/^(0|false|off)$/i.test(pDemo)) { demo = true; T = DEMO_TIMING; }

    state.shiftIndex = Math.floor(Math.random() * SHIFT_PATH.length);
    state.nextShiftAt = 0;                                     // first beat applies an offset
    if (config.flybyEnabled) {
      if (demo) state.nextFlybyAt = now + 5000; else restoreNextFlyby(now);
      if (pFly) {
        if (FLYBYS[pFly] && (config.holidaysEnabled || pFly === 'logo')) state.firstFlyby = pFly;
        state.nextFlybyAt = now + 2500;
      }
    }

    /* Console / preview / waiting.html API.  In the extension this lives in the content
     * script's isolated world, so the dashboard page never sees it. */
    try {
      window.ThermiteKiosk = {
        themes: THEMES, flybys: FLYBYS, assetURL: assetURL,
        today: today,
        themeFor: function (y, m, d) { var t = themeFor({ y: y, m: m, d: d }); return t ? t.name : null; },
        theme: function () { return state.theme; },
        isDark: pageIsDark,
        setTheme: function (name) {
          if (name === 'auto' || name === undefined) state.forced = undefined;
          else if (name === null || /^(none|off)$/i.test(String(name))) state.forced = null;
          else state.forced = themeByName(name) || null;
          try { applyTheme(wantedTheme(mono())); tickDecor(mono()); } catch (e) { /* ignore */ }
          return state.theme ? state.theme.name : null;
        },
        setDate: function (ymd) { state.dateOverride = parseDate(ymd); state.forced = undefined; try { applyTheme(wantedTheme(mono())); tickDecor(mono()); } catch (e) { /* ignore */ } return today(); },
        flyby: function (name) { try { return launchFlyby(name || pickFlyby()); } catch (e) { return false; } },
        shift: function () { try { advanceShift(); } catch (e) { /* ignore */ } return state.shift.slice(); },
        demo: function (on) { try { setDemo(on !== false); } catch (e) { /* ignore */ } return demo; },
        status: function () {
          return { theme: state.theme ? state.theme.name : null, date: today(), shift: state.shift.slice(), demo: demo,
                   decorOn: !!(decor && decor.on), flying: state.fly ? state.fly.name : null,
                   nextFlybyInSec: Math.max(0, Math.round((state.nextFlybyAt - mono()) / 1000)) };
        }
      };
    } catch (e) { /* ignore */ }

    beat();
  }

  try { start(); } catch (e) { /* never throw into the page */ }
})();
