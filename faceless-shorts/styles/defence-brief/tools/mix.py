"""Inside Out soundtrack: narration + soft procedural sound effects + a quiet music bed, all made here with numpy.
No samples, no AI audio, no downloads.

  python3 tools/mix.py [project=.]          → data/mix.wav (48 kHz stereo)

Reads data/cues.json (node tools/capture.mjs cues), data/narration.wav if it exists (voice.py or words.py --audio),
and script.json "music": "bed" (the procedural score, default) · "none" · "audio/your-track.mp3" (your own royalty-free
track, any format ffmpeg reads). The music ducks under the voice.

Sound rules (STYLE.md): every effect is soft and rounded, nothing above ~5 kHz, no ticks / hats / glitches / beeps.
Cue types: whoosh slide pop plop gulp boing bubbles sizzle sparkle thud slam tock zip alarm  (+ gain, dur)
"""
import json, subprocess, sys, os
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile

FFMPEG = os.environ.get("FFMPEG") or (r"c:\Users\hp\Downloads\automation\bin\ffmpeg.exe" if os.path.exists(r"c:\Users\hp\Downloads\automation\bin\ffmpeg.exe") else "ffmpeg")

P = Path(sys.argv[1] if len(sys.argv) > 1 else '.')
SR = 48000
rng = np.random.default_rng(11)
cj = json.loads((P / 'data/cues.json').read_text()) if (P / 'data/cues.json').exists() else {'cues': []}
script = json.loads((P / 'script.json').read_text())
lines_f = P / 'data/lines.json'
if lines_f.exists():
    lj = json.loads(lines_f.read_text())
    DUR = float(lj.get('duration') or cj.get('duration', 40))
else:
    DUR = float(cj.get('duration', 40))
N = int(DUR * SR) + SR // 10


def lp(x, f, o=2): b, a = signal.butter(o, min(f, SR / 2 - 100) / (SR / 2), 'low'); return signal.lfilter(b, a, x)
def hp(x, f, o=2): b, a = signal.butter(o, f / (SR / 2), 'high'); return signal.lfilter(b, a, x)
def bp(x, f0, f1, o=2): b, a = signal.butter(o, [f0 / (SR / 2), f1 / (SR / 2)], 'band'); return signal.lfilter(b, a, x)
def db(x): return 10 ** (x / 20)
def tt(d): return np.arange(int(d * SR)) / SR
def env(n, a=0.005, r=None):
    """attack a seconds then exponential release over the rest"""
    e = np.ones(n); na = max(1, int(a * SR)); e[:na] = np.linspace(0, 1, na)
    rest = n - na; e[na:] = np.exp(-np.linspace(0, r or 5, rest)) if rest > 0 else 1; return e
def sweep(f0, f1, d, shape='exp'):
    t = tt(d); f = f0 * (f1 / f0) ** (t / d) if shape == 'exp' else f0 + (f1 - f0) * t / d
    return np.sin(2 * np.pi * np.cumsum(f) / SR)
def noise(d): return rng.standard_normal(int(d * SR))


# ---------- the effects ----------
def whoosh(d=0.38, **_):
    n = noise(d); lo, hi = lp(n, 500), lp(n, 2200)
    k = np.sin(np.pi * np.linspace(0, 1, len(n))); x = (lo * (1 - k) + hi * k) * k ** 1.5
    return x / (np.abs(x).max() + 1e-9) * 0.5
def slide(d=1.0, **_):
    n = lp(noise(d), 700); e = np.sin(np.pi * np.linspace(0, 1, len(n))) ** 2
    return n / (np.abs(n).max() + 1e-9) * e * 0.35 + sweep(260, 120, d) * e * 0.08
def pop(**_): x = sweep(560, 240, 0.11) * env(int(0.11 * SR), 0.002, 6); return lp(x, 3000) * 0.7
def plop(**_): x = sweep(700, 180, 0.14) * env(int(0.14 * SR), 0.002, 5); return lp(x, 2500) * 0.6
def gulp(**_):
    a = sweep(320, 140, 0.16) * env(int(0.16 * SR), 0.01, 4); b = sweep(240, 90, 0.2) * env(int(0.2 * SR), 0.01, 4)
    x = np.concatenate([a, np.zeros(int(0.04 * SR)), b]); return lp(x, 1800) * 0.8
def boing(**_):
    d = 0.42; t = tt(d); f = 200 * (1 + 0.6 * t / d) * (1 + 0.08 * np.sin(2 * np.pi * 18 * t))
    return lp(np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.004, 4), 2000) * 0.55
def bubbles(d=2.0, **_):
    x = np.zeros(int(d * SR))
    for _ in range(int(d * 7)):
        st = rng.integers(0, max(1, len(x) - int(0.08 * SR))); f = rng.uniform(380, 900); b = sweep(f, f * 1.6, 0.06) * env(int(0.06 * SR), 0.003, 5)
        x[st:st + len(b)] += b * rng.uniform(0.2, 0.5)
    return lp(x, 2500) * 0.5
def sizzle(d=1.0, **_):
    n = bp(noise(d), 1800, 4500); crack = (rng.random(len(n)) < 0.002).astype(float); crack = lp(crack, 300) * 40
    e = np.minimum(1, np.linspace(0, 6, len(n))) * np.linspace(1, 0.2, len(n)); return n * (0.4 + crack) * e * 0.12
def sparkle(d=1.2, **_):
    notes = [784, 880, 1047, 1175, 1319, 1568]; x = np.zeros(int(d * SR) + SR // 2)
    for k, f in enumerate(notes):
        st = int(k * d / len(notes) * SR); n = int(0.4 * SR); t = tt(0.4)
        x[st:st + n] += (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * env(n, 0.004, 6) * 0.22
    return lp(x, 4500)
def thud(**_):
    d = 0.35; t = tt(d); x = np.sin(2 * np.pi * (70 + 40 * np.exp(-t * 30)) * t) * env(len(t), 0.002, 7)
    return x * 0.9 + lp(noise(d), 220) * env(len(t), 0.001, 12) * 0.3
def slam(**_):
    d = 0.5; t = tt(d); x = np.sin(2 * np.pi * (60 + 60 * np.exp(-t * 25)) * t) * env(len(t), 0.002, 6)
    return np.tanh(1.6 * (x + lp(noise(d), 1200) * env(len(t), 0.001, 10) * 0.6)) * 0.9
def tock(**_): d = 0.09; t = tt(d); return (np.sin(2 * np.pi * 420 * t) + 0.3 * np.sin(2 * np.pi * 840 * t)) * env(len(t), 0.001, 9) * 0.35
def zip_(**_):
    d = 0.32; n = bp(noise(d), 400, 3000); k = np.linspace(0, 1, len(n))
    return (n / (np.abs(n).max() + 1e-9) * 0.35 + sweep(300, 1100, d) * 0.12) * np.sin(np.pi * k) ** 1.2
def alarm(d=2.0, **_):
    x = np.zeros(int(d * SR)); one = np.sin(2 * np.pi * 150 * tt(0.22)) * env(int(0.22 * SR), 0.02, 5)
    for st in np.arange(0, d - 0.25, 0.5): i = int(st * SR); x[i:i + len(one)] += one
    return lp(x, 900) * 0.55

def inhale(d=1.0, **_):
    n = bp(noise(d), 300, 2600); k = np.linspace(0, 1, len(n)); e = np.sin(np.pi * np.minimum(1, k * 1.15)) ** 1.5 * (0.6 + 0.4 * k)
    return n / (np.abs(n).max() + 1e-9) * e * 0.5
def heartbeat(**_):
    one = lambda d, f: np.sin(2 * np.pi * f * tt(d)) * env(int(d * SR), 0.004, 7)
    knock = lambda d: bp(noise(d), 120, 700) * env(int(d * SR), 0.002, 14) * 0.6                     # so phones hear it
    x = np.concatenate([one(0.16, 58) + knock(0.16), np.zeros(int(0.09 * SR)), (one(0.2, 52) + knock(0.2)) * 0.75]); return lp(x, 900) * 1.0

# ---------- battle effects (hero stories). Phone speakers drop everything under ~150 Hz,
# so each effect also carries mid-range body / crack, not just low boom ----------
def gunfire(d=0.9, **_):
    """a short automatic burst: sharp cracks with a mid-range body"""
    x = np.zeros(int(d * SR)); step = 0.085; k = 0
    while k * step < d - 0.12:
        st = int((k * step + rng.uniform(-0.008, 0.008)) * SR); n = int(0.12 * SR)
        if st < 0: st = 0
        crack = bp(noise(0.12), 900, 6000) * env(n, 0.0005, 18)
        body = np.sin(2 * np.pi * 160 * tt(0.12)) * env(n, 0.001, 14) * 0.6
        x[st:st + n] += (crack + body)[:max(0, len(x) - st)] * rng.uniform(0.7, 1.0); k += 1
    return np.tanh(x * 1.5) * 0.8
def explosion(d=1.6, **_):
    """boom + crack + rumbling debris"""
    n = int(d * SR); t = tt(d)
    boom = np.sin(2 * np.pi * (45 + 90 * np.exp(-t * 6)) * t) * env(n, 0.003, 4)
    crack = bp(noise(d), 500, 4000) * env(n, 0.001, 14)
    rumble = lp(noise(d), 600) * env(n, 0.02, 3) * 1.4
    return np.tanh(1.8 * (boom + crack * 0.8 + rumble)) * 0.9
def drum(**_):
    """taiko-style hit: low skin + mid knock so it reads on phones"""
    d = 0.6; t = tt(d); n = len(t)
    skin = np.sin(2 * np.pi * (70 + 50 * np.exp(-t * 20)) * t) * env(n, 0.002, 6)
    knock = bp(noise(d), 180, 1400) * env(n, 0.001, 22) * 1.2
    return np.tanh(1.4 * (skin + knock)) * 0.9
def march(d=1.6, **_):
    """boots in step, 2 per second"""
    x = np.zeros(int(d * SR))
    for k, st in enumerate(np.arange(0, d - 0.15, 0.5)):
        i = int(st * SR); n = int(0.15 * SR)
        b = (bp(noise(0.15), 200, 2200) * env(n, 0.001, 16) + np.sin(2 * np.pi * 110 * tt(0.15)) * env(n, 0.001, 12) * 0.5)
        x[i:i + n] += b * (1 if k % 2 == 0 else 0.8)
    return x * 0.8
def jet(d=2.2, **_):
    """fly-by: rising then falling roar with a doppler whine"""
    k = np.linspace(0, 1, int(d * SR)); e = np.exp(-((k - 0.55) / 0.22) ** 2)
    roar = bp(noise(d), 250, 3500) * e; whine = sweep(1400, 700, d) * e * 0.15
    return (roar / (np.abs(roar).max() + 1e-9) * 0.8 + whine) * 0.8
def rumble(d=2.0, **_):
    """tank tracks: engine growl with a clanking rhythm"""
    t = tt(d); n = len(t)
    eng = np.sign(np.sin(2 * np.pi * 38 * t)) * 0.3 + bp(noise(d), 120, 700)
    clank = np.zeros(n)
    for st in np.arange(0, d - 0.06, 0.16): i = int(st * SR); m = int(0.06 * SR); clank[i:i + m] += bp(noise(0.06), 1200, 3500) * env(m, 0.001, 10) * 0.5
    e = np.minimum(1, np.linspace(0, 4, n)) * np.minimum(1, np.linspace(4, 0, n))
    return lp(eng + clank, 3500) * e * 0.6
def horn(d=2.4, **_):
    """short brass fanfare (own motif): D-A-D'-F' then hold"""
    notes = [(293.7, 0.0, 0.35), (440.0, 0.35, 0.35), (587.3, 0.7, 0.5), (698.5, 1.2, 1.2)]
    x = np.zeros(int(d * SR) + SR // 2)
    for f, st, du in notes:
        t = tt(du); n = len(t); vib = 1 + 0.004 * np.sin(2 * np.pi * 5.5 * t)
        tone = sum(np.sin(2 * np.pi * f * h * np.cumsum(vib) / SR) / h ** 1.1 for h in range(1, 7))
        e = np.minimum(1, t / 0.04) * np.minimum(1, (du - t) / 0.08)
        i = int(st * SR); x[i:i + n] += tone * e * 0.3
    return lp(x, 4000)

FX = dict(inhale=inhale, heartbeat=heartbeat, whoosh=whoosh, slide=slide, pop=pop, plop=plop, gulp=gulp, boing=boing, bubbles=bubbles, sizzle=sizzle,
          sparkle=sparkle, thud=thud, slam=slam, tock=tock, zip=zip_, alarm=alarm,
          gunfire=gunfire, explosion=explosion, drum=drum, march=march, jet=jet, rumble=rumble, horn=horn)
LEVEL = dict(inhale=-15, heartbeat=-8, whoosh=-17, slide=-19, pop=-14, plop=-15, gulp=-11, boing=-15, bubbles=-21, sizzle=-18, sparkle=-17,
             thud=-11, slam=-9, tock=-18, zip=-14, alarm=-17,
             gunfire=-14, explosion=-11, drum=-12, march=-15, jet=-13, rumble=-14, horn=-13)


# ---------- the music bed: soft pad + plucked arpeggio, 100 BPM, I–vi–IV–V ----------
def music_bed():
    bpm = 100; beat = 60 / bpm; bar = beat * 4
    chords = [[261.6, 329.6, 392.0], [220.0, 261.6, 329.6], [174.6, 220.0, 261.6], [196.0, 246.9, 293.7]]
    x = np.zeros(N)
    nb = int(np.ceil(DUR / bar)) + 1
    for b in range(nb):
        ch = chords[b % 4]; st = int(b * bar * SR); n = int(bar * SR)
        if st >= N: break
        t = tt(bar); e = np.minimum(1, t / 0.4) * np.minimum(1, (bar - t) / 0.4)
        pad = sum(np.sin(2 * np.pi * f / 2 * t) + 0.25 * np.sin(2 * np.pi * f * t) for f in ch) * e * 0.10
        x[st:st + n] += pad[:max(0, min(n, N - st))]
        for k in range(8):                                                       # eighth-note pluck arpeggio
            f = ch[[0, 1, 2, 1, 2, 0, 1, 2][k]] * (2 if k % 4 == 2 else 1); ps = st + int(k * beat / 2 * SR); pn = int(0.5 * SR)
            if ps + pn >= N: continue
            pt = tt(0.5); pl = (np.sin(2 * np.pi * f * pt) + 0.35 * np.sin(4 * np.pi * f * pt)) * env(pn, 0.003, 7) * 0.12
            x[ps:ps + pn] += pl
    x = lp(x, 3200)
    fade = np.ones(N); fo = int(1.2 * SR); fade[-fo:] = np.linspace(1, 0, fo)
    return x / (np.abs(x).max() + 1e-9) * fade

def music_tension():
    """low drone + slow minor pulse, for mysterious / tense explainers (script.json "music": "tension")"""
    t = np.arange(N) / SR; x = np.zeros(N)
    for f, g in [(55, 0.5), (82.4, 0.3), (110, 0.2), (130.8, 0.12)]: x += np.sin(2 * np.pi * f * t + np.sin(t * 0.3) * 0.5) * g
    for f, g in [(220, 0.16), (261.6, 0.09), (329.6, 0.08)]: x += sum(np.sin(2 * np.pi * f * h * t + np.sin(t * 0.21) * 0.4) / h ** 1.5 for h in (1, 2, 3)) * g   # mid layer: what phones actually play
    x *= 0.55 + 0.45 * np.sin(2 * np.pi * t / 8) ** 2
    beat = 60 / 84; ping = lambda f: (np.sin(2 * np.pi * f * tt(1.2)) + 0.3 * np.sin(4 * np.pi * f * tt(1.2))) * env(int(1.2 * SR), 0.01, 5)
    seq = [220.0, 261.6, 196.0, 174.6]
    for k in range(int(DUR / (beat * 2))):
        i = int(k * beat * 2 * SR); pg = ping(seq[(k // 2) % 4]) * 0.5
        if i + len(pg) < N: x[i:i + len(pg)] += pg
    x = lp(x, 2200); fade = np.ones(N); fo = int(1.5 * SR); fade[-fo:] = np.linspace(1, 0, fo); fi = int(0.8 * SR); fade[:fi] *= np.linspace(0, 1, fi)
    return x / (np.abs(x).max() + 1e-9) * fade

def music_heroic():
    """war-story score (script.json "music": "heroic"): D minor i-VI-III-VII string pad, mid-range
    staccato ostinato, taiko drums that build up, everything kept above ~110 Hz-heavy bass so phones play it"""
    bpm = 84; beat = 60 / bpm; bar = beat * 4; x = np.zeros(N)
    chords = [[146.8, 174.6, 220.0], [116.5, 146.8, 174.6], [174.6, 220.0, 261.6], [130.8, 164.8, 196.0]]
    nb = int(np.ceil(DUR / bar)) + 1
    for b in range(nb):
        st = int(b * bar * SR); n = int(bar * SR)
        if st >= N: break
        ch = chords[b % 4]; t = tt(bar); e = np.minimum(1, t / 0.5) * np.minimum(1, (bar - t) / 0.3)
        grow = min(1.0, 0.45 + b / max(1, nb) * 0.9)
        # strings: detuned saw-ish stacks, octave up for presence
        pad = sum(sum(np.sin(2 * np.pi * f * m * h * t) / h for h in range(1, 6)) for f in ch for m in (1.0, 2.003)) * e * 0.08
        x[st:st + n] += pad[:max(0, min(n, N - st))]
        # staccato ostinato on the root, eighth notes (from bar 2)
        if b >= 1:
            for k in range(8):
                f = ch[0] * 2 * (1.5 if k in (3, 7) else 1); ps = st + int(k * beat / 2 * SR); pn = int(0.22 * SR)
                if ps + pn >= N: continue
                pt = tt(0.22); pl = sum(np.sin(2 * np.pi * f * h * pt) / h ** 1.3 for h in range(1, 5)) * env(pn, 0.004, 9) * 0.26 * grow
                x[ps:ps + pn] += pl
        # drums: half-time at first, full pattern after a quarter of the reel
        hits = [0, 2] if b < nb * 0.25 else [0, 1.5, 2, 3, 3.5]
        for h in hits:
            i = st + int(h * beat * SR); dd = drum()
            if i + len(dd) < N: x[i:i + len(dd)] += dd * (0.5 if h % 1 else 0.85) * grow
    x = hp(x, 70)
    fade = np.ones(N); fo = int(1.5 * SR); fade[-fo:] = np.linspace(1, 0, fo); fi = int(0.6 * SR); fade[:fi] *= np.linspace(0, 1, fi)
    return x / (np.abs(x).max() + 1e-9) * fade

def load_audio(f):
    out = subprocess.run([FFMPEG, '-v', 'error', '-i', str(f), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    a = np.frombuffer(out, dtype=np.float32).reshape(-1, 2).astype(np.float64); return a


mix = np.zeros((N, 2))
# voice
vf = P / 'data/narration.wav'
voice = None
if vf.exists():
    v = load_audio(vf)[:N]; voice = np.zeros((N, 2)); voice[:len(v)] = v
    rms = np.sqrt(np.mean(voice ** 2) + 1e-12); voice *= db(-19) / rms
    mix += voice
# music
mus = script.get('music', 'bed')
if mus and mus != 'none':
    m = music_bed() if mus == 'bed' else music_tension() if mus == 'tension' else music_heroic() if mus == 'heroic' else None
    if m is None:
        a = load_audio(P / mus)[:N]; m = np.zeros(N); m[:len(a)] = a.mean(1); m /= np.abs(m).max() + 1e-9
    m = np.stack([m, m], 1) * db(-18 if voice is not None else -13)   # audible on phone speakers
    for c in cj['cues']:                                                         # "musicdip": the music falls away (hero sacrifice)
        if c.get('type') == 'musicdip':
            i0, i1 = int(c['t'] * SR), int((c['t'] + float(c.get('dur', 4))) * SR); ramp = int(0.6 * SR)
            env_d = np.ones(N); env_d[max(0, i0):min(N, i1)] = db(-14)
            cs = np.cumsum(np.concatenate([np.ones(ramp), env_d])); env_d = (cs[ramp:] - cs[:-ramp]) / ramp; m *= env_d[:, None]
    if voice is not None:                                                        # duck under the voice
        lev = np.abs(voice.mean(1)); lev = signal.lfilter([1 - 0.9995], [1, -0.9995], lev); lev /= lev.max() + 1e-9
        m *= (1 - 0.45 * np.clip(lev * 3, 0, 1))[:, None]
    mix += m
# effects
for c in cj['cues']:
    if c['type'] == 'musicdip': continue
    fn = FX.get(c['type'])
    if not fn: print('unknown cue type, skipped:', c['type']); continue
    x = fn(**({'d': c['dur']} if c.get('dur') else {}))
    x = lp(x, 5000) * db(LEVEL[c['type']]) * c.get('gain', 1.0) / (np.abs(x).max() + 1e-9) * 0.9
    i = int(c['t'] * SR); n = min(len(x), N - i)
    if n > 0 and i >= 0: pan = c.get('pan', 0.0); mix[i:i + n, 0] += x[:n] * (1 - max(0, pan)); mix[i:i + n, 1] += x[:n] * (1 + min(0, pan))
# master: gentle soft-clip, peak -1 dBFS
# loudness, not peak, sets the level: bring the whole mix to ~-15 dBFS RMS (Shorts/Reels loudness),
# then let a soft limiter tame the explosions so they don't push the music down
mix *= db(-15) / (np.sqrt(np.mean(mix ** 2)) + 1e-9)
mix = np.tanh(mix * 1.6) / 1.6
mix *= min(1.0, db(-1) / (np.abs(mix).max() + 1e-9))
wavfile.write(P / 'data/mix.wav', SR, (mix * 32767).astype(np.int16))
print(f"data/mix.wav: {DUR:.2f} s · voice: {'yes' if voice is not None else 'NO (captions-only)'} · music: {mus} · {len(cj['cues'])} cues")
