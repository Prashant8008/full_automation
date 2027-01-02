// Story scenes: round-headed cartoon soldiers acting out a moment (climb, charge, grenade, rescue...) in a simple
// flat set (mountain night, cliff, bunker line, city building, jungle, tank field, air base, parade ground).
// Everything is a pure function of time. scene = { setting, action, night, kit, weather, enemies, friends, vehicle, civilians, masked }.
//   setting: mountain | snow | jungle | plains | desert | city | airbase | river | parade
//   action:  training briefing march radio climb crawl charge fire defend outnumbered ambush grenade bunkers melee trench shelling mines tanks tankline gunsight drive jet
//            fastrope cordon river rescue carry shield wounded captive flag medal_parade salute memorial
//   kit:     army | nsg | iaf | un | winter | khaki   (what the soldiers wear)
import { ctx, W, H, TAU, clamp, lerp, seg, eo, eio, eob, rnd, rr, circle, ell, line } from './lib.js';

const C = {
  skin: '#E0A878', skinShade: '#C98E5F', olive: '#4E5B31', oliveDark: '#3B4524', helmet: '#5C6B38', enemy: '#7A6F5A', enemyDark: '#5B5242',
  mask: '#2B2B2B', ink: '#1B1B1F', white: '#FFFFFF', red: '#D62839', flash: '#FFE38A', fire: '#FF8A2A', rock: '#6B6F7A', rockDark: '#4E525C',
  snow: '#E9EEF5', sky1: '#1F3A78', sky2: '#4A68A8', day1: '#7EC8E3', day2: '#CFE9F2', grass: '#5E7D3A', sand: '#B89B6A', smoke: 'rgba(60,60,66,0.55)',
};
// uniforms: [cloth, dark cloth, helmet, helmet band]
const KITS = { army: ['#4E5B31', '#3B4524', '#5C6B38', '#3B4524'], nsg: ['#23262E', '#15171D', '#2E323C', '#15171D'], iaf: ['#4B6079', '#37485D', '#5B728E', '#37485D'], un: ['#6B7448', '#4F5734', '#5FA8E0', '#3D86BE'], winter: ['#E4E9F0', '#C3CCD8', '#F2F5F9', '#AEB9C7'], khaki: ['#A08A56', '#82703F', '#7C7346', '#5D5632'] };
let KIT = KITS.army;
const sky = (night, warm = false) => {
  const g = ctx.createLinearGradient(0, 0, 0, H); if (night) { g.addColorStop(0, C.sky1); g.addColorStop(1, warm ? '#4A2E3A' : C.sky2); } else { g.addColorStop(0, C.day1); g.addColorStop(1, C.day2); }
  ctx.fillStyle = g; ctx.fillRect(-300, -300, W + 600, H + 600);
  if (night) { for (let i = 0; i < 60; i++) circle(rnd(i) * W, rnd(i + 50) * 900, 1.5 + rnd(i + 9) * 2, `rgba(255,255,255,${0.3 + rnd(i + 3) * 0.6})`); circle(860, 260, 60, '#F4F1DE'); circle(840, 248, 60, night ? C.sky1 : C.day1); }
};
function mountains(night, y = 1180) {
  const far = night ? '#35508C' : '#8BA3B8', near = night ? '#4A6699' : '#6E879C';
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
  const body = side === 'enemy' ? C.enemy : side === 'civ' ? (o.color || '#3A7BD5') : KIT[0], dark = side === 'enemy' ? C.enemyDark : side === 'civ' ? '#2A5EA8' : KIT[1];
  ctx.save(); ctx.translate(x, y); ctx.scale(s * flip, s);
  const walk = pose === 'walk' || pose === 'run' ? Math.sin(t * (pose === 'run' ? 16 : 9)) : 0, lean = pose === 'run' ? 0.18 : pose === 'crawl' ? 1.25 : 0;
  ctx.rotate(lean);
  // legs
  const leg = (a, c) => { ctx.save(); ctx.translate(0, -70); ctx.rotate(a); rr(-14, 0, 28, 74, 12); ctx.fillStyle = c; ctx.fill(); rr(-16, 64, 40, 18, 8); ctx.fillStyle = C.ink; ctx.fill(); ctx.restore(); };
  if (pose !== 'kneel' && pose !== 'radio') { leg(walk * 0.6, dark); leg(-walk * 0.6, body); } else { leg(-1.3, dark); leg(0.2, body); }
  // torso
  rr(-40, -170, 80, 110, 28); ctx.fillStyle = body; ctx.fill();
  if (side === 'friend') { ctx.fillStyle = dark; ctx.fillRect(-40, -110, 80, 10); }
  // arms: pose decides
  const arm = (a, front, item) => { ctx.save(); ctx.translate(front ? 18 : -10, -150); ctx.rotate(a); rr(-11, 0, 22, 70, 11); ctx.fillStyle = front ? body : dark; ctx.fill(); circle(0, 72, 13, C.skin); if (item === 'rifle') { ctx.save(); ctx.translate(0, 70); ctx.rotate(-a + (o.aim ?? -0.05) - Math.PI / 2 + Math.PI / 2); rr(-10, -12, 120, 16, 4); ctx.fillStyle = '#2A2420'; ctx.fill(); rr(-40, -8, 40, 22, 6); ctx.fillStyle = '#5A3E28'; ctx.fill(); ctx.restore(); } if (item === 'grenade') circle(0, 84, 15, '#39452A'); ctx.restore(); };
  if (pose === 'salute') { arm(0.15, false); ctx.save(); ctx.translate(18, -150); ctx.rotate(-2.5); rr(-11, 0, 22, 62, 11); ctx.fillStyle = body; ctx.fill(); ctx.restore(); }
  else if (pose === 'throw') { const k = o.k ?? 0; arm(0.3, false); arm(lerp(-2.6, -0.4, eo(k)), true, k < 0.5 ? 'grenade' : null); }
  else if (pose === 'climb') { const c = Math.sin(t * 6); arm(-2.9 + c * 0.25, false); arm(-2.7 - c * 0.25, true); }
  else if (pose === 'hands') { arm(-2.9, false); arm(2.9, true); }
  else if (pose === 'point') { arm(0.15, false); arm(-1.7 + Math.sin(t * 3) * 0.12, true); }
  else if (pose === 'raise') { arm(0.15, false); arm(-2.9, true); }
  else if (pose === 'radio') { arm(-0.9, false); arm(-2.2, true); }
  else if (pose === 'punch') { const k = Math.max(0, Math.sin(t * 9 + (o.seed || 0))); arm(-0.9 - k * 0.7, false); arm(-1.1 - k * 0.5, true); }
  else if (pose === 'carry') { arm(-1.2, false); arm(-1.0, true); }
  else if (pose === 'aim' || pose === 'kneel' || pose === 'run' || pose === 'walk' || pose === 'crawl') { if (o.unarmed) { arm(0.15 + walk * 0.3, false); arm(-0.15 - walk * 0.3, true); } else { arm(-1.45 + walk * 0.1, false); arm(-1.5, true, side === 'civ' ? null : 'rifle'); } }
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
  if (side === 'friend') { ctx.beginPath(); ctx.ellipse(0, -18, 66, 52, 0, Math.PI, TAU); ctx.fillStyle = KIT[2]; ctx.fill(); rr(-70, -24, 140, 14, 7); ctx.fillStyle = KIT[3]; ctx.fill(); if (o.hero) { circle(40, -40, 9, '#F2C14E'); } }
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
  if (name === 'river') {
    sky(night); mountains(night, 1060); ground(night ? '#2C3A30' : '#6E8450', 1060); ctx.fillStyle = night ? '#1B3A5C' : '#3F86B5'; ctx.fillRect(-300, 1180, W + 600, H);
    for (let i = 0; i < 16; i++) { const x = ((i * 130 + lt * 90) % (W + 300)) - 150; line([[x, 1215 + (i % 5) * 62], [x + 70, 1215 + (i % 5) * 62]], 'rgba(255,255,255,0.3)', 5); } return 1180;
  }
  if (name === 'snow') {
    sky(night); mountains(night); ground(night ? '#AEBBD0' : '#EEF3F9', 1180); for (let i = 0; i < 9; i++) ell(rnd(i) * W, 1190 + rnd(i + 5) * 260, 150, 26, night ? 'rgba(220,230,245,0.35)' : 'rgba(190,205,225,0.5)'); return 1180;
  }
  // mountain (default)
  sky(night); mountains(night); ground(night ? '#3A4560' : '#7E8C99', 1180);
  ctx.fillStyle = night ? 'rgba(233,238,245,0.18)' : 'rgba(255,255,255,0.4)'; for (let i = 0; i < 10; i++) ell(rnd(i) * W, 1200 + rnd(i + 5) * 300, 80, 14, ctx.fillStyle);
  // falling snow
  for (let i = 0; i < 40; i++) circle((rnd(i) * W + lt * 30) % W, (rnd(i + 7) * H + lt * (60 + rnd(i) * 60)) % H, 3, 'rgba(255,255,255,0.7)');
  return 1180;
}

// ───────────── actions ─────────────
function classicScene(sc, lt, d, seed = 0) {
  const night = sc.night !== false, act = sc.action || 'march';
  const setName = sc.setting || (act === 'tanks' ? 'plains' : 'mountain');
  ctx.save();
  // close-up: the action fills the frame like a cartoon short (the climb is framed wide)
  const zoom = act === 'climb' ? 1.0 : 1.45;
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
    setting(setName === 'mountain' ? 'plains' : setName, night, lt); const gy = 1200;
    const tank = (x, y, s, enemy, firing, dead) => { ctx.save(); ctx.translate(x, y); ctx.scale(enemy ? -s : s, s); rr(-180, -40, 360, 80, 36); ctx.fillStyle = '#2A2A2A'; ctx.fill(); for (let i = 0; i < 5; i++) { circle(-140 + i * 70, 0, 24, '#555'); const a = dead ? 0 : lt * 4; line([[-140 + i * 70, 0], [-140 + i * 70 + Math.cos(a) * 20, Math.sin(a) * 20]], '#333', 5); } rr(-160, -110, 320, 80, 20); ctx.fillStyle = dead ? '#3B3733' : enemy ? '#7A6F5A' : '#56693A'; ctx.fill(); rr(-70, -170, 150, 70, 26); ctx.fill(); ctx.save(); ctx.translate(75, -140); ctx.rotate(dead ? 0.25 : 0); rr(0, -11, 190, 22, 8); ctx.fillStyle = '#333'; ctx.fill(); ctx.restore(); if (firing) ell(280, -139, 46, 22, C.flash); ctx.restore(); };
    const n = clamp(sc.enemies || 1, 1, 5), jeep = sc.vehicle === 'jeep', every = Math.min(1.1, (d - 0.9) / n);
    for (let i = 0; i < n; i++) {
      const hitAt = 0.9 + i * every, x = 900 - (i % 3) * 120 - Math.min(lt, hitAt) * 22, y = gy - 30 - i * 46, sz = 0.62 - i * 0.05, dead = lt > hitAt;
      tank(x, y, sz, true, !dead && Math.sin(lt * 4 + i * 2) > 0.94, dead); if (dead) { smokePuff(x, y - 120 - ((lt - hitAt) * 40) % 160, 90, 0.55); for (let f = 0; f < 3; f++) ell(x - 20 + f * 22, y - 95 - Math.abs(Math.sin(lt * 11 + f)) * 26, 15, 30, f % 2 ? C.fire : C.flash); }
      explosion(x - 20, y - 70, seg(lt, hitAt, hitAt + 0.8));
      const sh = seg(lt, hitAt - 0.28, hitAt); if (sh > 0 && sh < 1) { const sx = lerp(430, x - 40, sh), sy = lerp(gy - 80, y - 70, sh); line([[sx - 60, sy], [sx, sy]], C.flash, 10); ell(430, gy - 76, 60 * (1 - sh), 30 * (1 - sh), C.flash); }
    }
    const roll = Math.sin(lt * 9) * 3;
    if (jeep) { ctx.save(); ctx.translate(250, gy + 60 + roll); rr(-170, -90, 330, 76, 18); ctx.fillStyle = '#5B6A38'; ctx.fill(); rr(70, -132, 14, 50, 4); ctx.fill(); [-100, 90].forEach((x) => { circle(x, -6, 42, '#222'); circle(x, -6, 18, '#777'); }); line([[-90, -168], [205, -150]], '#2C2C2C', 24); ctx.restore(); person(170, gy - 10 + roll, 0.82, { pose: 'aim', t: lt, face: 'fierce', hero: true }); person(300, gy - 2 + roll, 0.66, { pose: 'stand', t: lt, face: 'calm', seed: 2 }); }
    else { tank(250, gy + 66 + roll, 0.95, false, false, false); person(235, gy - 76 + roll, 0.6, { pose: 'point', t: lt, face: 'shout', hero: true }); }
  } else if (act === 'salute') {
    setting('parade', false, lt); line([[760, 1240], [760, 380]], '#DDD', 10); tricolour(770, 400, 230, 150, lt * 3);
    person(420, 1360, 1.2, { pose: 'salute', t: lt, face: 'calm', hero: true });
  } else { // march
    setting(setName, night, lt); const gy = setName === 'city' ? 1260 : 1180;
    for (let i = 0; i < 4; i++) person(((lt * 120 + i * 260) % (W + 300)) - 150, gy + 110 + (i % 2) * 20, 0.85, { pose: 'walk', t: lt + i * 0.3, face: i === 1 ? 'fierce' : 'calm', hero: i === 1, seed: i });
  }
  ctx.restore();
}

// ───────────── more scenes, each drawn for one kind of moment ─────────────
function weather(kind, lt) {
  if (kind === 'snow') for (let i = 0; i < 90; i++) { const sp = 120 + rnd(i) * 170; circle((((rnd(i + 2) * W * 1.4 - lt * (60 + rnd(i) * 90)) % (W + 100)) + W + 100) % (W + 100) - 50, (rnd(i + 7) * H + lt * sp) % H, 2 + rnd(i + 4) * 5, `rgba(255,255,255,${0.4 + rnd(i) * 0.5})`); }
  else if (kind === 'rain') for (let i = 0; i < 80; i++) { const x = rnd(i) * (W + 200), y = (rnd(i + 7) * H + lt * 1700) % H; line([[x, y], [x - 12, y + 46]], 'rgba(190,215,240,0.35)', 3); }
  else if (kind === 'dust') { for (let i = 0; i < 7; i++) ell(((rnd(i) * 1500 + lt * 130) % (W + 500)) - 250, 1180 + rnd(i + 3) * 200, 260, 60, 'rgba(205,175,120,0.13)'); for (let i = 0; i < 30; i++) circle((rnd(i) * W + lt * 190) % W, 700 + rnd(i + 5) * 700, 3, 'rgba(225,200,150,0.5)'); }
}
/** dark shapes close to the camera: they slide faster than the scene and give it depth */
function foreground(set, lt, d) {
  const sh = lerp(40, -70, clamp(lt / Math.max(1, d)));
  if (set === 'city' || set === 'parade' || set === 'airbase') return;
  ctx.fillStyle = set === 'snow' ? 'rgba(196,208,226,0.95)' : 'rgba(10,16,24,0.82)';
  if (set === 'jungle' || set === 'plains' || set === 'river') for (let i = 0; i < 26; i++) { const x = i * 52 - 120 + sh * 2, h = 70 + rnd(i) * 120, b = Math.sin(lt * 2 + i) * 10; ctx.beginPath(); ctx.moveTo(x, H); ctx.quadraticCurveTo(x + b, H - 180 - h, x + 30 + b * 2, H - 250 - h); ctx.quadraticCurveTo(x + 34, H - 160 - h, x + 46, H); ctx.fill(); }
  else { ctx.beginPath(); ctx.moveTo(-200, H + 10); for (let i = 0; i < 14; i++) ctx.lineTo(-160 + i * 110 + sh * 2, H - 200 - rnd(i + 3) * 120 * (i % 2 ? 1 : 0.35)); ctx.lineTo(W + 300, H + 10); ctx.fill(); }
}
const building = (x, y, w, h, c, lt) => { rr(x, y - h, w, h, 8); ctx.fillStyle = c; ctx.fill(); for (let r = 0; r < Math.floor(h / 110); r++) for (let k = 0; k < Math.floor(w / 110); k++) { rr(x + 30 + k * 110, y - h + 34 + r * 110, 56, 60, 5); ctx.fillStyle = rnd(r * 7 + k) > 0.55 ? '#FFD27A' : '#1E222C'; ctx.fill(); } };
function heli(x, y, s, lt) {
  ctx.save(); ctx.translate(x, y + Math.sin(lt * 3) * 6); ctx.scale(s, s); ell(0, 0, 150, 66, '#3C4634'); rr(110, -22, 230, 30, 12); ctx.fillStyle = '#3C4634'; ctx.fill(); rr(320, -74, 24, 70, 8); ctx.fill(); ell(-78, -10, 56, 38, '#9CC4DA'); line([[0, -62], [0, -92]], '#222', 12);
  const r = 250 * Math.abs(Math.cos(lt * 26)) + 50; line([[-r, -94], [r, -94]], 'rgba(20,20,20,0.75)', 9); line([[-70, 84], [90, 84]], '#222', 9); line([[-40, 56], [-50, 84]], '#222', 7); line([[50, 56], [60, 84]], '#222', 7); ctx.restore();
}
const dome = (x, y, s) => { ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.fillStyle = '#B5694A'; ctx.fillRect(-330, -190, 660, 190); ctx.fillStyle = '#F0E6D2'; for (let i = 0; i < 9; i++) { rr(-300 + i * 70, -140, 40, 140, 20); ctx.fill(); } ctx.fillStyle = '#B5694A'; ctx.fillRect(-90, -300, 180, 300); circle(0, -310, 92, '#D9CDB4'); ctx.fillStyle = '#D9CDB4'; ctx.fillRect(-6, -450, 12, 60); ctx.restore(); };
const burst = (x, y, r, t) => { ctx.save(); ctx.translate(x, y); ctx.rotate(t * 2); ctx.beginPath(); for (let i = 0; i < 16; i++) { const a = i / 16 * TAU, q = i % 2 ? r * 0.45 : r; ctx.lineTo(Math.cos(a) * q, Math.sin(a) * q); } ctx.closePath(); ctx.fillStyle = C.flash; ctx.fill(); ctx.restore(); };
const tankShape = (x, y, s, flip, o = {}) => { ctx.save(); ctx.translate(x, y); ctx.scale(flip ? -s : s, s); rr(-180, -40, 360, 80, 36); ctx.fillStyle = '#2A2A2A'; ctx.fill(); for (let i = 0; i < 5; i++) { const a = (o.t || 0) * 5; circle(-140 + i * 70, 0, 24, '#555'); line([[-140 + i * 70, 0], [-140 + i * 70 + Math.cos(a) * 20, Math.sin(a) * 20]], '#333', 5); } rr(-160, -110, 320, 80, 20); ctx.fillStyle = o.c || '#7A6F5A'; ctx.fill(); rr(-70, -170, 150, 70, 26); ctx.fill(); rr(75, -151, 190, 22, 8); ctx.fillStyle = '#333'; ctx.fill(); if (o.fire) ell(285, -140, 46, 22, C.flash); ctx.restore(); };
const jeepShape = (x, y, s, t) => { ctx.save(); ctx.translate(x, y + Math.sin(t * 14) * 4); ctx.scale(s, s); person(-10, -60, 0.72, { pose: 'stand', t, face: 'calm', seed: 4 }); person(-95, -78, 0.85, { pose: 'aim', t, face: 'fierce', hero: true }); rr(-170, -90, 340, 76, 18); ctx.fillStyle = '#5B6A38'; ctx.fill(); line([[75, -90], [105, -150]], '#3D4727', 9); line([[-90, -176], [200, -190]], '#2C2C2C', 24); [-100, 95].forEach((w) => { circle(w, -6, 42, '#222'); circle(w, -6, 18, '#777'); line([[w, -6], [w + Math.cos(t * 12) * 30, -6 + Math.sin(t * 12) * 30]], '#999', 5); }); ctx.restore(); };
const dustTrail = (x, y, t, dir) => { for (let i = 0; i < 9; i++) { const q = (t * 1.5 + i / 9) % 1; circle(x - dir * q * 330, y - q * 60 - rnd(i) * 30, 24 + q * 74, `rgba(200,175,130,${0.5 * (1 - q)})`); } };
const fighter = (x, y, s, rot, c) => { ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s); ctx.beginPath(); [[170, 0], [60, -24], [-20, -110], [-62, -110], [-36, -22], [-120, -16], [-152, -70], [-176, -70], [-164, 0], [-176, 20], [-120, 16], [-36, 24], [60, 24]].forEach(([a, b], i) => (i ? ctx.lineTo(a, b) : ctx.moveTo(a, b))); ctx.closePath(); ctx.fillStyle = c; ctx.fill(); ell(78, -14, 34, 10, '#BFE3F5'); ell(-190, 2, 34 + rnd(Math.floor(x)) * 16, 11, C.fire); ctx.restore(); };

const SCENES = {
  training(sc, lt) {  // the academy: cadets marching in step
    sky(false); ground('#B9A98C', 1120); dome(540, 1120, 1.15); line([[930, 1120], [930, 560]], '#DDD', 10); tricolour(935, 570, 190, 120, lt * 3);
    for (let r = 0; r < 2; r++) for (let i = 0; i < 5; i++) person(((lt * 110 + i * 230 + r * 110) % (W + 350)) - 170, 1250 + r * 110, 0.82 + r * 0.14, { pose: 'walk', t: lt, hero: r === 1 && i === 2, seed: i + r });
  },
  briefing(sc, lt) {  // a tent, a map board, a volunteer stepping forward
    ctx.fillStyle = '#3A3A2C'; ctx.fillRect(-300, -300, W + 600, H + 600); ctx.fillStyle = '#4B4B38'; ctx.beginPath(); ctx.moveTo(540, 260); ctx.lineTo(-200, 980); ctx.lineTo(-200, 1180); ctx.lineTo(W + 200, 1180); ctx.lineTo(W + 200, 980); ctx.closePath(); ctx.fill(); ground('#57503A', 1180);
    const g = ctx.createRadialGradient(540, 520, 20, 540, 700, 620); g.addColorStop(0, 'rgba(255,220,140,0.55)'); g.addColorStop(1, 'rgba(255,220,140,0)'); ctx.fillStyle = g; ctx.fillRect(-300, 0, W + 600, H); line([[540, 260], [540, 470]], '#222', 6); circle(540, 490, 26, '#FFE9A8');
    rr(560, 640, 420, 330, 12); ctx.fillStyle = '#E9DFC3'; ctx.fill(); ctx.strokeStyle = '#6B5433'; ctx.lineWidth = 14; ctx.stroke(); [0, 1, 2].forEach((i) => { ctx.strokeStyle = '#A99A72'; ctx.lineWidth = 4; ctx.beginPath(); ctx.ellipse(800, 790, 60 + i * 42, 34 + i * 30, 0.3, 0, TAU); ctx.stroke(); });
    const k = eio(seg(lt, 0.5, 1.9)); ctx.setLineDash([18, 14]); line([[610, 920], [lerp(610, 790, k), lerp(920, 790, k)]], C.red, 9); ctx.setLineDash([]); if (k > 0.95) circle(800, 785, 15 + Math.sin(lt * 8) * 4, C.red);
    person(470, 1290, 1.05, { pose: 'point', t: lt, face: 'fierce', seed: 1 }); const st = eio(seg(lt, 1.0, 1.6));
    person(130, 1330, 0.95, { pose: 'stand', t: lt, seed: 2 }); person(lerp(270, 330, st), 1400, 1.05, { pose: lt > 1.1 ? 'raise' : 'stand', t: lt, face: 'fierce', hero: true }); person(880, 1350, 0.98, { pose: 'stand', t: lt, flip: true, seed: 4 });
  },
  radio(sc, lt, d, gy) {  // giving orders over the set
    explosion(900, gy - 190, seg(lt % 2.2, 1.0, 1.9)); sandbags(520, gy + 60, 5); person(330, gy + 130, 1.25, { pose: 'radio', t: lt, face: 'shout', hero: true }); rr(190, gy - 20, 90, 120, 12); ctx.fillStyle = '#2E3524'; ctx.fill(); line([[205, gy - 20], [170, gy - 260]], '#222', 6);
    for (let i = 0; i < 3; i++) { const r = ((lt * 120 + i * 70) % 210) + 20; ctx.strokeStyle = `rgba(255,227,138,${1 - r / 230})`; ctx.lineWidth = 8; ctx.beginPath(); ctx.arc(170, gy - 260, r, -1.2, 0.6); ctx.stroke(); }
    person(690, gy + 110, 0.9, { pose: 'aim', t: lt, face: 'fierce', seed: 3 }); if (Math.sin(lt * 20) > 0.4) ell(870, gy - 76, 36, 16, C.flash);
  },
  outnumbered(sc, lt, d, gy) {  // a handful against rows and rows
    const n = clamp(sc.enemies || 18, 8, 26); for (let i = n - 1; i >= 0; i--) { const r = Math.floor(i / 7), c = i % 7, k = eo(seg(lt, 0.1 + r * 0.25, 1.3 + r * 0.25)); person(lerp(1250, 560 + c * 88 + (r % 2) * 40, k) - lt * 12, gy + 40 - r * 52, 0.58 - r * 0.07, { side: 'enemy', mask: !!sc.masked, pose: 'walk', t: lt + i * 0.3, flip: true, seed: i }); }
    sandbags(20, gy + 70, 6); const f = clamp(sc.friends || 3, 1, 4); for (let i = 0; i < f; i++) person(150 + i * 105, gy + 130 + (i % 2) * 20, i ? 0.82 : 1.0, { pose: 'aim', t: lt + i * 0.2, face: 'fierce', hero: !i, seed: i });
    if (lt > 1.2) { for (let i = 0; i < 4; i++) { tracer(300, gy - 60, 1100, gy - 90 - i * 30, lt * 2 + i * 0.25); tracer(900, gy - 110, 120, gy - 40 - i * 36, lt * 1.7 + i * 0.3, '#FF6B6B'); } }
  },
  ambush(sc, lt, d, gy) {  // a column walks, then fire from both sides
    const hit = lt > 1.1; for (let i = 0; i < 4; i++) person(140 + i * 200 + Math.min(lt, 1.1) * 70, gy + 120 + (i % 2) * 24, 0.92, { pose: hit ? (i % 2 ? 'kneel' : 'aim') : 'walk', t: lt + i * 0.3, face: hit ? 'fierce' : 'calm', hero: i === 2, flip: hit && i < 2, seed: i });
    explosion(520, gy + 20, seg(lt, 1.1, 2.0)); if (hit) { for (let i = 0; i < 5; i++) { tracer(-40, gy - 260 + i * 26, 900, gy - 20, lt * 1.9 + i * 0.2, '#FF6B6B'); tracer(1120, gy - 300 + i * 30, 200, gy - 30, lt * 1.7 + i * 0.23, '#FF6B6B'); } [[60, 250], [180, 330], [980, 290], [880, 360]].forEach(([x, y], i) => { if (Math.sin(lt * 21 + i * 2) > 0.3) ell(x, gy - y, 30, 15, C.flash); }); }
  },
  bunkers(sc, lt, d, gy) {  // positions on the ridge go silent one by one
    const n = clamp(sc.enemies || 3, 2, 4), every = (d - 0.8) / n; for (let i = 0; i < n; i++) { const x = 250 + i * (620 / (n - 1)), y = gy - 260 + (i % 2) * 90, at = 0.8 + i * every, dead = lt > at; ctx.save(); ctx.translate(x, y); ctx.scale(0.72, 0.72); bunker(0, 0, !dead && Math.sin(lt * 15 + i) > 0.3 ? 1 : 0); ctx.restore(); if (!dead) for (let j = 0; j < 2; j++) tracer(x - 60, y - 40, 420, gy + 60, lt * 1.8 + j * 0.5 + i * 0.2, '#FF6B6B'); explosion(x, y - 50, seg(lt, at, at + 0.8)); if (dead) smokePuff(x, y - 110 - ((lt - at) * 40) % 130, 80, 0.55); }
    person(lerp(180, 640, eio(clamp(lt / d))), gy + 140, 1.05, { pose: Math.sin(lt * 2.4) > 0.55 ? 'throw' : 'run', k: seg(lt % 1.3, 0.2, 0.7), t: lt, face: 'shout', hero: true }); person(lerp(20, 400, eio(clamp(lt / d))), gy + 175, 0.88, { pose: 'run', t: lt + 0.3, face: 'fierce', seed: 1 });
  },
  melee(sc, lt, d, gy) {  // face to face
    const k = eo(seg(lt, 0, 0.7)), sh = Math.sin(lt * 9) * 10; person(lerp(120, 430, k) + sh, gy + 130, 1.2, { pose: lt < 0.7 ? 'run' : 'punch', t: lt, face: 'fierce', hero: true }); person(lerp(980, 660, k) + sh, gy + 130, 1.12, { side: 'enemy', mask: !!sc.masked, pose: lt < 0.7 ? 'run' : 'punch', t: lt + 0.5, flip: true, seed: 2 });
    if (lt > 0.7) { const b = (lt * 2.6) % 1; if (b < 0.35) burst(548 + sh, gy - 50 - rnd(Math.floor(lt * 2.6)) * 90, 110 * (1 - b), lt); } for (let i = 0; i < 6; i++) { const a = (lt * 1.6 + i / 6) % 1; ell(540 + (i - 3) * 90, gy + 150 - a * 40, 70 * a, 24 * a, `rgba(190,180,160,${0.4 * (1 - a)})`); }
  },
  trench(sc, lt, d, gy) {  // moving from post to post under fire
    ctx.fillStyle = '#4A3C2C'; ctx.fillRect(-300, gy + 40, W + 600, 260); ctx.fillStyle = '#35291D'; ctx.fillRect(-300, gy + 250, W + 600, 700); for (let i = 0; i < 9; i++) line([[i * 150 - 60, gy + 40], [i * 150 - 60, gy + 250]], '#6B5638', 12);
    [180, 560, 940].forEach((x, i) => { person(x, gy + 130, 0.92, { pose: 'aim', t: lt + i, face: 'fierce', seed: i + 1 }); if (Math.sin(lt * 20 + i * 2) > 0.5) ell(x + 180, gy - 56, 34, 15, C.flash); });
    const pos = lerp(-60, 860, clamp(lt / d)); person(pos, gy + 255, 1.12, { pose: 'run', t: lt, face: 'shout', hero: true }); [0, 1, 2].forEach((i) => sandbags(60 + i * 380, gy + 66, 4)); explosion(300, gy - 150, seg(lt % 2.4, 0.6, 1.5)); explosion(860, gy - 210, seg((lt + 1.1) % 2.4, 0.6, 1.5)); for (let i = 0; i < 4; i++) tracer(1120, gy - 200, 0, gy - 20 - i * 30, lt * 1.6 + i * 0.25, '#FF6B6B');
  },
  shelling(sc, lt, d, gy) {  // shells falling all around
    for (let i = 0; i < 6; i++) { const c = (lt + i * 0.55) % 3.3, x = 120 + rnd(i + 4) * 860, y = gy - 20 - (i % 3) * 70; if (c < 0.5) { const q = c / 0.5; line([[lerp(x + 260, x, q), lerp(200, y, q)], [lerp(x + 290, x + 30, q), lerp(150, y - 50, q)]], '#FFF1B8', 10); } explosion(x, y - 30, seg(c, 0.5, 1.4)); if (c > 1) smokePuff(x, y - 80 - c * 30, 80, 0.4 * (1 - c / 3.3)); }
    person(lerp(160, 620, eio(clamp(lt / d))), gy + 140, 1.05, { pose: 'run', t: lt, face: 'fierce', hero: true }); person(780, gy + 150, 0.9, { pose: 'kneel', t: lt, face: 'fierce', flip: true, seed: 2 });
  },
  mines(sc, lt, d, gy) {  // clearing a lane, flag by flag, for the vehicles behind
    const k = clamp(lt / d), front = lerp(330, 700, k); ctx.fillStyle = 'rgba(0,0,0,0.16)'; ctx.fillRect(-300, gy + 105, W + 600, 90);
    for (let i = 0; i < 7; i++) { const x = 330 + i * 100, y = gy + 150 + (i % 2) * 46, clear = x < front + 30; if (clear) { line([[x, y], [x, y - 90]], '#DDD', 6); ctx.fillStyle = '#22C55E'; ctx.beginPath(); ctx.moveTo(x, y - 90); ctx.lineTo(x + 54, y - 72); ctx.lineTo(x, y - 52); ctx.fill(); } else { ell(x, y, 38, 17, '#3B3F33'); ell(x, y - 6, 28, 11, '#565C49'); circle(x, y - 9, 6, Math.sin(lt * 9 + i) > 0 ? C.red : '#5A1E1E'); } }
    person(front - 60, gy + 110, 0.98, { pose: 'crawl', t: lt, face: 'fierce', hero: true }); ctx.save(); ctx.translate(front - 420, gy + 60); ctx.scale(0.8, 0.8); rr(-180, -40, 360, 80, 36); ctx.fillStyle = '#2A2A2A'; ctx.fill(); for (let i = 0; i < 5; i++) circle(-140 + i * 70, 0, 24, '#555'); rr(-160, -110, 320, 80, 20); ctx.fillStyle = '#56693A'; ctx.fill(); rr(-70, -170, 150, 70, 26); ctx.fill(); rr(70, -150, 190, 22, 8); ctx.fillStyle = '#333'; ctx.fill(); ctx.restore(); explosion(940, gy - 210, seg(lt % 2.6, 1.2, 2.1));
  },
  fastrope(sc, lt) {  // down the ropes onto the roof
    sky(true, true); building(-60, 1500, 330, 700, '#3C3F4C', lt); building(820, 1500, 380, 820, '#454251', lt); building(250, 1560, 600, 480, '#6E5A4A', lt); rr(230, 1060, 640, 34, 6); ctx.fillStyle = '#8A7460'; ctx.fill();
    const hx = 560, hy = 420; heli(hx, hy, 1.25, lt); [-70, 10, 90].forEach((dx, i) => { line([[hx + dx, hy + 70], [hx + dx + Math.sin(lt * 2 + i) * 8, 1060]], '#D9C9A3', 6); const k = clamp((lt - i * 0.45) / 1.5), y = lerp(hy + 330, 1066, eio(k)); if (lt > i * 0.45) person(hx + dx + (k >= 1 ? (lt - 1.5 - i * 0.45) * 50 * (i - 1) : 0), y, 0.72, { pose: k < 1 ? 'climb' : 'aim', t: lt, hero: i === 1, face: 'fierce', seed: i }); });
    const b = Math.sin(lt * 1.3) * 0.25; ctx.save(); ctx.translate(hx - 120, hy + 50); ctx.rotate(b); const g = ctx.createLinearGradient(0, 0, 0, 800); g.addColorStop(0, 'rgba(255,255,230,0.35)'); g.addColorStop(1, 'rgba(255,255,230,0)'); ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(-10, 0); ctx.lineTo(-130, 800); ctx.lineTo(130, 800); ctx.lineTo(10, 0); ctx.fill(); ctx.restore();
  },
  cordon(sc, lt, d, gy) {  // the house is surrounded
    ctx.fillStyle = '#6B5844'; ctx.fillRect(390, gy - 290, 320, 300); ctx.fillStyle = '#4A3326'; ctx.beginPath(); ctx.moveTo(350, gy - 290); ctx.lineTo(550, gy - 430); ctx.lineTo(750, gy - 290); ctx.fill(); [[430, 200], [610, 200]].forEach(([x, y], i) => { ctx.fillStyle = Math.sin(lt * 16 + i * 3) > 0.5 && lt > 1.4 ? C.flash : '#F2B65A'; ctx.fillRect(x, gy - y, 60, 70); }); ctx.fillStyle = '#2E2018'; ctx.fillRect(520, gy - 130, 66, 140);
    [[110, 1, 0], [290, 1, 1], [800, -1, 0], [980, -1, 1]].forEach(([x, dir, low], i) => { const k = eo(seg(lt, i * 0.15, 0.8 + i * 0.15)), px = lerp(dir > 0 ? -120 : 1200, x, k); const g = ctx.createLinearGradient(px, 0, px + dir * 330, 0); g.addColorStop(0, 'rgba(255,245,200,0.35)'); g.addColorStop(1, 'rgba(255,245,200,0)'); ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(px + dir * 60, gy - 20); ctx.lineTo(px + dir * 380, gy - 130); ctx.lineTo(px + dir * 380, gy + 70); ctx.fill(); person(px, gy + 120 + low * 46, 0.95, { pose: k < 1 ? 'run' : low ? 'kneel' : 'aim', t: lt, flip: dir < 0, face: 'fierce', hero: i === 1, seed: i }); });
    if (lt > 1.4) for (let i = 0; i < 3; i++) tracer(460, gy - 160, 60, gy - 30 - i * 40, lt * 1.8 + i * 0.3, '#FF6B6B');
  },
  tankline(sc, lt, d, gy) {  // enemy tanks roll closer out of the dust
    const n = clamp(sc.enemies || 5, 3, 7), k = lt / d; for (let i = 0; i < n; i++) { const r = i % 2, x = 480 + (i - (n - 1) / 2) * (r ? 190 : 210) + 70 - k * 60, z = (r ? 0.52 : 0.4) + k * 0.16, y = gy - 60 + r * 90 + k * 50; dustTrail(x + 120 * z, y + 10, lt + i * 0.2, -1); tankShape(x, y, z, true, { t: lt, fire: Math.sin(lt * 5 + i * 1.9) > 0.93 }); }
    person(190, gy + 190, 1.1, { pose: lt > 1 ? 'point' : 'kneel', t: lt, face: 'fierce', hero: true }); for (let i = 0; i < 26; i++) { const a = Math.sin(lt * 2 + i) * 8; line([[i * 46 - 60, gy + 300], [i * 46 - 60 + a, gy + 205 - rnd(i) * 50]], '#7E9A3E', 9); }
  },
  gunsight(sc, lt, d) {  // through the gun sight: find it, hold it, fire
    setting(['desert', 'plains', 'jungle', 'city'].includes(sc.setting) ? sc.setting : 'plains', sc.night === true, lt); const hit = d * 0.5, dead = lt > hit, tx = 640 - Math.min(lt, hit) * 46, ty = 1130, k = eio(seg(lt, 0, hit * 0.8)), cx = lerp(330, tx - 10, k) + Math.sin(lt * 2.4) * 8, cy = lerp(880, ty - 90, k) + Math.cos(lt * 2) * 6;
    dustTrail(tx + 170, ty, dead ? 0 : lt, -1); tankShape(tx, ty, 1.05, true, { t: dead ? 0 : lt, c: dead ? '#3B3733' : null }); if (dead) { smokePuff(tx, ty - 220 - ((lt - hit) * 60) % 200, 130, 0.6); for (let f = 0; f < 4; f++) ell(tx - 60 + f * 36, ty - 190 - Math.abs(Math.sin(lt * 11 + f)) * 40, 24, 50, f % 2 ? C.fire : C.flash); } explosion(tx, ty - 110, seg(lt, hit, hit + 1)); if (lt > hit - 0.22 && !dead) line([[540, H], [lerp(540, tx, (lt - hit + 0.22) / 0.22), lerp(H, ty - 100, (lt - hit + 0.22) / 0.22)]], C.flash, 14);
    ctx.save(); ctx.beginPath(); ctx.rect(-400, -400, W + 800, H + 800); ctx.arc(cx, cy, 430, 0, TAU, true); ctx.fillStyle = 'rgba(4,8,12,0.9)'; ctx.fill(); ctx.restore(); ctx.beginPath(); ctx.arc(cx, cy, 430, 0, TAU); ctx.strokeStyle = '#0B0F14'; ctx.lineWidth = 26; ctx.stroke(); const col = !dead && k > 0.95 ? '#FF4D4D' : 'rgba(20,24,20,0.9)'; [[-430, 0, -60, 0], [60, 0, 430, 0], [0, -430, 0, -60], [0, 60, 0, 430]].forEach(([a, b, c, e]) => line([[cx + a, cy + b], [cx + c, cy + e]], col, 6)); for (let i = 1; i < 5; i++) { line([[cx - 26, cy + 60 + i * 60], [cx + 26, cy + 60 + i * 60]], col, 5); } ctx.beginPath(); ctx.arc(cx, cy, 60, 0, TAU); ctx.strokeStyle = col; ctx.lineWidth = 6; ctx.stroke();
  },
  drive(sc, lt, d, gy) {  // racing to a new position
    const x = lerp(150, 660, eio(clamp(lt / d))), jeep = sc.vehicle === 'jeep'; explosion(900, gy - 90, seg(lt % 2, 0.5, 1.4)); explosion(250, gy - 130, seg((lt + 1.1) % 2.2, 0.6, 1.5)); dustTrail(x - 180, gy + 120, lt, 1); if (jeep) jeepShape(x, gy + 130, 1.35, lt); else { tankShape(x, gy + 110, 1.25, false, { t: lt, c: '#56693A' }); person(x - 10, gy - 70, 0.75, { pose: 'point', t: lt, face: 'shout', hero: true }); }
    for (let i = 0; i < 10; i++) { const q = ((lt * 1.5 + i / 10) % 1); line([[lerp(W + 150, -250, q), gy + 190 + (i % 4) * 26], [lerp(W + 260, -140, q), gy + 190 + (i % 4) * 26]], 'rgba(255,255,255,0.18)', 6); }
  },
  river(sc, lt, d) {  // crossing with rifles held high
    setting('river', sc.night !== false, lt); const k = clamp(lt / d); for (let i = 3; i >= 0; i--) { const x = lerp(-80, 560, k) + i * 170 - 60, y = 1420 + Math.sin(lt * 3 + i) * 8; person(x, y, 0.95, { pose: 'hands', t: lt + i * 0.3, face: 'fierce', hero: i === 2, seed: i }); line([[x - 80, y - 240], [x + 90, y - 250]], '#2A2420', 15); ctx.fillStyle = sc.night !== false ? '#1B3A5C' : '#3F86B5'; ctx.fillRect(x - 90, y - 100, 180, 170); ell(x, y - 98, 90, 16, 'rgba(255,255,255,0.35)'); }
    explosion(900, 1080, seg(lt % 2.3, 1.0, 1.9));
  },
  carry(sc, lt, d, gy) {  // bringing a wounded comrade out
    const x = lerp(820, 250, eio(clamp(lt / d))); smokePuff(900, gy - 220, 170, 0.5); explosion(960, gy - 120, seg(lt % 2.2, 0.5, 1.5)); for (let i = 0; i < 4; i++) tracer(1120, gy - 230, 60, gy - 60 - i * 40, lt * 1.9 + i * 0.25, '#FF6B6B');
    person(x, gy + 130, 1.15, { pose: 'run', t: lt * 0.7, face: 'fierce', hero: true, flip: true }); ctx.save(); ctx.translate(x + 20, gy - 70 + Math.sin(lt * 11) * 6); ctx.rotate(-1.45); person(0, 60, 0.82, { pose: 'stand', t: lt, face: 'hurt', seed: 5 }); ctx.restore(); person(x + 330, gy + 150, 0.95, { pose: 'aim', t: lt, face: 'fierce', seed: 2 }); if (Math.sin(lt * 20) > 0.4) ell(x + 520, gy - 48, 36, 16, C.flash);
  },
  shield(sc, lt, d, gy) {  // standing between the danger and his colleagues
    [0, 1, 2, 3].forEach((i) => person(120 + i * 105, gy + 120 + (i % 2) * 30, 0.8, { side: 'civ', color: ['#C0392B', '#2E86C1', '#8E44AD', '#D68910'][i], pose: lt > 1.0 ? 'kneel' : 'stand', t: lt, face: 'hurt', seed: i, flip: true })); const k = eo(seg(lt, 0.2, 1.1));
    person(lerp(420, 660, k), gy + 130, 1.2, { pose: 'run', t: lt, face: 'shout', hero: true }); if (lt < d * 0.62) person(930, gy + 120, 1.0, { side: 'enemy', mask: true, pose: 'stand', t: lt, flip: true }); const b = seg(lt, d * 0.62, d * 0.62 + 1); explosion(880, gy - 60, b * 0.99); if (b > 0 && b < 0.35) { ctx.fillStyle = `rgba(255,255,255,${1 - b / 0.35})`; ctx.fillRect(-300, -300, W + 600, H + 600); }
  },
  captive(sc, lt, d, gy) {  // taken away, head held high
    const x = lerp(260, 620, clamp(lt / d)); person(x - 190, gy + 130, 0.95, { side: 'enemy', pose: 'walk', t: lt, seed: 1 }); person(x + 10, gy + 130, 1.08, { pose: 'walk', unarmed: true, t: lt, face: 'fierce', hero: true }); person(x + 230, gy + 130, 0.95, { side: 'enemy', pose: 'walk', t: lt + 0.4, seed: 3 });
  },
  flag(sc, lt, d) {  // the tricolour goes up on the top
    const snow = sc.setting === 'snow'; const g = ctx.createLinearGradient(0, 0, 0, 1300); g.addColorStop(0, '#2F6FB5'); g.addColorStop(0.7, '#F7B267'); g.addColorStop(1, '#F4845F'); ctx.fillStyle = g; ctx.fillRect(-300, -300, W + 600, H + 600); ctx.save(); ctx.translate(560, 900); for (let i = 0; i < 14; i++) { ctx.rotate(TAU / 14); ctx.fillStyle = 'rgba(255,240,190,0.13)'; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(1500, -110 + Math.sin(lt) * 20); ctx.lineTo(1500, 110); ctx.fill(); } ctx.restore();
    ctx.fillStyle = snow ? '#DDE6F2' : '#4E525C'; ctx.beginPath(); ctx.moveTo(-200, H); ctx.lineTo(40, 1470); ctx.lineTo(300, 1290); ctx.lineTo(560, 1210); ctx.lineTo(820, 1300); ctx.lineTo(1120, 1500); ctx.lineTo(W + 250, H); ctx.fill(); const k = eio(seg(lt, 0.2, 1.4)), a = lerp(-1.1, 0, k); ctx.save(); ctx.translate(590, 1225); ctx.rotate(a); line([[0, 0], [0, -640]], '#EEE', 13); tricolour(6, -630, 340, 220, lt * 5); ctx.restore();
    person(500, 1235, 1.0, { pose: k < 1 ? 'carry' : 'raise', t: lt, face: 'shout', hero: true }); person(300, 1310, 0.9, { pose: lt > 1.3 ? 'raise' : 'carry', t: lt, seed: 2 }); person(790, 1320, 0.9, { pose: lt > 1.5 ? 'salute' : 'stand', t: lt, flip: true, seed: 3 });
  },
  memorial(sc, lt) {  // the nation remembers: eternal flame, helmet on a rifle, falling petals
    const g = ctx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#16213F'); g.addColorStop(0.62, '#7A4A55'); g.addColorStop(1, '#2A2230'); ctx.fillStyle = g; ctx.fillRect(-300, -300, W + 600, H + 600); ground('#3A3440', 1220); line([[170, 1220], [170, 520]], '#CCC', 10); tricolour(176, 690, 220, 145, lt * 2);
    rr(330, 1150, 420, 110, 10); ctx.fillStyle = '#1F1B26'; ctx.fill(); rr(390, 1060, 300, 100, 8); ctx.fillStyle = '#2C2735'; ctx.fill(); line([[540, 1060], [540, 800]], '#5A3E28', 20); line([[540, 1060], [540, 980]], '#333', 14); ctx.beginPath(); ctx.ellipse(540, 800, 78, 62, 0, Math.PI, TAU); ctx.fillStyle = KIT[2]; ctx.fill(); rr(456, 794, 168, 16, 8); ctx.fillStyle = KIT[3]; ctx.fill();
    [400, 680].forEach((x, j) => { const gl = ctx.createRadialGradient(x, 1110, 5, x, 1110, 170); gl.addColorStop(0, 'rgba(255,170,70,0.5)'); gl.addColorStop(1, 'rgba(255,170,70,0)'); ctx.fillStyle = gl; ctx.fillRect(x - 180, 930, 360, 360); for (let i = 0; i < 3; i++) ell(x + Math.sin(lt * 7 + i + j) * 7, 1128 - i * 20, 24 - i * 6, 42 - i * 8, ['#FF7A1A', '#FFB02E', '#FFF1B8'][i]); });
    person(200, 1400, 1.05, { pose: 'salute', t: lt, seed: 1 }); person(880, 1400, 1.05, { pose: 'salute', t: lt, flip: true, seed: 3 }); for (let i = 0; i < 26; i++) { const y = (rnd(i + 3) * H + lt * (70 + rnd(i) * 60)) % H; ell(rnd(i) * W + Math.sin(lt * 1.5 + i) * 40, y, 12, 7, i % 3 ? '#FF9933' : '#FFF4E0', lt + i); }
  },
  jet(sc, lt, d) {  // alone against the raiders
    sky(sc.night === true); for (let i = 0; i < 7; i++) { const x = (((rnd(i) * 1600 - lt * (160 + i * 50)) % 1700) + 1700) % 1700 - 300, y = 420 + rnd(i + 4) * 1000; [0, 70, 140].forEach((q) => ell(x + q, y - (q === 70 ? 26 : 0), 90, 44, 'rgba(255,255,255,0.55)')); }
    const n = clamp(sc.enemies || 2, 1, 4); for (let i = 0; i < n; i++) { const at = d * (0.45 + i * 0.3), hit = lt > at && i < 2, x = 800 - i * 130 + Math.sin(lt * 1.4 + i * 2) * 90, y = 560 + i * 210 + Math.cos(lt * 1.7 + i) * 60 + (hit ? (lt - at) * 260 : 0); fighter(x, y, 0.72, (hit ? 0.7 : 0.05) + Math.sin(lt + i) * 0.15, '#8A7A5E'); if (hit) for (let q = 0; q < 5; q++) smokePuff(x - 90 - q * 46, y - q * 44, 46, 0.5 - q * 0.08); explosion(x, y, seg(lt, at, at + 0.9)); }
    const hx = lerp(40, 300, eo(seg(lt, 0, 1.2))) + Math.sin(lt * 1.6) * 30, hy = 980 + Math.sin(lt * 2.2) * 90; fighter(hx, hy, 1.35, -0.22 + Math.sin(lt * 2.2) * 0.12, '#7D92AA'); circle(hx - 40, hy - 62, 15, '#FF9933'); circle(hx - 40, hy - 62, 10, '#FFF'); circle(hx - 40, hy - 62, 5, '#138808'); for (let i = 0; i < 5; i++) tracer(hx + 220, hy - 60, 1000, 540, lt * 2.4 + i * 0.2); for (let i = 0; i < 8; i++) { const q = (lt * 3 + i / 8) % 1; line([[lerp(W + 100, -200, q), 300 + i * 170], [lerp(W + 260, -40, q), 300 + i * 170]], 'rgba(255,255,255,0.22)', 4); }
  },
  takeoff(sc, lt, d) {
    setting('airbase', sc.night === true, lt); const k = eio(clamp(lt / d)); explosion(820, 1000, seg(lt % 2, 0.5, 1.4)); explosion(200, 960, seg((lt + 1) % 2, 0.4, 1.3)); smokePuff(860, 860, 130, 0.45); fighter(lerp(120, 900, k), lerp(1330, 700, k * k), 1.4, lerp(0, -0.5, k), '#7D92AA');
    for (let i = 0; i < 5; i++) { const q = (lt * 2 + i / 5) % 1; circle(lerp(120, 900, k) - 260 - q * 200, lerp(1330, 700, k * k) + 20 + q * 40, 20 + q * 40, `rgba(230,230,230,${0.4 * (1 - q)})`); }
  },
  medal_parade(sc, lt) {  // receiving the honour
    sky(false); ground('#A83232', 1240); ctx.fillStyle = '#E8DCC0'; ctx.fillRect(-300, 760, W + 600, 480); for (let i = 0; i < 9; i++) { ctx.fillStyle = '#CDBE99'; ctx.fillRect(-60 + i * 150, 760, 34, 480); } for (let i = 0; i < 3; i++) tricolour(120 + i * 340, 800, 180, 116, lt * 2 + i); person(400, 1390, 1.25, { pose: 'salute', t: lt, hero: true }); person(740, 1390, 1.15, { side: 'civ', color: '#2B2B33', pose: 'carry', t: lt, flip: true }); const p = 1 + Math.sin(lt * 5) * 0.08; circle(590, 1215, 34 * p, '#F2C14E'); burst(590, 1215, 52 * p, lt * 0.5); circle(590, 1215, 26 * p, '#F2C14E');
    for (let i = 0; i < 30; i++) ell(rnd(i) * W, (rnd(i + 9) * H + lt * 190) % H, 9, 14, ['#FF9933', '#FFFFFF', '#138808'][i % 3], lt * 3 + i);
  },
};
const WIDE = ['tankline', 'gunsight', 'training', 'briefing', 'fastrope', 'river', 'flag', 'memorial', 'jet', 'takeoff', 'medal_parade', 'outnumbered', 'bunkers', 'trench', 'shelling', 'cordon', 'ambush', 'mines', 'shield'];
const SHAKE = { drive: 5, tankline: 3, gunsight: 3, shelling: 9, tanks: 7, grenade: 6, defend: 4, ambush: 6, bunkers: 6, trench: 5, shield: 5, carry: 4, charge: 4, takeoff: 4 };
export const ACTIONS = ['march', 'climb', 'crawl', 'charge', 'fire', 'defend', 'grenade', 'wounded', 'rescue', 'tanks', 'salute', ...Object.keys(SCENES)];

export function storyScene(sc, lt, d, seed = 0) {
  KIT = KITS[sc.kit] || KITS.army;
  const act = sc.action || 'march', set = sc.setting || 'mountain', night = sc.night !== false, sh = SHAKE[act] || 0;
  ctx.save();
  // the camera is never still: a slow pan, and a shake when something explodes
  ctx.translate(540, 960); ctx.scale(1.05, 1.05); ctx.translate(-540 + lerp(16, -16, clamp(lt / Math.max(1, d))) * (seed % 2 ? 1 : -1) + Math.sin(lt * 61) * sh * 0.6, -960 + Math.sin(lt * 53 + 1) * sh * 0.6);
  if (SCENES[act]) {
    ctx.save();
    if (!WIDE.includes(act)) { ctx.translate(540, 1240); ctx.scale(1.25, 1.25); ctx.translate(-540, -1240); }
    const own = ['training', 'briefing', 'fastrope', 'river', 'flag', 'memorial', 'jet', 'takeoff', 'medal_parade', 'gunsight'].includes(act), gy = own ? 1180 : setting(set, night, lt);
    SCENES[act](sc, lt, d, gy); ctx.restore();
    if (!own) foreground(set, lt, d);
  } else { classicScene({ ...sc, action: act }, lt, d, seed); if (act !== 'climb' && act !== 'salute') foreground(set, lt, d); }
  if (!['briefing', 'flag', 'memorial', 'medal_parade', 'training', 'fastrope', 'gunsight'].includes(act)) weather(sc.weather || (set === 'snow' ? 'snow' : set === 'plains' || set === 'desert' ? 'dust' : ''), lt);
  ctx.restore();
}

/** sounds for a scene that lasts `d` seconds: [seconds, sound, volume] */
export function storySounds(sc, d) {
  const n = clamp(sc.enemies || (sc.action === 'bunkers' ? 3 : 1), 1, 5), hits = (from, every, k) => Array.from({ length: k }, (_, i) => [from + i * every, 'explosion', 0.75]);
  const S = {
    grenade: [[0.3, 'whoosh'], [1.3, 'explosion']], fire: [[0.1, 'gunfire'], [1.4, 'gunfire', 0.7]], defend: [[0.1, 'gunfire'], [0.9, 'explosion', 0.6], [1.6, 'gunfire', 0.7]], charge: [[0, 'drum'], [0.4, 'gunfire', 0.6]],
    tanks: [[0, 'rumble'], ...hits(0.9, Math.min(1.1, (d - 0.9) / n), n)], jet: [[0, 'jet'], [0.5, 'gunfire', 0.5], [d * 0.45, 'explosion', 0.7]], takeoff: [[0, 'jet'], [0.5, 'explosion', 0.5]], wounded: [[0.2, 'gunfire', 0.6], [0.45, 'thud']], salute: [[0, 'horn']], memorial: [[0, 'horn']],
    climb: [[0, 'slide'], [1.0, 'gunfire', 0.4]], rescue: [[0, 'gunfire', 0.6], [0.6, 'whoosh']], crawl: [[0, 'slide'], [0.8, 'gunfire', 0.4]], march: [[0, 'march']], training: [[0, 'march'], [0.1, 'drum', 0.6]], briefing: [[0, 'pop'], [1.1, 'drum', 0.7]], radio: [[0, 'zip'], [1.0, 'explosion', 0.5]],
    outnumbered: [[0, 'march'], [0.1, 'drum'], [1.3, 'gunfire', 0.7]], ambush: [[0, 'march', 0.5], [1.1, 'explosion'], [1.3, 'gunfire', 0.8]], bunkers: [[0, 'gunfire', 0.6], ...hits(0.8, (d - 0.8) / Math.max(2, n), Math.max(2, Math.min(4, n)))], melee: [[0, 'drum'], [0.75, 'thud'], [1.15, 'thud'], [1.55, 'thud', 0.8]], trench: [[0.1, 'gunfire', 0.6], [0.6, 'explosion', 0.6], [1.8, 'explosion', 0.5]],
    shelling: [[0.4, 'explosion'], [1.0, 'explosion', 0.7], [1.6, 'explosion', 0.8]], mines: [[0, 'rumble', 0.6], [0.5, 'pop'], [1.1, 'pop'], [1.7, 'pop']], fastrope: [[0, 'rumble'], [0.3, 'slide'], [0.8, 'slide', 0.7]], cordon: [[0, 'drum', 0.7], [1.5, 'gunfire', 0.6]], river: [[0, 'slide'], [1.0, 'explosion', 0.5]],
    tankline: [[0, 'rumble'], [0.2, 'drum', 0.7]], gunsight: [[0, 'zip', 0.6], [0.5, 'tick'], [d * 0.5, 'explosion']], drive: [[0, 'rumble'], [0.5, 'explosion', 0.6], [1.6, 'explosion', 0.5]],
    carry: [[0, 'gunfire', 0.6], [0.5, 'explosion', 0.6]], shield: [[0, 'drum'], [d * 0.62, 'explosion']], captive: [[0, 'drum', 0.6]], flag: [[0.1, 'whoosh'], [1.0, 'horn'], [1.3, 'sparkle', 0.6]], medal_parade: [[0, 'horn'], [0.4, 'sparkle', 0.6]],
  };
  return S[sc.action] || [[0, 'whoosh']];
}
