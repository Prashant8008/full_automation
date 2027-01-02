"""Small Gemini helper (free tier): text/JSON answers, looking at pictures, and natural speech.
The key is read from .env and sent in a header, never printed or put in a URL."""
import base64
import json
import os
import re
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = os.environ.get("GEMINI_BASE_URL", "https://generativelanguage.googleapis.com")
# Tried in this order: each model has its own free daily quota, and a busy one is skipped.
TEXT_MODELS = ["gemini-3.8-flash", "gemini-3.5-flash", "gemini-2.5-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
SPEECH_MODELS = ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"]
_busy = {}


def key():
    k = (os.environ.get("GEMINI_API_KEY") or "").strip()
    if k:
        return k
    try:
        with open(os.path.join(ROOT, ".env"), encoding="utf-8") as f:
            for line in f:
                if line.startswith("GEMINI_API_KEY="):
                    return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return None


def _post(path, body, timeout):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode(), method="POST",
                                 headers={"x-goog-api-key": key() or "", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def _try_models(models, call, what):
    if not key():
        print(f"  Gemini ({what}): no GEMINI_API_KEY in .env")
        return None
    for model in models:
        if _busy.get(model, 0) > time.time():
            continue
        for attempt in range(2):
            try:
                out = call(model)
                if out:
                    return out
                print(f"  Gemini ({what}, {model}): empty answer")
                break
            except urllib.error.HTTPError as e:
                print(f"  Gemini ({what}, {model}): HTTP {e.code}")
                if e.code in (500, 503) and attempt == 0 and model == models[-1]:
                    time.sleep(8)
                    continue
                if e.code in (429, 500, 503):
                    _busy[model] = time.time() + 300
                break
            except Exception as e:
                print(f"  Gemini ({what}, {model}): {type(e).__name__}")
                _busy[model] = time.time() + 300
                break
    return None


def write(prompt, as_json=True):
    """For scripts: waits for one of the better writers (they are often busy for a minute) before settling for a lighter one."""
    for pause in (0, 30, 60, 90):
        if pause:
            print(f"  The better writing models are busy: trying again in {pause} s", flush=True)
            time.sleep(pause)
            _busy.clear()
        out = ask(prompt, as_json=as_json, models=TEXT_MODELS[:3])
        if out:
            return out
    return ask(prompt, as_json=as_json)


def ask(prompt, system=None, as_json=False, images=(), models=None):
    """images: list of (label, jpeg bytes). Returns text, or the parsed object when as_json."""
    parts = [{"text": prompt}]
    for label, data in images:
        parts += [{"text": label}, {"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(data).decode()}}]
    body = {"contents": [{"role": "user", "parts": parts}], "generationConfig": {"maxOutputTokens": 12000}}
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    if as_json:
        body["generationConfig"]["responseMimeType"] = "application/json"

    def call(model):
        r = _post(f"/v1beta/models/{model}:generateContent", body, 45)
        text = "".join(p.get("text", "") for p in r["candidates"][0]["content"].get("parts", []) if not p.get("thought"))
        if not as_json:
            return text.strip()
        m = re.search(r"[\[{].*[\]}]", text, re.S)
        return json.loads(m.group(0)) if m else None
    return _try_models(models or TEXT_MODELS, call, "text")


def speech(text, style, voice):
    """One continuous recording as WAV bytes, or None when today's free recordings are used up."""
    def call(model):
        r = _post("/v1beta/interactions", {
            "model": model, "store": False,
            "input": [{"type": "user_input", "content": [{"type": "text", "text": text, "annotations": [{"type": "speech_metadata", "style": style}]}]}],
            "response_format": {"type": "audio"}, "generation_config": {"speech_config": [{"voice": voice}]}}, 120)
        audio = (r.get("output_audio") or {}).get("data")
        if not audio:
            for s in r.get("steps") or r.get("outputs") or []:
                for c in s.get("content") or [s]:
                    if c.get("type") == "audio":
                        audio = c.get("data")
        return base64.b64decode(audio) if audio else None
    return _try_models(SPEECH_MODELS, call, "voice")
