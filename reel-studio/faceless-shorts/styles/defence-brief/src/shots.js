// Defence Brief: shots are built from DATA, not hand-written. Each script line carries a "scene":
//   { "type": "title",    "kicker": "BREAKING", "title": "..." }
//   { "type": "map",      "focus": [lon, lat], "zoom": 1..6, "pins": [{ "name", "lon", "lat", "kind": "friend|threat|site" }],
//                         "arrows": [[fromPinName, toPinName]], "highlight": ["IND", "CHN"] }
//   { "type": "hardware", "kind": "jet|missile|ship|submarine|tank|drone|radar|satellite|helicopter", "name": "...",
//                         "specs": [["RANGE", "290 KM"], ...] }
//   { "type": "stat",     "value": "₹62,000 CR", "label": "..." }
//   { "type": "quote",    "text": "...", "who": "..." }
//   { "type": "points",   "title": "...", "items": ["...", "..."] }
//   { "type": "photo",    "img": "photos/0.jpg", "label": "...", "credit": "..." }   real photo, full width
//   { "type": "quiz",     "question": "...", "options": [a, b, c], "answer": 0 }   line.hold seconds of countdown, the next line is the answer
//   { "type": "challenge", "kicker": "...", "text": "...", "answer": "...", "step": [1, 4] }   SSB practice: countdown, then the sample answer
//   { "type": "story",    "action": "...", "then": "...", "setting": "...", "kit": "...", "weather": "...", "count": { "value", "label" }, "screen": "..." }   see core/story.js
//   { "type": "versus",   "weak": "...", "strong": "..." }
//   { "type": "timeline", "title": "...", "items": [["1987", "..."], ...] }
//   { "type": "ask",      "question": "...", "choices": [a, b] }   last card
//   { "type": "outro",    "line": "...", "handle": "@ssb.connect" }
//   { "type": "person",   "name": "Lt ...", "role": "...", "hometown": "..." }   photo from script.photo; real-person news opener
// A line without a scene continues the previous one (same picture, camera keeps moving).
import { ctx, W, H, clamp, lerp, seg, eo, eio, eob } from './core/lib.js';
import { L, Le, T } from './core/timing.js';
import * as K from './core/kit.js';
import { storyScene, storySounds } from './core/story.js';

let HUD = {};
let STRIPS = [];
let HOOK = null;
const STRONG = ['story', 'map', 'hardware', 'stat'];
export function overlay(t) {
  K.vignette();
  if (HOOK && t < HOOK.end) K.hookText(HOOK.kicker, HOOK.title, HUD.accent, t, HOOK.end, HOOK.y);
  const st = STRIPS.filter((x) => x.at <= t).pop();
  if (st && st.text && t < st.end) K.topStrip(st.text, HUD.accent, t - st.at);
  K.hud(t, HUD);
}

const INDIA = { lon: 80.5, lat: 22.5, zoom: 1 };

export function buildShots(script = {}) {
  const S = [], CUES = [];
  const cue = (t, type, o = {}) => CUES.push({ t: +Math.max(0, t).toFixed(3), type, ...o });
  const accent = script.format === 'hero' ? K.HERO_ACCENT : (K.ACCENT[script.format] || script.accent || K.P.saffron);
  HUD = { badge: (script.badge || 'DEFENCE UPDATE').toUpperCase(), accent, handle: script.handle || '@ssb.connect', date: script.date || '', dur: T.dur };

  let prevCam = { ...INDIA };
  STRIPS = []; HOOK = null;
  let last = null;
  const firstPhoto = script.lines.find((l) => l.scene && K.IMAGES[l.scene.img]);
  let back = firstPhoto ? K.IMAGES[firstPhoto.scene.img] : K.PHOTO.img ? K.PHOTO : null;  // a hero's own photo behind his cards
  // COLD OPEN: never start on a text card. If the first line is a title/hero plate and a later line has a real
  // visual (story action, map, hardware, stat), open on that visual and put the headline on top of it.
  const lines = script.lines.map((l) => ({ ...l }));
  const first = lines[0] && lines[0].scene;
  if (script.hook && first && !['title', 'quiz', 'challenge'].includes(first.type)) {  // big headline over the first picture, low enough to keep faces clear
    const low = first.type === 'photo' || first.type === 'person'; if (first.type === 'photo') first.quiet = true;
    HOOK = { kicker: script.hook.kicker, title: script.hook.title, end: Math.max(1.8, L(1) - 0.1), y: first.type === 'person' ? 590 : low ? 730 : 300 };
  }
  else if (!script.hook && first && (first.type === 'title' || first.type === 'hero')) {
    const pick = (types) => lines.findIndex((l, j) => j > 0 && l.scene && types.includes(l.scene.type));
    const k = pick(['story']) > 0 ? pick(['story']) : pick(STRONG);
    if (k > 0) {
      const title = first.type === 'hero' ? (first.name || script.title) : (first.title || script.title);
      const kicker = first.type === 'hero' ? (first.unit || first.award || HUD.badge) : (first.kicker || HUD.badge);
      const hookScene = { ...lines[k].scene };
      if (hookScene.type === 'story') hookScene.text = '';
      lines[0] = { ...lines[0], scene: hookScene };
      if (k === 1 && hookScene.type !== 'story') lines[1] = { ...lines[1], scene: undefined };
      HOOK = { kicker, title, end: Math.max(2.4, Math.min(3.6, L(1) || 3)) };
    } else if (first.type === 'hero') {
      HOOK = null;
    }
  }
  script = { ...script, lines };
  script.lines.forEach((ln, i) => {
    const at = i === 0 ? 0 : L(i) - 0.08;
    let sc = ln.scene;
    const cont = !sc && last;
    if (!sc) sc = last || { type: 'title', kicker: script.badge, title: script.title };
    const seed = i * 7;

    if (sc.type === 'photo' && K.IMAGES[sc.img]) {
      S.push({ id: `G${i}`, at, zoom: 0.02, note: `photo ${sc.label || sc.img}`, draw(lt, d) { K.photoShot(sc, accent, lt, d, i); } });
      if (!cont) cue(at, 'whoosh', { gain: 0.8 });
    } else if (sc.type === 'quiz' || sc.type === 'challenge') {
      if (!cont) { sc._c = { ask: at, from: Le(i), to: i + 1 < script.lines.length ? L(i + 1) : T.dur }; cue(at, 'slam', { gain: 0.5 }); for (let k = 0; k < Math.round(sc._c.to - sc._c.from); k++) cue(sc._c.from + k, 'tick'); cue(sc._c.to, sc.type === 'quiz' ? 'ding' : 'slam', { gain: 0.9 }); }
      const c = sc._c, card = sc.type === 'quiz' ? K.quizCard : K.challengeCard;
      S.push({ id: `U${i}`, at, zoom: 0.015, note: sc.type, draw(lt, d, t) { K.backdrop(t, accent, 3); card(sc, accent, t, c); } });
    } else if (sc.type === 'versus') {
      S.push({ id: `V${i}`, at, zoom: 0.02, note: 'versus', draw(lt) { K.backdrop(lt, accent, seed); K.versusCard(sc, accent, lt, cont); } });
      if (!cont) cue(at, sc.strong ? 'ding' : 'thud', { gain: 0.7 });
    } else if (sc.type === 'timeline') {
      S.push({ id: `L${i}`, at, zoom: 0.02, note: 'timeline', draw(lt, d) { K.backdrop(lt, accent, seed); K.timelineCard(sc.title, sc.items, accent, cont ? lt + 9 : lt, d); } });
      if (!cont) sc.items.forEach((_, j) => cue(at + 0.15 + j * 0.6, 'pop', { gain: 0.5 }));
    } else if (sc.type === 'ask') {
      S.push({ id: `K${i}`, at, zoom: 0.02, note: 'ask', draw(lt) { K.backdrop(lt, accent, seed); K.askCard(sc, accent, cont ? lt + 3 : lt); } });
      if (!cont) { cue(at, 'pop'); cue(at + 0.3, 'pop', { gain: 0.6 }); }
    } else if (sc.type === 'map') {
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
    } else if (sc.type === 'person') {
      S.push({ id: `R${i}`, at, zoom: 0.04, note: `person ${sc.name || ''}`, draw(lt) { K.backdrop(lt, accent, seed); K.personPlate(sc, accent, cont ? lt + 3 : lt); } });
      if (!cont) { cue(at, 'drum', { gain: 0.8 }); cue(at + 0.1, 'whoosh'); }
    } else if (sc.type === 'medal') {
      S.push({ id: `D${i}`, at, zoom: 0.06, cam: [540, 700], note: 'medal', draw(lt) { K.backdrop(lt, accent, seed); K.medal(sc.award, sc.posthumous, accent, cont ? lt + 3 : lt); } });
      if (!cont) { cue(at, 'drum', { gain: 0.8 }); cue(at + 0.3, 'horn', { gain: 0.9 }); cue(at + 1.6, 'sparkle', { gain: 0.5 }); }
    } else if (sc.type === 'story') {
      const end = i + 1 < script.lines.length ? L(i + 1) - 0.08 : T.dur;
      const beat = (sc2, from, len, over, tag) => {
        S.push({ id: `A${i}${tag}`, at: from, zoom: 0.05, cam: [540, 1000], note: `story ${sc2.setting || ''} ${sc2.action}`, draw(lt, d) {
          storyScene(sc2, lt, d, seed + (tag ? 3 : 0)); const ot = from - at + lt;
          if (over && sc.count) K.countBadge(sc.count, accent, ot); else if (over && sc.screen) K.hookText('', sc.screen, accent, ot, 99, 190);
        } });
        if (tag || !cont) storySounds(sc2, len).forEach(([dt, ty, g]) => cue(from + dt, ty, { gain: g || 0.9 }));
      };
      // a long line gets two pictures: first the scene, then what happens next
      const cut = sc.then && !cont && end - at > 3.4 ? at + (end - at) * 0.5 : null;
      beat(cont && sc.then ? { ...sc, action: sc.then } : sc, at, (cut || end) - at, !cont, '');
      if (cut) beat({ ...sc, action: sc.then }, cut, end - cut, true, 'b');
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
    if (sc.type === 'story') { if (!cont) STRIPS.push({ at, text: sc.text, end: 1e9 }); } else if (STRIPS.length) STRIPS[STRIPS.length - 1].end = Math.min(STRIPS[STRIPS.length - 1].end, at);
    last = sc;
    if (sc.type === 'photo' && K.IMAGES[sc.img]) back = K.IMAGES[sc.img];
    const shot = S[S.length - 1], im = back, paint = shot.draw; shot.draw = (...a) => { K.BACK.im = im; paint(...a); K.BACK.im = null; };
  });
  return { shots: S, cues: CUES, accent };
}
