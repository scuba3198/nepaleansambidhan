// The two drawings on the home page, made from the built data (index.json + map.json). Canvas only: nothing here builds markup, and nothing is fetched.
//   "map": every unit is a tile whose AREA is the length of its 2081 text (squarified treemap, grouped by part).
//   "web": every unit is a node on a ring; an arc joins a unit to each unit it names as "धारा N".
// Amended units are lit gold, open findings carry a pulsing red ring, units that differ between printings are tinted. The colours come from style.css.
const TAU = Math.PI * 2;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ease = (x) => 1 - (1 - x) ** 3;

/** Squarified treemap (Bruls et al.): rectangles whose areas are in the ratio of `vals`, filling X,Y,W,H. Returns [{i, x, y, w, h}] for the index i of each value. */
export function squarify(vals, X, Y, W, H) {
  const k = (W * H) / vals.reduce((a, b) => a + b, 0), items = vals.map((v, i) => ({ i, a: v * k })).sort((p, q) => q.a - p.a), out = [];
  let x = X, y = Y, w = W, h = H, row = [], rowA = 0;
  const worst = (areas, sum, side) => Math.max((side * side * Math.max(...areas)) / (sum * sum), (sum * sum) / (side * side * Math.min(...areas)));
  const lay = () => {
    const th = rowA / Math.min(w, h);
    let off = 0;
    for (const it of row) {
      const len = it.a / th;
      out.push(w >= h ? { i: it.i, x, y: y + off, w: th, h: len } : { i: it.i, x: x + off, y, w: len, h: th });
      off += len;
    }
    if (w >= h) { x += th; w -= th; } else { y += th; h -= th; }
    row = []; rowA = 0;
  };
  for (const it of items) {
    const side = Math.min(w, h), areas = row.map((r) => r.a);
    if (row.length && worst([...areas, it.a], rowA + it.a, side) > worst(areas, rowA, side)) lay();
    row.push(it); rowA += it.a;
  }
  if (row.length) lay();
  return out;
}

/** One record per unit, in document order, with what the built data says about it. */
export function model(ix, map) {
  const amd = new Set(map.amd), diff = new Set(map.print), finds = new Map();
  for (const f of ix.findings) (finds.get(f.unit) ?? finds.set(f.unit, []).get(f.unit)).push(f.id);
  const units = ix.order.map((id, i) => ({
    id, i, len: map.len[i], amd: amd.has(id), diff: diff.has(id), finds: finds.get(id) ?? [], cites: [], citedBy: [],
    group: id === 'preamble' ? 'p' : id.startsWith('sch:') ? 's' : String(ix.meta[id].part),
  }));
  const byId = new Map(units.map((u) => [u.id, u]));
  const arcs = map.refs.map(([a, b, n]) => { const A = byId.get(a), B = byId.get(b); A.cites.push(b); B.citedBy.push(a); return { a: A, b: B, n }; });
  return { units, byId, arcs };
}

/** Treemap of all units: area of a tile = length of its text, exactly. Groups (parts) are laid out first, then the units inside each. */
export function layoutMap(units, W, H) {
  const groups = new Map();
  for (const u of units) (groups.get(u.group) ?? groups.set(u.group, []).get(u.group)).push(u);
  const gs = [...groups.values()], out = [];
  squarify(gs.map((g) => g.reduce((a, u) => a + u.len, 0)), 0, 0, W, H).forEach((r) => {
    const g = gs[r.i];
    squarify(g.map((u) => u.len), r.x, r.y, r.w, r.h).forEach((t) => out.push({ u: g[t.i], x: t.x, y: t.y, w: t.w, h: t.h, gi: r.i, group: r }));
  });
  return out;
}

/** Ring of all units in document order, a small gap between parts; node radius grows with the square root of the length. */
export function layoutRing(units, W, H) {
  const k = Math.min(W, H) / 640, R = Math.min(W, H) / 2 - 58 * Math.max(k, 0.6), cx = W / 2, cy = H / 2, GAP = 0.045;
  const parts = new Set(units.map((u) => u.group)).size, step = (TAU - GAP * parts) / units.length, maxLen = Math.max(...units.map((u) => u.len));
  let g = null, gap = 0;
  return { k, R, cx, cy, nodes: units.map((u, i) => {
    if (u.group !== g) { g = u.group; gap += GAP; }
    const a = -Math.PI / 2 + gap + (i + 0.5) * step;
    return { u, a, x: cx + R * Math.cos(a), y: cy + R * Math.sin(a), r: (0.8 + 2.9 * Math.sqrt(u.len / maxLen)) * Math.max(k, 0.55) };
  }) };
}

const quad = (A, B, c, u) => { const m = { x: c.cx + ((A.x + B.x) / 2 - c.cx) * 0.22, y: c.cy + ((A.y + B.y) / 2 - c.cy) * 0.22 }, v = 1 - u; return [v * v * A.x + 2 * v * u * m.x + u * u * B.x, v * v * A.y + 2 * v * u * m.y + u * u * B.y]; };
const short = (id) => (id === 'preamble' ? 'P' : id.startsWith('art:') ? id.slice(4) : 'S' + id.slice(4));

/** Draw `kind` ("map" or "web") on `canvas`. onPick(unit | null) says which unit is under the pointer or was tapped; onOpen(id) asks to go to it. Returns a function that stops it. */
export function mount(kind, { canvas, ix, map, onPick, onOpen }) {
  const ctx = canvas.getContext && canvas.getContext('2d');
  if (!ctx) return () => {};
  const M = model(ix, map), mq = globalThis.matchMedia ? matchMedia('(prefers-reduced-motion: reduce)') : { matches: false, addEventListener() {}, removeEventListener() {} };
  let W = 0, H = 0, L = null, col = null, hov = null, sel = null, raf = 0, t0 = 0, visible = true, dead = false;
  const mapMode = kind === 'map';

  function size() {
    const r = canvas.getBoundingClientRect(), dpr = Math.min(globalThis.devicePixelRatio || 1, 2);
    if (!r.width || !r.height) return;
    W = Math.round(r.width); H = Math.round(r.height);
    canvas.width = W * dpr; canvas.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const s = getComputedStyle(canvas), v = (n) => s.getPropertyValue(n).trim();
    col = { plain: v('--c-plain'), plain2: v('--c-plain2'), diff: v('--c-diff'), amd: v('--c-amd'), open: v('--c-open'), edge: v('--c-edge'), ink: v('--fg'), label: v('--c-label'), bg: v('--c-bg') };
    L = mapMode ? layoutMap(M.units, W, H) : layoutRing(M.units, W, H);
    draw();
  }
  const active = () => hov || sel;

  function drawMap(t) {
    const phone = W < 520, gap = phone ? 0.5 : 0.9, still = !Number.isFinite(t);
    for (const lift of [false, true]) {
      for (const T of L) {
        const u = T.u;
        if (lift !== (u.amd || u.finds.length > 0)) continue;
        const p = still ? 1 : ease(clamp((t - 0.2 - u.i * 0.0032) / 0.55));
        if (p <= 0) continue;
        const w = (T.w - 2 * gap) * (0.6 + 0.4 * p), h = (T.h - 2 * gap) * (0.6 + 0.4 * p), x = T.x + (T.w - w) / 2, y = T.y + (T.h - h) / 2;
        ctx.globalAlpha = p;
        ctx.fillStyle = u.amd ? col.amd : u.diff ? col.diff : T.gi % 2 ? col.plain2 : col.plain;
        if (u.amd) { ctx.shadowColor = col.amd; ctx.shadowBlur = 16; }
        ctx.fillRect(x, y, Math.max(w, 0), Math.max(h, 0));
        ctx.shadowBlur = 0;
        if (u.finds.length) {
          const ph = still ? 0.5 : (t * 0.7) % 1;
          ctx.strokeStyle = col.open; ctx.lineWidth = 2.2; ctx.strokeRect(x - 1, y - 1, w + 2, h + 2);
          if (!still) { ctx.globalAlpha = (1 - ph) * 0.9 * p; ctx.lineWidth = 1.5; const d = 2 + ph * 12; ctx.strokeRect(x - d, y - d, w + 2 * d, h + 2 * d); }
        }
        ctx.globalAlpha = 1;
        if (!phone && T.w > 30 && T.h > 17 && p > 0.9) { ctx.fillStyle = u.amd ? col.bg : col.label; ctx.font = `${u.amd || u.finds.length ? 700 : 400} 10px system-ui,sans-serif`; ctx.fillText(short(u.id), x + 4, y + 12); }
      }
    }
    // thin lines between the parts
    ctx.strokeStyle = col.bg; ctx.lineWidth = phone ? 1.5 : 2.5;
    for (const g of new Set(L.map((T) => T.group))) ctx.strokeRect(g.x, g.y, g.w, g.h);
    const a = active() && L.find((T) => T.u === active());
    if (a) { ctx.strokeStyle = col.ink; ctx.lineWidth = 2; ctx.strokeRect(a.x + 1, a.y + 1, a.w - 2, a.h - 2); }
  }

  function drawWeb(t) {
    const still = !Number.isFinite(t), A = active(), k = L.k, byU = new Map(L.nodes.map((n) => [n.u, n]));
    ctx.lineCap = 'round';
    M.arcs.forEach((arc, i) => {
      const q = still ? 1 : clamp((t - 0.3 - i * 0.012) / 0.9), on = A && (arc.a === A || arc.b === A);
      if (q <= 0) return;
      const P = byU.get(arc.a), Q = byU.get(arc.b), n = Math.max(2, Math.ceil(30 * ease(q)));
      ctx.beginPath();
      for (let s = 0; s <= n; s++) { const [x, y] = quad(P, Q, L, (s / n) * ease(q)); s ? ctx.lineTo(x, y) : ctx.moveTo(x, y); }
      ctx.globalAlpha = A ? (on ? 0.95 : 0.07) : 0.3 + Math.min(arc.n, 3) * 0.08;
      ctx.strokeStyle = on ? col.open : col.edge; ctx.lineWidth = (0.8 + 0.5 * arc.n + (on ? 0.8 : 0)) * Math.max(k, 0.7);
      ctx.stroke();
      if (!still && q >= 1 && (!A || on)) { const [x, y] = quad(P, Q, L, (t * 0.1 + i * 0.37) % 1); ctx.globalAlpha = 0.95; ctx.fillStyle = on ? col.open : col.ink; ctx.beginPath(); ctx.arc(x, y, 1.7 * Math.max(k, 0.7), 0, TAU); ctx.fill(); }
    });
    ctx.globalAlpha = 1;
    let lastA = -9, lastD = 0;
    for (const N of L.nodes) {
      const u = N.u, p = still ? 1 : ease(clamp((t - 0.1 - u.i * 0.0025) / 0.5));
      if (p <= 0) continue;
      const near = A && (u === A || A.cites.includes(u.id) || A.citedBy.includes(u.id));
      ctx.globalAlpha = (A && !near && !u.amd && !u.finds.length ? 0.3 : 1) * p;
      ctx.fillStyle = u.amd ? col.amd : u.diff ? col.diff : col.plain;
      if (u.amd) { ctx.shadowColor = col.amd; ctx.shadowBlur = 14; }
      ctx.beginPath(); ctx.arc(N.x, N.y, N.r * (u.amd ? 1.7 : 1) * (0.5 + 0.5 * p), 0, TAU); ctx.fill(); ctx.shadowBlur = 0;
      if (u.finds.length) {
        const ph = still ? 0.4 : (t * 0.7) % 1;
        ctx.strokeStyle = col.open; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(N.x, N.y, N.r * 1.7 + 3, 0, TAU); ctx.stroke();
        if (!still) { ctx.globalAlpha = (1 - ph) * p; ctx.lineWidth = 1.4; ctx.beginPath(); ctx.arc(N.x, N.y, N.r * 1.7 + 3 + ph * 12 * Math.max(k, 0.7), 0, TAU); ctx.stroke(); }
      }
      if (u.amd || u.finds.length || u === A) {
        ctx.globalAlpha = p; ctx.fillStyle = u.finds.length ? col.open : u.amd ? col.ink : col.ink;
        ctx.font = `700 ${Math.round(11 * Math.max(k, 0.8))}px system-ui,sans-serif`;
        const c = Math.cos(N.a), near2 = Math.abs(N.a - lastA) < 0.09, d = (16 + (near2 && lastD === 0 ? 15 : 0)) * Math.max(k, 0.8);
        lastA = N.a; lastD = near2 && lastD === 0 ? 1 : 0;
        ctx.textAlign = Math.abs(c) < 0.2 ? 'center' : c > 0 ? 'left' : 'right'; ctx.textBaseline = 'middle';
        ctx.fillText(short(u.id), L.cx + (L.R + d) * c, L.cy + (L.R + d) * Math.sin(N.a));
      }
    }
    ctx.globalAlpha = 1; ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
  }

  function draw() {
    if (!col) return;
    ctx.clearRect(0, 0, W, H);
    const t = mq.matches ? Infinity : (performance.now() - t0) / 1000;
    (mapMode ? drawMap : drawWeb)(t);
  }
  function frame() { raf = 0; if (dead) return; draw(); if (!mq.matches && visible && !document.hidden) raf = requestAnimationFrame(frame); }
  const kick = () => { if (!raf && !dead) raf = requestAnimationFrame(frame); };
  const redraw = () => { if (!mq.matches) kick(); else draw(); };

  function hit(px, py) {
    if (mapMode) return (L.find((T) => px >= T.x && px < T.x + T.w && py >= T.y && py < T.y + T.h) || {}).u || null;
    let best = null, bd = (16 * Math.max(L.k, 0.7)) ** 2;
    for (const N of L.nodes) { const d = (N.x - px) ** 2 + (N.y - py) ** 2; if (d < bd) { bd = d; best = N.u; } }
    return best;
  }
  const at = (e) => { const r = canvas.getBoundingClientRect(); return [((e.clientX - r.left) * W) / r.width, ((e.clientY - r.top) * H) / r.height]; };
  const pick = (u) => { if (u !== hov) { hov = u; onPick(active()); redraw(); } };
  canvas.addEventListener('pointermove', (e) => { if (e.pointerType !== 'touch') pick(hit(...at(e))); });
  canvas.addEventListener('pointerleave', () => pick(null));
  canvas.addEventListener('click', (e) => {
    const u = hit(...at(e));
    if (!u) return;
    if (e.pointerType === 'touch' && sel !== u) { sel = u; hov = null; onPick(u); redraw(); } else onOpen(u.id);
  });
  const ro = globalThis.ResizeObserver ? new ResizeObserver(() => size()) : null;
  if (ro) ro.observe(canvas);
  const io = globalThis.IntersectionObserver ? new IntersectionObserver((es) => { visible = es[es.length - 1].isIntersecting; if (visible) redraw(); }) : null;
  if (io) io.observe(canvas);
  mq.addEventListener('change', redraw);
  t0 = performance.now();
  size();
  kick();
  return () => { dead = true; cancelAnimationFrame(raf); ro && ro.disconnect(); io && io.disconnect(); mq.removeEventListener('change', redraw); };
}
