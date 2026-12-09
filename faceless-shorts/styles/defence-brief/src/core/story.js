// Story scenes: round-headed cartoon soldiers acting out a moment (climb, charge, grenade, rescue...) in a simple
// flat set (mountain night, cliff, bunker line, city building, jungle, tank field, air base, parade ground).
// Everything is a pure function of time. scene = { setting, action, night }.
import { ctx, W, H, TAU, clamp, lerp, seg, eo, eio, eob, rnd, rr, circle, ell, line } from './lib.js';

const C = {
  skin: '#E0A878', skinShade: '#C98E5F', olive: '#4E5B31', oliveDark: '#3B4524', helmet: '#5C6B38', enemy: '#7A6F5A', enemyDark: '#5B5242',
  mask: '#2B2B2B', ink: '#1B1B1F', white: '#FFFFFF', red: '#D62839', flash: '#FFE38A', fire: '#FF8A2A', rock: '#6B6F7A', rockDark: '#4E525C',
  snow: '#E9EEF5', sky1: '#0B1530', sky2: '#22305A', day1: '#7EC8E3', day2: '#CFE9F2', grass: '#5E7D3A', sand: '#B89B6A', smoke: 'rgba(60,60,66,0.55)',
};
const sky = (night, warm = false) => {
  const g = ctx.createLinearGradient(0, 0, 0, H); if (night) { g.addColorStop(0, C.sky1); g.addColorStop(1, warm ? '#4A2E3A' : C.sky2); } else { g.addColorStop(0, C.day1); g.addColorStop(1, C.day2); }
  ctx.fillStyle = g; ctx.fillRect(-300, -300, W + 600, H + 600);
  if (night) { for (let i = 0; i < 60; i++) circle(rnd(i) * W, rnd(i + 50) * 900, 1.5 + rnd(i + 9) * 2, `rgba(255,255,255,${0.3 + rnd(i + 3) * 0.6})`); circle(860, 260, 60, '#F4F1DE'); circle(840, 248, 60, night ? C.sky1 : C.day1); }
};
function mountains(night, y = 1180) {
  const far = night ? '#1E2A4A' : '#8BA3B8', near = night ? '#2C3A5E' : '#6E879C';
  [[far, y - 260, 3], [near, y - 120, 7]].forEach(([c, base, sd]) => {
    ctx.beginPath(); ctx.moveTo(-300, H); for (let x = -300; x <= W + 300; x += 120) ctx.lineTo(x, base - 160 * Math.abs(Math.sin(x * 0.004 + sd)) - rnd(x + sd) * 90); ctx.lineTo(W + 300, H); ctx.closePath(); ctx.fillStyle = c; ctx.fill();
  });
  // snow caps on the far range
  ctx.fillStyle = 'rgba(233,238,245,0.5)'; for (let x = -300; x <= W + 300; x += 120) { const py = y - 260 - 160 * Math.abs(Math.sin(x * 0.004 + 3)) - rnd(x + 3) * 90; ctx.beginPath(); ctx.moveTo(x - 30, py + 40); ctx.lineTo(x, py); ctx.lineTo(x + 30, py + 40); ctx.closePath(); ctx.fill(); }
}
function ground(color, y = 1180) { ctx.fillStyle = color; ctx.fillRect(-300, y, W + 600, H - y + 300); }
function sandbags(x, y, n = 5) { for (let r = 0; r < 2; r++) for (let i = 0; i < n - r; i++) { rr(x + i * 70 + r * 35, y - r * 36, 68, 40, 16); ctx.fillStyle = r ? '#A88E5E' : C.sand; ctx.fill(); ctx.strokeStyle = 'rgba(0,0,0,0.25)'; ctx.lineWidth = 3; ctx.stroke(); } }
function bunker(x, y, flash = 0) {
  rr(x - 150, y - 120, 300, 130, 30); ctx.fillStyle = '#5A5148'; ctx.fill(); sandbags(x - 175, y + 10, 5);
  rr(x - 90, y - 70, 180, 34, 10); ctx.fillStyle = '#161616'; ctx.fill();
  if (flash > 0) { ctx.save(); ctx.globalAlpha = flash; ell(x - 110, y - 53, 50, 22, C.flash); ctx.restore(); }
}
function smokePuff(x, y, r, a) { ctx.save(); ctx.globalAlpha = a; for (let i = 0; i < 5; i++) circle(x + Math.cos(i * 1.3) * r * 0.5, y + Math.sin(i * 1.9) * r * 0.4, r * (0.6 + rnd(i) * 0.4), C.smoke); ctx.restore(); }
function explosion(x, y, p) {
  if (p <= 0 || p >= 1) return;
  const r = 40 + 220 * eo(p); ctx.save(); ctx.globalAlpha = 1 - p;
  for (let i = 0; i < 12; i++) { const a = i / 12 * TAU; ell(x + Math.cos(a) * r * 0.5, y + Math.sin(a) * r * 0.4, r * 0.45, r * 0.35, i % 2 ? C.fire : C.flash); }
  circle(x, y, r * 0.5, '#FFF6D0'); ctx.restore(); smokePuff(x, y - 40 * p, r * 0.8, 0.6 * (1 - p));
}
function tracer(x0, y0, x1, y1, t, color = C.flash) { const k = t % 1; const x = lerp(x0, x1, k), y = lerp(y0, y1, k); line([[x, y], [x + (x1 - x0) * 0.06, y + (y1 - y0) * 0.06]], color, 5); }
function tricolour(x, y, w, h, wave = 0) {
  const s = h / 3; for (let i = 0; i < 3; i++) { ctx.beginPath(); for (let k = 0; k <= 10; k++) { const xx = x + w * k / 10, yy = y + i * s + Math.sin(k * 0.8 + wave) * 6 * k / 10; k ? ctx.lineTo(xx, yy) : ctx.moveTo(xx, yy); } for (let k = 10; k >= 0; k--) { const xx = x + w * k / 10, yy = y + (i + 1) * s + Math.sin(k * 0.8 + wave) * 6 * k / 10; ctx.lineTo(xx, yy); } ctx.closePath(); ctx.fillStyle = ['#FF9933', '#FFFFFF', '#138808'][i]; ctx.fill(); }
  circle(x + w / 2, y + 1.5 * s + Math.sin(5 * 0.8 + wave) * 3, s * 0.32, '#000080');
}

/** a round-headed cartoon person. o = { side: 'friend'|'enemy'|'civ', face: 'calm'|'fierce'|'hurt'|'shout', pose, t, flip, hero } */
export function person(x, y, s, o = {}) {
  const side = o.side || 'friend', t = o.t || 0, pose = o.pose || 'stand', flip = o.flip ? -1 : 1;
  const body = side === 'enemy' ? C.enemy : side === 'civ' ? (o.color || '#3A7BD5') : C.olive, dark = side === 'enemy' ? C.enemyDark : side === 'civ' ? '#2A5EA8' : C.oliveDark;
  ctx.save(); ctx.translate(x, y); ctx.scale(s * flip, s);
  const walk = pose === 'walk' || pose === 'run' ? Math.sin(t * (pose === 'run' ? 16 : 9)) : 0, lean = pose === 'run' ? 0.18 : pose === 'crawl' ? 1.25 : 0;
  ctx.rotate(lean);
  // legs
  const leg = (a, c) => { ctx.save(); ctx.translate(0, -70); ctx.rotate(a); rr(-14, 0, 28, 74, 12); ctx.fillStyle = c; ctx.fill(); rr(-16, 64, 40, 18, 8); ctx.fillStyle = C.ink; ctx.fill(); ctx.restore(); };
  if (pose !== 'kneel') { leg(walk * 0.6, dark); leg(-walk * 0.6, body); } else { leg(-1.3, dark); leg(0.2, body); }
  // torso
  rr(-40, -170, 80, 110, 28); ctx.fillStyle = body; ctx.fill();
  if (side === 'friend') { ctx.fillStyle = dark; ctx.fillRect(-40, -110, 80, 10); }
  // arms: pose decides
  const arm = (a, front, item) => { ctx.save(); ctx.translate(front ? 18 : -10, -150); ctx.rotate(a); rr(-11, 0, 22, 70, 11); ctx.fillStyle = front ? body : dark; ctx.fill(); circle(0, 72, 13, C.skin); if (item === 'rifle') { ctx.save(); ctx.translate(0, 70); ctx.rotate(-a + (o.aim ?? -0.05) - Math.PI / 2 + Math.PI / 2); rr(-10, -12, 120, 16, 4); ctx.fillStyle = '#2A2420'; ctx.fill(); rr(-40, -8, 40, 22, 6); ctx.fillStyle = '#5A3E28'; ctx.fill(); ctx.restore(); } if (item === 'grenade') circle(0, 84, 15, '#39452A'); ctx.restore(); };
  if (pose === 'salute') { arm(0.15, false); ctx.save(); ctx.translate(18, -150); ctx.rotate(-2.5); rr(-11, 0, 22, 62, 11); ctx.fillStyle = body; ctx.fill(); ctx.restore(); }
  else if (pose === 'throw') { const k = o.k ?? 0; arm(0.3, false); arm(lerp(-2.6, -0.4, eo(k)), true, k < 0.5 ? 'grenade' : null); }
  else if (pose === 'climb') { const c = Math.sin(t * 6); arm(-2.9 + c * 0.25, false); arm(-2.7 - c * 0.25, true); }
  else if (pose === 'carry') { arm(-1.2, false); arm(-1.0, true); }
  else if (pose === 'aim' || pose === 'kneel' || pose === 'run' || pose === 'walk' || pose === 'crawl') { arm(-1.45 + walk * 0.1, false); arm(-1.5, true, side === 'civ' ? null : 'rifle'); }
  else { arm(0.15, false); arm(-0.15, true); }
  // head
  ctx.save(); ctx.translate(0, -215);
  circle(0, 0, 58, C.skin); ell(-20, 18, 30, 26, C.skinShade); circle(0, 0, 56, C.skin);
  if (side === 'enemy' && o.mask) { ctx.fillStyle = C.mask; ctx.beginPath(); ctx.arc(0, 0, 58, Math.PI * 0.9, Math.PI * 2.1); ctx.lineTo(56, 18); ctx.lineTo(-56, 18); ctx.closePath(); ctx.fill(); }
  // eyes
  const face = o.face || 'calm', blink = (t * 0.7 + (o.seed || 0)) % 3 < 0.08;
  [[-20, 0], [22, 0]].forEach(([ex, ey]) => {
    if (blink || face === 'hurt') { line([[ex - 10, ey], [ex + 10, ey + (face === 'hurt' ? -6 : 0)]], C.ink, 5); return; }
    ell(ex, ey, 11, 14, C.white); circle(ex + 3, ey + 2, 6, C.ink);
  });
  if (face === 'fierce') { line([[-34, -18], [-10, -10]], C.ink, 6); line([[34, -18], [10, -10]], C.ink, 6); }
  if (side !== 'enemy' || !o.mask) { if (face === 'shout') ell(4, 30, 13, 11, '#5A1E1E'); else line([[-8, 30], [12, 28]], '#7A3B2B', 4); }
  // headgear
  if (side === 'friend') { ctx.beginPath(); ctx.ellipse(0, -18, 66, 52, 0, Math.PI, TAU); ctx.fillStyle = C.helmet; ctx.fill(); rr(-70, -24, 140, 14, 7); ctx.fillStyle = C.oliveDark; ctx.fill(); if (o.hero) { circle(40, -40, 9, '#F2C14E'); } }
  else if (side === 'enemy') { ctx.beginPath(); ctx.ellipse(0, -22, 62, 44, 0, Math.PI, TAU); ctx.fillStyle = '#3A3A36'; ctx.fill(); }
  else { ctx.beginPath(); ctx.ellipse(0, -20, 60, 40, 0, Math.PI, TAU); ctx.fillStyle = '#2A1E16'; ctx.fill(); }
  ctx.restore();
  ctx.restore();
}

// ───────────── settings ─────────────
function setting(name, night, lt) {
  if (name === 'city') {
    sky(night, true); ground('#2A2A30', 1260);
    for (let b = 0; b < 3; b++) { const bx = 60 + b * 330, bh = 620 + rnd(b) * 220; rr(bx, 1260 - bh, 300, bh, 10); ctx.fillStyle = b === 1 ? '#6E5A4A' : '#4A4A55'; ctx.fill(); for (let r = 0; r < 9; r++) for (let c = 0; c < 4; c++) { rr(bx + 25 + c * 68, 1260 - bh + 40 + r * 70, 44, 44, 4); ctx.fillStyle = rnd(b * 50 + r * 4 + c) > 0.6 ? (Math.sin(lt * 6 + r + c) > 0.6 ? '#FFB347' : '#FFD27A') : '#22222A'; ctx.fill(); } }
    smokePuff(560, 520 - lt * 20, 120, 0.5); return 1260;
  }
  if (name === 'jungle') {
    sky(night); ground('#2F4A26', 1220);
    for (let i = 0; i < 9; i++) { const x = rnd(i + 3) * W, h = 380 + rnd(i) * 260; ctx.fillStyle = '#4A3A26'; ctx.fillRect(x - 12, 1220 - h, 24, h); circle(x, 1220 - h, 110 + rnd(i + 1) * 50, i % 2 ? '#2F5A2A' : '#3E6B30'); }
    return 1220;
  }
  if (name === 'airbase') {
    sky(night); ground('#4A4F58', 1240); ctx.fillStyle = '#E8E8E8'; for (let x = -100; x < W + 100; x += 160) ctx.fillRect(x + ((lt * 400) % 160), 1300, 80, 14);
    rr(700, 1000, 340, 240, 20); ctx.fillStyle = '#5A6270'; ctx.fill(); return 1240;
  }
  if (name === 'desert' || name === 'plains') { sky(night); ground(name === 'desert' ? '#C9A66B' : C.grass, 1200); return 1200; }
  if (name === 'parade') { sky(false); ground('#B9A98C', 1240); return 1240; }
  if (name === 'sea') { sky(night); ctx.fillStyle = night ? '#0E2340' : '#2F6E9E'; ctx.fillRect(-300, 1100, W + 600, H); for (let i = 0; i < 12; i++) line([[(i * 140 + lt * 60) % (W + 200) - 100, 1160 + (i % 3) * 60], [(i * 140 + lt * 60) % (W + 200) - 40, 1160 + (i % 3) * 60]], 'rgba(255,255,255,0.3)', 4); return 1140; }
  // mountain (default)
  sky(night); mountains(night); ground(night ? '#3A4560' : '#7E8C99', 1180);
  ctx.fillStyle = night ? 'rgba(233,238,245,0.18)' : 'rgba(255,255,255,0.4)'; for (let i = 0; i < 10; i++) ell(rnd(i) * W, 1200 + rnd(i + 5) * 300, 80, 14, ctx.fillStyle);
  // falling snow
  for (let i = 0; i < 40; i++) circle((rnd(i) * W + lt * 30) % W, (rnd(i + 7) * H + lt * (60 + rnd(i) * 60)) % H, 3, 'rgba(255,255,255,0.7)');
  return 1180;
}

// ───────────── actions ─────────────
export function storyScene(sc, lt, d, seed = 0) {
  const night = sc.night !== false, act = sc.action || 'march';
  const setName = sc.setting || (act === 'tanks' ? 'plains' : act === 'jet' ? 'airbase' : 'mountain');
  ctx.save();
  // close-up: the action fills the frame like a cartoon short (the jet and climb sets are framed wide)
  const zoom = act === 'jet' || act === 'climb' ? 1.0 : 1.45;
  ctx.translate(540, 1240); ctx.scale(zoom, zoom); ctx.translate(-540, -1240);
  if (act === 'climb') {
    sky(night); mountains(night);
    // cliff face on the right, hero climbing a rope with comrades below
    ctx.beginPath(); ctx.moveTo(380, H + 50); ctx.lineTo(420, 300); ctx.lineTo(560, 180); ctx.lineTo(W + 100, 160); ctx.lineTo(W + 100, H + 50); ctx.closePath(); ctx.fillStyle = C.rock; ctx.fill();
    for (let i = 0; i < 14; i++) line([[440 + rnd(i) * 600, 300 + rnd(i + 2) * 1400], [500 + rnd(i) * 600, 360 + rnd(i + 2) * 1400]], C.rockDark, 6);
    line([[470, 200], [440, 1700]], '#D9C9A3', 5);
    const k = eio(seg(lt, 0, d)), y = lerp(1380, 620, k);
    bunker(760, 260, (Math.sin(lt * 14) > 0.5) ? 1 : 0);
    for (let i = 0; i < 3; i++) tracer(650, 210, 300 + i * 80, 900 + i * 200, lt * 1.6 + i * 0.33);
    person(430, y + 180, 0.95, { pose: 'climb', t: lt, face: 'fierce', hero: true });
    person(420, y + 560, 0.8, { pose: 'climb', t: lt + 0.4, face: 'calm', seed: 2 });
  } else if (act === 'grenade') {
    setting(setName, night, lt); const gy = setName === 'city' ? 1260 : 1180;
    const k = seg(lt, 0.4, 1.3), bx = 820, by = gy - 40;
    bunker(bx, by, k < 1 && Math.sin(lt * 14) > 0.4 ? 1 : 0);
    person(240, gy + 120, 1.0, { pose: 'throw', k: seg(lt, 0.2, 0.6), t: lt, face: 'shout', hero: true });
    if (k > 0 && k < 1) { const gx = lerp(300, bx - 40, k), gyy = lerp(gy - 260, by - 60, k) - Math.sin(k * Math.PI) * 420; circle(gx, gyy, 16, '#39452A'); }
    explosion(bx - 30, by - 70, seg(lt, 1.3, 2.4));
    if (lt > 1.4) smokePuff(bx, by - 120 - (lt - 1.4) * 40, 130, 0.5);
  } else if (act === 'fire' || act === 'defend') {
    setting(setName, night, lt); const gy = setName === 'city' ? 1260 : 1180;
    sandbags(60, gy + 30, 6);
    person(240, gy + 120, 1.0, { pose: 'aim', t: lt, face: 'fierce', hero: true, flip: false });
    if (act === 'defend') person(420, gy + 140, 0.85, { pose: 'aim', t: lt + 0.3, face: 'fierce', seed: 3 });
    const fl = Math.sin(lt * 22) > 0.3; if (fl) ell(410 + (act === 'defend' ? 0 : -20), gy - 90, 40, 18, C.flash);
    for (let i = 0; i < 4; i++) tracer(400, gy - 90, 1100, gy - 140 - i * 40, lt * 2 + i * 0.25);
    const n = act === 'defend' ? 4 : 2; for (let i = 0; i < n; i++) { const ex = lerp(1150, 700 + i * 90, eo(seg(lt, i * 0.3, d))); person(ex, gy + 80 - i * 30, 0.7, { side: 'enemy', mask: !!sc.masked, pose: 'run', t: lt + i, flip: true, seed: i }); }
    for (let i = 0; i < 3; i++) tracer(1100, gy - 150, 300, gy - 100 - i * 30, lt * 1.8 + i * 0.4, '#FF6B6B');
  } else if (act === 'charge') {
    setting(setName, night, lt); const gy = setName === 'city' ? 1260 : 1180;
    const k = eo(seg(lt, 0, d)); bunker(900, gy - 40, Math.sin(lt * 14) > 0.4 ? 1 : 0);
    for (let i = 0; i < 3; i++) tracer(800, gy - 100, 100, gy - 60 - i * 60, lt * 1.7 + i * 0.3, '#FF6B6B');
    person(lerp(120, 560, k), gy + 120, 1.0, { pose: 'run', t: lt, face: 'shout', hero: true });
    person(lerp(-60, 330, k), gy + 150, 0.85, { pose: 'run', t: lt + 0.2, face: 'fierce', seed: 1 });
  } else if (act === 'crawl') {
    setting(setName, night, lt); const gy = setName === 'city' ? 1260 : 1180;
    bunker(880, gy - 40, Math.sin(lt * 14) > 0.4 ? 1 : 0);
    for (let i = 0; i < 4; i++) tracer(780, gy - 100, 0, gy - 40 - i * 20, lt * 1.5 + i * 0.25, '#FF6B6B');
    person(lerp(150, 520, eio(seg(lt, 0, d))), gy + 100, 0.95, { pose: 'crawl', t: lt, face: 'fierce', hero: true });
  } else if (act === 'rescue') {
    // the hero covers while the people he is saving run to safety
    setting(setName, night, lt); const gy = setName === 'city' ? 1260 : 1180;
    smokePuff(1000, gy - 320, 170, 0.5);
    const k = eio(seg(lt, 0, d));
    const civ = sc.civilians !== false;
    [[0, '#C0392B'], [1, '#2E86C1'], [2, '#8E44AD']].forEach(([i, col]) => person(lerp(620 + i * 130, -80 + i * 140, k), gy + 130 + (i % 2) * 20, 0.78, civ ? { side: 'civ', color: col, pose: 'run', t: lt + i * 0.4, flip: true, face: 'hurt', seed: i } : { pose: 'run', t: lt + i * 0.4, flip: true, face: 'hurt', seed: i }));
    person(780, gy + 120, 1.0, { pose: 'aim', t: lt, face: 'fierce', hero: true });
    if (Math.sin(lt * 20) > 0.4) ell(980, gy - 92, 36, 16, C.flash);
  } else if (act === 'wounded') {
    setting(setName, night, lt); const gy = setName === 'city' ? 1260 : 1180;
    const hit = seg(lt, 0.4, 0.6); ctx.save(); if (hit > 0 && hit < 1) ctx.translate(Math.sin(lt * 80) * 12, 0);
    person(420, gy + 120, 1.0, { pose: lt < 1 ? 'aim' : 'kneel', t: lt, face: lt < 0.5 ? 'fierce' : (lt < 1.6 ? 'hurt' : 'fierce'), hero: true });
    ctx.restore(); if (hit > 0 && hit < 1) { ctx.fillStyle = `rgba(214,40,57,${0.35 * (1 - hit)})`; ctx.fillRect(0, 0, W, H); }
    for (let i = 0; i < 4; i++) tracer(1100, gy - 150, 380, gy - 120 - i * 20, lt * 2 + i * 0.25, '#FF6B6B');
  } else if (act === 'tanks') {
    setting('plains', night, lt); const gy = 1200;
    const tank = (x, y, s, enemy, firing) => { ctx.save(); ctx.translate(x, y); ctx.scale(enemy ? -s : s, s); rr(-180, -40, 360, 80, 36); ctx.fillStyle = '#2A2A2A'; ctx.fill(); for (let i = 0; i < 5; i++) circle(-140 + i * 70, 0, 24, '#555'); rr(-160, -110, 320, 80, 20); ctx.fillStyle = enemy ? '#7A6F5A' : '#56693A'; ctx.fill(); rr(-70, -170, 150, 70, 26); ctx.fill(); rr(70, -150, 190, 22, 8); ctx.fillStyle = '#333'; ctx.fill(); if (firing) ell(280, -139, 46, 22, C.flash); ctx.restore(); };
    tank(260, gy + 60, 0.9, false, Math.sin(lt * 3) > 0.92);
    const hitAt = 1.2; tank(860, gy - 20, 0.65, true, false); explosion(820, gy - 90, seg(lt, hitAt, hitAt + 1.1));
    if (lt > hitAt + 0.3) smokePuff(860, gy - 200 - (lt - hitAt) * 50, 140, 0.6);
  } else if (act === 'jet') {
    setting('airbase', night, lt);
    const jet = (x, y, s, rot, c) => { ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s); ctx.beginPath(); ctx.moveTo(150, 0); ctx.lineTo(40, -22); ctx.lineTo(-20, -90); ctx.lineTo(-50, -90); ctx.lineTo(-30, -20); ctx.lineTo(-120, -14); ctx.lineTo(-150, -60); ctx.lineTo(-170, -60); ctx.lineTo(-160, 0); ctx.lineTo(-170, 20); ctx.lineTo(-120, 14); ctx.lineTo(-30, 20); ctx.lineTo(40, 22); ctx.closePath(); ctx.fillStyle = c; ctx.fill(); ell(-175, 0, 30, 10, C.fire); ctx.restore(); };
    const k = (lt * 0.25) % 1;
    jet(lerp(-200, 1300, k), 520 + Math.sin(lt * 1.5) * 80, 1.0, -0.08, '#6E7B8B');
    for (let i = 0; i < 3; i++) jet(lerp(1300, -200, (k + 0.2 + i * 0.12) % 1), 360 + i * 120, 0.7, 0.05 + Math.PI, '#8A7A5E');
    for (let i = 0; i < 4; i++) tracer(lerp(-200, 1300, k) + 140, 520, 1300, 420 + i * 30, lt * 2 + i * 0.25);
    explosion(400, 1100, seg((lt % 3), 1.5, 2.5));
  } else if (act === 'salute') {
    setting('parade', false, lt); line([[760, 1240], [760, 380]], '#DDD', 10); tricolour(770, 400, 230, 150, lt * 3);
    person(420, 1360, 1.2, { pose: 'salute', t: lt, face: 'calm', hero: true });
  } else { // march
    setting(setName, night, lt); const gy = setName === 'city' ? 1260 : 1180;
    for (let i = 0; i < 4; i++) person(((lt * 120 + i * 260) % (W + 300)) - 150, gy + 110 + (i % 2) * 20, 0.85, { pose: 'walk', t: lt + i * 0.3, face: i === 1 ? 'fierce' : 'calm', hero: i === 1, seed: i });
  }
  ctx.restore();
}
