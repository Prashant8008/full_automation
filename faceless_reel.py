"""
faceless_reel.py
Animated "Defence Brief" reels: turns a news/SSB card (newscard_N.json / ssbcard_N.json) into a fully animated
1080x1920 reel rendered in code (faceless-shorts/styles/defence-brief): real maps with pins and arrows for
geopolitics, blueprint cutaways with spec panels for hardware, counters for numbers, word-synced captions.

Flow:  card JSON -> reel_router format -> scene plan (Gemini, or a keyword fallback) -> edge-tts per line with word
timings -> headless Chrome renders every frame -> procedural sound mix -> output/reel_N.mp4

Used by generate_news_reel.render_all_daily_reels(). Control with the env var FACELESS_REELS:
  auto (default)  animate 3d_map + 3d_cutaway stories and hero stories, keep the photo reel for studio_desk
  all             animate every reel (SSB tips become numbered point cards)
  off             never animate (old photo reels only)

Run alone:  python faceless_reel.py newscard_1.json output/test.mp4 [--format 3d_map] [--no-gemini]
"""
import asyncio
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import traceback
import wave

ROOT = os.path.dirname(os.path.abspath(__file__))
STYLE_DIR = os.path.join(ROOT, "faceless-shorts", "styles", "defence-brief")
WORK_DIR = os.path.join(ROOT, "output", "faceless")
SR = 48000
LEAD, GAP, OUTRO = 0.3, 0.22, 0.9

try:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:
    FFMPEG = shutil.which("ffmpeg") or "ffmpeg"


# ───────────────────────── places & hardware the fallback planner knows ─────────────────────────
PLACES = {
    "ladakh": (77.6, 34.2), "galwan": (78.2, 34.75), "pangong": (78.7, 33.75), "depsang": (78.1, 35.3), "siachen": (77.1, 35.4),
    "kargil": (76.1, 34.55), "leh": (77.58, 34.16), "srinagar": (74.8, 34.08), "kashmir": (74.8, 34.1), "jammu": (74.86, 32.73),
    "pahalgam": (75.32, 34.01), "uri": (74.05, 34.08), "poonch": (74.1, 33.77), "rajouri": (74.3, 33.38), "loc": (74.3, 34.0),
    "pok": (73.6, 34.4), "muzaffarabad": (73.47, 34.37), "lac": (79.5, 33.0), "arunachal": (94.0, 28.0), "tawang": (91.86, 27.59),
    "doklam": (89.0, 27.3), "sikkim": (88.5, 27.5), "siliguri": (88.4, 26.7), "chumbi": (88.9, 27.5), "pathankot": (75.65, 32.27),
    "delhi": (77.21, 28.61), "new delhi": (77.21, 28.61), "mumbai": (72.88, 19.08), "pune": (73.86, 18.52), "bengaluru": (77.59, 12.97),
    "bangalore": (77.59, 12.97), "hyderabad": (78.49, 17.39), "chennai": (80.27, 13.08), "kolkata": (88.36, 22.57), "kochi": (76.27, 9.93),
    "visakhapatnam": (83.22, 17.69), "vizag": (83.22, 17.69), "karwar": (74.12, 14.81), "goa": (73.83, 15.49), "lucknow": (80.95, 26.85),
    "pokhran": (71.92, 26.92), "jaisalmer": (70.91, 26.91), "balasore": (86.93, 21.49), "chandipur": (87.02, 21.45), "abdul kalam island": (87.08, 20.76),
    "sriharikota": (80.23, 13.72), "thiruvananthapuram": (76.94, 8.52), "ambala": (76.78, 30.38), "gwalior": (78.18, 26.22),
    "andaman": (92.7, 11.7), "port blair": (92.73, 11.62), "lakshadweep": (72.6, 10.6), "nicobar": (93.8, 7.9),
    "islamabad": (73.05, 33.68), "rawalpindi": (73.05, 33.6), "lahore": (74.35, 31.55), "karachi": (67.0, 24.86), "gwadar": (62.33, 25.13),
    "balochistan": (66.0, 28.5), "khyber": (71.5, 34.0), "kabul": (69.17, 34.53), "afghanistan": (66.0, 33.9), "pakistan": (69.3, 29.9),
    "beijing": (116.4, 39.9), "tibet": (88.0, 31.5), "lhasa": (91.11, 29.65), "xinjiang": (85.0, 41.0), "china": (90.0, 35.0),
    "kathmandu": (85.32, 27.72), "nepal": (84.1, 28.4), "bhutan": (90.4, 27.5), "thimphu": (89.64, 27.47), "dhaka": (90.41, 23.81),
    "bangladesh": (90.3, 23.7), "chittagong": (91.8, 22.35), "myanmar": (96.0, 21.0), "sri lanka": (80.7, 7.8), "colombo": (79.86, 6.93),
    "hambantota": (81.12, 6.12), "maldives": (73.5, 3.2), "male": (73.51, 4.17), "chabahar": (60.64, 25.29), "iran": (53.7, 32.4),
    "tehran": (51.39, 35.69), "hormuz": (56.5, 26.6), "strait of hormuz": (56.5, 26.6), "red sea": (38.5, 20.0), "gulf of aden": (48.0, 12.5),
    "bab el-mandeb": (43.4, 12.6), "aden": (45.03, 12.79), "yemen": (48.0, 15.5), "somalia": (46.2, 5.2), "djibouti": (43.15, 11.6),
    "arabian sea": (64.0, 15.0), "bay of bengal": (88.0, 15.0), "indian ocean": (78.0, 0.0), "malacca": (100.5, 3.0),
    "strait of malacca": (100.5, 3.0), "south china sea": (114.0, 14.0), "taiwan": (121.0, 23.7), "taipei": (121.56, 25.03),
    "philippines": (122.0, 12.0), "singapore": (103.82, 1.35), "diego garcia": (72.42, -7.31), "seychelles": (55.45, -4.68),
    "mauritius": (57.55, -20.35), "israel": (34.85, 31.05), "gaza": (34.45, 31.4), "dubai": (55.27, 25.2), "uae": (54.4, 24.0),
    "saudi": (45.0, 24.0), "oman": (57.0, 21.0), "duqm": (57.7, 19.67), "riyadh": (46.68, 24.71), "russia": (60.0, 50.0),
}
THREAT_WORDS = ("pakistan", "china", "pla", "terror", "hostile", "enemy", "intrusion", "infiltrat", "houthi", "attack", "strike")
INDIA_WORDS = ("india", "bharat", "indian", "iaf", "navy", "army", "drdo", "isro", "ins ")
HARDWARE = [  # (keyword regex, kind, display name)
    (r"brahmos", "missile", "BrahMos"), (r"agni[- ]?\w*", "missile", None), (r"prithvi", "missile", "Prithvi"), (r"pralay", "missile", "Pralay"),
    (r"nirbhay", "missile", "Nirbhay"), (r"astra", "missile", "Astra"), (r"akash", "missile", "Akash"), (r"s-400", "missile", "S-400"),
    (r"pinaka", "missile", "Pinaka"), (r"\bmrsam\b|\bqrsam\b|\bvshorads\b", "missile", None), (r"hypersonic", "missile", "Hypersonic Missile"),
    (r"missile", "missile", None), (r"rocket", "missile", None),
    (r"rafale", "jet", "Rafale"), (r"tejas", "jet", "Tejas"), (r"su-30\w*", "jet", "Su-30MKI"), (r"\bamca\b", "jet", "AMCA"), (r"f-35", "jet", "F-35"),
    (r"j-20", "jet", "J-20"), (r"fighter|jet\b|aircraft", "jet", None),
    (r"prachand|\blch\b|apache|\balh\b|dhruv|chinook|helicopter", "helicopter", None),
    (r"arihant|aridhaman|scorpene|kalvari|submarine", "submarine", None),
    (r"ins \w+|vikrant|destroyer|frigate|corvette|warship|carrier|vessel", "ship", None),
    (r"zorawar|arjun|t-90|t-72|\btank", "tank", None),
    (r"tapas|ghatak|mq-9\w*|predator|heron|drone|uav|ucav", "drone", None),
    (r"radar", "radar", None), (r"satellite|isro|gaganyaan|nisar", "satellite", None),
]
UNIT = r"(km|kilometres?|kilometers?|kg|tonnes?|tons?|mach|crore|cr|lakh|billion|million|%|percent|knots|metres?|meters?|feet|units?|jets?|missiles?|ships?|drones?|soldiers?|troops)"


def _sentences(text):
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    parts = re.split(r"(?<=[.!?।])\s+", text)
    out = []
    for s in parts:
        words = s.split()
        if len(words) > 16:  # split long sentences at a comma near the middle
            mid = [m.start() for m in re.finditer(r",\s", s)]
            if mid:
                c = min(mid, key=lambda x: abs(x - len(s) / 2))
                out += [s[: c + 1].strip(), s[c + 1 :].strip()]
                continue
        if s:
            out.append(s)
    return [s for s in out if re.search(r"\w", s)]


def _places_in(text):
    t = text.lower()
    found = []
    for name, (lon, lat) in sorted(PLACES.items(), key=lambda kv: -len(kv[0])):
        if re.search(r"(?<![a-z])" + re.escape(name) + r"(?![a-z])", t) and not any(name in f["_k"] for f in found):
            found.append({"_k": name, "name": name.upper() if len(name) <= 4 else name.title(), "lon": lon, "lat": lat})
    for f in found:
        f["kind"] = "threat" if any(w in f["_k"] for w in ("pakistan", "china", "islamabad", "rawalpindi", "beijing", "lhasa", "tibet", "gwadar", "pok", "muzaffarabad", "yemen")) else "site"
    return found


def _hardware_in(text):
    t = text.lower()
    for rx, kind, name in HARDWARE:
        m = re.search(rx, t)
        if m:
            return kind, (name or m.group(0).strip().title())
    return None, None


def _numbers_in(text):
    out = [(m.group(1).strip(), m.group(2)) for m in re.finditer(r"(₹?\s?\d[\d,.]*)\s*" + UNIT + r"(?![a-z])", text, re.I)]
    out += [(m.group(1), "mach") for m in re.finditer(r"\bmach\s*(\d[\d.]*)", text, re.I)]
    return out


SPEC_LABEL = {"km": "RANGE", "kilomet": "RANGE", "mach": "SPEED", "knots": "SPEED", "kg": "WEIGHT", "tonne": "WEIGHT", "ton": "WEIGHT",
              "crore": "COST", "cr": "COST", "lakh": "COST", "billion": "COST", "million": "COST", "%": "SHARE", "percent": "SHARE"}


def _spec(n, u):
    lab = next((v for k, v in SPEC_LABEL.items() if u.lower().startswith(k)), u.upper())
    val = f"MACH {n}" if u.lower() == "mach" else f"{n} {u}".upper()
    return [lab, val]


BIG_AREAS = ("sea", "ocean", "bay", "pakistan", "china", "afghanistan", "iran", "myanmar", "bangladesh", "nepal", "tibet", "xinjiang",
             "russia", "saudi", "oman", "yemen", "somalia", "philippines", "lac", "loc", "arunachal", "kashmir", "ladakh", "balochistan")


def _zoom_for(pins):
    lons, lats = [p["lon"] for p in pins], [p["lat"] for p in pins]
    span = max(max(lons) - min(lons), (max(lats) - min(lats)) * 0.9)
    if len(pins) == 1:
        return 1.4 if any(b in pins[0]["name"].lower() for b in BIG_AREAS) else 3.5
    return round(max(0.55, min(4.5, 20.0 / max(span, 1.0))), 2)


def plan_fallback(card, fmt):
    """Keyword planner: no API needed. Splits the spoken script into cuts and picks a scene for each."""
    script = card.get("spoken_script") or card.get("headline") or ""
    lines = _sentences(script)[:9] or [card.get("headline", "Defence update")]
    full = " ".join([card.get("headline", ""), card.get("topic", ""), script])
    all_places = _places_in(full)
    kind, hw_name = _hardware_in(full)
    out = []
    used_map = used_hw = False
    for i, text in enumerate(lines):
        low = text.lower()
        sc = None
        if i == 0:
            sc = {"type": "title", "kicker": card.get("badge") or "DEFENCE UPDATE", "title": card.get("headline") or text}
        elif i >= len(lines) - 2 and re.search(r"follow|ssb connect|share", low):
            sc = {"type": "outro", "line": "Daily defence updates & SSB prep", "handle": "@ssb.connect"}
        elif i >= len(lines) - 3 and re.search(r"aapka kya|comment|what do you think|\?$", low):
            sc = {"type": "title", "kicker": "YOUR TAKE?", "title": re.sub(r"^(ispar|is par)\s+", "", text, flags=re.I)}
        elif fmt == "studio_desk":
            if not any(o.get("scene", {}).get("type") == "points" for o in out):
                items = [s for s in lines[1:-1]][:4]
                sc = {"type": "points", "title": card.get("topic") or "Key points", "items": [re.sub(r"[.!?]$", "", s)[:70] for s in items]}
        else:
            nums = _numbers_in(text)
            here = _places_in(text)
            if (fmt == "3d_map" and (here or not used_map) and all_places) or (fmt == "3d_cutaway" and here and used_hw):
                pins = here or all_places
                pins = pins[:4]
                sc = {"type": "map", "pins": [{k: v for k, v in p.items() if k != "_k"} for p in pins],
                      "zoom": _zoom_for(pins),
                      "highlight": ["IND"] + (["CHN"] if "china" in full.lower() else []) + (["PAK"] if "pakistan" in full.lower() else [])}
                if len(pins) >= 2 and pins[0]["kind"] != pins[1]["kind"]:
                    sc["arrows"] = [[pins[0]["name"], pins[1]["name"]]]
                used_map = True
            elif fmt == "3d_cutaway" and kind and not used_hw:
                specs = [_spec(n, u) for n, u in _numbers_in(full)][:3]
                sc = {"type": "hardware", "kind": kind, "name": hw_name, "specs": specs}
                used_hw = True
            elif nums:
                n, u = nums[0]
                lab = re.sub(r"[.!?,]$", "", " ".join(text.split()[:8]))
                sc = {"type": "stat", "value": _spec(n, u)[1], "label": lab}
            elif fmt == "3d_cutaway" and kind:
                sc = None  # keep the cutaway on screen, camera keeps moving
            elif fmt == "3d_map" and all_places and not here:
                sc = None
        o = {"text": text}
        if sc:
            o["scene"] = sc
        out.append(o)
    return out


GEMINI_MODELS = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-flash-latest"]
PLAN_PROMPT = """You storyboard a 20-30 second vertical news reel for an Indian defence & SSB page. The reel is animated in code
with a fixed set of scene types. Split the SPOKEN SCRIPT into 5-9 cuts (each cut 4-14 words, at natural pauses) WITHOUT
changing, adding or dropping any spoken word, and give each cut a scene. Format chosen for this story: {fmt}.

Scene types (JSON):
- {{"type":"title","kicker":"2-3 WORDS","title":"short headline, max 9 words"}}   (use for the first cut)
- {{"type":"map","focus":[lon,lat],"zoom":1-6,"pins":[{{"name":"PLACE","lon":0.0,"lat":0.0,"kind":"friend|threat|site"}}],"arrows":[["PIN NAME","PIN NAME"]],"highlight":["IND","CHN","PAK"]}}
   zoom 1 = all of India, 3 = a state, 5 = a valley. Real coordinates only. highlight uses ISO3 codes.
- {{"type":"hardware","kind":"jet|missile|ship|submarine|tank|drone|radar|satellite|helicopter","name":"BrahMos","specs":[["RANGE","290 KM"],["SPEED","MACH 2.8"]]}}
   specs ONLY from the article/script facts; leave [] if none are given.
- {{"type":"stat","value":"₹62,700 CR","label":"what the number means, max 8 words"}}   (only numbers stated in the facts)
- {{"type":"points","title":"...","items":["max 6 words each", "..."]}}   (2-4 items; for SSB tips)
- {{"type":"quote","text":"...","who":"..."}}
- {{"type":"outro","line":"max 6 words","handle":"@ssb.connect"}}   (for the follow / CTA cut)
Omit "scene" on a cut to keep the previous picture on screen. Change the picture every 1-2 cuts. Prefer map scenes for
{map_hint}. Never invent facts, numbers or specs.

Return ONLY JSON: {{"lines":[{{"text":"...","caps":"optional 1-3 word caption chunks split by |, one *highlighted word each","scene":{{...}}}}]}}

HEADLINE: {headline}
TOPIC: {topic}
SPOKEN SCRIPT: {script}"""


def _gemini_key():
    k = os.environ.get("GEMINI_API_KEY")
    if k:
        return k
    try:
        with open(os.path.join(ROOT, ".env"), encoding="utf-8") as f:
            for line in f:
                if line.startswith("GEMINI_API_KEY="):
                    return line.split("=", 1)[1].strip().strip('"')
    except Exception:
        pass
    return None


def plan_gemini(card, fmt):
    import urllib.request
    key = _gemini_key()
    if not key:
        return None
    prompt = PLAN_PROMPT.format(
        fmt=fmt, headline=card.get("headline", ""), topic=card.get("topic", ""), script=card.get("spoken_script", ""),
        map_hint="borders, places and sea routes" if fmt == "3d_map" else "any place that is named",
    )
    payload = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
               "generationConfig": {"maxOutputTokens": 4000, "responseMimeType": "application/json"}}
    for model in GEMINI_MODELS:
        try:
            req = urllib.request.Request(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",
                data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=40) as r:
                resp = json.loads(r.read().decode())
            txt = resp["candidates"][0]["content"]["parts"][0]["text"]
            txt = txt[txt.find("{"): txt.rfind("}") + 1]
            return json.loads(txt).get("lines")
        except Exception as e:
            print(f"  Gemini scene plan ({model}) failed: {e}")
    return None


SCENES = {"title", "map", "hardware", "stat", "points", "quote", "outro"}


def validate_plan(lines, card):
    """Keep the plan only if it speaks the same words as the script and every scene is usable."""
    if not isinstance(lines, list) or not 2 <= len(lines) <= 14:
        return None
    norm = lambda s: re.sub(r"[^a-z0-9]+", " ", str(s).lower()).split()
    want, got = norm(card.get("spoken_script", "")), norm(" ".join(l.get("text", "") for l in lines if isinstance(l, dict)))
    if want and (abs(len(want) - len(got)) > max(3, len(want) * 0.08) or len(set(want) & set(got)) < len(set(want)) * 0.85):
        print("  Scene plan changed the spoken words: using the keyword planner instead")
        return None
    out = []
    for l in lines:
        o = {"text": str(l.get("text", "")).strip()}
        if not o["text"]:
            continue
        if l.get("caps") and "*" in str(l["caps"]):
            o["caps"] = str(l["caps"])
        sc = l.get("scene")
        if isinstance(sc, dict) and sc.get("type") in SCENES:
            if sc["type"] == "map":
                pins = []
                for p in sc.get("pins") or []:
                    try:
                        lon, lat = float(p["lon"]), float(p["lat"])
                        if 20 <= lon <= 140 and -25 <= lat <= 55:
                            pins.append({"name": str(p.get("name", ""))[:22], "lon": lon, "lat": lat, "kind": p.get("kind", "site")})
                    except Exception:
                        pass
                sc["pins"] = pins[:5]
                if not pins and not sc.get("focus"):
                    sc = None
            if sc and sc["type"] == "hardware":
                sc["specs"] = [[str(a)[:16], str(b)[:18]] for a, b in (sc.get("specs") or []) if a and b][:4]
            if sc:
                o["scene"] = sc
        out.append(o)
    if out and "scene" not in out[0]:
        out[0]["scene"] = {"type": "title", "kicker": card.get("badge") or "DEFENCE UPDATE", "title": card.get("headline", "")}
    return out or None


# ───────────────────────── voice: edge-tts with word timings ─────────────────────────
async def _tts_line(text, voice, rate, mp3):
    import edge_tts
    kw = {"rate": rate}
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    if proxy:
        kw["proxy"] = proxy
    try:
        comm = edge_tts.Communicate(text, voice, boundary="WordBoundary", **kw)
    except TypeError:
        comm = edge_tts.Communicate(text, voice, **kw)
    words = []
    with open(mp3, "wb") as f:
        async for ch in comm.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                s = ch["offset"] / 1e7
                words.append({"w": ch["text"], "s": s, "e": s + ch["duration"] / 1e7})
    return words


def _pcm(mp3):
    r = subprocess.run([FFMPEG, "-v", "error", "-i", mp3, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True)
    return r.stdout


def voice_and_timing(proj, lines, voice, rate):
    os.makedirs(os.path.join(proj, "data"), exist_ok=True)
    pcm, t, L, Wd = bytearray(), LEAD, [], []
    pcm += b"\x00\x00" * int(LEAD * SR)
    for i, ln in enumerate(lines):
        mp3 = os.path.join(proj, "data", f"line{i}.mp3")
        words = asyncio.run(_tts_line(ln["text"], voice, rate, mp3))
        audio = _pcm(mp3)
        dur = len(audio) / 2 / SR
        if not words:  # no boundaries: spread the words evenly
            ws = ln["text"].split()
            words = [{"w": w, "s": dur * k / len(ws), "e": dur * (k + 1) / len(ws)} for k, w in enumerate(ws)]
        L.append({"i": i, "text": ln["text"], "start": round(t, 3), "end": round(t + dur, 3)})
        Wd += [{"w": w["w"], "line": i, "s": round(t + w["s"], 3), "e": round(t + w["e"], 3)} for w in words]
        pcm += audio
        t += dur
        gap = GAP if i < len(lines) - 1 else OUTRO
        pcm += b"\x00\x00" * int(gap * SR)
        t += gap
        os.remove(mp3)
    with wave.open(os.path.join(proj, "data", "narration.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(bytes(pcm))
    json.dump({"duration": round(t, 3), "lines": L}, open(os.path.join(proj, "data", "lines.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(Wd, open(os.path.join(proj, "data", "words.json"), "w", encoding="utf-8"), ensure_ascii=False)
    return t


# ───────────────────────── render ─────────────────────────
def renderer_available():
    if not shutil.which("node") or not os.path.isdir(STYLE_DIR):
        return False
    try:
        v = subprocess.run(["node", "-v"], capture_output=True, text=True).stdout.strip().lstrip("v")
        return int(v.split(".")[0]) >= 22
    except Exception:
        return False


def _run(cmd, cwd, env):
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0 or "CHECK FAILED" in (r.stdout or ""):
        raise RuntimeError(f"{' '.join(cmd)} failed:\n{(r.stdout or '')[-1500:]}\n{(r.stderr or '')[-1500:]}")
    return r.stdout


def build_faceless_reel(card, output_video, fmt=None, use_gemini=True, voice=None, rate=None, name=None):
    from reel_router import classify_story_format
    hero = card.get("card_type") == "HeroCard"
    fmt = "hero" if hero else (fmt or classify_story_format(card))
    voice = voice or os.environ.get("REEL_VOICE", "hi-IN-MadhurNeural")
    rate = rate or os.environ.get("REEL_RATE", "+8%")
    name = name or os.path.splitext(os.path.basename(output_video))[0]
    proj = os.path.join(WORK_DIR, name)

    print(f"🎬 Animated reel ({fmt}) → {output_video}")
    if hero:
        from hero_stories import hero_scene_lines
        lines = hero_scene_lines(card)
        if not lines:
            raise ValueError(f"unknown hero {card.get('hero_id')}")
    else:
        lines = (validate_plan(plan_gemini(card, fmt), card) if use_gemini else None) or plan_fallback(card, fmt)
    for l in lines:
        print(f"   · {l.get('scene', {}).get('type', '(cont)'):9s} {l['text']}")

    if os.path.isdir(proj):
        shutil.rmtree(proj)
    shutil.copytree(STYLE_DIR, proj, ignore=shutil.ignore_patterns("data", "renders", "review", "example*"))
    for l in lines:  # real photos (hero reels): copy into the project, the page loads them by "src"
        sc = l.get("scene") or {}
        if sc.get("type") == "photo":
            src = sc.pop("file", None)
            os.makedirs(os.path.join(proj, os.path.dirname(sc["src"])), exist_ok=True)
            shutil.copyfile(src, os.path.join(proj, sc["src"]))
    script = {
        "title": card.get("headline", ""), "badge": card.get("badge") or ("SSB TIP" if card.get("card_type") == "SSBCard" else "DEFENCE UPDATE"),
        "format": fmt, "ticker": (card.get("headline", "") + ("  •  " + card.get("image_source", "").split("|")[0].strip() if hero else "")), "handle": "@ssb.connect",
        "date": datetime.date.today().strftime("%d %b %Y").upper(), "music": "heroic" if hero else ("tension" if fmt != "studio_desk" else "bed"),
        "lines": lines,
    }
    json.dump(script, open(os.path.join(proj, "script.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print(f"🎙️ Voice: {voice} {rate}")
    dur = voice_and_timing(proj, lines, voice, rate)
    env = {**os.environ, "FFMPEG": FFMPEG}
    print(f"🖼️ Rendering {dur:.1f}s in headless Chrome...")
    _run(["node", "tools/capture.mjs", "check"], proj, env)
    _run(["node", "tools/capture.mjs", "cues"], proj, env)
    _run([sys.executable, "tools/mix.py", "."], proj, env)
    out_abs = os.path.abspath(output_video)
    os.makedirs(os.path.dirname(out_abs), exist_ok=True)
    _run(["node", "tools/capture.mjs", "video", out_abs], proj, env)
    print(f"✅ {output_video}")
    return output_video


def try_faceless_reel(card, output_video):
    """Called by generate_news_reel. Returns the video path, or None to fall back to the photo reel."""
    mode = os.environ.get("FACELESS_REELS", "auto").lower()
    if mode in ("off", "0", "false", "no"):
        return None
    from reel_router import classify_story_format
    fmt = "hero" if card.get("card_type") == "HeroCard" else classify_story_format(card)
    if mode != "all" and fmt == "studio_desk":
        return None
    if not renderer_available():
        print("⚠️ Animated reels need Node 22+ and Chrome: using the photo reel")
        return None
    try:
        return build_faceless_reel(card, output_video, fmt=fmt)
    except Exception:
        traceback.print_exc()
        print("⚠️ Animated reel failed: falling back to the photo reel")
        return None


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Render an animated Defence Brief reel from a card JSON")
    ap.add_argument("card")
    ap.add_argument("out")
    ap.add_argument("--format", choices=["3d_map", "3d_cutaway", "studio_desk"])
    ap.add_argument("--no-gemini", action="store_true")
    a = ap.parse_args()
    sys.path.insert(0, ROOT)
    with open(a.card, encoding="utf-8") as f:
        build_faceless_reel(json.load(f), a.out, fmt=a.format, use_gemini=not a.no_gemini)
