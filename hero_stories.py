"""
hero_stories.py
Bravery stories of Indian soldiers for the daily "Hero Story" reels.

hero_stories.json holds 30 gallantry award recipients (Param Vir Chakra / Ashoka Chakra). Each has a "story" written
from his Wikipedia article, which quotes the official award citation, in five parts:
  man (who he was) · stakes (what was at risk, the odds) · action (what he did, step by step)
  sacrifice (how he fell, or what it cost him) · legacy (what it saved, how he is remembered)
Every sentence can be checked at "source". The reel and caption may only use those sentences: Gemini retells them as
a Hinglish story, and a script that adds a number or a quote that is not in the story, or leaves a part out, is
rejected (the template script is used instead).

Each hero also has a "photo": a free-to-use picture on Wikimedia Commons (Indian Army / PIB photos under GODL-India,
or Creative Commons), with its credit. The reel opens on his real photo and ends on it; hero_photo_path() downloads it
once into assets/hero_photos/ (python hero_stories.py --photos fetches all 30). Without the photo the reel keeps its
cartoon opening.

hero-story-log.json records who was posted, so nobody repeats until the whole list has been used.
"""
import json
import os
import re
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
HEROES_PATH = os.path.join(ROOT, "hero_stories.json")
HERO_LOG_PATH = "hero-story-log.json"
BEATS = {"intro", "place", "fact", "bridge", "signature", "award", "cta"}
KINDS = ["man", "stakes", "action", "sacrifice", "legacy"]


def load_heroes():
    with open(HEROES_PATH, encoding="utf-8") as f:
        heroes = json.load(f)
    for h in heroes:  # flat, numbered list of story sentences + the part each belongs to
        h["facts"] = [f for k in KINDS for f in h["story"].get(k, [])]
        h["fact_kind"] = [k for k in KINDS for _ in h["story"].get(k, [])]
        h.setdefault("signature", [])
    return heroes


# ───────────────────────── signature lines ─────────────────────────
# Each hero's recorded words (war cry he shouted, radio call, last words, diary) or, where none is recorded, his
# regiment's war cry. Every line carries its source; words he said are also inside his story sentences.
SIG_LABEL = {"war_cry": "HIS WAR CRY", "radio": "ON THE RADIO", "last_words": "HIS LAST WORDS", "words": "IN HIS WORDS",
             "diary": "FROM HIS DIARY"}
SIG_SAY = {"war_cry": 'Aur goonja unka naara: "{t}"', "radio": 'Radio par unki awaaz goonji: "{t}"',
           "last_words": 'Unke aakhri shabd the: "{t}"', "words": 'Unhone kaha tha: "{t}"', "diary": 'Unki diary mein likha tha: "{t}"',
           "regiment_war_cry": 'Unki regiment, {r}, ka war cry: "{t}"', "motto": '{r} ka motto: "{t}"'}


def sig_label(s):
    if s["kind"] == "regiment_war_cry":
        return f"{s.get('regiment', 'REGIMENT')} WAR CRY".upper()
    if s["kind"] == "motto":
        return f"{s.get('regiment', '')} MOTTO".strip().upper()
    return SIG_LABEL.get(s["kind"], "IN HIS WORDS")


def sig_after(h, s):
    """Index of the story sentence the line belongs after."""
    last = lambda kind: max((i for i, k in enumerate(h["fact_kind"]) if k == kind), default=0)
    if s.get("in_fact"):
        n = _norm(s["in_fact"])
        hit = next((i for i, f in enumerate(h["facts"]) if n in _norm(f)), None)
        if hit is not None:
            return hit
    if s.get("place") in KINDS:
        return last(s["place"])
    return last("stakes")  # a regiment's war cry: just before the fight begins


def sig_line(h, k):
    s = h["signature"][k]
    if s.get("in_fact"):  # his words were just told in the story: echo them, loud and alone
        return f'"{s["text"]}"'
    return SIG_SAY.get(s["kind"], '"{t}"').format(t=s["text"], r=s.get("regiment", ""))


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
    # least-posted first: nobody repeats until everyone has been posted once.
    # Ties go round the list by date, so a run that has no log (a fresh GitHub Actions checkout,
    # where hero-story-log.json is not kept) still moves on to new heroes every day.
    import datetime
    times = {h["id"]: 0 for h in heroes}
    for e in log:
        if e.get("id") in times:
            times[e["id"]] += 1
    start = (datetime.date.today().toordinal() * max(1, count)) % len(heroes)
    order = sorted(range(len(heroes)), key=lambda i: (times[heroes[i]["id"]], (i - start) % len(heroes)))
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
def template_lines(h):
    """Script written only from the stored story. Hinglish frame, English story sentences."""
    lines = [{"beat": "intro", "text": f"{h['name']}. Ek naam jo har Hindustani ko yaad hona chahiye."},
             {"beat": "place", "text": f"{h['date']}, {h['place']}. {h['conflict']}."}]
    for i, (fact, kind) in enumerate(zip(h["facts"], h["fact_kind"])):
        if kind == "sacrifice" and h["fact_kind"][i - 1] != "sacrifice":
            lines.append({"beat": "bridge", "text": "Aur phir aaya woh pal." if h["posthumous"] else "Lekin is jeet ki keemat bhari thi."})
        lines.append({"beat": "fact", "fact": i, "text": fact})
        for k, sg in enumerate(h["signature"]):
            if sig_after(h, sg) == i:
                lines.append({"beat": "signature", "sig": k, "text": sig_line(h, k)})
    lines.append({"beat": "award", "text": f"Is adamya saahas ke liye unhe {h['award']} se sammanit kiya gaya{', maranoparant' if h['posthumous'] else ''}."})
    lines.append({"beat": "cta", "text": "Aise veeron ki sachchi kahaniyon ke liye follow kijiye SSB Connect. Jai Hind!"})
    return lines


SCRIPT_PROMPT = """You write the voiceover for a 90-120 second Instagram/YouTube reel telling the TRUE story of an Indian
gallantry award recipient, for the page SSB Connect. The viewer must come away knowing who this man was, what was at
stake, exactly what he did, what it cost him, and what his sacrifice saved. Do not skim the surface: tell it like a
senior telling a young cadet the story late at night, slowly and with respect, building to the sacrifice.

Language: warm, serious, conversational Hinglish in Roman script (Hindi flow, military terms in English).
16-26 lines, each 6-20 words, about 220-300 words in total.

STORY (numbered sentences, in five parts):
{facts}

SIGNATURE LINES (the most important moments of the reel; his own recorded words, or his regiment's war cry):
{signatures}

RULES:
- Use ONLY the story sentences above. Do not add any number, name, place, date, weapon, quote, feeling he "must have
  felt", or detail that is not in them. No exaggeration, no invented dialogue.
- Retell EVERY numbered sentence, in order. A long sentence may take two lines.
- Words he actually said (in quotes above) stay in their original words, inside double quotes.
- Every SIGNATURE LINE appears exactly once as its own "signature" line, right after the story sentence named
  for it, with the words exactly as given inside double quotes (do not translate them). Introduce it in a few words
  ("Radio par unki awaaz goonji:", "Unke aakhri shabd the:", "Unki regiment ka war cry:"), then the line itself.
- Never mock or insult anyone. No em-dashes.

Each line has a "beat":
- "intro": the first line, a hook that makes people stay (drawn only from the story, e.g. his age and what he faced)
- "place": when and where, and the war or operation
- "fact": retells one numbered sentence; give its number in "fact"
- "signature": one SIGNATURE LINE; give its number in "sig"
- "bridge": at most 3 short lines with no new facts and no numbers, to build tension before the sacrifice
  (e.g. "Aur phir aaya woh pal...")
- "award": the award   - "cta": the last line: follow SSB Connect for more true stories, end with Jai Hind
On "fact" lines also give "action": what the cartoon soldier does on screen, one of
march, climb, crawl, charge, fire, defend, grenade, wounded, rescue, tanks, jet, salute (salute only for his death).

Also write an Instagram caption in Hinglish (under 1,800 characters): a hook line in caps, a line starting with 📍 and
the place, then the story in 6-10 short lines covering who he was, the odds, what he did and his sacrifice, his
signature line(s) in double quotes, the line
"Source: {source_label}", the line "Follow @ssb.connect for daily SSB prep & defence updates.", then 6-8 hashtags.

Return ONLY JSON: {{"lines":[{{"beat":"intro","text":"..."}},{{"beat":"fact","fact":0,"action":"march","text":"..."}},{{"beat":"signature","sig":0,"text":"..."}}],"caption":"..."}}

Name: {name} | Rank: {rank} | Unit: {unit} | Award: {award}{posthumous}
Date: {date} | Conflict: {conflict} | Place: {place}"""


def _numbers(s):
    return set(re.findall(r"\d+", str(s).replace(",", "")))


def _quotes(s):
    return [q.strip() for q in re.findall(r'"([^"]{8,})"', str(s))]


def _norm(s):
    return re.sub(r"[^a-z0-9 ]+", "", str(s).lower().replace("\u2019", "'"))


def validate_lines(lines, h):
    if not isinstance(lines, list) or not 10 <= len(lines) <= 32:
        return None
    story = " ".join(h["facts"] + [sg["text"] for sg in h["signature"]])
    allowed = _numbers(" ".join([h["date"], h["unit"], h["place"], h["conflict"], h["name"], story]))
    out, seen, bridges = [], [], 0
    for l in lines:
        if not isinstance(l, dict) or l.get("beat") not in BEATS or not str(l.get("text", "")).strip():
            return None
        text = str(l["text"]).strip()
        if not _numbers(text) <= (set() if l["beat"] == "bridge" else allowed):
            print(f"  Hero script: number not in the story ({text}): using the template script")
            return None
        if any(_norm(q) not in _norm(story) for q in _quotes(text)):
            print(f"  Hero script: quote not in the story ({text}): using the template script")
            return None
        o = {"beat": l["beat"], "text": text}
        if l.get("action") in ACTIONS:
            o["action"] = l["action"]
        if l["beat"] == "bridge":
            bridges += 1
        if l["beat"] == "signature":
            try:
                o["sig"] = int(l.get("sig"))
                assert 0 <= o["sig"] < len(h["signature"]) and _norm(h["signature"][o["sig"]]["text"]) in _norm(text)
            except Exception:
                print(f"  Hero script: signature line wrong ({text}): using the template script")
                return None
        if l["beat"] == "fact":
            try:
                o["fact"] = int(l.get("fact"))
                assert 0 <= o["fact"] < len(h["facts"])
            except Exception:
                return None
            seen.append(o["fact"])
        out.append(o)
    if out[0]["beat"] != "intro" or out[-1]["beat"] != "cta" or bridges > 3:
        return None
    sigs = sorted(o["sig"] for o in out if o["beat"] == "signature")
    if sigs != list(range(len(h["signature"]))):
        print("  Hero script: a signature line is missing or repeated: using the template script")
        return None
    if sorted(set(seen)) != list(range(len(h["facts"]))) or seen != sorted(seen):
        print("  Hero script: story sentences missing or out of order: using the template script")
        return None
    words = sum(len(o["text"].split()) for o in out)
    if not 120 <= words <= 430:
        print(f"  Hero script: {words} words: using the template script")
        return None
    return out


def template_caption(h):
    st = h["story"]
    tags = "#IndianArmy #Bravehearts #" + re.sub(r"\W", "", h["award"].title()) + " #JaiHind #SSBConnect #IndianHeroes #NeverForget"
    head = (f"🇮🇳 {h['name'].upper()}: {h['award'].upper()}{' (POSTHUMOUS)' if h['posthumous'] else ''}\n"
            f"📍 {h['place']}\n\n"
            + "".join(f'🗣️ "{sg["text"]}" ({sig_label(sg).title()}{": " + sg["meaning"] if sg.get("meaning") else ""})\n' for sg in h["signature"])
            + ("\n" if h["signature"] else ""))
    tail = (f"\n\nUnit: {h['unit']} | {h['date']} | {h['conflict']}\n\n"
            f"Source: {h['source_label']}\n\n"
            f"Follow @ssb.connect for daily SSB prep & defence updates.\n\n{tags}")
    parts = st["man"][:1] + st["stakes"][:1] + st["action"] + st["sacrifice"] + st["legacy"][:1]
    while True:  # Instagram allows 2,200 characters
        body = "\n\n".join(parts)
        if len(head + body + tail) <= 2150 or len(parts) <= 3:
            return head + body + tail
        acts = [i for i, p in enumerate(parts) if p in st["action"]]
        parts.pop(acts[-1] if len(acts) > 1 else 1)


PHOTO_DIR = os.path.join(ROOT, "assets", "hero_photos")


def hero_photo_path(h, download=True):
    """Local copy of the hero's photo (downloaded from Wikimedia Commons the first time), or None."""
    p = h.get("photo")
    if not p or os.environ.get("HERO_PHOTOS", "on").lower() in ("off", "0", "no", "false"):
        return None
    dst = os.path.join(PHOTO_DIR, h["id"] + ".jpg")
    if os.path.exists(dst) and os.path.getsize(dst) > 2000:
        return dst
    if not download:
        return None
    url = "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(p["file"].replace(" ", "_")) \
        + (f"?width={p['width']}" if p.get("width") else "")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "HeroReels/1.0 (educational short videos; python-urllib)"})
        with urllib.request.urlopen(req, timeout=40) as r:
            data = r.read()
        if not data.startswith(b"\xff\xd8"):
            raise ValueError("not a JPEG")
        os.makedirs(PHOTO_DIR, exist_ok=True)
        with open(dst, "wb") as f:
            f.write(data)
        return dst
    except Exception as e:
        print(f"  ⚠️ Photo of {h['name']} not downloaded ({e}): the reel keeps the cartoon opening")
        return None


def photo_credit(h):
    p = h.get("photo")
    return p["credit"] if p else ""


def build_hero_post(hero_id, num, make_call=None):
    """Returns (caption, card_data) for post `num`. make_call(system, user) -> text is the Gemini helper from
    generate_instagram_posts (None = template only)."""
    h = get_hero(hero_id)
    if not h:
        raise ValueError(f"unknown hero {hero_id}")
    lines, caption = None, None
    if make_call:
        prompt = SCRIPT_PROMPT.format(
            source_label=h["source_label"], name=h["name"], rank=h["rank"], unit=h["unit"], award=h["award"],
            posthumous=" (posthumous)" if h["posthumous"] else " (he survived)", date=h["date"], conflict=h["conflict"], place=h["place"],
            facts="\n".join(f"{i}. [{k}] {f}" for i, (f, k) in enumerate(zip(h["facts"], h["fact_kind"]))),
            signatures="\n".join(f'S{k} ({sig_label(sg).lower()}, after sentence {sig_after(h, sg)}): "{sg["text"]}"'
                                  + (f' (meaning: {sg["meaning"]})' if sg.get("meaning") else "") for k, sg in enumerate(h["signature"])) or "(none)")
        try:
            try:
                resp = make_call("You write factual, respectful military history scripts. Output JSON only.", prompt, 8000)
            except TypeError:
                resp = make_call("You write factual, respectful military history scripts. Output JSON only.", prompt)
            if resp:
                data = json.loads(resp[resp.find("{"): resp.rfind("}") + 1])
                lines = validate_lines(data.get("lines"), h)
                cap = str(data.get("caption") or "")
                if lines and "Source:" in cap and len(cap) <= 2150 and all(_norm(sg["text"]) in _norm(cap) for sg in h["signature"]) \
                        and not (_numbers(cap) - _numbers(template_caption(h) + " ".join(h["facts"]))) \
                        and all(_norm(q) in _norm(" ".join(h["facts"] + [sg["text"] for sg in h["signature"]])) for q in _quotes(cap)):
                    caption = cap
        except Exception as e:
            print(f"  Hero script via Gemini failed: {e}")
    lines = lines or template_lines(h)
    caption = caption or template_caption(h)
    if "@ssb.connect" not in caption:
        caption += "\n\nFollow @ssb.connect for daily SSB prep & defence updates."
    if h.get("photo") and photo_credit(h) not in caption:  # credit the photo under the source line (the video shows it too)
        cl = caption.split("\n")
        at = next((i + 1 for i, x in enumerate(cl) if x.startswith("Source:")), len(cl))
        with_credit = "\n".join(cl[:at] + ["📷 " + photo_credit(h)] + cl[at:])
        if len(with_credit) <= 2200:
            caption = with_credit
    card = {
        "card_type": "HeroCard",
        "badge": "BRAVEHEART",
        "hero_id": h["id"],
        "headline": f"{h['name']}: {h['award']}".upper(),
        "highlight_phrases": [h["award"].upper()],
        "spoken_script": " ".join(l["text"] for l in lines),
        "hero_lines": lines,
        "topic": h["name"],
        "image_source": f"Source: {h['source_label']} | @ssb.connect",
        "source_url": h["source"],
        "background_image": "./assets/defence_soldiers.png",
    }
    return caption, card


ACTIONS = ["march", "climb", "crawl", "charge", "fire", "defend", "grenade", "wounded", "rescue", "tanks", "jet", "salute"]
ACTION_RULES = [
    (r"grenade|lobbed|hurled", "grenade"), (r"\bclimb|cliff|scal", "climb"), (r"remains|never been found", "salute"), (r"\btanks?\b|armour|armored|armoured", "tanks"),
    (r"air base|aircraft|jets?\b|raid|took off", "jet"), (r"carried|evacuat|got him out|rescue|saved", "rescue"), (r"crawl", "crawl"),
    (r"killed|died|lost their lives|last breath|succumbed", "salute"), (r"wounded|injur|shot|hit by|bullets|hit in", "wounded"),
    (r"repelled|beat back|held|defend|counter-attack|outnumbered|surrounded", "defend"), (r"charg|assault|attack|captur|\bled\b|against", "charge"),
    (r"machine.gun|fire|fought|firing", "fire"),
]


def action_for(text):
    t = str(text).lower()
    return next((a for rx, a in ACTION_RULES if re.search(rx, t)), "march")


def setting_for(h):
    p = (h["place"] + " " + h["conflict"]).lower()
    if re.search(r"mumbai|hotel|house|kabul|elisabethville", p):
        return "city"
    if re.search(r"air base", p):
        return "airbase"
    if re.search(r"sri lanka|forest|jungle|bangla|gangasagar", p):
        return "jungle"
    if re.search(r"1965|basantar|shakargarh|sialkot|khem karan|asal uttar|jarpal", p):
        return "plains"
    return "mountain"


STAKES_ACTIONS = {"march", "tanks", "jet", "defend", "climb"}
VARY = {"rescue": "fire", "climb": "charge", "jet": "march", "tanks": "fire", "charge": "fire", "fire": "charge",
        "defend": "fire", "march": "charge", "grenade": "charge", "crawl": "charge", "wounded": "fire"}


def hero_scene_lines(card):
    """Script lines + scenes for faceless_reel (format 'hero'). A new picture starts with each story part and with
    each action sentence; every line puts its own words in the strip at the top, like subtitles."""
    h = get_hero(card.get("hero_id"))
    if not h:
        return None
    lines = card.get("hero_lines") or template_lines(h)
    if any(l.get("beat") == "fact" and not 0 <= int(l.get("fact", -1)) < len(h["facts"]) for l in lines):
        lines = template_lines(h)  # the story changed since this card was written
    setting = setting_for(h)
    masked = bool(re.search(r"terror|insurgen|militant|ambush", h["conflict"] + " " + " ".join(h["facts"]), re.I))
    last_sac = max((i for i, k in enumerate(h["fact_kind"]) if k == "sacrifice"), default=-1)
    out, prev_fact, prev_act = [], None, None
    photo = hero_photo_path(h)
    pmeta = h.get("photo") or {}

    def photo_scene(mode):
        return {"type": "photo", "mode": mode, "src": f"photo/{h['id']}.jpg", "file": photo, "kind": pmeta.get("kind", "portrait"),
                "name": h["name"], "unit": h["unit"], "award": h["award"], "posthumous": h["posthumous"], "date": h["date"],
                "conflict": h["conflict"], "caption": pmeta.get("caption", ""), "credit": pmeta.get("credit", "")}

    def story(text, act, **kw):
        return {"type": "story", "setting": kw.pop("setting", setting), "action": act, "night": setting != "plains", "text": text,
                "civilians": bool(re.search(r"hostage|civilian|guests|colleague", text, re.I)), "masked": masked, **kw}

    for l in lines:
        b, sc, strip = l["beat"], None, None
        if b == "intro":
            if photo and pmeta.get("kind") == "portrait":  # open on the real man
                sc = photo_scene("open")
            else:
                sc = {"type": "hero", "name": h["name"], "unit": h["unit"], "date": h["date"]}
        elif b == "place":
            if h.get("lon") is not None:
                sc = {"type": "map", "pins": [{"name": h["place"].split(",")[0][:22], "lon": h["lon"], "lat": h["lat"], "kind": "site"}],
                      "zoom": 3.0 if 66 <= h["lon"] <= 98 and 6 <= h["lat"] <= 37 else 1.0, "highlight": ["IND"]}
            else:
                sc = {"type": "fact", "label": h["date"], "text": f"{h['conflict']}. {h['place']}.", "motif": "radar"}
        elif b == "bridge":
            strip = l["text"]  # same picture, new words
        elif b == "signature":
            k = int(l.get("sig", 0))
            if 0 <= k < len(h["signature"]):
                sg = h["signature"][k]
                sc = {"type": "signature", "kind": sg["kind"], "text": sg["text"], "label": sig_label(sg), "meaning": sg.get("meaning", ""),
                      "who": h["name"] if sg["kind"] in SIG_LABEL else ""}
        elif b == "fact":
            i = int(l.get("fact", 0)); kind = h["fact_kind"][i]; fact = h["facts"][i]
            prev_kind = h["fact_kind"][prev_fact] if prev_fact is not None else None
            same_fact = i == prev_fact
            strip = l["text"]
            if same_fact:
                pass  # second line on the same sentence: keep the picture
            elif kind == "man":
                if prev_kind != "man":
                    sc = story(fact, "march", setting="parade", night=False)
            elif kind == "stakes":
                if prev_kind != "stakes":
                    act = l.get("action") if l.get("action") in STAKES_ACTIONS else action_for(fact)
                    act = act if act in STAKES_ACTIONS else "march"
                    sc = story(fact, "defend" if act == prev_act else act)
            elif kind == "action":
                act = l.get("action") if l.get("action") in ACTIONS else action_for(fact)
                if act == "salute":
                    act = "wounded" if re.search(r"wound|hit|shot", fact, re.I) else "fire"
                if act == prev_act:
                    act = VARY.get(act, "charge")
                sc = story(fact, act)
            elif kind == "sacrifice":
                if h["posthumous"] and i == last_sac and prev_act != "salute":
                    sc = story(fact, "salute", mood="sacrifice")
                elif prev_kind != "sacrifice":
                    if h["posthumous"] or re.search(r"wound|hit by|shot|bullet", fact, re.I):
                        act = "wounded"
                    else:  # he survived: show the effort, not a fall
                        act = action_for(fact)
                        act = act if act not in ("salute", "wounded") else "charge"
                    sc = story(fact, act, mood="sacrifice" if h["posthumous"] else "grit")
            elif kind == "legacy":
                if prev_kind != "legacy":
                    sc = {"type": "fact", "label": "AMAR RAHE" if h["posthumous"] else "VIRASAT", "text": fact, "motif": "ridge"}
                strip = None
            prev_fact = i
        elif b == "award":
            sc = {"type": "medal", "award": h["award"], "posthumous": h["posthumous"]}
        elif b == "cta":
            if photo:  # end on him again: this was a real man
                sc = {**photo_scene("reveal"), "handle": "@ssb.connect", "source": "Source: " + h["source_label"]}
            else:
                sc = {"type": "outro", "line": "Jai Hind", "handle": "@ssb.connect", "source": "Source: " + h["source_label"]}
        if sc and sc.get("type") == "story":
            prev_act = sc["action"]
        o = {"text": l["text"]}
        if sc:
            o["scene"] = sc
        if strip:
            o["strip"] = strip
        out.append(o)
    return out


if __name__ == "__main__":
    import sys
    if "--photos" in sys.argv:  # download every hero's photo into assets/hero_photos/
        for h in load_heroes():
            print(("✅ " if hero_photo_path(h) else "❌ ") + h["name"])
