// The drawings on the home page, made from the built data (index.json + map.json). Canvas only: nothing here builds markup, and nothing is fetched.
// The design (the text as cloth, the strip of changes under it, the turning web of cross-references) is adapted from Leanvidhan by Kuber Mehta (Apache 2.0).
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));

/** One record per unit, in document order, with what the built data says about it. */
export function model(ix, map) {
  const amd = new Set(map.amd), diff = new Set(map.print), finds = new Map();
  for (const f of ix.findings) (finds.get(f.unit) ?? finds.set(f.unit, []).get(f.unit)).push(f.id);
  const never = map.days.length;
  const units = ix.order.map((id, i) => {
    const runs = map.runs[i].map(([n, src, born, died, open]) => ({ n, src, born, died, open }));
    return { id, i, runs, len: runs.reduce((a, r) => a + (r.died === never ? r.n : 0), 0), amd: amd.has(id), diff: diff.has(id), finds: finds.get(id) ?? [] };
  });
  return { units, days: map.days };
}

// ---- dates (BS, written as digits: 20721116) ----
export const year = (d) => Math.floor(d / 10000) + (Math.floor(d / 100) % 100 - 1) / 12 + ((d % 100) - 1) / 365;
const FROM = 2072, TO = 2081.6;
/** Where a day sits along the strip, 0 to 1. */
export const along = (d) => clamp((year(d) - FROM) / (TO - FROM));
/** How many of `days` have happened at position p of the strip. The first (adoption) always has. */
export const stopAt = (days, p) => days.reduce((n, d, i) => (i === 0 || along(d) <= p + 1e-9 ? i : n), 0);

/** The text as cloth: every unit keeps its own slot on a wrapped line, for ever, so what moves is the law and not the page.
 *  A run is there at stop s if it was born by then and has not died. Returns [{u, run, x, y, w, h}]. */
export function weave(units, W, H, s) {
  const rows = Math.max(22, Math.round(H / (W < 700 ? 7 : 10))), rh = H / rows, th = rh * 0.66, gap = W < 700 ? 1.6 : 3;
  const size = (u) => u.runs.reduce((a, r) => a + r.n, 0);
  const total = units.reduce((a, u) => a + size(u), 0), per = total / Math.max(1, W * rows - units.length * (gap + 0.6));
  const out = [];
  let at = 0;
  for (const u of units) {
    let x = at;
    for (const run of u.runs) {
      if (run.born > s || run.died <= s) continue;
      // an edit is often a few letters: it is drawn at least 3 px wide, or it could not be seen
      let left = run.src || run.open ? Math.max(3, run.n / per) : run.n / per;
      let from = x;
      while (left > 0.01) {
        const row = Math.floor(from / W), cx = from - row * W, w = Math.min(W - cx, left);
        if (row < rows) out.push({ u, run, x: cx, y: row * rh + (rh - th) / 2, w: w + 0.25, h: th });
        from += Math.max(w, 0.01); left -= w;
      }
      x += run.n / per;
    }
    at += size(u) / per + gap;
  }
  return out;
}

/** Which colour a run has at stop s. Open findings are findings about the 2081 wording, so they only show on the last day. */
export const colourOf = (run, s, last) => (run.open && s === last ? 'e4' : run.src === 1 ? 'e1' : run.src === 2 ? 'e2' : run.src === 3 ? 'e3' : 'k');

const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
/** The page's colours as the browser resolves them for the current theme (a canvas cannot read light-dark()). */
let inked = null;
function inks() {
  const theme = `${document.documentElement.dataset.theme}${matchMedia('(prefers-color-scheme: dark)').matches}`;
  if (inked?.theme === theme) return inked.o; // the web redraws every frame
  const probe = document.body.appendChild(document.createElement('span')), o = {};
  for (const k of ['k', 'e1', 'e2', 'e3', 'e4', 'e5', 'bg', 'ink', 'mute', 'faint', 'hair']) { probe.style.color = `var(--${k})`; o[k] = getComputedStyle(probe).color; }
  probe.remove();
  inked = { theme, o };
  return o;
}
/** A canvas sized to its box in device pixels. */
function fit(canvas) {
  const w = canvas.clientWidth, h = canvas.clientHeight, d = Math.min(2, self.devicePixelRatio || 1), ctx = canvas.getContext('2d');
  if (canvas.width !== Math.round(w * d) || canvas.height !== Math.round(h * d)) { canvas.width = Math.round(w * d); canvas.height = Math.round(h * d); }
  ctx.setTransform(d, 0, 0, d, 0, 0);
  ctx.clearRect(0, 0, w, h);
  return { ctx, w, h };
}
/** Redraw when the box changes size or the theme flips. */
function watch(canvas, draw) {
  const ro = new ResizeObserver(draw), mq = matchMedia('(prefers-color-scheme: dark)'), mo = new MutationObserver(draw);
  ro.observe(canvas);
  mq.addEventListener('change', draw);
  mo.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  return () => { ro.disconnect(); mo.disconnect(); mq.removeEventListener('change', draw); };
}

/** The cloth and the strip under it. onPick(unit | null) says which unit is under the pointer or was tapped; onOpen(id) asks to go to it;
 *  onStop(stop, position) says which day is shown. Returns { stop(), play(), seek(p) }. */
export function mountCloth({ canvas, strip, ix, map, onPick, onOpen, onStop, onPlaying }) {
  if (!canvas.getContext || !canvas.getContext('2d')) return { stop: () => {}, play: () => {}, seek: () => {} };
  const M = model(ix, map), last = M.days.length - 1;
  let p = 1, s = last, rects = [], hover = null, raf = 0, reveal = calm() ? 1 : 0, playing = false;

  function drawCloth() {
    const { ctx, w, h } = fit(canvas), C = inks();
    rects = weave(M.units, w, h, s);
    for (const r of rects) {
      // on arrival the threads are laid in from the left, row by row
      const t = reveal >= 1 ? 1 : clamp(reveal * 2.2 - r.y / h - r.x / w * 0.2);
      if (t <= 0) continue;
      ctx.globalAlpha = hover && r.u !== hover ? 0.32 : 1;
      ctx.fillStyle = C[colourOf(r.run, s, last)];
      ctx.fillRect(r.x, r.y, r.w * t, r.h);
    }
  }
  function drawStrip() {
    const { ctx, w, h } = fit(strip), C = inks(), base = h - 20;
    ctx.fillStyle = C.hair; ctx.fillRect(0, base, w, 1);
    ctx.font = `13px ${getComputedStyle(strip).fontFamily}`; ctx.textBaseline = 'alphabetic'; ctx.fillStyle = C.mute;
    for (let y = FROM; y <= 2081; y += w < 560 ? 3 : 1) {
      const x = (y - FROM) / (TO - FROM) * w;
      ctx.textAlign = y === FROM ? 'left' : 'center';
      ctx.fillText(String(y), x, h - 4);
    }
    // one bar for each unit changed on each day, as tall as the text that changed
    const byDay = M.days.map(() => []);
    for (const u of M.units) {
      const n = new Map();
      for (const r of u.runs) if (r.born) n.set(r.born, [(n.get(r.born)?.[0] ?? 0) + r.n, r.src]);
      for (const [d, v] of n) byDay[d].push(v);
    }
    const max = Math.sqrt(Math.max(...byDay.flat().map((v) => v[0]), 1));
    byDay.forEach((bars, d) => {
      const step = 3.4, span = Math.min(bars.length * step, w * 0.16), dx = span / Math.max(1, bars.length);
      const x0 = clamp(along(M.days[d]) * w - span / 2, 0, w - span);
      bars.forEach(([n, src], i) => {
        const k = Math.sqrt(n) / max * (base - 6);
        ctx.fillStyle = C[src === 1 ? 'e1' : src === 2 ? 'e2' : src === 3 ? 'e3' : 'k'];
        ctx.globalAlpha = d <= s ? 1 : 0.25;
        ctx.fillRect(x0 + i * dx, base - Math.max(2, k), Math.min(2.5, Math.max(1, dx - 0.6)), Math.max(2, k));
      });
      ctx.globalAlpha = 1;
    });
  }
  const draw = () => { drawCloth(); drawStrip(); };
  function seek(next) {
    p = clamp(next); const n = stopAt(M.days, p);
    if (n !== s) { s = n; drawCloth(); drawStrip(); }
    onStop(s, p);
  }
  const stop = () => { cancelAnimationFrame(raf); playing = false; onPlaying(false); };
  function play() {
    stop(); playing = true; onPlaying(true);
    const from = p >= 1 ? 0 : p, start = performance.now(), time = 11000 * (1 - from);
    const tick = (now) => { const k = clamp((now - start) / time); seek(from + (1 - from) * k); if (k < 1) raf = requestAnimationFrame(tick); else stop(); };
    raf = requestAnimationFrame(tick);
  }

  const at = (e) => {
    const b = canvas.getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top;
    let best = null, d = 7;
    for (const r of rects) { const dist = Math.max(r.x - x, 0, x - r.x - r.w, r.y - y, y - r.y - r.h); if (dist < d) { d = dist; best = r.u; if (!d) break; } }
    return best;
  };
  const pick = (u) => { if (u === hover) return; hover = u; canvas.classList.toggle('on', !!u); drawCloth(); onPick(u); };
  canvas.addEventListener('pointermove', (e) => { if (e.pointerType === 'mouse') pick(at(e)); });
  canvas.addEventListener('pointerleave', (e) => { if (e.pointerType === 'mouse') pick(null); });
  canvas.addEventListener('click', (e) => { const u = at(e); if (!u) return pick(null); if (e.pointerType === 'mouse' || hover === u) return onOpen(u.id); pick(u); });
  const unwatch = [watch(canvas, draw), watch(strip, drawStrip)];
  onStop(s, p);
  draw();
  if (reveal < 1) {
    const start = performance.now();
    const tick = (now) => { reveal = clamp((now - start) / 1400); drawCloth(); if (reveal < 1) raf = requestAnimationFrame(tick); };
    raf = requestAnimationFrame(tick);
  }
  return { play: () => (playing ? stop() : play()), seek: (v) => { stop(); reveal = 1; seek(v); }, stop: () => { stop(); unwatch.forEach((f) => f()); } };
}

/** Every unit as a point on a turning ball, joined to the units it mentions. onPick(id | null). Returns a function that stops it. */
export function mountNet({ canvas, ix, map, onPick, onOpen }) {
  if (!canvas.getContext || !canvas.getContext('2d')) return () => {};
  const M = model(ix, map), n = M.units.length, deg = new Array(n).fill(0);
  for (const [a, b] of map.refs) { deg[a]++; deg[b]++; }
  // points spread evenly on a sphere (golden angle); the most mentioned sit a little inside it
  const P = M.units.map((u, i) => { const y = 1 - (i + 0.5) / n * 2, r = Math.sqrt(1 - y * y), a = i * 2.399963, k = 1 - Math.min(0.35, deg[i] * 0.02); return [Math.cos(a) * r * k, y * k, Math.sin(a) * r * k]; });
  const tint = M.units.map((u) => (u.finds.length ? 'e4' : u.amd ? 'e1' : ['k', 'e3', 'e1', 'e5', 'e2'][Math.floor(u.i / 64) % 5]));
  let turn = 0, screen = [], hover = -1, raf = 0, seen = false, prev = 0;
  function draw() {
    const { ctx, w, h } = fit(canvas), C = inks(), R = Math.min(w, h) * 0.47, c = Math.cos(turn), s = Math.sin(turn);
    screen = P.map(([x, y, z]) => { const X = x * c - z * s, Z = x * s + z * c, k = 1 / (1.6 - Z * 0.6); return [w / 2 + X * R * k * 1.5, h / 2 + y * R * k * 1.5, Z]; });
    for (const [a, b] of map.refs) {
      const on = a === hover || b === hover;
      ctx.strokeStyle = C[on ? 'ink' : tint[b]]; ctx.lineWidth = on ? 1.4 : 0.7;
      ctx.globalAlpha = on ? 0.95 : hover >= 0 ? 0.06 : 0.22 + (screen[a][2] + screen[b][2] + 2) * 0.09;
      ctx.beginPath(); ctx.moveTo(screen[a][0], screen[a][1]); ctx.lineTo(screen[b][0], screen[b][1]); ctx.stroke();
    }
    screen.forEach(([x, y, z], i) => {
      ctx.globalAlpha = 0.45 + (z + 1) * 0.275; ctx.fillStyle = C[i === hover ? 'ink' : tint[i]];
      ctx.beginPath(); ctx.arc(x, y, (2 + Math.sqrt(deg[i])) * (0.8 + (z + 1) * 0.2), 0, 7); ctx.fill();
    });
    ctx.globalAlpha = 1;
  }
  function tick(now) {
    if (hover < 0) turn += Math.min(50, now - (prev || now)) * 0.00012;
    prev = now; draw(); raf = seen && !calm() ? requestAnimationFrame(tick) : 0;
  }
  const near = (e) => {
    const b = canvas.getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top;
    let best = -1, d = 12;
    screen.forEach(([px, py], i) => { const dist = Math.hypot(px - x, py - y); if (dist < d) { d = dist; best = i; } });
    return best;
  };
  const pick = (i) => { if (i === hover) return; hover = i; canvas.classList.toggle('on', i >= 0); onPick(i < 0 ? null : M.units[i].id); if (!raf) draw(); };
  canvas.addEventListener('pointermove', (e) => { if (e.pointerType === 'mouse') pick(near(e)); });
  canvas.addEventListener('pointerleave', (e) => { if (e.pointerType === 'mouse') pick(-1); });
  canvas.addEventListener('click', (e) => { const i = near(e); if (i < 0) return pick(-1); if (e.pointerType === 'mouse' || hover === i) return onOpen(M.units[i].id); pick(i); });
  const io = new IntersectionObserver((es) => { seen = es[es.length - 1].isIntersecting; if (seen && !raf) { prev = 0; raf = requestAnimationFrame(tick); } });
  io.observe(canvas);
  const unwatch = watch(canvas, draw);
  return () => { seen = false; cancelAnimationFrame(raf); io.disconnect(); unwatch(); };
}
