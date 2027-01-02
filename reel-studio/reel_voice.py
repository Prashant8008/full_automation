"""Narration for the reels: one natural recording for the whole script (not line by line), Indian English.

1. Gemini voice (free tier). REEL_SPEAKER picks the speaker (default Charon).
2. Microsoft's Indian English voice (edge-tts, REEL_BACKUP_VOICE) if Gemini's free recordings are used up.
Long pauses are shortened, slow takes are sped up a little, and every word is timed so the captions follow the voice.
Gemini gives no word times, so they come from matching its recording to an edge-tts reading of the same words (DTW).
"""
import asyncio
import hashlib
import json
import os
import re
import subprocess
import time
import wave

import numpy as np
from scipy.fft import dct
from scipy.spatial.distance import cdist

import gemini_api

SR = 48000
TAKES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output", "voice")
LEAD, OUTRO = 0.12, 0.7
MIN_WPM, MAX_WPM = 172, 192
SPEAKER = os.environ.get("REEL_SPEAKER", "Charon")
BACKUP = os.environ.get("REEL_BACKUP_VOICE", "en-IN-PrabhatNeural")
if not BACKUP.startswith("en-IN"):
    BACKUP = "en-IN-PrabhatNeural"
STYLES = {
    "news": "Young Indian news creator with a natural, educated Indian English accent. Brisk, clear, lively and conversational, like a popular "
            "Instagram reel creator telling a friend something surprising. Real curiosity on questions, punch on numbers and names, very short pauses. Never an announcer drone.",
    "hero": "Indian storyteller with a natural, educated Indian English accent. Gripping and warm, brisk pace, building tension like a film trailer, "
            "then sincere pride and respect at the end. Very short pauses. Never flat, never slow.",
    "ssb": "Young Indian quiz host with a natural, educated Indian English accent. Friendly, clear and quick. Says each word or situation crisply, "
           "then reads the sample answer warmly and simply, without judging anyone. Very short pauses. Never a lecture.",
}
SAY = [(r"\bLt\.? ?Gen\.?(?=\s)", "Lieutenant General"), (r"\bLt\.? ?Col\.?(?=\s)", "Lieutenant Colonel"), (r"\bMaj\.? ?Gen\.?(?=\s)", "Major General"),
       (r"\bLt\.?(?=\s[A-Z])", "Lieutenant"), (r"\bCapt\.?(?=\s[A-Z])", "Captain"), (r"\bGen\.(?=\s[A-Z])", "General"), (r"\bMaj\.?(?=\s[A-Z])", "Major"),
       (r"₹\s?([\d,.]+)\s*(crore|lakh)\b", r"\1 \2 rupees"), (r"₹\s?([\d,.]+)", r"\1 rupees"), (r"\bcr\b", "crore"),
       (r"(\d)\s?km/h\b", r"\1 kilometres per hour"), (r"(\d)\s?km\b", r"\1 kilometres"), (r"(\d)\s?kg\b", r"\1 kilos"), (r"(\d)\s?%", r"\1 percent"),
       (r"\s*[—–]\s*", ", "), (r"&", "and"), (r"[*_#“”\"]", "")]


def speakable(text):
    """The words as they are spoken: the captions show the same words."""
    for rx, to in SAY:
        text = re.sub(rx, to, text)
    return re.sub(r"\s+", " ", text).strip()


def _decode(data, ffmpeg, tempo=1.0):
    af = ["-af", f"atempo={tempo:.3f}"] if abs(tempo - 1) > 0.005 else []
    r = subprocess.run([ffmpeg, "-v", "error", "-i", "pipe:0", *af, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"], input=data, capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768


async def _edge(text, voice, rate):
    import edge_tts
    kw = {"rate": rate}
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    if proxy:
        kw["proxy"] = proxy
    err = None
    for v in dict.fromkeys([voice, "en-IN-PrabhatNeural", "en-IN-NeerjaNeural"]):
        for attempt in range(3):
            audio, marks = bytearray(), []
            try:
                async for ch in edge_tts.Communicate(text, v, boundary="WordBoundary", **kw).stream():
                    if ch["type"] == "audio":
                        audio += ch["data"]
                    elif ch["type"] == "WordBoundary":
                        marks.append((ch["text"], ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7))
                if len(audio) > 500 and marks:
                    return bytes(audio), marks
            except Exception as e:
                err = e
            await asyncio.sleep(1.5 * (attempt + 1))
    raise err or RuntimeError("edge-tts returned no audio")


def _rms(x, hop=480):
    n = len(x) // hop
    return np.sqrt((x[: n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12)


def tighten(x, longest=0.26):
    """Cut every pause down to `longest` seconds. Returns (audio, f) where f maps an old time to the new one."""
    e = _rms(x)
    quiet = e < max(0.004, np.percentile(e, 95) * 0.045)
    cuts, i = [], 0
    while i < len(quiet):
        if quiet[i]:
            j = i
            while j < len(quiet) and quiet[j]:
                j += 1
            keep = 0.03 if i == 0 or j == len(quiet) else longest
            extra = (j - i) * 0.01 - keep
            if extra > 0.02:
                a = 0.0 if i == 0 else i * 0.01 + keep / 2
                cuts.append((a, a + extra))
            i = j
        else:
            i += 1
    keep = np.ones(len(x), bool)
    for a, b in cuts:
        keep[int(a * SR): int(b * SR)] = False
    return x[keep], lambda t: t - sum(min(max(t - a, 0), b - a) for a, b in cuts)


def _features(x):
    x = x[::3]  # 16 kHz
    x = np.append(x[0], x[1:] - 0.97 * x[:-1])
    n, hop = 400, 320
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(x, (0, n)), n)[::hop] * np.hamming(n)
    power = np.abs(np.fft.rfft(frames, 512)) ** 2
    mel = np.linspace(0, 2595 * np.log10(1 + 8000 / 700), 28)
    hz = np.floor(513 * 700 * (10 ** (mel / 2595) - 1) / 16000).astype(int)
    bank = np.zeros((26, 257))
    for m in range(26):
        a, b, c = hz[m], max(hz[m + 1], hz[m] + 1), max(hz[m + 2], hz[m + 1] + 1, hz[m] + 2)
        bank[m, a:b] = (np.arange(a, b) - a) / (b - a)
        bank[m, b:c] = (c - np.arange(b, c)) / (c - b)
    f = dct(np.log(power @ bank.T + 1e-8), norm="ortho")[:, :13]
    f = (f - f.mean(0)) / (f.std(0) + 1e-6)
    return np.hstack([f, np.gradient(f, axis=0) * 2])


def align(ref, x):
    """Function that maps a time in `ref` to the time of the same sound in `x`."""
    C = cdist(_features(ref), _features(x))
    n, m = C.shape
    D = np.full((n + 1, m + 1), np.inf)
    D[0, 0] = 0
    for d in range(2, n + m + 1):  # one anti-diagonal at a time
        i = np.arange(max(1, d - m), min(n, d - 1) + 1)
        j = d - i
        D[i, j] = C[i - 1, j - 1] + np.minimum(D[i - 1, j - 1], np.minimum(D[i - 1, j], D[i, j - 1]) + 1.0)
    i, j, path = n, m, []
    while i > 0 and j > 0:
        path.append((i - 1, j - 1))
        k = int(np.argmin([D[i - 1, j - 1], D[i - 1, j] + 1.0, D[i, j - 1] + 1.0]))
        i, j = (i - 1, j - 1) if k == 0 else (i - 1, j) if k == 1 else (i, j - 1)
    p = np.array(path[::-1], float) * 0.02
    a, first = np.unique(p[:, 0], return_index=True)
    last = np.append(first[1:], len(p)) - 1
    b = (p[first, 1] + p[last, 1]) / 2
    return lambda t: float(np.interp(t, a, b))


def _token_times(text, marks):
    """Edge names the words it spoke; give each written word of `text` its start and end."""
    spans = [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]
    times, pos = [None] * len(spans), 0
    for w, s, e in marks:
        at = text.find(w, pos)
        if at < 0 or at - pos > 40:
            continue
        pos = at + len(w)
        k = next((k for k, (a, b) in enumerate(spans) if a <= at < b), None)
        if k is not None:
            times[k] = (times[k][0], e) if times[k] else (s, e)
    known = [k for k, t in enumerate(times) if t]
    if len(known) < len(times) * 0.7:
        raise RuntimeError("could not time the words")
    for k in range(len(times)):
        if times[k] is None:  # a word without its own mark sits between its neighbours
            p = max((q for q in known if q < k), default=None)
            n = min((q for q in known if q > k), default=None)
            a = times[p][1] if p is not None else times[n][0]
            b = times[n][0] if n is not None else a + 0.25
            times[k] = (a, max(a + 0.05, b))
    return times


def record(text, style, allow_gemini):
    """Gemini's take. It is kept for a week, so making the same reel again costs none of the ten free recordings a day."""
    os.makedirs(TAKES, exist_ok=True)
    for f in os.listdir(TAKES):
        if time.time() - os.path.getmtime(os.path.join(TAKES, f)) > 7 * 86400:
            os.remove(os.path.join(TAKES, f))
    path = os.path.join(TAKES, hashlib.sha1(f"{SPEAKER}|{style}|{text}".encode()).hexdigest()[:20] + ".wav")
    if os.path.exists(path):
        with open(path, "rb") as f:
            return f.read()
    wav = gemini_api.speech(text, style, SPEAKER) if allow_gemini else None
    if wav:
        with open(path, "wb") as f:
            f.write(wav)
    return wav


def narrate(proj, lines, kind, ffmpeg, allow_gemini=True):
    """Writes data/narration.wav, lines.json and words.json. lines: [{"text", "hold": seconds of thinking time after it}]"""
    texts = [speakable(l["text"]) for l in lines]
    text = " ".join(texts)
    count = len(text.split())
    mp3, marks = asyncio.run(_edge(text, BACKUP, "+32%"))
    ref, f = tighten(_decode(mp3, ffmpeg))
    times = [(f(a), f(b)) for a, b in _token_times(text, marks)]
    wav = record(text, STYLES.get(kind, STYLES["news"]), allow_gemini)
    audio, used = ref, BACKUP
    if wav:
        take, _ = tighten(_decode(wav, ffmpeg))
        wpm = count / (len(take) / SR) * 60
        if not 95 <= wpm <= 260:  # it skipped or repeated words
            print(f"  Voice take rejected ({wpm:.0f} words a minute), using the backup voice")
        else:
            tempo = min(1.15, MIN_WPM / wpm) if wpm < MIN_WPM else max(0.9, MAX_WPM / wpm) if wpm > MAX_WPM else 1
            if abs(tempo - 1) > 0.01:
                take, _ = tighten(_decode(wav, ffmpeg, tempo))
            to = align(ref, take)
            times = [(to(a), to(b)) for a, b in times]
            audio, used = take, f"Gemini {SPEAKER}"

    # thinking time after a question: split the recording in the quiet spot between two lines
    L, W, out, t, k, src = [], [], [np.zeros(int(LEAD * SR), np.float32)], LEAD, 0, 0
    e = _rms(audio)
    for i, tx in enumerate(texts):
        n = len(tx.split())
        mine = times[k: k + n]
        k += n
        if i < len(texts) - 1:
            a, b = mine[-1][1] - 0.12, times[k][0] + 0.1
            lo, hi = max(src // 480 + 1, int(a * 100)), max(src // 480 + 2, int(b * 100) + 1)
            cut = (lo + int(np.argmin(e[lo:hi]))) * 480 if lo < len(e) else len(audio)
        else:
            cut = len(audio)
        shift = t - src / SR
        words = [(max(t, a + shift), b + shift) for a, b in mine]
        end = t + (cut - src) / SR
        W += [{"w": w, "line": i, "s": round(a, 3), "e": round(max(a + 0.05, min(b, end)), 3)} for w, (a, b) in zip(tx.split(), words)]
        out.append(audio[src:cut])
        L.append({"i": i, "text": tx, "start": round(t, 3), "end": round(end, 3)})
        t, src = end, cut
        hold = float(lines[i].get("hold") or 0)
        if hold:
            out.append(np.zeros(int(hold * SR), np.float32))
            t += int(hold * SR) / SR
    out.append(np.zeros(int(OUTRO * SR), np.float32))
    t += OUTRO
    data = os.path.join(proj, "data")
    os.makedirs(data, exist_ok=True)
    with wave.open(os.path.join(data, "narration.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(np.concatenate(out), -1, 1) * 32767).astype(np.int16).tobytes())
    json.dump({"duration": round(t, 3), "voice": used, "lines": L}, open(os.path.join(data, "lines.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(W, open(os.path.join(data, "words.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print(f"🎙️ Voice: {used}, {count / (len(audio) / SR) * 60:.0f} words a minute, {t:.1f}s")
    return t
