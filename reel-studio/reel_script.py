"""Writes the spoken script, the scenes and the caption for each reel. English only, short, and made to be answered:
hook -> facts -> quiz with a countdown -> answer -> why it matters -> one question for the comments.

Every number, and every quiz answer, must be in the source text: a script that adds its own is sent back once, then replaced
by a plain one made from the source.
Each line: {"text": spoken words, "scene": picture (left out = keep the last one), "hold": seconds to think}."""
import html
import json
import os
import random
import re
import urllib.request

import gemini_api
from ssb_practice import ADVICE
from reel_voice import speakable

FOLLOW = "Follow @ssb.connect for daily SSB practice & defence updates."
HINGLISH = set("hai hain aap aapka aapke aapko kya kyun nahi nahin mein liye karein karna kijiye kiya gaya gaye raha rahe yeh woh ki ka ke ko se aur bhi hum humare desh dekhiye batayein ispar par toh hoga".split()) - {"par", "se", "ki"}
STALE = re.compile(r"\b(delve|game.?changer|groundbreaking|revolutionary|tapestry|testament to|in conclusion|stay tuned|without further ado)\b", re.I)
BADGES = ["DEFENCE NEWS", "GLOBAL DEFENCE", "SPACE WATCH", "BORDER WATCH", "TECH WATCH"]
AWARDS = ["Param Vir Chakra", "Ashoka Chakra", "Maha Vir Chakra", "Kirti Chakra"]


# ───────── checks ─────────
def english_only(text):
    words = re.findall(r"[^\W\d_]+", str(text).lower())
    return not re.search(r"[\u0900-\u0dff]", str(text)) and sum(w in HINGLISH for w in words) < 2


def numbers(text):
    return {n.strip(".").lstrip("0") or "0" for n in re.findall(r"\d[\d.]*", str(text).replace(",", ""))}


WORDS = dict(zip("two three four five six seven eight nine ten eleven twelve".split(), map(str, range(2, 13))))


def source_numbers(text):
    """Numbers in the source, also those written as words: "three attacks" allows "3 attacks"."""
    return numbers(text) | {WORDS[w] for w in re.findall(r"[a-z]+", str(text).lower()) if w in WORDS}


def grounded(value, source):
    """Every important word of `value` appears in the source."""
    have = set(re.findall(r"[a-z0-9]+", source.lower()))
    return all(w in have for w in re.findall(r"[a-z0-9]+", str(value).lower()) if w not in {"the", "of", "in", "and", "a", "an", "indian", "percent", "kilometres", "years"})


def article_text(url, limit=6000):
    """The article's own paragraphs: the RSS summary alone is too thin for an informative reel."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36"})
        with urllib.request.urlopen(req, timeout=20) as r:
            page = r.read(2_000_000).decode("utf-8", "ignore")
    except Exception as e:
        print(f"  Article page not read ({type(e).__name__}): using the feed's summary")
        return ""
    page = re.sub(r"(?is)<(script|style|noscript|aside|footer|nav|form)\b.*?</\1>", " ", page)
    paras = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", p))).strip() for p in re.findall(r"(?is)<p\b[^>]*>(.*?)</p>", page)]
    paras = [p for p in paras if len(p) > 60 and not re.search(r"cookie|subscribe|newsletter|all rights reserved|originally published|click here|whatsapp", p, re.I)]
    return "\n".join(dict.fromkeys(paras))[:limit]


# ───────── scenes ─────────
def clean_scene(v, source):
    """A usable scene, or None. Numbers that are not in the source never reach the screen."""
    if not isinstance(v, dict):
        return None
    from faceless_reel import PLACES
    t, ok = v.get("type"), lambda s: numbers(s) <= source_numbers(source) and english_only(s)
    short = lambda s, n: re.sub(r"\s+", " ", str(s or "")).strip()[:n]
    if t == "photo" and v.get("query"):
        label = short(v.get("label"), 34)
        return {"type": "photo", "query": short(v["query"], 60), "label": label if ok(label) else ""}
    if t == "map":
        pins = []
        for p in v.get("pins") or []:
            try:
                name = short(p["name"], 22)
                lon, lat = PLACES.get(name.lower()) or (float(p["lon"]), float(p["lat"]))
                if 20 <= lon <= 140 and -25 <= lat <= 55:
                    pins.append({"name": name, "lon": lon, "lat": lat, "kind": p.get("kind") if p.get("kind") in ("friend", "threat", "site") else "site"})
            except (KeyError, TypeError, ValueError):
                continue
        if pins:
            from faceless_reel import _zoom_for
            codes = [c for c in v.get("highlight") or ["IND"] if re.fullmatch(r"[A-Z]{3}", str(c))]
            return {"type": "map", "pins": pins[:4], "zoom": _zoom_for(pins[:4]), "highlight": codes[:3] or ["IND"],
                    "arrows": [a for a in v.get("arrows") or [] if isinstance(a, list) and len(a) == 2][:3]}
    if t == "stat" and numbers(v.get("value")) and ok(v.get("value")) and ok(v.get("label")):
        return {"type": "stat", "value": short(v["value"], 16).upper(), "label": short(v.get("label"), 60)}
    if t == "timeline":
        items = [[short(a, 12), short(b, 44)] for a, b in (i for i in v.get("items") or [] if isinstance(i, list) and len(i) == 2) if ok(a) and ok(b)]
        if len(items) >= 2:
            return {"type": "timeline", "title": short(v.get("title"), 30), "items": items[:4]}
    if t == "hardware":
        specs = [[short(a, 16), short(b, 18)] for a, b in (i for i in v.get("specs") or [] if isinstance(i, list) and len(i) == 2) if ok(b)]
        return {"type": "hardware", "kind": "drone" if v.get("kind") == "jet" and re.search(r"drone|unmanned|uav", source.split("\n")[0], re.I) else v.get("kind"), "name": short(v.get("name"), 24), "specs": specs[:3]}
    if t == "points":
        items = [short(i, 60) for i in v.get("items") or [] if ok(i)]
        if len(items) >= 2:
            return {"type": "points", "title": short(v.get("title"), 30), "items": items[:3]}
    return None


def quiz_lines(question, options, answer, reveal, hold=2.6, shown=None):
    sc = {"type": "quiz", "question": shown or question, "options": options, "answer": answer}
    return [{"text": question, "scene": sc, "hold": hold}, {"text": reveal}]


def ask_line(text, choices=None):
    return {"text": text, "scene": {"type": "ask", "question": text, "choices": (choices or [])[:2], "handle": "@ssb.connect"}}


VISUALS = """"visual" is what the viewer sees during that line. Use a different one for each line, with at least 3 real photos (ships, aircraft, vehicles, places, parades; a person only if they are the subject, searched by full name):
- {"type":"photo","query":"2-4 words naming ONE concrete real thing likely to have a photo on Wikimedia Commons (INS Vikrant, HAL Tejas, Pinaka rocket launcher, Srinagar Dal Lake, Indian Army parade)","label":"max 4 words"}
- {"type":"map","pins":[{"name":"SRINAGAR","lon":74.8,"lat":34.08,"kind":"friend|threat|site"}],"arrows":[["FROM PIN","TO PIN"]],"highlight":["IND"]}
- {"type":"stat","value":"39 YEARS","label":"what the number means"}   (only if that line says the number)
- {"type":"timeline","title":"max 4 words","items":[["1987","Joined the Rajputana Rifles"],["2022","Led the Chinar Corps"]]}   (2-4 dated steps)
- {"type":"hardware","kind":"jet|missile|ship|submarine|tank|drone|radar|satellite|helicopter","name":"...","specs":[["RANGE","290 KM"]]}   (only if the weapon itself is the story)"""

RULES = """LANGUAGE: English only. Simple, natural Indian English that a 17-year-old NDA aspirant follows at first hearing. No Hindi words, no Hinglish.
VOICE: you are talking to one friend. Contractions, short sentences, strong verbs, varied rhythm. Say "you". No newsreader phrases ("In a significant development"), no cliches, no flattery, no hype words.
TRUTH: use only facts from the source. Never add a number, name, date, place, quote or cause that is not there. Write numbers as digits.
STAGE: say exactly how far things are. Planned, being built, tested, ordered and in service are different: never say "built", "has" or "inducted" if the source says it is still planned, in development or being tested.
Spell ranks in full (Lieutenant General). Explain any short form the first time in three or four words."""

NEWS_PROMPT = """Write a 30-40 second Instagram reel about this defence news for @ssb.connect, an Indian page for SSB, NDA, CDS and AFCAT aspirants.

{rules}

STRUCTURE (70 to 92 spoken words in all, quiz and last question included):
1. "hook": max 12 words. A question to the viewer or the single most surprising true fact. Name the subject. It must make a stranger stop scrolling, and the story must really answer it.
   Good: "In 1987 he joined as a young officer. This week, he took the uniform off." / "One Indian ship can now hide 24 missiles. Where?" / "Why did the Army just buy 500 robots?"
   Bad: "Did you know a top General retired?" / "Big news for the Indian Army!"
2. "story": 3 or 4 lines, max 17 words each. Who, what, where, and the one detail most people don't know. Each line adds something new. Then the consequence.
3. "quiz": one question whose answer IS STATED IN THE SOURCE and that is worth knowing (not already given away in the hook or story). 3 short options, only one right. "reveal" says the answer and one extra fact about it, max 16 words.
4. "why": one line, max 15 words: why this matters to India, as the source explains it.
5. "ask": max 13 words. A specific question people want to answer, with two choices or a one-word answer. An opinion, not another quiz. Never "What do you think?".
"hook_title": the hook as max 6 words for the screen. "ask_choices": the two choices, max 3 words each, or [].
Give news only: no advice, no tips, nothing about how to use it in an interview, a lecturette or an exam.

{visuals}

"caption": Instagram caption in English. First line: hook in capitals. If the source names a place: a line "📍 place". Then 3-4 short lines with the facts, each on its own line, a blank line, the quiz question without its answer and "Comment your answer before it is revealed 👇", a blank line, 5-7 relevant hashtags. No dashes as punctuation. Don't name the website.
{avoid}
Return only JSON:
{{"headline":"max 11 words","badge":"one of {badges}","topic":"2-4 words","highlight_phrases":["1-2 phrases copied from the headline"],"hook_title":"...","hook":{{"text":"...","visual":{{}}}},"story":[{{"text":"...","visual":{{}}}}],"quiz":{{"question":"...","options":["...","...","..."],"answer":0,"reveal":"..."}},"why":{{"text":"...","visual":{{}}}},"ask":"...","ask_choices":["...","..."],"caption":"..."}}

SOURCE
Title: {title}
Date: {date}
{body}"""


def check_news(d, source):
    """List of problems with Gemini's script (empty = good)."""
    bad = []
    try:
        lines = [d["hook"]["text"], *[s["text"] for s in d["story"]], d["quiz"]["question"], d["quiz"]["reveal"], d["why"]["text"], d["ask"]]
        opts, ans = d["quiz"]["options"], d["quiz"]["answer"]
    except (KeyError, TypeError):
        return ["a required field is missing"]
    spoken = " ".join(map(str, lines))
    n = len(spoken.split())
    if not 58 <= n <= 104:
        bad.append(f"it has {n} spoken words: write 70 to 92")
    if not 2 <= len(d["story"]) <= 5:
        bad.append("story needs 3 or 4 lines")
    if len(str(d["hook"]["text"]).split()) > 14 or re.match(r"did you know", str(d["hook"]["text"]), re.I):
        bad.append("the hook must be 12 words or fewer and not start with 'Did you know'")
    extra = numbers(spoken + " " + str(d.get("headline"))) - source_numbers(source)
    if extra:
        bad.append(f"these numbers are not in the source: {', '.join(sorted(extra))}")
    if not english_only(spoken) or not english_only(d.get("caption", "")):
        bad.append("it contains Hindi or Hinglish words: English only")
    if ADVICE.search(spoken + " " + str(d.get("caption"))) or re.search(r"\b(aspirants?|your (?:ssb|interview|exam)|group discussion)\b", spoken, re.I):
        bad.append("no advice, tips or interview talk: only the news and why it matters")
    if STALE.search(spoken):
        bad.append(f"remove the cliche '{STALE.search(spoken).group(0)}'")
    if not (isinstance(opts, list) and len(opts) == 3 and len({str(o).strip().lower() for o in opts}) == 3 and isinstance(ans, int) and 0 <= ans < 3):
        bad.append("quiz needs 3 different options and the index of the right one")
    else:
        if not grounded(opts[ans], source):
            bad.append("the quiz answer is not stated in the source: ask something the source answers")
        said = " ".join([d["hook"]["text"], *[s["text"] for s in d["story"]]]).lower()
        if str(opts[ans]).lower() in said:
            bad.append("the story already says the quiz answer: leave it for the reveal")
        if str(opts[ans]).split()[0].lower() not in str(d["quiz"]["reveal"]).lower():
            bad.append("reveal must say the right answer")
    return bad


def without_added_facts(d, source, ask):
    """A second look: sentences that claim something the source doesn't say are corrected, word for word."""
    said = {k: d.get(k) for k in ("hook", "hook_title", "intro", "life", "story", "legacy", "quiz", "why", "caption") if d.get(k)}
    r = ask("You are the fact checker of a defence page. SOURCE is all we know. Find sentences in SCRIPT that would give a viewer a false or unsupported FACT: an added detail, number, place, cause, "
            "'first ever', 'massive', 'secret', a wrong order of events, a wrong quiz answer, or something called built, finished or in service when the source says it is planned, in development or being tested. Do NOT list: questions, rewording, present tense or 'you' used for storytelling, opinions, "
            'wrong quiz options, hashtags. Usually there are none. Answer only JSON: {"errors":[{"sentence":"copied exactly from SCRIPT","fix":"the same sentence, same length, with only supported facts"}]}'
            f"\n\nSOURCE\n{source}\n\nSCRIPT\n{json.dumps(said, ensure_ascii=False)}", as_json=True)
    errors = r.get("errors") if isinstance(r, dict) else None
    if errors is None:
        print("  Fact check not available: relying on the number and answer checks")
        return d

    def swap(x, old, new):
        if isinstance(x, str):
            return x.replace(old, new)
        if isinstance(x, list):
            return [swap(i, old, new) for i in x]
        return {k: v if k == "quote" else swap(v, old, new) for k, v in x.items()} if isinstance(x, dict) else x
    for e in errors:
        old, new = str(e.get("sentence", "")).strip(), str(e.get("fix", "")).strip()
        if old and new and old != new:
            print(f"  Fact check: '{old[:90]}' -> '{new[:90]}'")
            d = swap(d, old, new)
    return d


def draft(prompt, check, source, ask, checker, repair=None):
    """Up to three tries for a script that passes `check`; what went wrong is sent back each time. From the second try on, `repair` may save the script."""
    first = prompt
    for attempt in range(3):
        got = ask(prompt, as_json=True)
        if not got:
            return None
        bad = check(got) if isinstance(got, dict) else ["answer with one JSON object"]
        if bad and repair and attempt and isinstance(got, dict):
            mended = repair(got)
            if mended and not check(mended):
                got, bad = mended, []
        if not bad:
            fixed = without_added_facts(got, source, checker)
            bad = check(fixed)
            if not bad:
                return fixed
        print("  Script sent back: " + "; ".join(bad))
        prompt = first + "\n\nYour last script was rejected: " + "; ".join(bad) + ". Write a better one.\nLast script: " + json.dumps(got, ensure_ascii=False)[:6000]
    return None


def news_post(article, avoid="", ask=None):
    """(caption, card) for one news story."""
    ask, check = ask or gemini_api.write, ask or gemini_api.ask
    title, body = article.get("title", ""), article_text(article.get("url", "")) or article.get("description", "")
    source = f"{title}\n{article.get('description', '')}\n{body}\n{article.get('pubDate', '')}"
    prompt = NEWS_PROMPT.format(rules=RULES, visuals=VISUALS, badges=", ".join(BADGES), title=title, date=article.get("pubDate", ""), body=body, avoid=avoid)
    d = draft(prompt, lambda got: check_news(got, source), source, ask, check)
    base = {"card_type": "NewsCard", "image_source": f"Source: {article.get('source', 'News')} | @ssb.connect", "article_url": article.get("url", ""),
            "background_image": article.get("background_image", "")}
    if not d:
        return plain_news(article, body, base)
    q = d["quiz"]
    lines = [{"text": d["hook"]["text"], "scene": clean_scene(d["hook"].get("visual"), source)}]
    lines += [{"text": s["text"], "scene": clean_scene(s.get("visual"), source)} for s in d["story"]]
    lines += quiz_lines(q["question"], [str(o)[:34] for o in q["options"]], q["answer"], q["reveal"])
    lines += [{"text": d["why"]["text"], "scene": clean_scene(d["why"].get("visual"), source) or {"type": "title", "kicker": "WHY IT MATTERS", "title": d["why"]["text"]}},
              ask_line(d["ask"], [str(c)[:22] for c in d.get("ask_choices") or []])]
    for l in lines:  # a big number only while that number is being said
        sc = l.get("scene") or {}
        if sc.get("type") == "stat" and not numbers(sc["value"]) <= source_numbers(l["text"]):
            l["scene"] = {"type": "photo", "query": str(d.get("topic") or title)[:60], "label": ""}
    shot = next((i for i, l in enumerate(lines) if (l.get("scene") or {}).get("type") == "photo"), 0)
    if shot and (lines[0].get("scene") or {}).get("type") != "photo":  # a real picture stops the scroll better than a map or a chart
        lines[0]["scene"], lines[shot]["scene"] = {**lines[shot]["scene"], "label": ""}, lines[0]["scene"]
    badge = d.get("badge") if d.get("badge") in BADGES else BADGES[0]
    plain = str(d.get("headline") or title)
    card = {**base, "badge": badge, "youtube_title": title if plain.isupper() else plain, "headline": plain.upper()[:120], "highlight_phrases": [str(p).upper() for p in d.get("highlight_phrases") or []][:2],
            "topic": str(d.get("topic") or title)[:40], "hook": {"kicker": badge, "title": str(d.get("hook_title") or d["hook"]["text"])[:60]}}
    return finish(card, lines, d["caption"])


def plain_news(article, body, base):
    """No usable answer from Gemini: the story's own first sentences, in English, without a quiz."""
    title = re.sub(r"\s+", " ", article.get("title", "")).strip().rstrip(".")
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", body or article.get("description", ""))) if 6 <= len(s.split()) <= 24 and english_only(s) and s[-1:] in ".!" and not s.endswith("..") and "»" not in s]
    sents = [s for s in sents if s.lower().rstrip(".") != title.lower()][:3]
    lines = [{"text": title + ".", "scene": {"type": "photo", "query": "Indian Army parade", "label": ""}}]
    lines += [{"text": s, "scene": {"type": "title", "kicker": "THE FACTS", "title": s}} for s in sents]
    lines.append(ask_line("Is this good news for India? Comment yes or no.", ["Yes", "No"]))
    card = {**base, "badge": BADGES[0], "youtube_title": title, "headline": title.upper()[:120], "highlight_phrases": [], "topic": title[:40], "hook": {"kicker": BADGES[0], "title": " ".join(title.split()[:7])}}
    return finish(card, lines, f"{title.upper()}\n\n" + "\n".join(sents) + "\n\nIs this good news for India? Comment yes or no 👇\n\n#IndianDefence #DefenceNews #CurrentAffairs #SSBPrep #NDA #CDS")


AI_NOTE = "🤖 AI label: the voice and animation in this reel are made with AI."


def finish(card, lines, caption):
    out = []
    for l in lines:
        l = {**l, "text": speakable(l["text"])}
        if not l.get("scene"):
            l.pop("scene", None)
        out.append(l)
    card["reel_lines"] = out
    card["spoken_script"] = " ".join(l["text"] for l in out)
    caption = re.sub(r"\s*[—–]\s*", ", ", str(caption)).strip()
    tags = re.search(r"\n+(#\w+[\s#\w]*)$", caption)
    body = caption[: tags.start()].rstrip() if tags else caption
    if AI_NOTE not in body:
        body += "\n\n" + AI_NOTE
    if FOLLOW not in body:
        body += "\n\n" + FOLLOW
    return body + ("\n\n" + tags.group(1).strip() if tags else ""), card


# ───────── hero stories ─────────
HERO_PROMPT = """Write a 50-60 second Instagram reel telling the TRUE story of an Indian gallantry award recipient, for @ssb.connect. Viewers should learn details they never knew and see every moment acted out by cartoon soldiers.

{rules}
RESPECT: never "killed", "died" or "death" for an Indian soldier. Say "made the supreme sacrifice", "laid down his life" or "was martyred". Never mock anyone. No invented dialogue, thoughts or feelings. Don't count enemy dead: say what he did ("silenced the machine gun"). Use your own words, don't copy sentences from the source.

STRUCTURE (125 to 155 spoken words in all):
- "hook": max 13 words. Put the viewer in the soldier's place with a question built on the single most striking fact of HIS story: first the fact, then a short question. "hook_quote": the words in the source that prove that fact. The story must then show how that happened. Don't name the award.
- "intro": max 18 words, one full sentence: his name and unit, and where and when this happened ("In October 1962, Major ... of the ... held a post in ..."). Every line is a short spoken sentence, active and easy to say aloud. Don't begin more than three lines with "He".
- "life": one line, max 18 words, about where he came from and how he became a soldier. "steps": 2 to 4 dated steps of his life before the battle, each [year, max 6 words].
- "story": 5 to 7 lines, max 19 words each, in the order it happened: the danger, the task, what he did step by step, the turning point, how it ended. Spend most lines on the one action he is honoured for, up to its very last moment; earlier battles get one line at most. Concrete details: numbers, distances, hours, weapons, names of places. Each line adds something new and raises the tension.
- "legacy": one line, max 18 words: how he is remembered, or what followed (a place named after him, a record he still holds). Not a nickname, not something already told. Only from the source.
- "honour": max 14 words. What India gave him, without saying the award's name ("India honoured him with one of its highest gallantry awards.").
Never write the words "{award}" in any spoken line: a quiz asks for it at the end.
- "ask": max 13 words. One respectful question to the viewer; if it has two choices, both are admirable ("Courage or loyalty: which matters more?"). End with "Jai Hind!"
"hook_title": max 6 words for the screen. "ask_choices": two choices, max 3 words each, or [].

For "life", every story line and "legacy" give "quote": 6 to 25 words in a row copied EXACTLY, letter for letter, from the source that prove the line. A number in the line must be in its quote.
For every story line and "legacy" also give what is drawn:
- "action": the scene that shows exactly what this line says, one of: {actions}
- "then": a second action if the line has two moments (he climbs, then throws a grenade), else "". Don't use the same action twice in a row.
- "screen": max 4 words shown big ("SURROUNDED", "ONE MAN LEFT").
- "count": if the line says a striking number, {{"value":"8","label":"TANKS DESTROYED"}}, else null.
- "enemies": how many enemy tanks, jets, bunkers or men to draw if the source says it, else 0. "friends": the same for his own men.
- "night": true only if the source says night, dawn or dark. "weather": "snow", "rain", "dust" or "".

"tags": 6 hashtags.

Return only JSON: {{"hook":"...","hook_quote":"...","hook_title":"...","intro":"...","life":{{"text":"...","quote":"...","steps":[["1974","Born in ..."]]}},"story":[{{"text":"...","quote":"...","action":"climb","then":"grenade","screen":"...","count":null,"enemies":0,"friends":0,"night":false,"weather":""}}],"legacy":{{"text":"...","quote":"...","action":"memorial","screen":"..."}},"honour":"...","ask":"...","ask_choices":[],"tags":["#..."]}}

SOURCE
Name: {name}
Rank: {rank}
Unit: {unit}
Award: {award}{posthumous}
Date: {date}
Conflict: {conflict}
Place: {place}
{facts}

{article}"""


HERO_SCRIPTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "heroes", "scripts")


def hero_source(h, article=""):
    return " ".join([h["name"], h["rank"], h["unit"], h["date"], h["place"], h["conflict"], f"Awarded the {h['award']}{', posthumously' if h['posthumous'] else ''}.", *h["facts"], article])


def hero_details(h, limit=24000):
    """His Wikipedia article without the parts a story doesn't need."""
    from hero_stories import hero_article
    parts = re.split(r"\n(?=== [^=])", hero_article(h) or "")
    keep = [p for p in parts if not re.match(r"== (?:In popular|Popular|In the media|Portray|Film|See also|Notes|References|Footnotes|Bibliography|External|Further|Citations|Sources)", p)]
    text = re.sub(r"\n{2,}", "\n", "\n".join(keep)).strip()
    return text if len(text) <= limit else text[:limit - 6000] + "\n...\n" + text[-6000:]  # the end tells how he is remembered


def quoted(quote, source):
    """True if the quote really is in the source (small slips in spacing or one word are forgiven)."""
    w = lambda s: re.findall(r"[a-z0-9]+", str(s).lower())
    q, src = w(quote), " " + " ".join(w(source)) + " "
    if len(q) < 4:
        return False
    runs = [" " + " ".join(q[i:i + 3]) + " " for i in range(len(q) - 2)]
    return sum(r in src for r in runs) / len(runs) >= 0.75


COMMON = set("with that this from have been were their them then they would could your after before while when where which there still into over just only even same very more most some other about being under against army indian soldiers soldier".split())


def around(quote, source):
    """The quote with the sentences right before and after it."""
    i = source.find(str(quote).strip(" .\"'")[:40])
    return source[max(0, i - 160):i + len(quote) + 160] if i >= 0 else str(quote)


def backed(text, quote, near=""):
    """True if the quote is about the same thing: it has the line's numbers and at least two of its main words."""
    stems = lambda t: {w[:5] for w in re.findall(r"[a-z]{4,}", str(t).lower()) if w not in COMMON}
    return numbers(text) | ({WORDS[w] for w in re.findall(r"[a-z]+", str(text).lower()) if w in WORDS}) <= source_numbers(f"{quote} {near}") and len(stems(text) & stems(quote)) >= 2


def strange_names(text, source):
    """Names in the middle of a sentence that the source never mentions."""
    have = set(re.findall(r"[a-z]+", source.lower())) | {"india", "indian", "army", "jai", "hind", "i", "captain", "major", "lieutenant", "general", "colonel", "jawan"}
    return sorted({m for m in re.findall(r"(?<=[a-z,] )([A-Z][a-z]{2,})", str(text)) if m.lower() not in have and m.lower().rstrip("s") not in have})


def check_hero(d, h, source=None):
    source = source or hero_source(h)
    try:
        proven = [x for x in (d.get("life"), *d["story"], d.get("legacy")) if x]
        lines = [d["hook"], d["intro"], *[x["text"] for x in proven], d["honour"], d["ask"]]
        [x["quote"] for x in proven]
        facts = [*([] if d.get("plain_hook") else [(d["hook"], d["hook_quote"])]), *((x["text"], x["quote"]) for x in proven)]
    except (KeyError, TypeError):
        return ["a required field is missing"]
    spoken, bad = " ".join(map(str, lines)), []
    n = len(spoken.split())
    if not 100 <= n <= 178:
        bad.append(f"it has {n} spoken words: write 125 to 155")
    if not 4 <= len(d["story"]) <= 8:
        bad.append("story needs 5 to 7 lines")
    extra = numbers(spoken) - source_numbers(source)
    if extra:
        bad.append(f"these numbers are not in the source: {', '.join(sorted(extra))}")
    wrong = [str(t)[:60] for t, q in facts if not quoted(q, source)]
    if wrong:
        bad.append("these lines have a quote that is not in the source, copy it letter for letter or drop the line: " + " | ".join(wrong))
    loose = [str(t)[:60] for t, q in facts if quoted(q, source) and not backed(t, q, around(q, source))]
    if loose:
        bad.append("the quote of these lines doesn't prove them (another subject, or a number is missing in the quote); quote a better sentence or rewrite the line: " + " | ".join(loose))
    odd = strange_names(" ".join(lines), source)
    if odd:
        bad.append(f"these names are not in the source: {', '.join(odd)}")
    if not english_only(re.sub(r"Yeh Dil Maange More|Jai Hind", "", spoken, flags=re.I)):
        bad.append("English only, no Hindi")
    if re.search(r"\b(he|his) (was killed|died|death)\b", spoken, re.I):
        bad.append("use respectful words for his sacrifice")
    if re.search(KILL_COUNT, spoken, re.I):
        bad.append("don't say how many enemies he killed: say what he did")
    if len(str(d["intro"]).split(". ")) > 2 or not re.search(r"\b(was|were|is|held|led|fought|faced|served|stood|commanded|flew|took|went|joined|defended|\w+ed)\b", str(d["intro"])):
        bad.append("the intro must be one full sentence")
    if re.search(re.escape(h["award"]), spoken, re.I):
        bad.append("don't name the award: the quiz asks for it")
    if h["name"].split()[-1].lower() not in spoken.lower():
        bad.append("the intro must name him")
    if any(re.match(r"(you|your)\b", str(x["text"]), re.I) for x in proven):
        bad.append("tell the story about him: 'he', not 'you' (only the hook and the last question talk to the viewer)")
    return bad


KILL_COUNT = r"\bkill(?:ed|ing)? (?:\w+ )?(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b"


def without_weak_lines(d, source, h):
    """The same script without the story lines that the source doesn't prove, and with a plain hook if the hook isn't proven."""
    try:
        good = lambda t, q: quoted(q, source) and backed(t, q, around(q, source)) and not strange_names(t, source) and not re.search(KILL_COUNT, t, re.I)
        out = {**d, **{k: d.get(k) if d.get(k) and good(d[k]["text"], d[k]["quote"]) else None for k in ("life", "legacy")}, "story": [x for x in d["story"] if good(x["text"], x["quote"])]}
        if not good(d["hook"], d["hook_quote"]):
            out.update(hook=f"Do you know what {h['name']} did at {h['place'].split(',')[0]}?", hook_title="Do you know his story?", hook_quote="", plain_hook=True)
        return out
    except (KeyError, TypeError):
        return None


def hero_scene(x, h, source, prev):
    """The animation for one line: the writer's choice if it can be drawn, else one that fits the words."""
    from hero_stories import ACTIONS, action_for, kit_for, setting_for
    words = f"{x.get('text')} {x.get('quote', '')}"
    act = x.get("action") if x.get("action") in ACTIONS else action_for(x.get("text"))
    if act == "memorial" and not h["posthumous"] and not re.search(r"honou?r|memor|named|statue|remember", words, re.I):
        act = "salute"
    said, jeep = str(x.get("text")), bool(re.search(r"recoilless|\bjeep\b", source, re.I) and not re.search(r"horse|armou?red regiment", h["unit"], re.I))
    if x.get("checked"):  # picked by hand: leave it
        pass
    elif re.search(r"\btanks?\b", said, re.I) and act in ("fire", "defend", "outnumbered", "ambush", "march", "charge", "shelling", "bunkers", "tanks"):  # tanks in the words, tanks in the picture
        act = ("tankline" if re.search(r"advanc|approach|arriv|attack(?:ed)? with|came|spotted|saw|regiment of|outnumber", said, re.I) and not re.search(r"destroy|knock|hit|flames|burn", said, re.I)
               else "gunsight" if prev in ("tanks", "drive") else "tanks")
    elif jeep and (act == "march" or re.search(r"\bjeep\b", said, re.I) and act not in ("shelling", "wounded", "memorial")):
        act = "drive"
    if act == prev and not x.get("checked"):  # a new picture for every line
        other = action_for(x.get("text"))
        act = other if other != prev else {"charge": "crawl", "fire": "charge", "march": "briefing", "climb": "fire", "defend": "fire", "tanks": "gunsight", "gunsight": "tanks", "tankline": "shelling", "drive": "fire", "shelling": "trench", "wounded": "salute", "memorial": "salute", "jet": "takeoff"}.get(act, "march" if act != "march" else "radio")
    then = x.get("then") if x.get("then") in ACTIONS and x.get("then") != act else ""
    if not re.search(r"\btanks?\b|armou?r", words, re.I):  # no tank in a story line without one
        act, then = ("fire" if act == "gunsight" else act), ("" if then in ("gunsight", "tanks", "tankline") else then)
    num = lambda k: int(x[k]) if isinstance(x.get(k), (int, float)) and 0 < x[k] < 1000 and {str(int(x[k]))} <= source_numbers(source) else 0
    sc = {"type": "story", "setting": setting_for(h), "kit": kit_for(h), "action": act, "then": then, "night": bool(x.get("night")) and bool(re.search(r"night|dawn|dark|midnight|a\.?m\b|early morning|hours", source, re.I)),
          "weather": x.get("weather") if x.get("weather") in ("snow", "rain", "dust") and re.search({"snow": r"snow|ice|glacier|winter|freez", "rain": r"rain|monsoon", "dust": r"desert|dust|sand|plain|tank"}.get(x.get("weather"), "$^"), source, re.I) else "",
          "enemies": num("enemies"), "friends": num("friends"), "text": "",
          "civilians": bool(re.search(r"hostage|civilian|passenger|colleague|guest", words, re.I)), "masked": bool(re.search(r"terror|insurgen|militant", h["conflict"] + " ".join(h["facts"]), re.I)),
          "vehicle": "jeep" if jeep else ""}
    c = x.get("count")
    if isinstance(c, dict) and numbers(c.get("value")) and numbers(c.get("value")) <= source_numbers(x.get("text")) and numbers(c["value"]) != {"1"} and c.get("label") and english_only(c["label"]) and not re.search(r"kill|dead|death", str(c["label"]), re.I):
        sc["count"] = {"value": re.search(r"\d[\d,.]*", str(c["value"])).group(0).strip(".,"), "label": str(c["label"])[:28]}
    shown = str(x.get("screen") or "")[:32]
    sc["screen"] = shown if numbers(shown) <= source_numbers(x.get("text")) and not re.search(re.escape(h["award"]), shown, re.I) else ""
    return sc


def hero_post(h, ask=None, fresh=False):
    """(caption, card) for a hero from hero_stories.json. The details come from his Wikipedia article."""
    from hero_stories import ACTIONS, _respectful_text, template_caption
    ask = ask or gemini_api.write
    article = hero_details(h)
    source = hero_source(h, article)
    prompt = HERO_PROMPT.format(rules=RULES, posthumous=" (posthumous)" if h["posthumous"] else "", source_label=h["source_label"], actions="; ".join(f"{k} ({v})" for k, v in ACTIONS.items()),
                                facts="\n".join(h["facts"]), article=article, **{k: h[k] for k in ("name", "rank", "unit", "award", "date", "conflict", "place")})
    saved = os.path.join(HERO_SCRIPTS, h["id"] + ".json")
    d = None
    if os.path.exists(saved) and not fresh:  # written and checked earlier
        with open(saved, encoding="utf-8") as f:
            d = json.load(f)
        bad = check_hero(d, h, source)
        if bad:
            print("  Saved script not used: " + "; ".join(bad))
            d = None
    d = d or draft(prompt, lambda got: check_hero(got, h, source), source, ask, ask, lambda got: without_weak_lines(got, source, h))
    if d and not os.path.exists(saved) or d and fresh:
        os.makedirs(HERO_SCRIPTS, exist_ok=True)
        with open(saved, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
    if not d:  # no usable script: his checked facts, word for word
        d = {"hook": f"Do you know what {h['name']} did at {h['place'].split(',')[0]}?", "hook_title": "Do you know his story?", "intro": f"{h['name']} served in the {h['unit']}. {h['date']}, {h['conflict']}.",
             "life": None, "story": [{"text": f} for f in h["facts"]], "legacy": None, "honour": "India honoured him with one of its highest gallantry awards.",
             "ask": "Courage or selflessness: which one do you admire more? Jai Hind!", "ask_choices": ["Courage", "Selflessness"], "caption": template_caption(h)}
    where = {"type": "fact", "label": h["date"], "text": f"{h['conflict']}. {h['place']}.", "motif": "radar"}
    if h.get("lon") is not None:
        where = {"type": "map", "pins": [{"name": h["place"].split(",")[0][:22], "lon": h["lon"], "lat": h["lat"], "kind": "site"}],
                 "zoom": 3.0 if 66 <= h["lon"] <= 98 and 6 <= h["lat"] <= 37 else 1.0, "highlight": ["IND"]}
    prev, story = None, []
    if d.get("life"):
        steps = [[str(a)[:12], str(b)[:40]] for a, b in (s for s in d["life"].get("steps") or [] if isinstance(s, list) and len(s) == 2)
                 if numbers(a) and numbers(a) | numbers(b) <= source_numbers(source) and english_only(b) and not re.search(re.escape(h["award"]), str(b), re.I) and not strange_names("x " + str(b), source)]
        story.append({"text": _respectful_text(d["life"]["text"]), "scene": {"type": "timeline", "title": "Before the battle", "items": [[a, _respectful_text(b)] for a, b in steps[:4]]} if len(steps) >= 2 else hero_scene({**d["life"], "action": "training"}, h, source, None)})
    for x in [*d["story"], *([d["legacy"]] if d.get("legacy") else [])]:
        sc = hero_scene(x, h, source, prev)
        prev = sc["then"] or sc["action"]
        story.append({"text": _respectful_text(x["text"]), "scene": sc})
    rnd = random.Random(h["id"])
    options = [h["award"], *rnd.sample([a for a in AWARDS if a.lower() != h["award"].lower()], 2)]
    rnd.shuffle(options)
    quiz = quiz_lines("Quick question! Which medal did he receive?", options, options.index(h["award"]), f"The {h['award']}{', posthumously' if h['posthumous'] else ''}!", hold=2.2, shown="Which medal did he receive?")
    quiz[1]["scene"] = {"type": "medal", "award": h["award"], "posthumous": h["posthumous"]}
    lines = [{"text": d["hook"], "scene": {"type": "person", "name": h["name"], "role": h["unit"], "hometown": h["date"]}}, {"text": d["intro"], "scene": where}, *story,
             {"text": _respectful_text(d["honour"]), "scene": hero_scene({"text": d["honour"], "action": "memorial" if h["posthumous"] and prev != "memorial" else "medal_parade" if not h["posthumous"] and prev != "medal_parade" else "salute"}, h, source, prev)},
             *quiz, ask_line(d["ask"], [str(c)[:22] for c in d.get("ask_choices") or []])]
    card = {"card_type": "HeroCard", "badge": "BRAVEHEART", "hero_id": h["id"], "headline": f"{h['name']}: {h['award']}".upper(), "highlight_phrases": [h["award"].upper()],
            "topic": h["name"], "image_source": f"Source: {h['source_label']} | @ssb.connect", "source_url": h["source"], "background_image": "./assets/defence_soldiers.png",
            "hook": {"kicker": "TRUE STORY", "title": str(d.get("hook_title") or d["hook"])[:60]}}
    caption = d.get("caption") or hero_caption(d, h, story)
    return finish(card, lines, _respectful_text(caption))


def hero_caption(d, h, story):
    """The caption repeats the checked lines, so it can't claim anything new."""
    tags = [t for t in d.get("tags") or [] if re.fullmatch(r"#\w{3,30}", str(t)) and re.sub(r"\W", "", h["award"]).lower() not in t.lower()][:6] or ["#IndianArmy", "#Bravehearts", "#JaiHind", "#NeverForget"]
    return (f"{d['hook'].upper()}\n\n{d['intro']}\n📍 {h['place']}\n\n" + "\n".join("▪️ " + x["text"] for x in story) +
            f"\n\nSource: {h['source_label']}\n\n{d['ask']}\n\n{' '.join(tags)}")


# ───────── SSB practice ─────────
SSB_PHOTOS = ["Indian Military Academy parade", "National Defence Academy India", "Indian Army parade", "Republic Day parade marching contingent"]


def ssb_post(topic, ask=None, seed=None):
    """(caption, card) for a WAT or SRT practice reel: question, time to think, one sample answer. Nothing else: no tips, no verdicts."""
    import datetime
    import ssb_practice
    kind = topic if topic in ssb_practice.KINDS else "WAT"
    k, wat = ssb_practice.KINDS[kind], kind == "WAT"
    items, nxt = ssb_practice.pick(kind, ask or gemini_api.ask)
    n = len(items)
    hook = f"{n} words. One sentence each. Can you keep up?" if wat else f"{n} situations. What would you do?"
    lines = [{"text": f"{kind} practice. {hook}", "scene": {"type": "photo", "query": random.Random(seed or datetime.date.today().isoformat() + kind).choice(SSB_PHOTOS), "label": ""}}]
    for i, x in enumerate(items, 1):
        lines += [{"text": (f"Word {i}. {x['q']}." if wat else f"Situation {i}. {x['q']}"), "scene": {"type": "challenge", "kicker": k["name"], "text": x["q"], "answer": x["a"], "step": [i, n]}, "hold": k["think"]},
                  {"text": x["a"]}]
    lines.append({"text": f"Your turn. The word is {nxt['q']}. Comment your sentence!" if wat else f"Your turn. {nxt['q']} Comment your reaction!",
                  "scene": {"type": "ask", "question": nxt["q"], "choices": [], "handle": "@ssb.connect", "small": f"A sample answer comes in the next {kind} reel"}})
    shown = "\n".join(f"{i}. {x['q']}" for i, x in enumerate(items, 1))
    title = f"{kind} practice: {n} words" if wat else f"{kind} practice: {n} situations"
    card = {"card_type": "SSBCard", "topic": kind, "badge": f"{kind} PRACTICE", "background_image": "", "hook": {"kicker": f"{kind} PRACTICE", "title": f"{n} words. 1 sentence each." if wat else "What would you do?"},
            "headline": title.upper(), "header": k["name"].upper(), "header_highlight": k["name"].split()[0].upper(), "detail": ", ".join(x["q"] for x in items) if wat else items[0]["q"], "detail_highlights": [],
            "youtube_title": title + (": " + ", ".join(x["q"].title() for x in items) if wat else " to react to"), "practice": [x["q"] for x in items]}
    return finish(card, lines, f"{title.upper()}\n\n{shown}\n\nWrite yours before the sample answer appears 👇\n\n{'Word' if wat else 'Situation'} for the comments: {nxt['q']}\n\n"
                  f"For practice only. These are sample answers, not official ones.\n\n#{kind} #SSBInterview #SSBPractice #NDA #CDS #AFCAT #Defence")
