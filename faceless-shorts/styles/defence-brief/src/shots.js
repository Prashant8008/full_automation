// Defence Brief: shots are built from DATA, not hand-written. Each script line carries a "scene":
//   { "type": "title",    "kicker": "BREAKING", "title": "..." }
//   { "type": "map",      "focus": [lon, lat], "zoom": 1..6, "pins": [{ "name", "lon", "lat", "kind": "friend|threat|site" }],
//                         "arrows": [[fromPinName, toPinName]], "highlight": ["IND", "CHN"] }
//   { "type": "hardware", "kind": "jet|missile|ship|submarine|tank|drone|radar|satellite|helicopter", "name": "...",
//                         "specs": [["RANGE", "290 KM"], ...] }
//   { "type": "stat",     "value": "₹62,000 CR", "label": "..." }
//   { "type": "quote",    "text": "...", "who": "..." }
//   { "type": "points",   "title": "...", "items": ["...", "..."] }
//   { "type": "outro",    "line": "...", "handle": "@ssb.connect" }
// A line without a scene continues the previous one (same picture, camera keeps moving).
import { ctx, W, H, clamp, lerp, seg, eo, eio, eob } from './core/lib.js';
import { L, T } from './core/timing.js';
import * as K from './core/kit.js';
import { storyScene } from './core/story.js';

let HUD = {};
let STRIPS = [];
export function overlay(t) {
  K.vignette();
  const st = STRIPS.filter((x) => x.at <= t).pop();
  if (st && st.text && t < st.end) K.topStrip(st.text, HUD.accent, t - st.at);
  K.hud(t, HUD);
}

const INDIA = { lon: 80.5, lat: 22.5, zoom: 1 };

// big, outlined, punching text for a signature line (war cry / radio / last words / his words)
function signatureCard(sc, accent, lt) {
  const loud = !['last_words', 'words', 'diary'].includes(sc.kind);
  // light rays turning slowly behind the words
  ctx.save(); ctx.translate(540, 840); ctx.rotate(lt * 0.12);
  for (let k = 0; k < 24; k++) {
    ctx.rotate(Math.PI / 12); ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(1500, -110); ctx.lineTo(1500, 110); ctx.closePath();
    ctx.fillStyle = k % 2 ? 'rgba(255,255,255,0.045)' : 'rgba(242,193,78,0.085)'; ctx.fill();
  }
  ctx.restore();
  // label pill
  const lp = eob(seg(lt, 0, 0.3));
  if (sc.label && lp > 0) {
    ctx.save(); ctx.font = K.FONT(34); const lw = ctx.measureText(sc.label).width + 60; ctx.translate(540, 520); ctx.scale(lp, lp);
    ctx.beginPath(); ctx.roundRect(-lw / 2, -32, lw, 64, 32); ctx.fillStyle = accent; ctx.fill(); ctx.lineWidth = 4; ctx.strokeStyle = 'rgba(0,0,0,0.85)'; ctx.stroke();
    K.txt(sc.label, 0, 2, 34, K.P.ink); ctx.restore();
  }
  const str = loud ? String(sc.text).toUpperCase() : '\u201C' + sc.text + '\u201D';
  const f = K.fit(str, 920, loud ? 112 : 70, loud ? 4 : 7, loud ? 60 : 42), lh = f.size * 1.14;
  const y0 = 860 - ((f.lines.length - 1) * lh) / 2, shake = loud ? Math.max(0, 1 - lt * 1.6) * 12 : 0;
  f.lines.forEach((l, k) => {
    const p = eob(seg(lt, 0.15 + k * 0.1, 0.5 + k * 0.1)); if (p <= 0) return;
    ctx.save(); ctx.translate(540 + Math.sin(lt * 57 + k) * shake, y0 + k * lh); const s = lerp(loud ? 1.9 : 1.15, 1, p); ctx.scale(s, s);
    ctx.globalAlpha = clamp(p * 2); ctx.font = K.FONT(f.size); ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    ctx.lineWidth = loud ? 18 : 12; ctx.strokeStyle = 'rgba(0,0,0,0.92)'; ctx.strokeText(l, 0, 0);
    ctx.fillStyle = loud ? (k % 2 ? K.P.white : K.P.gold) : K.P.white; ctx.fillText(l, 0, 0); ctx.restore();
  });
  const below = y0 + (f.lines.length - 1) * lh + f.size * 0.6 + 50, mp = eo(seg(lt, 0.7, 1.1));
  if (sc.meaning && mp > 0) K.txt(String(sc.meaning), 540, below, 38, 'rgba(255,255,255,0.85)', 'center', mp);
  if (sc.who && mp > 0) K.txt('\u2014 ' + String(sc.who).toUpperCase(), 540, below + (sc.meaning ? 64 : 0), 34, accent, 'center', mp);
}

export function buildShots(script = {}) {
  const S = [], CUES = [];
  const cue = (t, type, o = {}) => CUES.push({ t: +Math.max(0, t).toFixed(3), type, ...o });
  const accent = script.format === 'hero' ? K.HERO_ACCENT : (K.ACCENT[script.format] || script.accent || K.P.saffron);
  HUD = { badge: (script.badge || 'DEFENCE UPDATE').toUpperCase(), accent, handle: script.handle || '@ssb.connect', ticker: (script.ticker || script.title || '').toUpperCase(), date: script.date || '' };

  let prevCam = { ...INDIA };
  STRIPS = [];
  let last = null;
  const lineStrips = script.lines.some((l) => l.strip);
  // start of the next line that is not part of the same sacrifice moment (for the music dip)
  const nextCalm = (i) => { for (let j = i + 1; j < script.lines.length; j++) { const s2 = script.lines[j].scene; if (s2 && s2.mood !== 'sacrifice') return L(j); } return T.dur; };
  script.lines.forEach((ln, i) => {
    const at = i === 0 ? 0 : L(i) - 0.08;
    let sc = ln.scene;
    const cont = !sc && last;
    if (!sc) sc = last || { type: 'title', kicker: script.badge, title: script.title };
    const seed = i * 7;

    if (sc.type === 'map') {
      const pins = (sc.pins || []).filter((p) => isFinite(p.lon) && isFinite(p.lat));
      const f = sc.focus && sc.focus.length === 2 ? sc.focus : pins.length ? [pins.reduce((a, p) => a + p.lon, 0) / pins.length, pins.reduce((a, p) => a + p.lat, 0) / pins.length] : [INDIA.lon, INDIA.lat];
      const target = cont ? { lon: f[0], lat: f[1], zoom: Math.min(8, (sc.zoom || 1.6) * 1.35) } : { lon: f[0], lat: f[1], zoom: clamp(sc.zoom || 1.6, 0.4, 8) };
      const from = { ...prevCam };
      const byName = Object.fromEntries(pins.map((p) => [String(p.name).toLowerCase(), p]));
      const arrows = (sc.arrows || []).map(([a, b]) => [byName[String(a).toLowerCase()], byName[String(b).toLowerCase()]]).filter(([a, b]) => a && b);
      S.push({ id: `M${i}`, at, zoom: 0.03, note: `map ${pins.map((p) => p.name).join(', ')}`, draw(lt, d) {
        K.backdrop(lt, accent, seed);
        const k = eio(seg(lt, 0, Math.min(1.1, d * 0.6)));
        const cam = { lon: lerp(from.lon, target.lon, k), lat: lerp(from.lat, target.lat, k), zoom: Math.exp(lerp(Math.log(from.zoom), Math.log(target.zoom), k)) };
        K.mapBase(cam, { accent, highlight: sc.highlight || ['IND'], avoid: pins.map((p) => K.project(cam, p.lon, p.lat)) });
        arrows.forEach(([a, b], j) => K.arrow(cam, [a.lon, a.lat], [b.lon, b.lat], eio(seg(lt, 0.5 + j * 0.3, 1.4 + j * 0.3)), b.kind === 'threat' || a.kind === 'threat' ? K.P.red : accent));
        pins.forEach((p, j) => K.pin(cam, p, cont ? lt + 2 : lt, j, accent));
      } });
      prevCam = target;
      if (!cont) { cue(at, 'whoosh'); pins.forEach((p, j) => cue(at + 0.25 + j * 0.25, p.kind === 'threat' ? 'thud' : 'pop', { gain: 0.6 })); }
    } else if (sc.type === 'hardware') {
      const kind = K.HW_KINDS.includes(sc.kind) ? sc.kind : 'missile';
      const specs = (sc.specs || []).filter((r) => Array.isArray(r) && r.length === 2);
      S.push({ id: `H${i}`, at, zoom: 0.05, cam: [540, 700], note: `hardware ${kind} ${sc.name || ''}`, draw(lt, d) {
        K.backdrop(lt, accent, seed);
        const name = String(sc.name || kind).toUpperCase(), f = K.fit(name, 900, 76, 2, 44);
        f.lines.forEach((l, j) => K.txt(l, 540, 250 + j * f.size * 1.1, f.size, K.P.white, 'center', clamp(seg(lt, 0, 0.3))));
        const p = cont ? 1 : seg(lt, 0.1, 1.2);
        const hy = specs.length ? 640 : 780;
        const anchors = K.hardware(kind, 560, hy, 0.78, p, lt, accent);
        // callouts go to the side their anchor is on: above the hardware, or above + below when there are no specs
        const slots = specs.length ? [hy - 250] : [hy - 250, hy + 250];
        const used = { '-1': 0, '1': 0 };
        anchors.slice(0, 4).forEach((a, j) => {
          const side = a.x < 560 ? -1 : 1, n = used[side]++;
          if (n >= slots.length) return;
          K.callout(a, a.k, side, slots[n], seg(lt, 0.9 + j * 0.2, 1.4 + j * 0.2), accent);
        });
        if (specs.length) K.specs(specs, 90, 960, 900, cont ? lt + 3 : lt, accent);
      } });
      if (!cont) { cue(at, 'zip'); cue(at + 0.9, 'tock', { gain: 0.5 }); }
    } else if (sc.type === 'stat') {
      S.push({ id: `N${i}`, at, zoom: 0.05, note: `stat ${sc.value}`, draw(lt) { K.backdrop(lt, accent, seed); K.statCard(sc.value, sc.label, accent, cont ? lt + 3 : lt); } });
      if (!cont) { cue(at, 'slam', { gain: 0.6 }); cue(at + 1.1, 'sparkle', { gain: 0.5 }); }
    } else if (sc.type === 'quote') {
      S.push({ id: `Q${i}`, at, zoom: 0.04, note: 'quote', draw(lt) { K.backdrop(lt, accent, seed); K.quoteCard(sc.text, sc.who, accent, cont ? lt + 3 : lt); } });
      if (!cont) cue(at, 'whoosh');
    } else if (sc.type === 'points') {
      const items = (sc.items || []).slice(0, 4);
      S.push({ id: `P${i}`, at, zoom: 0.03, note: 'points', draw(lt, d) { K.backdrop(lt, accent, seed); K.pointsCard(sc.title, items, accent, cont ? lt + 9 : lt, d); } });
      if (!cont) items.forEach((_, j) => cue(at + 0.2 + j * 0.5, 'pop', { gain: 0.5 }));
    } else if (sc.type === 'hero') {
      S.push({ id: `R${i}`, at, zoom: 0.05, note: 'hero plate', draw(lt) { K.backdrop(lt, accent, seed); K.heroPlate(sc, accent, cont ? lt + 3 : lt); } });
      if (!cont) { cue(at, 'drum', { gain: 0.9 }); cue(at + 0.1, 'whoosh'); }
    } else if (sc.type === 'medal') {
      S.push({ id: `D${i}`, at, zoom: 0.06, cam: [540, 700], note: 'medal', draw(lt) { K.backdrop(lt, accent, seed); K.medal(sc.award, sc.posthumous, accent, cont ? lt + 3 : lt); } });
      if (!cont) { cue(at, 'drum', { gain: 0.8 }); cue(at + 0.3, 'horn', { gain: 0.9 }); cue(at + 1.6, 'sparkle', { gain: 0.5 }); }
    } else if (sc.type === 'story') {
      S.push({ id: `A${i}`, at, zoom: 0.07, cam: [540, 1000], note: `story ${sc.setting || ''} ${sc.action}`, draw(lt, d) {
        storyScene(sc, lt, d, seed);
      } });
      const SFX = { grenade: [[0.3, 'whoosh'], [1.3, 'explosion']], fire: [[0.1, 'gunfire'], [1.4, 'gunfire', 0.7]], defend: [[0.1, 'gunfire'], [0.9, 'explosion', 0.6], [1.6, 'gunfire', 0.7]], charge: [[0, 'drum'], [0.4, 'gunfire', 0.6]], tanks: [[0, 'rumble'], [1.2, 'explosion']], jet: [[0, 'jet'], [1.5, 'explosion', 0.7]], wounded: [[0.2, 'gunfire', 0.6], [0.45, 'thud']], salute: [[0, 'horn']], climb: [[0, 'slide'], [1.0, 'gunfire', 0.4]], rescue: [[0, 'gunfire', 0.6], [0.6, 'whoosh']], crawl: [[0, 'slide'], [0.8, 'gunfire', 0.4]], march: [[0, 'march']] };
      const sad = sc.mood === 'sacrifice';
      if (!cont) (SFX[sc.action] || [[0, 'whoosh']]).forEach(([dt, ty, g]) => cue(at + dt, ty, { gain: (g || 0.9) * (sad ? 0.6 : 1) }));
      // the sacrifice: the music falls away and a heartbeat comes in
      if (!cont && sad && !(last && last.mood === 'sacrifice')) { cue(at, 'musicdip', { dur: +(nextCalm(i) - at).toFixed(2) }); cue(at + 0.3, 'heartbeat'); cue(at + 1.3, 'heartbeat', { gain: 0.8 }); cue(at + 2.3, 'heartbeat', { gain: 0.6 }); }
      if (!cont && sc.mood === 'grit') cue(at + 0.2, 'heartbeat', { gain: 0.7 });
    } else if (sc.type === 'signature') {
      // the hero's own words or his regiment's war cry: the moment of the reel
      S.push({ id: `G${i}`, at, zoom: 0.08, cam: [540, 820], note: 'signature', draw(lt, d) { K.backdrop(lt, accent, seed); signatureCard(sc, accent, cont ? lt + 3 : lt); } });
      if (!cont) {
        if (sc.kind === 'last_words') { cue(at, 'musicdip', { dur: +(nextCalm(i) - at).toFixed(2) }); cue(at + 0.2, 'heartbeat'); cue(at + 1.2, 'heartbeat', { gain: 0.7 }); }
        else if (sc.kind === 'radio') { cue(at, 'sizzle', { gain: 0.8, dur: 0.6 }); cue(at + 0.5, 'drum', { gain: 0.9 }); }
        else if (sc.kind === 'words' || sc.kind === 'diary') { cue(at, 'drum', { gain: 0.7 }); cue(at + 0.4, 'whoosh', { gain: 0.6 }); }
        else { cue(at, 'drum'); cue(at + 0.25, 'drum', { gain: 0.8 }); cue(at + 0.5, 'explosion', { gain: 0.5 }); cue(at + 0.6, 'horn', { gain: 0.8 }); }
      }
    } else if (sc.type === 'fact') {
      S.push({ id: `F${i}`, at, zoom: 0.05, note: 'fact', draw(lt) { K.backdrop(lt, accent, seed); K.factCard(sc.label, sc.text, accent, cont ? lt + 9 : lt, sc.motif || 'ridge', seed); } });
      if (!cont) cue(at, 'whoosh');
    } else if (sc.type === 'outro') {
      S.push({ id: `O${i}`, at, zoom: 0.03, note: 'outro', draw(lt) { K.backdrop(lt, accent, seed); K.outroCard(sc.handle || HUD.handle, sc.line, accent, cont ? lt + 3 : lt); if (sc.source) K.txt(String(sc.source).toUpperCase(), 540, 1130, 26, K.P.dim); } });
      if (!cont) cue(at, 'sparkle', { gain: 0.6 });
    } else {
      S.push({ id: `T${i}`, at, zoom: 0.05, note: 'title', draw(lt) { K.backdrop(lt, accent, seed); K.titleCard(sc.kicker || HUD.badge, sc.title || script.title || '', accent, cont ? lt + 3 : lt); } });
      if (!cont) { cue(at, 'slam', { gain: 0.7 }); cue(at + 0.05, 'whoosh'); }
    }
    if (sc.type === 'story') {
      if (lineStrips) { if (ln.strip) STRIPS.push({ at, text: ln.strip, end: 1e9 }); }
      else if (!cont) STRIPS.push({ at, text: sc.text, end: 1e9 });
    } else if (STRIPS.length) STRIPS[STRIPS.length - 1].end = Math.min(STRIPS[STRIPS.length - 1].end, at);
    last = sc;
  });
  return { shots: S, cues: CUES };
}
