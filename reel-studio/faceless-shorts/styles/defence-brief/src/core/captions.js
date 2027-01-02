// Captions: 2-3 words at a time, and the word being spoken lights up. Times come from data/words.json.
import { clamp, lerp, seg, eob } from './lib.js';
import { T } from './timing.js';
import { captionStrip, CAPLOOK } from './kit.js';

let caps = [], accent;
const long = (ws) => ws.reduce((n, w) => n + w.w.length + 1, 0);
export function buildCaptions(script, color) {
  caps = []; accent = color;
  script.lines.forEach((ln, i) => {
    let cur = [];
    const push = () => { if (cur.length) caps.push({ line: i, s: cur[0].s - 0.04, words: cur.map((w) => w.w.toUpperCase()), at: cur.map((w) => w.s - 0.03) }); cur = []; };
    T.words.filter((w) => w.line === i).forEach((w) => {
      if (cur.length && (cur.length >= 3 || long([...cur, w]) > 19)) push();
      cur.push(w); if (/[.!?,:;]$/.test(w.w)) push();
    });
    push();
  });
  caps.forEach((c, k) => { const n = caps[k + 1], end = T.lines[c.line].end; c.e = n && n.s - end < 0.5 ? n.s : n ? end + 0.15 : T.dur; });
  return caps;
}
export const captionList = () => caps;

export function drawCaption(t) {
  const c = caps.find((c) => t >= c.s && t < c.e); if (!c) return;
  const lt = t - c.s, sc = lt < 0.14 ? lerp(0.8, 1, eob(seg(lt, 0, 0.14))) : 1;
  let on = 0; c.at.forEach((s, i) => { if (t >= s) on = i; });
  captionStrip(c.words, 540, CAPLOOK.y, sc, on, accent);
}
