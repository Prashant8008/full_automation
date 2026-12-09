"""
hero_stories.py
Bravery stories of Indian soldiers for the daily "Hero Story" reels.

hero_stories.json holds 30 gallantry award recipients (Param Vir Chakra / Ashoka Chakra) with facts condensed
from their Wikipedia articles, which quote the official award citations. Each fact can be checked at "source".
The reel and caption may only use those facts: Gemini rewrites them as a Hinglish story, and any line with a number
that is not in the facts is rejected (the template script is used instead).

hero-story-log.json records who was posted, so nobody repeats until the whole list has been used.
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
HEROES_PATH = os.path.join(ROOT, "hero_stories.json")
HERO_LOG_PATH = "hero-story-log.json"
BEATS = {"intro", "place", "fact", "award", "cta"}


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
    """Script written only from the stored facts. Hinglish frame, English facts."""
    lines = [{"beat": "intro", "text": f"Yeh kahani hai {h['name']} ki, {h['unit']}."},
             {"beat": "place", "text": f"{h['date']}, {h['place']}. {h['conflict']}."}]
    for i, fact in enumerate(h["facts"]):
        lines.append({"beat": "fact", "fact": i, "text": fact})
    lines.append({"beat": "award", "text": f"Is adamya saahas ke liye unhe {h['award']} se sammanit kiya gaya{', maranoparant' if h['posthumous'] else ''}."})
    lines.append({"beat": "cta", "text": "Aise veeron ki sachchi kahaniyon ke liye follow kijiye SSB Connect. Jai Hind!"})
    return lines


SCRIPT_PROMPT = """You write the voiceover for a 35-45 second Instagram reel telling the TRUE story of an Indian gallantry
award recipient, for the page SSB Connect. Language: warm, respectful, conversational Hinglish in Roman script
(Hindi flow, military terms in English), like a senior telling a cadet the story. 7-10 lines, each 6-16 words.

STRICT RULES: use ONLY the facts below. Do not add any number, name, place, date, quote, weapon or detail that is not
in the facts. No exaggeration, no invented dialogue. Never mock or insult anyone.

Each line has a "beat":
- "intro" (first line: who he was)  - "place" (when/where, the conflict)  - "fact" (one fact, give its index in "fact")
- "award" (the award)  - "cta" (last line: follow SSB Connect, end with Jai Hind)
On "fact" lines also give "action": what the cartoon soldier does on screen, one of
march, climb, crawl, charge, fire, defend, grenade, wounded, rescue, tanks, jet, salute (salute for a death).
Use every fact in order, one or two lines per fact.

Also write an Instagram caption in Hinglish: hook line in caps, a line starting with 📍 and the place, 3-5 short lines
of the story, the line "Source: {source_label}", the line "Follow @ssb.connect for daily SSB prep & defence updates.",
then 6-8 hashtags. No em-dashes.

Return ONLY JSON: {{"lines":[{{"beat":"intro","text":"..."}},{{"beat":"fact","fact":0,"text":"..."}}],"caption":"..."}}

FACTS:
Name: {name}
Rank: {rank}
Unit: {unit}
Award: {award}{posthumous}
Date: {date}
Conflict: {conflict}
Place: {place}
{facts}"""


def _numbers(s):
    return set(re.findall(r"\d+", str(s).replace(",", "")))


def validate_lines(lines, h):
    if not isinstance(lines, list) or not 5 <= len(lines) <= 14:
        return None
    allowed = _numbers(" ".join([h["date"], h["unit"], h["place"], h["conflict"], h["name"]] + h["facts"]))
    out = []
    for l in lines:
        if not isinstance(l, dict) or l.get("beat") not in BEATS or not str(l.get("text", "")).strip():
            return None
        if not _numbers(l["text"]) <= allowed:
            print(f"  Hero script: number not in the facts ({l['text']}): using the template script")
            return None
        o = {"beat": l["beat"], "text": str(l["text"]).strip()}
        if l.get("action") in ACTIONS:
            o["action"] = l["action"]
        if l["beat"] == "fact":
            try:
                o["fact"] = int(l.get("fact"))
                assert 0 <= o["fact"] < len(h["facts"])
            except Exception:
                return None
        out.append(o)
    if out[0]["beat"] != "intro" or out[-1]["beat"] != "cta":
        return None
    return out


def template_caption(h):
    tags = "#IndianArmy #Bravehearts #" + re.sub(r"\W", "", h["award"].title()) + " #JaiHind #SSBConnect #IndianHeroes #NeverForget"
    return (f"🇮🇳 {h['name'].upper()}: {h['award'].upper()}{' (POSTHUMOUS)' if h['posthumous'] else ''}\n"
            f"📍 {h['place']}\n\n"
            + "\n".join("• " + f for f in h["facts"]) +
            f"\n\nUnit: {h['unit']} | {h['date']} | {h['conflict']}\n\n"
            f"Source: {h['source_label']}\n\n"
            f"Follow @ssb.connect for daily SSB prep & defence updates.\n\n{tags}")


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
            posthumous=" (posthumous)" if h["posthumous"] else "", date=h["date"], conflict=h["conflict"], place=h["place"],
            facts="\n".join(f"Fact {i}: {f}" for i, f in enumerate(h["facts"])))
        try:
            resp = make_call("You write factual, respectful military history scripts. Output JSON only.", prompt)
            if resp:
                data = json.loads(resp[resp.find("{"): resp.rfind("}") + 1])
                lines = validate_lines(data.get("lines"), h)
                cap = str(data.get("caption") or "")
                if lines and "Source:" in cap and not (_numbers(cap) - _numbers(template_caption(h))):
                    caption = cap
        except Exception as e:
            print(f"  Hero script via Gemini failed: {e}")
    lines = lines or template_lines(h)
    caption = caption or template_caption(h)
    if "@ssb.connect" not in caption:
        caption += "\n\nFollow @ssb.connect for daily SSB prep & defence updates."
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


def hero_scene_lines(card):
    """Script lines + scenes for faceless_reel (format 'hero')."""
    h = get_hero(card.get("hero_id"))
    if not h:
        return None
    out, map_shown = [], False
    for l in card.get("hero_lines") or template_lines(h):
        b, sc = l["beat"], None
        if b == "intro":
            sc = {"type": "hero", "name": h["name"], "unit": h["unit"], "date": h["date"]}
        elif b == "place":
            if h.get("lon") is not None:
                sc = {"type": "map", "pins": [{"name": h["place"].split(",")[0][:22], "lon": h["lon"], "lat": h["lat"], "kind": "site"}],
                      "zoom": 3.0 if 66 <= h["lon"] <= 98 and 6 <= h["lat"] <= 37 else 1.0, "highlight": ["IND"]}
                map_shown = True
            else:
                sc = {"type": "fact", "label": h["date"], "text": f"{h['conflict']}. {h['place']}.", "motif": "radar"}
        elif b == "fact":
            i = l.get("fact", 0)
            act = l.get("action") if l.get("action") in ACTIONS else action_for(h["facts"][i])
            prev = next((o["scene"].get("action") for o in reversed(out) if o.get("scene")), None)
            if act == prev and act != "salute":  # vary the picture between consecutive facts
                act = {"rescue": "fire", "climb": "charge", "jet": "march", "tanks": "fire", "charge": "fire", "fire": "charge", "defend": "fire", "march": "charge"}.get(act, "march")
            sc = {"type": "story", "setting": setting_for(h), "action": act, "night": setting_for(h) != "plains", "text": h["facts"][i],
                  "civilians": bool(re.search(r"hostage|civilian|passenger|colleague", h["facts"][i], re.I)), "masked": bool(re.search(r"terror|insurgen|attack|militant", h["conflict"] + " " + " ".join(h["facts"]), re.I))}
            if out and out[-1].get("scene", {}).get("text") == sc["text"]:
                sc = None  # second line on the same fact: keep it on screen
        elif b == "award":
            sc = {"type": "medal", "award": h["award"], "posthumous": h["posthumous"]}
        elif b == "cta":
            sc = {"type": "outro", "line": "Jai Hind", "handle": "@ssb.connect", "source": "Source: " + h["source_label"]}
        o = {"text": l["text"]}
        if sc:
            o["scene"] = sc
        out.append(o)
    return out
