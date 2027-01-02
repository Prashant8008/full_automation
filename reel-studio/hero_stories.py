"""
hero_stories.py
Bravery stories of Indian soldiers for the daily "Hero Story" reels.

hero_stories.json holds 30 gallantry award recipients (Param Vir Chakra / Ashoka Chakra) with facts condensed
from their Wikipedia articles, which quote the official award citations. Each fact can be checked at "source".
The reel and caption may only use those facts: reel_script.hero_post writes the story in English and rejects anything
that is not in them.

hero-story-log.json records who was posted, so nobody repeats until the whole list has been used.
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
HEROES_PATH = os.path.join(ROOT, "hero_stories.json")
HERO_LOG_PATH = "hero-story-log.json"


def load_heroes():
    with open(HEROES_PATH, encoding="utf-8") as f:
        return json.load(f)


def get_hero(hero_id):
    return next((h for h in load_heroes() if h["id"] == hero_id), None)


def pick_heroes(count, log_path=HERO_LOG_PATH):
    """The next `count` heroes to post."""
    heroes = load_heroes()
    log = []
    if os.path.exists(log_path):
        try:
            with open(log_path, encoding="utf-8") as f:
                log = json.load(f)
        except Exception:
            log = []
    # least-posted first, list order breaks ties: nobody repeats until everyone has been posted once
    times = {h["id"]: 0 for h in heroes}
    for e in log:
        if e.get("id") in times:
            times[e["id"]] += 1
    order = sorted(range(len(heroes)), key=lambda i: (times[heroes[i]["id"]], i))
    picks = [heroes[i]["id"] for i in order[:count]]
    return picks


def log_hero(hero_id, num, log_path=HERO_LOG_PATH):
    import datetime
    log = []
    if os.path.exists(log_path):
        try:
            with open(log_path, encoding="utf-8") as f:
                log = json.load(f)
        except Exception:
            log = []
    h = get_hero(hero_id) or {}
    log.append({"date": datetime.date.today().isoformat(), "id": hero_id, "name": h.get("name", ""), "post_num": num})
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(log[-200:], f, indent=2, ensure_ascii=False)


# ───────────────────────── script ─────────────────────────
def _respectful_text(text):
    """Replace blunt 'killed/died' phrasing for a soldier's sacrifice with respectful terms."""
    s = str(text)
    replacements = [
        (r"\b(he|she|they)\s+was\s+killed\b", r"\1 was martyred"),
        (r"\b(he|she|they)\s+were\s+killed\b", r"\1 were martyred"),
        (r"\bdied\s+of\s+(his|her|their)\s+(injuries|wounds)\b", r"attained martyrdom from \1 \2"),
        (r"\buntil\s+(he|she)\s+died\b", r"until \1 attained martyrdom"),
        (r"\b(he|she|they)\s+died\b", r"\1 attained martyrdom"),
        (r"\blost\s+(his|her|their)\s+li(?:fe|ves)\b", r"made the supreme sacrifice"),
    ]
    for rx, rep in replacements:
        s = re.sub(rx, rep, s, flags=re.I)
    return s


def template_caption(h):
    tags = "#IndianArmy #Bravehearts #" + re.sub(r"\W", "", h["award"].title()) + " #JaiHind #SSBConnect #IndianHeroes #NeverForget"
    return (f"🇮🇳 {h['name'].upper()}: {h['award'].upper()}{' (POSTHUMOUS)' if h['posthumous'] else ''}\n"
            f"📍 {h['place']}\n\n"
            + "\n".join("• " + _respectful_text(f) for f in h["facts"]) +
            f"\n\nUnit: {h['unit']} | {h['date']} | {h['conflict']}\n\n"
            f"Source: {h['source_label']}\n\n"
            f"Follow @ssb.connect for daily SSB practice & defence updates.\n\n{tags}")


# what the cartoon can act out (drawn in faceless-shorts/styles/defence-brief/src/core/story.js)
ACTIONS = {
    "training": "cadets marching at the academy (joining the army, early life)", "briefing": "orders at a map in a tent, a volunteer raises his hand", "march": "soldiers walking in a line",
    "radio": "giving orders or a message over the radio", "climb": "climbing a cliff on ropes", "crawl": "crawling forward under fire", "charge": "running at an enemy bunker", "fire": "firing from cover",
    "defend": "holding a post against attackers", "outnumbered": "a few men facing rows of enemies", "ambush": "a column suddenly under fire from both sides", "grenade": "throwing a grenade at a bunker",
    "bunkers": "enemy bunkers destroyed one by one", "melee": "hand-to-hand fight", "trench": "running from post to post in a trench", "shelling": "shells exploding all around", "mines": "clearing mines for the tanks behind",
    "tanks": "tank battle, enemy tanks hit one by one", "tankline": "a line of enemy tanks rolling closer", "gunsight": "the view through his gun sight as a tank is hit", "drive": "driving a jeep or tank across the field to a new position", "jet": "air fight", "takeoff": "a jet taking off from a base under attack", "fastrope": "commandos sliding from a helicopter onto a roof", "cordon": "soldiers surrounding a house",
    "river": "crossing a river", "rescue": "leading people to safety", "carry": "carrying a wounded comrade out", "shield": "standing between a bomber and his colleagues", "wounded": "hit but still going",
    "captive": "taken prisoner", "flag": "raising the tricolour on the top", "medal_parade": "receiving an honour", "salute": "a salute under the flag", "memorial": "eternal flame (only for a sacrifice or how he is remembered)"}
ACTION_RULES = [
    (r"in his honou?r|memorial|named after|renamed|statue|remembered|commemorat", "memorial"), (r"martyr|laid down|supreme sacrifice|veergati|was killed|killed in action|he died|lost their lives|last breath|succumbed|remains|never been found", "memorial"),
    (r"prisoner|captured by|in chinese custody|wounded and captured", "captive"), (r"\bborn\b|commissioned|enlisted|joined the|had joined|academy|passed out", "training"), (r"fast-rop|helicopter", "fastrope"), (r"ambush", "ambush"), (r"\bmines?\b|minefield|roadblock", "mines"),
    (r"took off|scrambled", "takeoff"), (r"air base|aircraft|jets?\b|\bsabres?\b|\bgnat\b|raid", "jet"), (r"hand-to-hand|bayonet", "melee"), (r"bunkers", "bunkers"), (r"grenade|lobbed|hurled", "grenade"), (r"\bclimb|cliff|scal(?:e|ing)|ropes", "climb"),
    (r"\btanks?\b|armou?red", "tanks"), (r"carried|got him out|evacuated him", "carry"), (r"evacuat|rescue|hostage|saved|saving", "rescue"), (r"suicide bomber|unarmed", "shield"), (r"crawl", "crawl"), (r"cordon|surrounded a house|hideout|search operation", "cordon"),
    (r"post to post|trench to trench", "trench"), (r"shelling|artillery|mortar", "shelling"), (r"wounded|injur|\bshot\b|hit by|bullets|hit in", "wounded"), (r"outnumbered|much larger|surrounded", "outnumbered"), (r"volunteer|ordered to|tasked|orders|plan", "briefing"),
    (r"radio|wireless|message", "radio"), (r"awarded|recipient|honou?red|medal", "medal_parade"), (r"hoisted|raise the indian flag|captured (?:the|point|jubar)|recaptured|victory", "flag"), (r"river|canal", "river"), (r"repelled|beat back|held|defend|counter-attack", "defend"),
    (r"charg|assault|attack|captur|\bled\b|against", "charge"), (r"machine.gun|fire|fought|firing", "fire"),
]


def action_for(text):
    t = str(text).lower()
    return next((a for rx, a in ACTION_RULES if re.search(rx, t)), "march")


def kit_for(h):
    """What his men wear in the cartoon."""
    p = f"{h['unit']} {h['conflict']} {h['place']}".lower()
    if re.search(r"nsg|national security guard|mumbai", p):
        return "nsg"
    if re.search(r"squadron|air force|garud", p):
        return "iaf"
    if re.search(r"congo|\bun\b", p):
        return "un"
    if re.search(r"siachen|1947|1948", p) or re.search(r"194[78]", h["date"]):
        return "winter" if "siachen" in p else "khaki"
    return "army"


def setting_for(h):
    p = (h["place"] + " " + h["conflict"]).lower()
    if re.search(r"siachen|tiger hill|rezang|bum la|glacier", p):
        return "snow"
    if re.search(r"mumbai|hotel|house|kabul|elisabethville", p):
        return "city"
    if re.search(r"air base", p):
        return "airbase"
    if re.search(r"sri lanka|forest|jungle|bangla|gangasagar", p):
        return "jungle"
    if re.search(r"1965|basantar|shakargarh|sialkot|khem karan|asal uttar|jarpal", p):
        return "plains"
    return "mountain"


# ───────── the full article: where the extra details of a story come from ─────────
def hero_article(h, download=True):
    """Plain text of the hero's Wikipedia article, cached in assets/heroes/articles/<id>.txt ("" if it can't be read)."""
    import time
    import urllib.error
    import urllib.parse
    import urllib.request
    path = os.path.join(ROOT, "assets", "heroes", "articles", f"{h['id']}.txt")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return f.read()
    if not download or "/wiki/" not in (h.get("source") or ""):
        return ""
    title = urllib.parse.unquote(h["source"].rsplit("/wiki/", 1)[-1])
    url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(dict(action="query", prop="extracts", explaintext=1, redirects=1, format="json", titles=title))
    for wait in (5, 20, 0):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "reel-studio/1.0 (hero facts lookup)"}), timeout=20) as r:
                text = next(iter(json.load(r)["query"]["pages"].values())).get("extract", "")
            text = re.split(r"\n== (?:See also|References|Notes|Footnotes|Bibliography|External links|Further reading)", text)[0].strip()
            if text:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
            return text
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503):
                break
            time.sleep(wait)
        except Exception as e:
            print(f"  article for {h['id']} not read: {type(e).__name__}")
            break
    return ""


# ───────── real photo of the hero (opening shot of the reel) ─────────
HERO_PHOTO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "heroes")


def hero_photo(h, download=True):
    """Path to a real photo of the hero (the lead image of their Wikipedia article: a portrait or an India Post stamp),
    cached in assets/heroes/<id>.jpg. Returns None if there is none. Drop your own <id>.jpg there to override it."""
    import time
    import urllib.error
    import urllib.parse
    import urllib.request
    path = os.path.join(HERO_PHOTO_DIR, f"{h['id']}.jpg")
    if os.path.exists(path):
        return path
    if not download or "/wiki/" not in (h.get("source") or ""):
        return None
    ua = {"User-Agent": "reel-studio/1.0 (hero photo lookup)"}
    title = urllib.parse.unquote(h["source"].rsplit("/wiki/", 1)[-1])
    api = "https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(title, safe="")
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(api, headers=ua), timeout=20) as r:
                img = (json.load(r).get("originalimage") or {}).get("source")
            if not img:
                return None
            os.makedirs(HERO_PHOTO_DIR, exist_ok=True)
            with urllib.request.urlopen(urllib.request.Request(img, headers=ua), timeout=40) as r:
                raw = r.read()
            from PIL import Image
            import io
            im = Image.open(io.BytesIO(raw)).convert("RGB")
            im.thumbnail((1400, 1400))
            im.save(path, "JPEG", quality=90)
            return path
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(5 * (attempt + 1))
                continue
            print(f"  hero photo for {h['id']} not found: HTTP {e.code}")
            return None
        except Exception as e:
            print(f"  hero photo for {h['id']} not found: {e}")
            return None
    return None
