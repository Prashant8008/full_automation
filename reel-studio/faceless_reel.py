"""
faceless_reel.py
Turns a card (newscard_N.json / herocard_N.json / ssbcard_N.json) into an animated 1080x1920 reel, drawn in code by
faceless-shorts/styles/defence-brief: real photos, maps, timelines, a quiz with a countdown, word-by-word captions.

Flow:  card JSON (words + scenes from reel_script.py) -> real_photos.py -> reel_voice.py (one natural Indian English
recording, every word timed) -> headless Chrome renders every frame -> sound mix -> output/reel_N.mp4

Run alone:  python faceless_reel.py newscard_1.json output/test.mp4 [--no-gemini]
"""
import datetime
import json
import os
import shutil
import subprocess
import sys
import traceback

from reel_router import classify_story_format

ROOT = os.path.dirname(os.path.abspath(__file__))
STYLE_DIR = os.path.join(ROOT, "faceless-shorts", "styles", "defence-brief")
WORK_DIR = os.path.join(ROOT, "output", "faceless")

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

BIG_AREAS = ("sea", "ocean", "bay", "pakistan", "china", "afghanistan", "iran", "myanmar", "bangladesh", "nepal", "tibet", "xinjiang",
             "russia", "saudi", "oman", "yemen", "somalia", "philippines", "lac", "loc", "arunachal", "kashmir", "ladakh", "balochistan")


def _zoom_for(pins):
    lons, lats = [p["lon"] for p in pins], [p["lat"] for p in pins]
    span = max(max(lons) - min(lons), (max(lats) - min(lats)) * 0.9)
    if len(pins) == 1:
        return 1.4 if any(b in pins[0]["name"].lower() for b in BIG_AREAS) else 3.5
    return round(max(0.55, min(4.5, 20.0 / max(span, 1.0))), 2)


def scenes_ready(lines, photos):
    """Swap photo scenes for the real picture, or for a text card when there is no honest picture."""
    out, k = [], 0
    for i, l in enumerate(lines):
        o = {**l}
        sc = l.get("scene")
        if sc and sc["type"] == "photo":
            got, k = photos[k], k + 1
            if got:
                o["scene"] = {"type": "photo", "img": got["file"], "label": sc.get("label", ""), "credit": got["credit"]}
            elif i == 0:
                o["scene"] = {"type": "map", "pins": [], "focus": [80.5, 22.5], "zoom": 1, "highlight": ["IND"]}
            else:
                o["scene"] = {"type": "title", "kicker": sc.get("label") or "THE FACTS", "title": l["text"]}
        out.append(o)
    return out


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


def _person_photo(src, dest):
    """Copy the article photo (fetched by fetch_card_images.py) as a JPEG for the person plate. None if there is no usable photo."""
    if not src or not os.path.exists(src) or src.lower().endswith(".svg"):
        return None
    try:
        from PIL import Image
        im = Image.open(src).convert("RGB")
        if min(im.size) < 120:  # tiny logos and placeholders, not a face
            return None
        im.thumbnail((1400, 1400))
        im.save(dest, "JPEG", quality=90)
        return dest
    except Exception as e:
        print(f"  person photo skipped: {e}")
        return None


def build_faceless_reel(card, output_video, allow_gemini=True, name=None):
    import gemini_api
    import real_photos
    from reel_script import plain_news
    from reel_voice import narrate
    hero, ssb = card.get("card_type") == "HeroCard", card.get("card_type") == "SSBCard"
    lines = card.get("reel_lines")
    if not lines:  # a card made by hand: read its headline and text
        _, made = plain_news({"title": card.get("headline", ""), "description": card.get("spoken_script", "")}, "", {})
        lines, card = made["reel_lines"], {**made, **card}
    name = name or os.path.splitext(os.path.basename(output_video))[0]
    proj = os.path.join(WORK_DIR, name)
    print(f"🎬 {'Hero' if hero else 'SSB' if ssb else 'News'} reel → {output_video}")
    if os.path.isdir(proj):
        shutil.rmtree(proj)
    shutil.copytree(STYLE_DIR, proj, ignore=shutil.ignore_patterns("data", "renders", "review", "example*", "__pycache__"))

    wanted = [l["scene"] for l in lines if (l.get("scene") or {}).get("type") == "photo"]
    photos = []
    if wanted:
        os.makedirs(os.path.join(proj, "photos"), exist_ok=True)
        for i, p in enumerate(real_photos.find(wanted, card.get("headline", ""), search_web=allow_gemini)):
            if p:
                with open(os.path.join(proj, "photos", f"{i}.jpg"), "wb") as f:
                    f.write(p["data"])
                if p.get("label"):
                    wanted[i]["label"] = p["label"]  # a stand-in says what it really shows
                elif not real_photos.label_fits(wanted[i].get("label"), p.get("title", "")):
                    wanted[i]["label"] = "File photo"
                p = {"file": f"photos/{i}.jpg", "credit": p["credit"]}
            photos.append(p)
    lines = scenes_ready(lines, photos)
    fmt = "hero" if hero else "studio_desk" if ssb else classify_story_format(card)
    script = {"title": card.get("headline", ""), "badge": card.get("badge") or "DEFENCE NEWS", "format": fmt, "handle": "@ssb.connect", "hook": card.get("hook"),
              "date": "" if hero or ssb else datetime.date.today().strftime("%d %b %Y").upper(), "music": "heroic" if hero else "tension" if fmt != "studio_desk" else "bed", "lines": lines}
    if lines[0].get("scene", {}).get("type") == "person":
        from hero_stories import get_hero, hero_photo
        h = get_hero(card.get("hero_id"))
        src = hero_photo(h) if h else None
        if _person_photo(src, os.path.join(proj, "person.jpg")):
            script["photo"] = "person.jpg"
    for l in lines:
        print(f"   · {l.get('scene', {}).get('type', '(same)'):9s} {l['text']}")
    with open(os.path.join(proj, "script.json"), "w", encoding="utf-8") as f:
        json.dump(script, f, ensure_ascii=False, indent=1)

    dur = narrate(proj, lines, "hero" if hero else "ssb" if ssb else "news", FFMPEG, allow_gemini=allow_gemini)
    env = {**os.environ, "FFMPEG": FFMPEG}
    print(f"🖼️ Rendering {dur:.1f}s in headless Chrome...")
    _run(["node", "tools/capture.mjs", "check"], proj, env)
    _run(["node", "tools/capture.mjs", "cues"], proj, env)
    _run([sys.executable, "tools/mix.py", "."], proj, env)
    out_abs = os.path.abspath(output_video)
    os.makedirs(os.path.dirname(out_abs), exist_ok=True)
    part = out_abs[:-4] + ".part.mp4"  # a half-made file must never be posted
    _run(["node", "tools/capture.mjs", "video", part], proj, env)
    os.replace(part, out_abs)
    print(f"✅ {output_video}")
    return output_video


def try_faceless_reel(card, output_video):
    """Called by generate_news_reel. A failed reel is tried once more with the simplest parts; None means no reel."""
    if not renderer_available():
        print("⚠️ Reels need Node 22+ and Google Chrome")
        return None
    for allow_gemini in (True, False):
        try:
            return build_faceless_reel(card, output_video, allow_gemini=allow_gemini)
        except Exception:
            traceback.print_exc()
            print("⚠️ Reel failed" + (": trying again with the backup voice" if allow_gemini else ""))
    return None


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Render a reel from a card JSON")
    ap.add_argument("card")
    ap.add_argument("out")
    ap.add_argument("--no-gemini", action="store_true", help="backup voice, saved photos only")
    a = ap.parse_args()
    sys.path.insert(0, ROOT)
    with open(a.card, encoding="utf-8") as f:
        build_faceless_reel(json.load(f), a.out, allow_gemini=not a.no_gemini)
