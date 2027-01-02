"""Real, free-to-use photos for the reels, from Wikimedia Commons (public domain, CC0, GODL-India, CC BY, CC BY-SA).
Every photo carries its credit, which the reel shows on screen. Gemini looks at the candidates and turns down wrong
ones (another country's soldiers, logos, stamps, maps), so a story never gets a misleading picture."""
import hashlib
import html
import io
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image

import gemini_api

LIBRARY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "photo_library")  # approved photos, reused when the search is busy
BANK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "photo_bank")  # photos checked by hand, for when the search has nothing
UA = {"User-Agent": "reel-maker/1.0 (image lookup)"}
LICENCES = re.compile(r"^(public domain|pd|cc0|godl|cc by(-sa)?[ -]\d)", re.I)
SKIP = re.compile(r"\b(logo|crest|emblem|insignia|badge|capbadge|stamp|colnect|map|diagram|cgi|flag|seal|poster|coin|book|chart|cover|signature|svg)\b", re.I)
GENERIC = {"army", "navy", "force", "general", "officer", "officers", "soldier", "soldiers", "lieutenant", "colonel", "major", "captain", "commander", "chief", "minister", "military", "defence", "academy", "parade", "corps", "regiment", "air"}
STOP = {"the", "of", "in", "and", "a", "an", "at", "on", "with", "indian", "india"}


def _get(url, timeout=25):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


_resting_until = 0


def _ask_commons(params):
    """Pages with their pictures. None when Wikimedia is busy."""
    q = urllib.parse.urlencode(dict(action="query", format="json", prop="imageinfo", iiprop="url|size|extmetadata", iiurlwidth=1280, **params))
    try:
        d = json.loads(_get("https://commons.wikimedia.org/w/api.php?" + q))
    except urllib.error.HTTPError as e:
        if e.code not in (429, 503):
            raise
        return None
    return None if "error" in d else d.get("query", {}).get("pages", {})


def _search_pages(query):
    """Wikimedia's search is often busy for a moment: try the category of that name, then ask again. Never hammer it."""
    global _resting_until
    if time.time() < _resting_until:
        return {}
    for wait in (4, 10, 0):
        pages = _ask_commons(dict(generator="search", gsrsearch=query, gsrnamespace=6, gsrlimit=25))
        if pages is not None:
            return pages
        pages = _ask_commons(dict(generator="categorymembers", gcmtitle=f"Category:{query}", gcmtype="file", gcmlimit=40))
        if pages:
            return pages
        time.sleep(wait)
    _resting_until = time.time() + 300  # leave Wikimedia alone for a while: the photo bank fills in
    print(f"  Photo search is busy, no answer for: {query}")
    return {}


def search(query, limit=4):
    pages = _search_pages(query)
    need = [w for w in re.findall(r"[a-z0-9]+", query.lower()) if w not in STOP]
    out = []
    for p in sorted(pages.values(), key=lambda p: p.get("index", 99)):
        i = (p.get("imageinfo") or [{}])[0]
        m = i.get("extmetadata") or {}
        field = lambda k: html.unescape(re.sub(r"<[^>]+>", "", str((m.get(k) or {}).get("value", "")))).strip()
        title, lic = p["title"][5:], field("LicenseShortName")
        about = f"{title} {field('ImageDescription')} {field('Categories')}".lower()
        if not title.lower().endswith((".jpg", ".jpeg", ".png", ".webp")) or not LICENCES.match(lic) or SKIP.search(title.replace("_", " ")) or i.get("width", 0) < 800 or i.get("height", 0) < 500:
            continue
        if not all(w in about for w in need):
            continue
        who = re.sub(r"\s+", " ", field("Artist"))[:34] or "Wikimedia Commons"
        out.append({"title": title, "url": i.get("thumburl") or i["url"], "about": about[:160], "credit": f"Photo: {who} / {lic}"})
        if len(out) >= limit:
            break
    return out


def _jpeg(raw, size):
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    im.thumbnail((size, size))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=88)
    return b.getvalue()


def _shelf(query):
    return os.path.join(LIBRARY, hashlib.sha1(" ".join(query.lower().split()).encode()).hexdigest()[:16])


def _from_library(query):
    try:
        with open(_shelf(query) + ".json", encoding="utf-8") as f:
            c = json.load(f)
        with open(_shelf(query) + ".jpg", "rb") as f:
            return {**c, "data": f.read()}
    except (OSError, ValueError):
        return None


def _keep(query, c):
    os.makedirs(LIBRARY, exist_ok=True)
    with open(_shelf(query) + ".jpg", "wb") as f:
        f.write(c["data"])
    with open(_shelf(query) + ".json", "w", encoding="utf-8") as f:
        json.dump({"query": query, "title": c["title"], "credit": c["credit"]}, f, ensure_ascii=False)


def names_the_person(query, headline):
    """True when the photo was searched by the name of somebody in the headline (every photo found has all the query's words)."""
    names = {w for w in re.findall(r"[a-z]{4,}", query.lower())} - GENERIC - STOP
    return bool(names) and names <= set(re.findall(r"[a-z]+", headline.lower()))


def _from_bank(text, used):
    """A checked photo from assets/photo_bank (bank.json says which words each one fits), or None."""
    try:
        with open(os.path.join(BANK, "bank.json"), encoding="utf-8") as f:
            shelf = json.load(f)
    except (OSError, ValueError):
        return None
    for b in shelf:
        if b["file"] not in used and re.search(rf"\b({b['fits']})\b", text, re.I):
            used.add(b["file"])
            with open(os.path.join(BANK, b["file"]), "rb") as f:
                return {"title": b["title"], "credit": b["credit"], "data": f.read(), "label": "File photo: " + b["label"]}
    return None


def label_fits(label, title):
    """True if the photo's own title backs up every main word of the label (no "Mahe Range" on a picture from elsewhere)."""
    have = re.findall(r"[a-z0-9]{3,}", title.lower())
    need = [w for w in re.findall(r"[a-z0-9]{3,}", (label or "").lower()) if w not in ("the", "and", "indian")]
    return bool(need) and all(any(h.startswith(w[:5]) for h in have) for w in need)


def find(wanted, headline, pick=None, search_web=True):
    """wanted: [{"query", "label"}] -> one {"data", "credit"} or None per item. Order: a fresh photo from Wikimedia, then the bank."""
    found = _find(wanted, headline, pick) if search_web else [_from_library(w["query"]) for w in wanted]
    used, out = set(), []
    for i, (w, p) in enumerate(zip(wanted, found)):
        p = p or _from_bank(f"{w['query']} {w.get('label') or ''}", used)
        if not p and i == 0:  # the opening picture matters most: take one that fits the story as a whole
            p = _from_bank(headline, used) or _from_bank("army", used)
        out.append(p)
    return out


def _find(wanted, headline, pick=None):
    """wanted: [{"query", "label"}]. Returns one {"data", "credit"} or None per item; no photo is used twice."""
    sets, seen = [], set()
    ready = [_from_library(w["query"]) for w in wanted]
    for w, have in zip(wanted, ready):
        if have:
            sets.append([])
            continue
        words, cands = w["query"].split(), []
        for q in dict.fromkeys([w["query"], " ".join(words[:2]), " ".join(words[-2:])]):
            if (len(q.split()) < 2 and len(words) > 1) or (q != w["query"] and names_the_person(w["query"], headline)):
                continue
            try:
                found = search(q)
            except Exception as e:
                print(f"  Photo search failed: {type(e).__name__}")
                found = []
            for c in found:
                if c["title"] in seen or len(cands) >= 3:
                    continue
                try:
                    c["data"] = _jpeg(_get(c["url"]), 1400)
                    seen.add(c["title"])
                    cands.append(c)
                except Exception:
                    continue
            if cands:
                break
        sets.append(cands)
    shots = [(f"Scene {i}, photo {j}: {c['title'][:70]}. {c['about'][:110]}", c) for i, s in enumerate(sets) for j, c in enumerate(s)]
    if not shots:
        return ready
    prompt = (f"News reel headline: {headline}\nScenes:\n" + "\n".join(f"{i}: {w.get('label') or ''} ({w['query']})" for i, w in enumerate(wanted)) +
              "\nFor each scene choose the photo that truthfully and clearly shows that subject and looks good in a phone video, or null. Turn down: another country's forces or "
              "equipment, a different type of weapon, logos, stamps, drawings, old black-and-white photos for today's news, screenshots, blurry or text-heavy pictures, and "
              "pictures of dead or injured people, and above all any portrait or close-up of a recognisable person who is not the person named in the headline. "
              'Answer only JSON: {"choice":{"0":0,"1":null},"portrait":[numbers of the scenes whose chosen photo is mainly one recognisable person]}')
    answer = (pick or gemini_api.ask)(prompt, as_json=True, images=[(n, _jpeg(c["data"], 448)) for n, c in shots])
    choice = answer.get("choice") if isinstance(answer, dict) else None
    if not isinstance(choice, dict):
        return ready  # nobody checked the pictures: better no photo than a wrong one
    portraits, out = {str(x) for x in answer.get("portrait") or []}, []
    for i, s in enumerate(sets):
        j = choice.get(str(i))
        if str(i) in portraits and not names_the_person(wanted[i]["query"], headline):
            j = None  # another officer's face in this story would be a false claim about a real person
        best = s[j] if isinstance(j, int) and 0 <= j < len(s) else None
        if best:
            _keep(wanted[i]["query"], best)
        out.append(best or ready[i])
    return out
