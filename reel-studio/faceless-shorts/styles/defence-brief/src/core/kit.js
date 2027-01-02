// Defence Brief: the COMPONENT KIT. A dark tactical-HUD news look for Indian defence & geopolitics reels.
// Everything is flat vector drawing on canvas: grid, maps from real outlines (src/geo.js), blueprint hardware,
// spec panels, stat counters. One accent colour per reel (map = HUD green, cutaway = blueprint cyan, desk = saffron).
import { ctx, W, H, TAU, clamp, lerp, seg, eo, eob, rnd, rr, circle, line } from './lib.js';
import { GEO } from '../geo.js';

export const P = {
  bg: '#071733', bg2: '#1C4A8F', panel: 'rgba(16,52,120,0.94)', grid: 'rgba(255,255,255,0.12)',
  green: '#3DDC97', cyan: '#4FC3F7', saffron: '#FF9933', red: '#FF4D4D', gold: '#F2C14E', white: '#FFFFFF',
  dim: 'rgba(255,255,255,0.7)', ink: '#0A1F3D', indiaGreen: '#138808',
  land: '#EED39A', landEdge: 'rgba(110,72,30,0.75)', sea: '#3AA0E8',
};
export const ACCENT = { '3d_map': P.green, '3d_cutaway': '#FFD23F', studio_desk: P.saffron };
export const FONT = (size, w = 900) => `${w} ${size}px Inter, sans-serif`;

// ═════════════════════════ TEXT ═════════════════════════
export function wrap(text, maxW, font) {
  ctx.font = font; const out = []; let cur = '';
  String(text).split(/\s+/).filter(Boolean).forEach((w) => { const t = cur ? cur + ' ' + w : w; if (ctx.measureText(t).width > maxW && cur) { out.push(cur); cur = w; } else cur = t; });
  if (cur) out.push(cur); return out;
}
/** fit text in maxW lines (shrinks the size until it fits in maxLines). returns { lines, size } */
export function fit(text, maxW, size, maxLines = 3, min = 34) {
  let s = size, ls = wrap(text, maxW, FONT(s));
  while (ls.length > maxLines && s > min) { s -= 4; ls = wrap(text, maxW, FONT(s)); }
  return { lines: ls, size: s };
}
export function txt(text, x, y, size, color = P.white, align = 'center', alpha = 1) {
  ctx.save(); ctx.globalAlpha *= alpha; ctx.font = FONT(size); ctx.textAlign = align; ctx.textBaseline = 'middle'; ctx.fillStyle = color; ctx.fillText(text, x, y); ctx.restore();
}
/** typewriter: reveal p (0..1) of the string */
export const typed = (s, p) => String(s).slice(0, Math.round(String(s).length * clamp(p)));

// ═════════════════════════ BACKGROUND / FRAME ═════════════════════════
export const BACK = { im: null };
export function backdrop(lt, accent, seed = 0) {
  const g = ctx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, P.bg2); g.addColorStop(1, P.bg);
  ctx.fillStyle = g; ctx.fillRect(-300, -300, W + 600, H + 600);
  if (BACK.im) {  // the story's own photo, dark and slowly moving, behind the cards
    const { img } = BACK.im, s = Math.max(W / img.width, H / img.height) * (1.08 + 0.012 * Math.min(6, lt)), w = img.width * s, h = img.height * s;
    ctx.drawImage(img, (W - w) / 2, (H - h) / 2, w, h); ctx.fillStyle = 'rgba(5,16,40,0.76)'; ctx.fillRect(-300, -300, W + 600, H + 600);
  }
  ctx.strokeStyle = P.grid; ctx.lineWidth = 2;
  const off = (lt * 18) % 90;
  for (let x = -90 + off; x <= W + 90; x += 90) { ctx.beginPath(); ctx.moveTo(x, -300); ctx.lineTo(x, H + 300); ctx.stroke(); }
  for (let y = -90 + off; y <= H + 90; y += 90) { ctx.beginPath(); ctx.moveTo(-300, y); ctx.lineTo(W + 300, y); ctx.stroke(); }
  // drifting particles
  for (let i = 0; i < 26; i++) {
    const x = rnd(i + seed) * W, y = ((rnd(i * 3 + seed) * H - lt * (20 + rnd(i) * 40)) % H + H) % H;
    circle(x, y, 2 + rnd(i + 9) * 3, hexA(accent, 0.25));
  }
}
export function vignette() {
  const g = ctx.createRadialGradient(540, 900, 450, 540, 900, 1250); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,10,30,0.3)');
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
}
export function hexA(hex, a) { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`; }

/** corner brackets around a box */
export function brackets(x, y, w, h, color, len = 40, lw = 5) {
  ctx.strokeStyle = color; ctx.lineWidth = lw; ctx.lineCap = 'square';
  [[x, y, 1, 1], [x + w, y, -1, 1], [x, y + h, 1, -1], [x + w, y + h, -1, -1]].forEach(([cx, cy, sx, sy]) => {
    ctx.beginPath(); ctx.moveTo(cx + sx * len, cy); ctx.lineTo(cx, cy); ctx.lineTo(cx, cy + sy * len); ctx.stroke();
  });
}

/** the always-on header: badge, page name, and a bar that fills as the reel plays. Drawn outside the camera.
 *  The bottom 300 px stay empty: Instagram and YouTube put their own text and buttons there. */
export function hud(t, o) {
  const { badge = 'DEFENCE NEWS', accent = P.saffron, handle = '@ssb.connect', date = '', dur = 1 } = o;
  const g = ctx.createLinearGradient(0, 0, 0, 210); g.addColorStop(0, 'rgba(3,10,26,0.9)'); g.addColorStop(1, 'rgba(3,10,26,0)');
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, 210);
  ctx.fillStyle = 'rgba(255,255,255,0.22)'; ctx.fillRect(0, 0, W, 10);
  ctx.fillStyle = accent; ctx.fillRect(0, 0, W * clamp(t / dur), 10);
  ctx.font = FONT(34); const bw = ctx.measureText(badge).width + 56;
  rr(44, 48, bw, 62, 31); ctx.fillStyle = accent; ctx.fill();
  txt(badge, 44 + bw / 2, 81, 34, P.ink);
  txt(handle, W - 44, date ? 68 : 81, 32, P.white, 'right');
  ctx.font = FONT(24); const aw = ctx.measureText('AI-GENERATED').width + 36; rr(W - 44 - aw, 124, aw, 42, 21); ctx.fillStyle = 'rgba(4,14,36,0.72)'; ctx.fill(); ctx.strokeStyle = 'rgba(255,255,255,0.55)'; ctx.lineWidth = 2; ctx.stroke(); txt('AI-GENERATED', W - 44 - aw / 2, 146, 24, P.white);
  if (date) txt(date, W - 44, 104, 24, P.dim, 'right');
}

// ═════════════════════════ CARDS ═════════════════════════
export function panel(x, y, w, h, accent, a = 1) {
  ctx.save(); ctx.globalAlpha *= a; rr(x, y, w, h, 18); ctx.fillStyle = P.panel; ctx.fill();
  ctx.strokeStyle = hexA(accent, 0.6); ctx.lineWidth = 3; ctx.stroke(); brackets(x - 8, y - 8, w + 16, h + 16, accent, 34, 5); ctx.restore();
}
/** hook / title card: kicker pill + big headline, typed on */
export function titleCard(kicker, title, accent, lt) {
  const p = eob(seg(lt, 0, 0.35));
  ctx.save(); ctx.translate(540, 720); ctx.scale(lerp(0.85, 1, p), lerp(0.85, 1, p)); ctx.globalAlpha = clamp(p * 1.5);
  const f = fit(String(title).toUpperCase(), 860, 92, 4, 56);
  const lh = f.size * 1.12, h = f.lines.length * lh + 200;
  panel(-470, -h / 2, 940, h, accent);
  if (kicker) {
    ctx.font = FONT(34); const kw = ctx.measureText(kicker.toUpperCase()).width + 50;
    rr(-kw / 2, -h / 2 - 30, kw, 60, 30); ctx.fillStyle = accent; ctx.fill(); txt(kicker.toUpperCase(), 0, -h / 2 + 2, 34, P.ink);
  }
  const chars = f.lines.join(' ').length, tp = seg(lt, 0.15, 0.15 + Math.min(1.2, chars * 0.018));
  let used = 0; const shown = Math.round(chars * tp);
  f.lines.forEach((l, i) => { const s = l.slice(0, Math.max(0, shown - used)); used += l.length + 1; txt(s, 0, -h / 2 + 110 + i * lh + lh / 2 - 10, f.size, i === 0 ? P.white : P.white); });
  ctx.restore();
}
/** big number counter */
export function statCard(value, label, accent, lt) {
  const p = eob(seg(lt, 0, 0.35));
  ctx.save(); ctx.translate(540, 760); ctx.scale(p, p);
  panel(-450, -260, 900, 520, accent);
  // count up the first number in the value
  const m = String(value).match(/[\d,.]+/);
  let shown = String(value);
  if (m) { const n = parseFloat(m[0].replace(/,/g, '')); if (isFinite(n)) { const k = eo(seg(lt, 0.15, 1.1)); const dec = (m[0].split('.')[1] || '').length; const cur = (n * k).toFixed(dec); shown = String(value).replace(m[0], m[0].includes(',') ? Number(cur).toLocaleString('en-IN') : cur); } }
  const f = fit(shown, 820, 170, 1, 70);
  txt(shown, 0, -60, f.size, accent);
  const lf = fit(String(label || '').toUpperCase(), 800, 50, 2, 32);
  lf.lines.forEach((l, i) => txt(l, 0, 90 + i * lf.size * 1.15, lf.size, P.white, 'center', clamp(seg(lt, 0.4, 0.7))));
  ctx.restore();
}
export function quoteCard(text, who, accent, lt) {
  const p = eo(seg(lt, 0, 0.4));
  ctx.save(); ctx.globalAlpha = p; ctx.translate(0, lerp(60, 0, p));
  const f = fit('“' + text + '”', 820, 64, 5, 40), lh = f.size * 1.2, h = f.lines.length * lh + 190;
  panel(70, 760 - h / 2, 940, h, accent);
  f.lines.forEach((l, i) => txt(l, 540, 760 - h / 2 + 80 + i * lh, f.size, P.white));
  if (who) txt('— ' + String(who).toUpperCase(), 540, 760 + h / 2 - 60, 34, accent);
  ctx.restore();
}
/** bullet points that land one by one */
export function pointsCard(title, items, accent, lt, d) {
  const n = items.length; panel(70, 300, 940, 980, accent, clamp(seg(lt, 0, 0.2)));
  if (title) txt(String(title).toUpperCase(), 540, 380, 48, accent);
  items.forEach((it, i) => {
    const at = 0.2 + i * Math.min(0.9, (d * 0.7) / Math.max(1, n)), p = eob(seg(lt, at, at + 0.3));
    if (p <= 0) return;
    const y = 500 + i * 190;
    ctx.save(); ctx.translate(lerp(-200, 0, p), 0); ctx.globalAlpha = clamp(p);
    circle(160, y, 42, accent); txt(String(i + 1), 160, y + 2, 44, P.ink);
    const f = fit(String(it), 740, 46, 2, 32); f.lines.forEach((l, k) => txt(l, 230, y - (f.lines.length - 1) * f.size * 0.6 + k * f.size * 1.2, f.size, P.white, 'left'));
    ctx.restore();
  });
}
export function outroCard(handle, line1, accent, lt) {
  const p = eob(seg(lt, 0, 0.4));
  ctx.save(); ctx.translate(540, 760); ctx.scale(p, p);
  // tricolour ring
  [[P.saffron, -1], [P.white, 0], [P.indiaGreen, 1]].forEach(([c], i) => { ctx.beginPath(); ctx.arc(0, -120, 150 - i * 18, -Math.PI / 2, -Math.PI / 2 + TAU * eo(seg(lt, 0.1 + i * 0.1, 0.9))); ctx.strokeStyle = c; ctx.lineWidth = 14; ctx.stroke(); });
  txt('🇮🇳', 0, -115, 110, P.white);
  txt(String(line1 || 'FOLLOW FOR DAILY DEFENCE UPDATES').toUpperCase(), 0, 120, 44, P.white);
  rr(-300, 180, 600, 100, 50); ctx.fillStyle = accent; ctx.fill(); txt(handle, 0, 232, 52, P.ink);
  ctx.restore();
}

// ═════════════════════════ MAP ═════════════════════════
// Equirectangular map from real outlines. cam = { lon, lat, zoom }. zoom 1 = India fills the width.
const BOX = { x: 40, y: 190, w: 1000, h: 1150 };
const BASE = 31; // px per degree at zoom 1
const POLYS = Object.entries(GEO).flatMap(([code, c]) => c.p.map((p) => {
  let a = 1e9, b = -1e9, e = 1e9, f = -1e9; for (let i = 0; i < p.length; i += 2) { a = Math.min(a, p[i]); b = Math.max(b, p[i]); e = Math.min(e, p[i + 1]); f = Math.max(f, p[i + 1]); }
  return { code, p, bb: [a, b, e, f] };
}));
export const LABELS = {
  IND: ['INDIA', 78.5, 21.5], PAK: ['PAKISTAN', 68.5, 28.5], CHN: ['CHINA', 90, 36], NPL: ['NEPAL', 84, 28.3], BGD: ['BANGLADESH', 90.2, 23.6],
  LKA: ['SRI LANKA', 80.7, 7.6], MMR: ['MYANMAR', 96, 21.5], AFG: ['AFGHANISTAN', 65.5, 33.8], BTN: ['BHUTAN', 90.4, 27.5], IRN: ['IRAN', 55, 31],
  SAU: ['SAUDI ARABIA', 45, 24], THA: ['THAILAND', 101, 15.5], IDN: ['INDONESIA', 113, -1.5], TWN: ['TAIWAN', 121, 23.7], OMN: ['OMAN', 57, 20.5],
};
export const SEAS = [['ARABIAN SEA', 64, 15], ['BAY OF BENGAL', 88.5, 15], ['INDIAN OCEAN', 78, 1], ['SOUTH CHINA SEA', 114, 14], ['RED SEA', 38.5, 20]];
export function project(cam, lon, lat) {
  const k = BASE * cam.zoom, cx = BOX.x + BOX.w / 2, cy = BOX.y + BOX.h / 2, cl = Math.cos(cam.lat * Math.PI / 180);
  return [cx + (lon - cam.lon) * k * cl, cy - (lat - cam.lat) * k];
}
export function mapBase(cam, o = {}) {
  const { accent = P.green, highlight = ['IND'], avoid = [] } = o;
  ctx.save(); rr(BOX.x, BOX.y, BOX.w, BOX.h, 24); ctx.fillStyle = P.sea; ctx.fill(); ctx.clip();
  // lat/lon graticule
  ctx.strokeStyle = 'rgba(255,255,255,0.18)'; ctx.lineWidth = 2;
  for (let lo = 0; lo <= 180; lo += 5) { const [x] = project(cam, lo, 0); if (x > -50 && x < W + 50) { ctx.beginPath(); ctx.moveTo(x, BOX.y); ctx.lineTo(x, BOX.y + BOX.h); ctx.stroke(); } }
  for (let la = -40; la <= 70; la += 5) { const [, y] = project(cam, 0, la); if (y > -50 && y < H + 50) { ctx.beginPath(); ctx.moveTo(BOX.x, y); ctx.lineTo(BOX.x + BOX.w, y); ctx.stroke(); } }
  // visible lon/lat window (for culling)
  const k = BASE * cam.zoom, cl = Math.cos(cam.lat * Math.PI / 180), hw = BOX.w / 2 / (k * cl) + 2, hh = BOX.h / 2 / k + 2;
  const vis = (bb) => bb[1] > cam.lon - hw && bb[0] < cam.lon + hw && bb[3] > cam.lat - hh && bb[2] < cam.lat + hh;
  const hl = new Set(highlight);
  for (const pass of [0, 1]) POLYS.forEach(({ code, p, bb }) => {
    if (!vis(bb) || hl.has(code) !== !!pass) return;
    ctx.beginPath(); for (let i = 0; i < p.length; i += 2) { const [x, y] = project(cam, p[i], p[i + 1]); i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); } ctx.closePath();
    const rival = pass && code !== 'IND' && !['NPL','BTN','LKA','BGD','MDV'].includes(code);
    ctx.fillStyle = P.land; ctx.fill(); if (pass) { ctx.fillStyle = rival ? hexA(P.red, 0.2) : hexA(accent, 0.5); ctx.fill(); }
    ctx.strokeStyle = pass ? (rival ? P.red : accent) : P.landEdge; ctx.lineWidth = pass ? 3.5 : 2; ctx.stroke();
  });
  // labels
  const ls = Math.min(46, 22 + cam.zoom * 9);
  SEAS.forEach(([n, lo, la]) => { const [x, y] = project(cam, lo, la); if (avoid.some(([ax, ay]) => Math.abs(ax - x) < 260 && Math.abs(ay - y) < 90)) return; if (x > 120 && x < 960 && y > 260 && y < 1300) txt(n, x, y, ls * 0.75, 'rgba(255,255,255,0.9)'); });
  const near = (x, y) => avoid.some(([ax, ay]) => Math.abs(ax - x) < 220 && Math.abs(ay - y) < 90);
  Object.entries(LABELS).forEach(([c, [n, lo, la]]) => { if (!GEO[c]) return; const [x, y] = project(cam, lo, la); if (near(x, y)) return; if (x > 120 && x < 960 && y > 260 && y < 1300) txt(n, x, y, ls, hl.has(c) ? P.ink : 'rgba(70,45,15,0.85)'); });
  ctx.restore();
  ctx.strokeStyle = hexA(accent, 0.7); ctx.lineWidth = 3; rr(BOX.x, BOX.y, BOX.w, BOX.h, 24); ctx.stroke();
  brackets(BOX.x - 10, BOX.y - 10, BOX.w + 20, BOX.h + 20, accent, 50, 6);
}
const KIND = { friend: P.green, threat: P.red, site: P.gold };
export function pin(cam, pn, lt, i, accent) {
  const at = 0.25 + i * 0.25, p = eob(seg(lt, at, at + 0.35)); if (p <= 0) return;
  const [x, y] = project(cam, pn.lon, pn.lat); const c = KIND[pn.kind] || accent;
  if (x < 30 || x > 1050 || y < 180 || y > 1350) return;
  const pulse = (lt * 1.4 + i * 0.3) % 1;
  ctx.beginPath(); ctx.arc(x, y, 18 + pulse * 70, 0, TAU); ctx.strokeStyle = hexA(c, 0.8 * (1 - pulse)); ctx.lineWidth = 4; ctx.stroke();
  circle(x, y, 18 * p, c); circle(x, y, 7 * p, P.ink);
  if (pn.name) {
    const up = y > 400; const ly = up ? y - 62 : y + 62;
    ctx.font = FONT(36); const w = ctx.measureText(pn.name.toUpperCase()).width + 36;
    const lx = clamp(x, 60 + w / 2, 1020 - w / 2);
    ctx.save(); ctx.globalAlpha = clamp(p); rr(lx - w / 2, ly - 28, w, 56, 10); ctx.fillStyle = 'rgba(10,36,74,0.9)'; ctx.fill(); ctx.strokeStyle = c; ctx.lineWidth = 3; ctx.stroke();
    txt(pn.name.toUpperCase(), lx, ly + 2, 36, P.white); ctx.restore();
  }
}
/** animated arrow between two lon/lat points, p 0..1 */
export function arrow(cam, a, b, p, color) {
  if (p <= 0) return;
  const [x0, y0] = project(cam, a[0], a[1]), [x1, y1] = project(cam, b[0], b[1]);
  const mx = (x0 + x1) / 2, my = (y0 + y1) / 2 - Math.hypot(x1 - x0, y1 - y0) * 0.25;
  const q = (t) => [(1 - t) ** 2 * x0 + 2 * (1 - t) * t * mx + t * t * x1, (1 - t) ** 2 * y0 + 2 * (1 - t) * t * my + t * t * y1];
  ctx.beginPath(); for (let i = 0; i <= 40; i++) { const [x, y] = q(p * i / 40); i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); }
  ctx.strokeStyle = color; ctx.lineWidth = 9; ctx.setLineDash([26, 14]); ctx.lineDashOffset = -p * 200; ctx.stroke(); ctx.setLineDash([]);
  const [hx, hy] = q(p), [px, py] = q(Math.max(0, p - 0.03)), ang = Math.atan2(hy - py, hx - px);
  ctx.save(); ctx.translate(hx, hy); ctx.rotate(ang); ctx.beginPath(); ctx.moveTo(26, 0); ctx.lineTo(-18, -20); ctx.lineTo(-18, 20); ctx.closePath(); ctx.fillStyle = color; ctx.fill(); ctx.restore();
}

// ═════════════════════════ HARDWARE (blueprint cutaways) ═════════════════════════
// Side-view silhouettes in a 1000 x 500 box centred on (0,0). Each = outline polygon + inner detail lines + callout anchors.
const S = {
  jet: { o: [[-470, 20], [-420, -10], [-250, -30], [-120, -40], [-60, -120], [20, -150], [60, -150], [40, -40], [250, -35], [380, -20], [470, 5], [380, 25], [250, 35], [60, 40], [140, 150], [100, 160], [-40, 45], [-300, 40], [-420, 120], [-470, 120], [-430, 35]],
    d: [[[-330, -5], [-250, -5]], [[230, -30], [330, -60], [380, -20]], [[-120, 0], [200, 0]]], a: { ENGINE: [-380, 20], COCKPIT: [300, -45], WING: [80, 120], RADAR: [440, 5] } },
  missile: { o: [[-440, -55], [260, -55], [380, -35], [470, 0], [380, 35], [260, 55], [-440, 55], [-470, 140], [-360, 55], [-360, -55], [-470, -140]],
    x: [[-60, -55], [0, -110], [60, -110], [40, -55]], y: [[-60, 55], [0, 110], [60, 110], [40, 55]],
    d: [[[-200, -55], [-200, 55]], [[100, -55], [100, 55]], [[260, -55], [260, 55]]], a: { WARHEAD: [380, 0], GUIDANCE: [200, 0], MOTOR: [-300, 0], FINS: [-450, 70] } },
  ship: { o: [[-480, 20], [470, 20], [440, 110], [-420, 110]].concat([]),
    x: [[-300, 20], [-300, -40], [-120, -40], [-120, -150], [-60, -150], [-60, -40], [80, -40], [80, -90], [160, -90], [160, 20]],
    d: [[[-90, -150], [-90, -230]], [[-130, -200], [-50, -200]], [[260, 20], [260, -20], [330, -20]]], a: { RADAR: [-90, -220], BRIDGE: [-90, -80], GUN: [320, -20], HULL: [0, 80] } },
  submarine: { o: [[-460, 0], [-400, -60], [-100, -80], [300, -80], [430, -50], [470, 0], [430, 50], [300, 80], [-100, 80], [-400, 60]],
    x: [[40, -80], [70, -170], [210, -170], [230, -80]], d: [[[-470, -40], [-470, 40]], [[-100, -80], [-100, 80]], [[200, -80], [200, 80]]], a: { SAIL: [140, -150], REACTOR: [-50, 0], TORPEDO: [440, 0], PROPULSOR: [-450, 0] } },
  tank: { o: [[-440, 40], [440, 40], [400, 140], [-400, 140]], x: [[-300, 40], [-260, -40], [160, -40], [220, 40]],
    d: [[[160, -10], [480, -20]], [[-60, -40], [-40, -90], [60, -90], [80, -40]]].concat([...Array(6)].map((_, i) => [[-330 + i * 130, 90], [-330 + i * 130, 91]])), a: { GUN: [420, -20], TURRET: [0, -40], ARMOUR: [-200, 0], TRACKS: [0, 120] } },
  drone: { o: [[-420, 0], [-300, -40], [200, -50], [420, -20], [440, 0], [420, 20], [200, 40], [-300, 30]], x: [[-100, -20], [-160, -230], [-60, -230], [80, -20]],
    d: [[[-440, -70], [-440, 70]], [[300, -50], [380, -45]]], a: { SENSORS: [400, 30], WING: [-110, -200], ENGINE: [-420, 0], AVIONICS: [100, 0] } },
  radar: { o: [[-120, 200], [120, 200], [60, 40], [-60, 40]], x: [[-260, -220], [260, -220], [300, -40], [-300, -40]],
    d: [[[0, 40], [0, -40]], ...[...Array(6)].map((_, i) => [[-250 + i * 100, -200], [-270 + i * 108, -60]])], a: { ARRAY: [0, -140], MAST: [0, 40], BASE: [0, 180] } },
  satellite: { o: [[-90, -90], [90, -90], [90, 90], [-90, 90]], x: [[-460, -60], [-130, -60], [-130, 60], [-460, 60]], y: [[130, -60], [460, -60], [460, 60], [130, 60]],
    d: [[[-90, 0], [-130, 0]], [[90, 0], [130, 0]], [[0, -90], [0, -170]], ...[...Array(4)].map((_, i) => [[-380 + i * 80, -60], [-380 + i * 80, 60]])], a: { SOLAR: [-300, 0], PAYLOAD: [0, 0], ANTENNA: [0, -160] } },
  helicopter: { o: [[-460, -10], [-100, -20], [-40, -90], [200, -90], [300, -40], [330, 30], [250, 80], [-40, 80], [-120, 20], [-460, 10]],
    d: [[[-420, -260], [520, -260]], [[60, -90], [60, -260]], [[-470, -60], [-470, 60]], [[-40, 120], [260, 120]]], a: { ROTOR: [60, -250], COCKPIT: [260, -20], TAIL: [-430, 0] } },
};
S.ship.o = [[-480, 20], [470, 20], [440, 110], [-420, 110]];
S.tank.w = [-330, -200, -70, 60, 190, 320].map((x) => [x, 95, 42]);
S.helicopter.w = [[-470, 0, 40]];
export const HW_KINDS = Object.keys(S);
const poly = (pts) => { ctx.beginPath(); pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.closePath(); };
/** blueprint draw-on of a hardware silhouette at (cx, cy), scale s. p = draw progress, lt for the scan line */
export function hardware(kind, cx, cy, s, p, lt, accent) {
  const sh = S[kind] || S.missile;
  ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s);
  // blueprint grid under it
  ctx.strokeStyle = hexA(accent, 0.12); ctx.lineWidth = 1.5 / s;
  for (let x = -500; x <= 500; x += 50) { ctx.beginPath(); ctx.moveTo(x, -300); ctx.lineTo(x, 300); ctx.stroke(); }
  for (let y = -300; y <= 300; y += 50) { ctx.beginPath(); ctx.moveTo(-500, y); ctx.lineTo(500, y); ctx.stroke(); }
  const parts = [sh.o, sh.x, sh.y].filter(Boolean);
  ctx.setLineDash([4000 * clamp(p * 1.3), 4000]);
  ctx.shadowColor = accent; ctx.shadowBlur = 22;
  parts.forEach((pt) => { poly(pt); ctx.fillStyle = hexA(accent, 0.2 * clamp(p * 2 - 1)); ctx.fill(); ctx.strokeStyle = accent; ctx.lineWidth = 6 / s; ctx.stroke(); });
  ctx.shadowBlur = 0;
  // exhaust plume for things that fly
  if (p >= 1 && ['missile', 'jet', 'drone'].includes(kind)) {
    const ex = sh.o.reduce((m, q) => Math.min(m, q[0]), 0), fl = 1 + 0.25 * Math.sin(lt * 40) + 0.15 * Math.sin(lt * 23);
    const g = ctx.createLinearGradient(ex, 0, ex - 260 * fl, 0); g.addColorStop(0, 'rgba(255,220,140,0.95)'); g.addColorStop(0.4, 'rgba(255,140,40,0.6)'); g.addColorStop(1, 'rgba(255,80,20,0)');
    ctx.beginPath(); ctx.moveTo(ex, -40); ctx.quadraticCurveTo(ex - 140 * fl, -30, ex - 260 * fl, 0); ctx.quadraticCurveTo(ex - 140 * fl, 30, ex, 40); ctx.closePath(); ctx.fillStyle = g; ctx.fill();
  }
  ctx.setLineDash([]);
  (sh.w || []).forEach(([x, y, r]) => { ctx.beginPath(); ctx.arc(x, y, r, 0, TAU * clamp(p * 1.3)); ctx.strokeStyle = accent; ctx.lineWidth = 5 / s; ctx.stroke(); });
  ctx.globalAlpha = clamp(p * 2 - 1);
  (sh.d || []).forEach((l) => line(l, hexA(accent, 0.7), 3 / s));
  ctx.globalAlpha = 1;
  // scan beam
  if (p > 0.5) { const sx = -500 + ((lt * 500) % 1000); const g = ctx.createLinearGradient(sx - 80, 0, sx, 0); g.addColorStop(0, hexA(accent, 0)); g.addColorStop(1, hexA(accent, 0.35)); ctx.fillStyle = g; ctx.fillRect(sx - 80, -260, 80, 520); ctx.fillStyle = accent; ctx.fillRect(sx, -260, 3, 520); }
  ctx.restore();
  return Object.entries(sh.a || {}).map(([k, [x, y]]) => ({ k, x: cx + x * s, y: cy + y * s }));
}
/** callout label from an anchor point to a side box */
export function callout(a, label, side, y, p, accent) {
  if (p <= 0) return;
  const bx = side < 0 ? 80 : 1000, ex = lerp(a.x, bx, eo(p));
  line([[a.x, a.y], [lerp(a.x, (a.x + bx) / 2, eo(p)), y], [ex, y]], accent, 3);
  circle(a.x, a.y, 9, accent);
  if (p > 0.6) { ctx.font = FONT(32); const w = ctx.measureText(label).width + 30; const x = side < 0 ? bx : bx - w; ctx.save(); ctx.globalAlpha = seg(p, 0.6, 1); rr(x, y - 26, w, 52, 8); ctx.fillStyle = 'rgba(10,36,74,0.9)'; ctx.fill(); ctx.strokeStyle = accent; ctx.lineWidth = 2; ctx.stroke(); txt(label, x + w / 2, y + 2, 32, P.white); ctx.restore(); }
}
/** spec rows (label · value) */
export function specs(rows, x, y, w, lt, accent) {
  rows.slice(0, 4).forEach(([k, v], i) => {
    const p = eob(seg(lt, 0.5 + i * 0.25, 0.85 + i * 0.25)); if (p <= 0) return;
    const yy = y + i * 108;
    ctx.save(); ctx.globalAlpha = clamp(p); ctx.translate(lerp(80, 0, p), 0);
    rr(x, yy, w, 92, 14); ctx.fillStyle = P.panel; ctx.fill(); ctx.strokeStyle = hexA(accent, 0.5); ctx.lineWidth = 2; ctx.stroke();
    ctx.fillStyle = accent; ctx.fillRect(x, yy, 10, 92);
    txt(String(k).toUpperCase(), x + 36, yy + 47, 32, P.dim, 'left');
    const f = fit(String(v).toUpperCase(), w * 0.55, 44, 1, 26); txt(f.lines[0] || '', x + w - 30, yy + 47, f.size, accent, 'right');
    ctx.restore();
  });
}

// ═════════════════════════ CAPTIONS ═════════════════════════
// 1-3 words, Inter Black, white with thick dark outline, the * word in the accent colour, on a dark pill.
export const CAPLOOK = { font: FONT(88), y: 1455, maxW: 940, fg: P.white };
export function captionStrip(words, x, y, sc = 1, on = -1, accent = P.gold, look = CAPLOOK) {
  ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc); ctx.font = look.font; ctx.textBaseline = 'middle'; ctx.textAlign = 'left'; ctx.lineJoin = 'round';
  const sp = 30, ws = words.map((w) => ctx.measureText(w).width), tw = ws.reduce((a, b) => a + b, 0) + sp * (words.length - 1);
  const k = Math.min(1, look.maxW / (tw + 50)); ctx.scale(k, k);
  let cx = -tw / 2; words.forEach((w, i) => {
    if (i === on) { rr(cx - 16, -56, ws[i] + 32, 112, 20); ctx.fillStyle = accent; ctx.fill(); ctx.fillStyle = P.ink; ctx.fillText(w, cx, 6); }
    else { ctx.lineWidth = 18; ctx.strokeStyle = 'rgba(0,0,0,0.92)'; ctx.strokeText(w, cx, 6); ctx.fillStyle = look.fg; ctx.fillText(w, cx, 6); }
    cx += ws[i] + sp;
  });
  ctx.restore();
}

// ═════════════════════════ HERO STORIES ═════════════════════════
export const HERO_ACCENT = '#F2C14E';
function tricolour(x, y, w, h = 12) { const s = w / 3; ctx.fillStyle = P.saffron; ctx.fillRect(x, y, s, h); ctx.fillStyle = P.white; ctx.fillRect(x + s, y, s, h); ctx.fillStyle = P.indiaGreen; ctx.fillRect(x + 2 * s, y, s, h); }
/** name plate: rank + name, unit, date */
export function heroPlate(o, accent, lt) {
  const p = eob(seg(lt, 0, 0.4));
  ctx.save(); ctx.translate(540, 760); ctx.scale(lerp(0.8, 1, p), lerp(0.8, 1, p)); ctx.globalAlpha = clamp(p * 1.4);
  panel(-470, -330, 940, 660, accent); tricolour(-470, -330, 940, 14);
  // silhouette of a saluting soldier, drawn as one flat shape
  ctx.save(); ctx.translate(0, -150); ctx.fillStyle = hexA(accent, 0.9);
  circle(0, -60, 46, hexA(accent, 0.9)); ctx.beginPath(); ctx.ellipse(0, -100, 62, 18, 0, Math.PI, TAU); ctx.fill();
  ctx.beginPath(); ctx.moveTo(-70, 0); ctx.quadraticCurveTo(0, -20, 70, 0); ctx.lineTo(80, 70); ctx.lineTo(-80, 70); ctx.closePath(); ctx.fill();
  ctx.beginPath(); ctx.moveTo(55, 5); ctx.lineTo(95, -40); ctx.lineTo(40, -78); ctx.lineTo(30, -65); ctx.lineTo(72, -38); ctx.lineTo(45, -10); ctx.closePath(); ctx.fill();
  ctx.restore();
  const nf = fit(String(o.name).toUpperCase(), 860, 66, 2, 40);
  nf.lines.forEach((l, i) => txt(l, 0, 10 + i * nf.size * 1.1, nf.size, P.white));
  const y0 = 10 + nf.lines.length * nf.size * 1.1 + 10;
  const uf = fit(String(o.unit || ''), 840, 38, 2, 26); uf.lines.forEach((l, i) => txt(l, 0, y0 + i * uf.size * 1.2, uf.size, accent));
  txt(String(o.date || '').toUpperCase(), 0, 270, 34, P.dim);
  ctx.restore();
}
/** the medal: star medal on a ribbon, award name, posthumous tag */
export function medal(award, posthumous, accent, lt) {
  const p = eob(seg(lt, 0, 0.5)), sw = Math.sin(lt * 2) * 0.05;
  ctx.save(); ctx.translate(540, 640); ctx.rotate(sw * (1 - clamp(lt / 3)));
  const pvc = /param vir/i.test(award), rib = pvc ? '#7A1F3D' : '#2E7D32';
  ctx.fillStyle = rib; ctx.beginPath(); ctx.moveTo(-70, -330); ctx.lineTo(70, -330); ctx.lineTo(40, -120); ctx.lineTo(-40, -120); ctx.closePath(); ctx.fill();
  ctx.scale(p, p);
  ctx.shadowColor = accent; ctx.shadowBlur = 40;
  ctx.beginPath(); for (let i = 0; i <= 16; i++) { const a = i / 16 * TAU - Math.PI / 2, r = i % 2 ? 90 : 190; ctx.lineTo(Math.cos(a) * r, Math.sin(a) * r); } ctx.closePath();
  const g = ctx.createRadialGradient(-40, -40, 10, 0, 0, 200); g.addColorStop(0, '#FFF3C4'); g.addColorStop(1, '#B8860B'); ctx.fillStyle = g; ctx.fill();
  ctx.shadowBlur = 0; circle(0, 0, 70, '#8B6914'); circle(0, 0, 58, '#D4A73A');
  // chakra spokes
  ctx.strokeStyle = '#5A4108'; ctx.lineWidth = 3; for (let i = 0; i < 24; i++) { const a = i / 24 * TAU + lt * 0.4; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.cos(a) * 52, Math.sin(a) * 52); ctx.stroke(); }
  // light sweep
  const sx = -260 + ((lt * 260) % 700); ctx.save(); ctx.globalCompositeOperation = 'lighter'; const lg = ctx.createLinearGradient(sx - 60, 0, sx + 60, 0); lg.addColorStop(0, 'rgba(255,255,255,0)'); lg.addColorStop(0.5, 'rgba(255,255,255,0.35)'); lg.addColorStop(1, 'rgba(255,255,255,0)'); ctx.fillStyle = lg; ctx.beginPath(); ctx.arc(0, 0, 190, 0, TAU); ctx.fill(); ctx.restore();
  ctx.restore();
  const q = clamp(seg(lt, 0.4, 0.8));
  const f = fit(String(award).toUpperCase(), 900, 84, 1, 50); txt(f.lines[0], 540, 960, f.size, accent, 'center', q);
  if (posthumous) { ctx.save(); ctx.globalAlpha = q; ctx.font = FONT(34); const w = ctx.measureText('POSTHUMOUS').width + 50; rr(540 - w / 2, 1020, w, 58, 29); ctx.strokeStyle = P.white; ctx.lineWidth = 3; ctx.stroke(); txt('POSTHUMOUS', 540, 1051, 34, P.white); ctx.restore(); }
}
/** a key fact, typed on, with a small label */
export function factCard(label, text, accent, lt, motif = 'ridge', seed = 0) {
  const p = eo(seg(lt, 0, 0.3));
  backdropMotif(motif, accent, lt, seed);
  const f = fit(String(text), 820, 58, 6, 36), lh = f.size * 1.22, h = f.lines.length * lh + 170;
  ctx.save(); ctx.globalAlpha = p; ctx.translate(0, lerp(50, 0, p) - 170);
  panel(70, 760 - h / 2, 940, h, accent);
  if (label) { ctx.font = FONT(32); const w = ctx.measureText(String(label).toUpperCase()).width + 44; rr(540 - w / 2, 760 - h / 2 - 28, w, 56, 28); ctx.fillStyle = accent; ctx.fill(); txt(String(label).toUpperCase(), 540, 760 - h / 2 + 2, 32, P.ink); }
  const total = f.lines.join(' ').length, shown = Math.round(total * clamp(seg(lt, 0.1, 0.1 + total * 0.022)));
  let used = 0; f.lines.forEach((l, i) => { txt(l.slice(0, Math.max(0, shown - used)), 540, 760 - h / 2 + 95 + i * lh, f.size, P.white); used += l.length + 1; });
  ctx.restore();
}

/** lower-third motion under a fact: a mountain ridge with an advancing route, or a radar sweep */
export function backdropMotif(motif, accent, lt, seed = 0) {
  const y0 = 1330;
  if (motif === 'ridge') {
    const pts = []; for (let i = 0; i <= 24; i++) { const x = -40 + i * 48; const hgt = 120 + 170 * Math.sin(i / 24 * Math.PI) + 60 * Math.sin(i * 1.7 + seed) * (rnd(i + seed) - 0.3); pts.push([x, y0 - hgt]); }
    ctx.beginPath(); ctx.moveTo(-40, y0 + 40); pts.forEach(([x, y]) => ctx.lineTo(x, y)); ctx.lineTo(1120, y0 + 40); ctx.closePath();
    const g = ctx.createLinearGradient(0, y0 - 320, 0, y0); g.addColorStop(0, hexA(accent, 0.28)); g.addColorStop(1, hexA(accent, 0.04)); ctx.fillStyle = g; ctx.fill();
    ctx.beginPath(); pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.strokeStyle = hexA(accent, 0.7); ctx.lineWidth = 3; ctx.stroke();
    const top = pts.reduce((a, b) => (b[1] < a[1] ? b : a)); const st = [80, y0 - 30];
    const pr = clamp(seg(lt, 0.3, 2.6)); const cx = lerp(st[0], top[0], pr), cy = lerp(st[1], top[1], eo(pr));
    ctx.setLineDash([16, 12]); line([st, [cx, cy]], P.saffron, 5); ctx.setLineDash([]);
    circle(cx, cy, 10, P.saffron);
    if (pr >= 1) { line([[top[0], top[1]], [top[0], top[1] - 70]], P.white, 4); const w = Math.sin(lt * 5) * 6; ctx.fillStyle = P.saffron; ctx.fillRect(top[0], top[1] - 70, 50, 12 + w * 0.1); ctx.fillStyle = P.white; ctx.fillRect(top[0], top[1] - 58, 50, 12); ctx.fillStyle = P.indiaGreen; ctx.fillRect(top[0], top[1] - 46, 50, 12); }
  } else {
    ctx.save(); ctx.translate(540, y0 - 110);
    [80, 160, 240].forEach((r) => { ctx.beginPath(); ctx.arc(0, 0, r, Math.PI, TAU); ctx.strokeStyle = hexA(accent, 0.25); ctx.lineWidth = 2; ctx.stroke(); });
    const a = Math.PI + ((lt * 1.2) % 1) * Math.PI; line([[0, 0], [Math.cos(a) * 240, Math.sin(a) * 240]], hexA(accent, 0.7), 3);
    for (let i = 0; i < 5; i++) { const b = Math.PI + rnd(i + seed) * Math.PI, r = 60 + rnd(i * 3 + seed) * 170, on = ((a - b + TAU) % TAU) < 1.2; if (on) circle(Math.cos(b) * r, Math.sin(b) * r, 8, i % 2 ? P.red : accent); }
    ctx.restore();
  }
}

/** the story's sentence in a dark strip under the top bar (like a subtitle card) */
/** cold-open hook: kicker pill + huge outlined headline slammed over the opening visual (no box) */
export function hookText(kicker, title, accent, t, end, y0 = 300) {
  const out = clamp((end - t) / 0.3), a = Math.min(1, out);
  const f = fit(String(title).toUpperCase(), 960, 96, 3, 56), lh = f.size * 1.08;
  ctx.save(); ctx.globalAlpha = a; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
  if (kicker) {
    const kp = eob(seg(t, 0, 0.25)); ctx.font = FONT(36); const kw = ctx.measureText(String(kicker).toUpperCase()).width + 56;
    ctx.save(); ctx.translate(540, y0); ctx.scale(kp, kp); rr(-kw / 2, -32, kw, 64, 32); ctx.fillStyle = accent; ctx.fill();
    ctx.lineWidth = 4; ctx.strokeStyle = 'rgba(0,0,0,0.85)'; ctx.stroke(); txt(String(kicker).toUpperCase(), 0, 2, 36, P.ink); ctx.restore();
  }
  f.lines.forEach((l, i) => {
    const p = eob(seg(t, 0.08 + i * 0.12, 0.3 + i * 0.12)); if (p <= 0) return;
    ctx.save(); ctx.translate(540, y0 + 110 + i * lh); ctx.scale(lerp(1.6, 1, p), lerp(1.6, 1, p)); ctx.globalAlpha = a * clamp(p * 2);
    ctx.font = FONT(f.size); ctx.lineWidth = 16; ctx.strokeStyle = 'rgba(0,0,0,0.95)'; ctx.strokeText(l, 0, 0);
    ctx.fillStyle = i === 0 ? P.gold : P.white; ctx.fillText(l, 0, 0); ctx.restore();
  });
  ctx.restore();
}
/** a number from the story that counts up; hours get a running clock, heights get a measuring scale. o = { value: '8', label: 'TANKS DESTROYED' } */
export function countBadge(o, accent, lt) {
  const n = parseFloat(String(o.value).replace(/,/g, '')), k = eo(seg(lt, 0.15, 1.3)), p = eob(seg(lt, 0, 0.3)), lab = String(o.label || '').toUpperCase();
  const dec = (String(o.value).split('.')[1] || '').length, now = isFinite(n) ? (n * k).toLocaleString('en-IN', { minimumFractionDigits: dec, maximumFractionDigits: dec }) : String(o.value);
  const clock = /HOUR|MINUTE|DAY/.test(lab), high = /HIGH|HEIGHT|CLIFF|CLIMB|WALL|ALTITUDE|TO THE TOP/.test(lab);
  ctx.save(); ctx.translate(540, 330); ctx.scale(p, p); ctx.font = FONT(150); const w = Math.max(430, ctx.measureText(String(o.value)).width + (clock ? 330 : 130));
  rr(-w / 2, -125, w, 250, 34); ctx.fillStyle = 'rgba(4,14,36,0.86)'; ctx.fill(); ctx.strokeStyle = accent; ctx.lineWidth = 6; ctx.stroke();
  const dx = clock ? 70 : 0; txt(now, dx, -28, 140, accent); const f = fit(lab, w - 50 - (clock ? 130 : 0), 44, 1, 26); txt(f.lines[0] || '', dx, 76, f.size, P.white);
  if (clock) { const cx = -w / 2 + 105; circle(cx, 0, 66, P.white); circle(cx, 0, 56, '#0B1E42'); const a = lt * 5; line([[cx, 0], [cx + Math.sin(a) * 44, -Math.cos(a) * 44]], accent, 7); line([[cx, 0], [cx + Math.sin(a / 12) * 30, -Math.cos(a / 12) * 30]], P.white, 8); }
  ctx.restore();
  if (high) { const y0 = 1330, y1 = 560, y = lerp(y0, y1, k); line([[70, y0], [70, y1]], 'rgba(255,255,255,0.45)', 8); for (let i = 0; i <= 8; i++) line([[70, lerp(y0, y1, i / 8)], [i % 4 ? 96 : 116, lerp(y0, y1, i / 8)]], 'rgba(255,255,255,0.7)', 5); line([[70, y0], [70, y]], accent, 12); ctx.beginPath(); ctx.moveTo(84, y); ctx.lineTo(130, y - 24); ctx.lineTo(130, y + 24); ctx.closePath(); ctx.fillStyle = accent; ctx.fill(); }
}
export function topStrip(text, accent, lt) {
  const p = eo(seg(lt, 0, 0.3)); const f = fit(String(text), 940, 40, 4, 28), lh = f.size * 1.25, h = f.lines.length * lh + 40;
  ctx.save(); ctx.globalAlpha = p; rr(40, 172, 1000, h, 16); ctx.fillStyle = 'rgba(10,36,74,0.82)'; ctx.fill(); ctx.fillStyle = accent; ctx.fillRect(40, 172, 8, h);
  f.lines.forEach((l, i) => txt(l, 540, 172 + 20 + lh / 2 + i * lh, f.size, P.white)); ctx.restore();
}

// ═════════════════════════ REAL-PERSON NEWS STORY ═════════════════════════
/** Photo of the person loaded by main.js before rendering (script.photo), or null. */
export const PHOTO = { img: null };
/** opening plate for a real-person news story: photo (slow push-in), name, role, hometown. Readable from frame 1. */
export function personPlate(o, accent, lt) {
  const p = eob(seg(lt, 0, 0.35));
  const img = PHOTO.img;
  const bx = 90, by = 160, bw = 900, bh = 790;
  ctx.save(); ctx.globalAlpha = clamp(0.35 + p);
  if (img && img.width) {
    ctx.save();
    ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 28); ctx.clip();
    const z = 1.04 + 0.08 * clamp(lt / 6);           // slow push-in on the face
    const s = Math.max(bw / img.width, bh / img.height) * z;
    const w = img.width * s, h = img.height * s;
    ctx.drawImage(img, bx + (bw - w) / 2, by + (bh - h) * 0.35, w, h); // bias up: faces sit in the top half
    const g = ctx.createLinearGradient(0, by + bh * 0.55, 0, by + bh); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,0.75)');
    ctx.fillStyle = g; ctx.fillRect(bx, by, bw, bh);
    ctx.restore();
    ctx.strokeStyle = accent; ctx.lineWidth = 6; ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 28); ctx.stroke();
  } else {
    panel(bx, by, bw, bh, accent);
    circle(540, by + 330, 150, hexA(accent, 0.85));
    ctx.fillStyle = hexA(accent, 0.85); ctx.beginPath(); ctx.ellipse(540, by + 720, 260, 190, 0, Math.PI, Math.PI * 2); ctx.fill();
  }
  tricolour(bx, by + bh + 18, bw, 14);
  const nf = fit(String(o.name || '').toUpperCase(), 900, 78, 2, 46);
  const y0 = by + bh + 92;
  nf.lines.forEach((l, i) => txt(l, 540, y0 + i * nf.size * 1.08, nf.size, P.white));
  let y = y0 + nf.lines.length * nf.size * 1.08 + 8;
  if (o.role) { const rf = fit(String(o.role), 880, 42, 2, 30); rf.lines.forEach((l, i) => txt(l, 540, y + i * rf.size * 1.2, rf.size, accent)); y += rf.lines.length * rf.size * 1.2 + 10; }
  if (o.hometown) { const hf = fit(String(o.hometown).toUpperCase(), 900, 34, 1, 22); txt(hf.lines[0] || '', 540, y + 10, hf.size, P.dim); }
  ctx.restore();
}

// ═════════════════════════ REAL PHOTOS ═════════════════════════
/** scene.img -> { img, blur } loaded by main.js before the first frame */
export const IMAGES = {};
/** real photo: sharp picture that keeps moving, a soft copy of it behind, label and credit */
export function photoShot(o, accent, lt, d, seed = 0) {
  const im = IMAGES[o.img]; if (!im) return false;
  const { img, blur } = im, back = Math.max(W / blur.width, H / blur.height) * 1.15;
  ctx.imageSmoothingEnabled = true; ctx.drawImage(blur, (W - blur.width * back) / 2, (H - blur.height * back) / 2, blur.width * back, blur.height * back);
  ctx.fillStyle = 'rgba(4,12,30,0.45)'; ctx.fillRect(-300, -300, W + 600, H + 600);
  const by = 190, bh = 1090, k = eo(clamp(lt / Math.max(1.5, d))), z = lerp(1.0, 1.12, seed % 2 ? 1 - k : k);
  const s = Math.max((W + 60) / img.width, bh / img.height) * z, w = img.width * s, h = img.height * s, slack = w - W;
  const px = lerp(0.38, 0.62, seed % 4 < 2 ? k : 1 - k);
  ctx.save(); ctx.beginPath(); ctx.rect(-300, by, W + 600, bh); ctx.clip();
  ctx.drawImage(img, -slack * px, by + (bh - h) * 0.4, w, h);
  const g = ctx.createLinearGradient(0, by + bh * 0.62, 0, by + bh); g.addColorStop(0, 'rgba(3,10,26,0)'); g.addColorStop(1, 'rgba(3,10,26,0.88)'); ctx.fillStyle = g; ctx.fillRect(-300, by, W + 600, bh); ctx.restore();
  ctx.fillStyle = accent; ctx.fillRect(-300, by + bh, W + 600, 6);
  if (o.label && !o.quiet) {
    const p = eo(seg(lt, 0.12, 0.4)), f = fit(String(o.label).toUpperCase(), 860, 62, 2, 40), lh = f.size * 1.1, top = by + bh - 50 - f.lines.length * lh;
    ctx.save(); ctx.globalAlpha = p; ctx.translate(lerp(-120, 0, p), 0); ctx.fillStyle = accent; ctx.fillRect(56, top - 4, 12, f.lines.length * lh);
    f.lines.forEach((l, i) => txt(l, 92, top + lh / 2 + i * lh - 2, f.size, P.white, 'left')); ctx.restore();
  }
  if (o.label && o.quiet) txt(String(o.label), 30, by + bh + 34, 28, 'rgba(255,255,255,0.92)', 'left');  // under a big headline: still say what the picture is
  if (o.credit) txt(o.credit, W - 30, by + bh + (o.label && o.quiet ? 72 : 32), 21, 'rgba(255,255,255,0.72)', 'right');
  return true;
}

// ═════════════════════════ PLAY ALONG ═════════════════════════
/** countdown ring: seconds left in the middle */
function ring(x, y, r, left, total, accent) {
  const p = clamp(left / total); circle(x, y, r, 'rgba(4,14,36,0.92)');
  ctx.beginPath(); ctx.arc(x, y, r - 10, -Math.PI / 2, -Math.PI / 2 + TAU * p); ctx.strokeStyle = p < 0.34 ? P.red : accent; ctx.lineWidth = 16; ctx.lineCap = 'round'; ctx.stroke();
  const n = Math.max(1, Math.ceil(left)), beat = 1 + 0.16 * (left % 1); ctx.save(); ctx.translate(x, y + 4); ctx.scale(beat, beat); txt(String(n), 0, 0, r * 0.95, P.white); ctx.restore();
}
/** quiz: question, three options, countdown, then the right one turns green. c = { ask, from, to } in film time */
export function quizCard(o, accent, t, c) {
  const lt = t - c.ask, shown = t >= c.to;
  const p = eob(seg(lt, 0, 0.3)), f = fit(String(o.question), 860, 74, 3, 46), lh = f.size * 1.14, qh = f.lines.length * lh + 110;
  ctx.save(); ctx.translate(540, 250 + qh / 2); ctx.scale(lerp(0.8, 1, p), lerp(0.8, 1, p)); ctx.globalAlpha = clamp(p);
  rr(-480, -qh / 2, 960, qh, 32); ctx.fillStyle = 'rgba(4,14,36,0.9)'; ctx.fill(); ctx.strokeStyle = accent; ctx.lineWidth = 5; ctx.stroke();
  ctx.font = FONT(34); rr(-120, -qh / 2 - 32, 240, 64, 32); ctx.fillStyle = accent; ctx.fill(); txt('QUIZ TIME', 0, -qh / 2 + 2, 34, P.ink);
  f.lines.forEach((l, i) => txt(l, 0, -qh / 2 + 62 + lh / 2 + i * lh, f.size, P.white)); ctx.restore();
  const y0 = 250 + qh + 50;
  o.options.forEach((op, i) => {
    const q = eob(seg(lt, 0.25 + i * 0.14, 0.55 + i * 0.14)); if (q <= 0) return;
    const right = i === o.answer, y = y0 + i * 168, hit = shown && right ? 1 + 0.05 * Math.sin(Math.min(1, (t - c.to) * 3) * Math.PI) : 1;
    ctx.save(); ctx.globalAlpha = clamp(q) * (shown && !right ? 0.38 : 1); ctx.translate(540 + lerp(i % 2 ? 300 : -300, 0, q), y + 70); ctx.scale(hit, hit);
    rr(-480, -70, 960, 140, 28); ctx.fillStyle = shown && right ? '#16A34A' : 'rgba(255,255,255,0.96)'; ctx.fill();
    circle(-400, 0, 44, shown && right ? P.white : accent); txt('ABC'[i], -400, 3, 46, P.ink);
    const of = fit(String(op), 720, 58, 1, 32); txt(of.lines[0] || '', -325, 3, of.size, shown && right ? P.white : P.ink, 'left');
    if (shown && right) line([[372, 2], [396, 26], [440, -26]], P.white, 13);
    ctx.restore();
  });
  const ry = y0 + 3 * 168 + 105;
  if (t >= c.from && !shown) ring(540, ry, 92, c.to - t, c.to - c.from, accent);
}
/** SSB practice: a word or situation, a countdown, then one sample answer under it. o.step = [2, 4] shows the progress */
export function challengeCard(o, accent, t, c) {
  const col = o.step ? [accent, '#4FD1E8', P.gold, '#7BE495'][(o.step[0] - 1) % 4] : accent, shown = o.answer && t >= c.to, k = shown ? eo(seg(t - c.to, 0, 0.35)) : 0;
  const p = eob(seg(t - c.ask, 0, 0.35)), one = String(o.text).split(/\s+/).length <= 2;
  const f = fit(one ? String(o.text).toUpperCase() : String(o.text), 840, one ? 170 : 72, one ? 1 : 6, 46), lh = f.size * 1.16, h = f.lines.length * lh + 130;
  txt(String(o.kicker || 'YOUR TURN').toUpperCase(), 540, 232, 40, col);
  if (o.step) for (let i = 0; i < o.step[1]; i++) { const w = 120, x = 540 + (i - (o.step[1] - 1) / 2) * (w + 18); rr(x - w / 2, 276, w, 12, 6); ctx.fillStyle = i < o.step[0] - 1 || (i === o.step[0] - 1 && shown) ? col : 'rgba(255,255,255,0.25)'; ctx.fill(); if (i === o.step[0] - 1 && !shown) { rr(x - w / 2, 276, w * clamp((t - c.ask) / (c.to - c.ask)), 12, 6); ctx.fillStyle = col; ctx.fill(); } }
  const top = 340, mid = Math.max(top + h / 2, 620), y = lerp(mid, top + h / 2, k);
  ctx.save(); ctx.translate(540, y); ctx.scale(p, p); rr(-480, -h / 2, 960, h, 36); ctx.fillStyle = P.white; ctx.fill(); ctx.fillStyle = col; rr(-480, h / 2 - 14, 960, 14, 7); ctx.fill();
  f.lines.forEach((l, i) => txt(l, 0, -h / 2 + 62 + lh / 2 + i * lh, f.size, P.ink)); ctx.restore();
  if (t >= c.from && t < c.to) ring(540, Math.min(1230, y + h / 2 + 190), 120, c.to - t, c.to - c.from, col);
  if (shown) {
    const q = eob(seg(t - c.to, 0.08, 0.4)), y0 = top + h + 62; let size = 74, g, gh, bh;
    do { g = fit(String(o.answer), 870, size, 9, size); gh = g.size * 1.2; bh = g.lines.length * gh + 104; size -= 4; } while (y0 + bh > 1372 && size >= 36);  // stays clear of the captions

    ctx.save(); ctx.globalAlpha = clamp(q); ctx.translate(0, lerp(80, 0, q)); rr(60, y0, 960, bh, 34); ctx.fillStyle = 'rgba(4,14,36,0.93)'; ctx.fill(); ctx.strokeStyle = '#22C55E'; ctx.lineWidth = 6; ctx.stroke();
    rr(350, y0 - 33, 380, 66, 33); ctx.fillStyle = '#22C55E'; ctx.fill(); txt('SAMPLE ANSWER', 540, y0 + 2, 36, P.ink);
    g.lines.forEach((l, i) => { const e = clamp(seg(t - c.to, 0.2 + i * 0.12, 0.45 + i * 0.12)); txt(l, 540, y0 + 60 + gh / 2 + i * gh, g.size, P.white, 'center', e); }); ctx.restore();
  }
}
/** weak answer against the strong one */
export function versusCard(o, accent, lt, cont) {
  const box = (y, h, col, mark, head, text, p) => {
    if (p <= 0) return; ctx.save(); ctx.globalAlpha = clamp(p); ctx.translate(0, lerp(60, 0, p));
    rr(60, y, 960, h, 30); ctx.fillStyle = 'rgba(4,14,36,0.92)'; ctx.fill(); ctx.strokeStyle = col; ctx.lineWidth = 6; ctx.stroke();
    circle(130, y + 74, 38, col); mark(130, y + 74); txt(head, 192, y + 76, 42, col, 'left');
    const f = fit(String(text), 860, 66, 3, 40), lh = f.size * 1.15; f.lines.forEach((l, i) => txt(l, 540, y + 130 + (h - 150) / 2 - (f.lines.length - 1) * lh / 2 + i * lh, f.size, P.white)); ctx.restore();
  };
  box(230, 420, P.red, (x, y) => { line([[x - 14, y - 14], [x + 14, y + 14]], P.white, 9); line([[x + 14, y - 14], [x - 14, y + 14]], P.white, 9); }, 'WEAK ANSWER', o.weak, o.strong ? 1 : eob(seg(lt, 0, 0.3)));
  if (o.strong) box(710, 480, '#22C55E', (x, y) => line([[x - 16, y], [x - 3, y + 14], [x + 18, y - 14]], P.white, 9), 'STRONG ANSWER', o.strong, cont ? 1 : eob(seg(lt, 0, 0.3)));
}
/** last card: one question, two choices to answer in the comments */
export function askCard(o, accent, lt) {
  const p = eob(seg(lt, 0, 0.3)), f = fit(String(o.question), 860, String(o.question).split(/\s+/).length < 3 ? 150 : 76, 4, 46), lh = f.size * 1.14, h = f.lines.length * lh + 150;
  ctx.save(); ctx.translate(540, 250 + h / 2); ctx.scale(lerp(0.85, 1, p), lerp(0.85, 1, p)); ctx.globalAlpha = clamp(p);
  rr(-480, -h / 2, 960, h, 40); ctx.fillStyle = P.white; ctx.fill(); ctx.beginPath(); ctx.moveTo(-330, h / 2 - 4); ctx.lineTo(-300, h / 2 + 62); ctx.lineTo(-220, h / 2 - 4); ctx.closePath(); ctx.fill();
  f.lines.forEach((l, i) => txt(l, 0, -h / 2 + 75 + lh / 2 + i * lh, f.size, P.ink)); ctx.restore();
  const y = 250 + h + 130, ch = o.choices || [];
  ch.forEach((c, i) => {
    const q = eob(seg(lt, 0.3 + i * 0.15, 0.6 + i * 0.15)), pulse = 1 + 0.025 * Math.sin(lt * 7 + i * Math.PI); if (q <= 0) return;
    ctx.save(); ctx.translate(ch.length > 1 ? 295 + i * 490 : 540, y + 75); ctx.scale(q * pulse, q * pulse); rr(-225, -75, 450, 150, 34); ctx.fillStyle = i ? P.saffron : '#22C55E'; ctx.fill();
    const g = fit(String(c).toUpperCase(), 400, 54, 2, 30); g.lines.forEach((l, k) => txt(l, 0, 3 + (k - (g.lines.length - 1) / 2) * g.size * 1.1, g.size, P.ink)); ctx.restore();
  });
  const y2 = y + (ch.length ? 250 : 40), b = Math.abs(Math.sin(lt * 4)) * 14;
  if (o.small) { const g = fit(String(o.small), 900, 38, 2, 28); g.lines.forEach((l, i) => txt(l, 540, y2 + 170 + i * 46, g.size, 'rgba(255,255,255,0.85)')); }
  txt('COMMENT YOUR ANSWER', 540, y2, 50, accent); line([[540, y2 + 50 + b], [540, y2 + 105 + b]], accent, 10); line([[515, y2 + 82 + b], [540, y2 + 107 + b], [565, y2 + 82 + b]], accent, 10);
}
/** dated steps that light up one after another */
export function timelineCard(title, items, accent, lt, d) {
  const n = items.length, gap = Math.min(250, 940 / n), y0 = 400, step = Math.min(0.9, (d * 0.75) / n);
  if (title) { const f = fit(String(title).toUpperCase(), 920, 58, 1, 36); txt(f.lines[0], 540, 270, f.size, accent); }
  const at = (i) => 0.1 + i * step, grow = clamp((lt - 0.1) / (step * Math.max(1, n - 1)));
  line([[120, y0], [120, y0 + gap * (n - 1)]], 'rgba(255,255,255,0.2)', 10); if (grow > 0) line([[120, y0], [120, y0 + gap * (n - 1) * grow]], accent, 10);
  items.forEach(([when, what], i) => {
    const p = eob(seg(lt, at(i), at(i) + 0.3)), y = y0 + i * gap; circle(120, y, 24, p > 0 ? accent : 'rgba(255,255,255,0.3)'); if (p <= 0) return;
    ctx.save(); ctx.globalAlpha = clamp(p); ctx.translate(lerp(90, 0, p), 0); rr(190, y - 88, 830, 176, 24); ctx.fillStyle = 'rgba(4,14,36,0.88)'; ctx.fill();
    const wf = fit(String(when), 760, 62, 1, 34); txt(wf.lines[0] || '', 226, y - 40, wf.size, accent, 'left'); const f = fit(String(what), 760, 42, 2, 30);
    f.lines.forEach((l, k) => txt(l, 226, y + 22 + k * f.size * 1.08 - (f.lines.length > 1 ? 4 : 0), f.size, P.white, 'left')); ctx.restore();
  });
}
