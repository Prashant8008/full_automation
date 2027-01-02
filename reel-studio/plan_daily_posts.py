"""
plan_daily_posts.py
Plans daily Instagram output (changed 18 Dec 2026 after the page analysis):
1 bravery-story reel first (best performer), 1 top news reel, and two SSB practice reels (WAT and SRT) every day.
So 2 or 3 posts a day instead of 6.
"""
import json
import os
import re
import sys
from datetime import datetime, timezone

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

NEWS_PATH = "ai_news_data.json"
NEWS_LOG_PATH = "news-card-log.json"
OUTPUT_PATH = "daily_post_plan.json"

MIN_NEWS_CARDS = 1
HERO_COUNT = int(os.environ.get("HERO_COUNT", 1))  # bravery stories of Indian soldiers per day
SSB_TOPICS = ["WAT", "SRT"]  # practice only, one reel each per day: no tips

# Banned keywords: Never publish commercial gadgets, consumer tech, celebrity gossip, or petty retail news
BANNED_KEYWORDS = [
    # Consumer electronics / commercial smartphones / gadgets
    "iphone", "apple intelligence", "macbook", "ipad", "airpods", "smartwatch",
    "samsung galaxy", "smartphone", "snapdragon", "qualcomm", "playstation", "xbox", "nintendo",
    "pixel 8", "pixel 9", "pixel 10", "oneplus", "gadget", "foldable phone", "ios ", "android 1",

    # Entertainment, Bollywood, celebrities, movies & viral pop culture
    "bollywood", "actor", "actress", "celebrity", "box office", "trailer",
    "movie", "cinema", "web series", "ott release", "triptii", "ap dhillon",
    "meme", "wedding", "horoscope", "zodiac", "fashion week", "fashion show",

    # Hyper-local, petty municipal/crime or irrelevant retail trends
    "chandni chowk", "mcd seal", "jewellery shop", "gold rate", "silver rate",
    "petrol price", "diesel price", "traffic challan", "local police arrest",

    # Silicon Valley internal corporate gossip & crypto speculation
    "openai adds", "board of directors", "sam altman", "doomer", "crypto",
    "bitcoin", "ethereum", "dogecoin", "meme coin", "nft", "stock tip", "cryptocurrency"
]

# Keywords strongly tied to Indian Defence, National Security & Armed Forces
INDIAN_DEFENCE_KEYWORDS = [
    "india", "indian", "iaf", "indian army", "indian navy", "drdo", "hal", "isro",
    "mod", "rajnath", "agniveer", "lac", "loc", "galwan", "ladakh", "arunachal",
    "ins ", "tejas", "su-30", "rafale", "brahmos", "akash", "prithvi", "agni",
    "k-15", "pinaka", "zorawar", "t-90", "arjun", "amca", "tedbf", "ssb", "nda",
    "cds", "afcat", "tri-services", "indigenous", "atmanirbhar", "make in india",
    "procurement", "defence export", "warship", "frigate", "destroyer", "submarine",
    "scorpene", "project 75", "coastal security", "coast guard", "bsf", "crpf", "itbp"
]

# Dedicated Defence, SSB & Strategic sources get priority selection
TIER_1_SOURCES = {
    # Indian Defence & SSB
    "SSBCrack",
    "SSBCrack News",
    "ThePrint Defence",
    "PIB Defence",
    "IDRW Defence",
    "Indian Defence Review",
    "Defence.in",
    "Indian Defence News",
    "IADN",
    # Strategic Geopolitics & Defence
    "StratNews Global",
    "The Diplomat South Asia",
    "Defense News",
    "Breaking Defense",
    "SpaceNews",
}


def _load_json(path, default):
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _normalize_title(title):
    return re.sub(r"\s+", " ", (title or "").strip().lower())


def _parse_date(pub_date):
    if not pub_date:
        return datetime.min
    raw = pub_date.strip()[:31]
    for fmt in (
        "%a, %d %b %Y %H:%M:%S %z",
        "%a, %d %b %Y %H:%M:%S %Z",
        "%Y-%m-%d",
        "%d %b %Y",
        "%B %d, %Y",
    ):
        try:
            dt = datetime.strptime(raw, fmt)
            if dt.tzinfo is not None:
                dt = dt.replace(tzinfo=None)
            return dt
        except ValueError:
            continue
    return datetime.min


def _has(keywords, text):
    """Whole words only: "hal" must not match "shall", nor "mod" match "modern"."""
    return any(re.search(r"\b" + re.escape(k.strip()) + ("" if k == "geopolit" else r"(?:s|'s)?\b"), text) for k in keywords)


def _text(item):
    return f"{item.get('title', '')} {item.get('description', '')}".lower()


def _is_banned(item):
    text = _text(item)
    return any(kw in text for kw in BANNED_KEYWORDS)


# "India", a country name or "space" alone does not make a defence story (a fish study in California once got through)
CORE_KEYWORDS = [k for k in INDIAN_DEFENCE_KEYWORDS if k not in ("india", "indian", "procurement", "indigenous", "make in india", "atmanirbhar")] + [
    "army", "navy", "air force", "military", "missile", "warfare", "stealth", "hypersonic", "pentagon", "nato", "fighter jet", "soldier", "troop",
    "defence", "defense", "national security", "maritime security", "bilateral exercise", "yudh abhyas", "malabar", "nuclear submarine", "counter-drone",
    "gaganyaan", "chandrayaan", "pslv", "gslv", "sslv", "aditya-l1", "ceasefire", "airstrike", "border"]


# coaching articles ("how to crack SSB", "10 tips") are not news
COACHING = re.compile(r"\b(tips?|tricks?|how to|ssb interview|lecturettes?|gd topics?|syllabus|cut.?off|admit card|answer key|notification|mock test|study material|aspirants?)\b", re.I)


# deaths and disasters must not become a quiz reel
TRAGEDY = re.compile(r"\b(avalanches?|earthquakes?|landslides?|cloudbursts?|stampedes?|tragedy|tragic|death toll|deaths?|dead|dies|died|killed|kills|bod(?:y|ies) (?:found|recovered)|"
                     r"martyred|mortal remains|last rites|funerals?|wreath|condol\w+|mourns?|suicides?|fratricide|(?:air|jet|plane|aircraft|helicopter|chopper|copter)s? crash\w*|crash(?:es|ed)?|missing)\b", re.I)
TRAGEDY_TEXT = re.compile(r"\b(death toll|(?:were|was|been|people|soldiers|jawans|personnel) killed|killed (?:in|at least)|lost their lives|lost (?:his|her) life|avalanche|mortal remains)\b", re.I)


def _is_tragedy(item):
    return bool(TRAGEDY.search(item.get("title", "")) or TRAGEDY_TEXT.search(re.sub("<[^>]+>", " ", item.get("description") or "")))


def _is_defence_relevant(item):
    return not _is_tragedy(item) and not COACHING.search(item.get("title", "")) and not _is_banned(item) and _has(CORE_KEYWORDS, _text(item))


def _most_interesting(items):
    """Ask Gemini which story makes the best reel. Keeps the score order if it doesn't answer."""
    if len(items) < 2:
        return items
    try:
        import gemini_api
        listing = "\n".join(f"{i}: {it['title']}. {re.sub('<[^>]+>', '', it.get('description', ''))[:160]}" for i, it in enumerate(items))
        r = gemini_api.ask("Young Indian NDA, CDS and SSB aspirants scroll Instagram. Which ONE of these stories would make them stop, watch to the end and comment? Prefer new weapons, operations, "
                           "tests, borders, exercises, rescues, records and surprising facts about India's forces. Avoid retirements, appointments, condolences, deaths, accidents, disasters, exam notices, coaching adverts, "
                           f'opinion pieces, and party politics.\n{listing}\n\nAnswer only JSON: {{"best":[index, index, index]}} (best first)', as_json=True)
        best = [i for i in dict.fromkeys(r.get("best") or []) if isinstance(i, int) and 0 <= i < len(items)]
        return [items[i] for i in best] + [it for i, it in enumerate(items) if i not in best]
    except Exception as e:
        print(f"[plan_daily_posts] Story choice by score only ({type(e).__name__})")
        return items


def _are_similar(title1, title2):
    # Split into words of length > 3
    words1 = {w for w in re.findall(r"\b\w{4,}\b", (title1 or "").lower())}
    words2 = {w for w in re.findall(r"\b\w{4,}\b", (title2 or "").lower())}
    overlap = words1.intersection(words2)
    # If they share 3 or more significant words, they are similar
    return len(overlap) >= 3


def _pick_top_news(news_data, news_log, count=MIN_NEWS_CARDS):
    recent_topics = set()
    recent_urls = set()
    for e in news_log[-40:]:
        if e.get("topic"):
            recent_topics.add(_normalize_title(e["topic"]))
        if e.get("headline"):
            recent_topics.add(_normalize_title(e["headline"]))
        if e.get("url"):
            recent_urls.add(e["url"].strip().lower())

    candidates = []
    seen_titles = set()
    for item in news_data:
        title = item.get("title", "").strip()
        url = (item.get("url") or "").strip().lower()
        norm = _normalize_title(title)
        if not title or norm in seen_titles:
            continue
        if not _is_defence_relevant(item):
            continue
        seen_titles.add(norm)
        
        # Check direct URL match
        if url and url in recent_urls:
            continue

        # Check direct topic/headline match
        if norm in recent_topics:
            continue
            
        # Check similarity match against logged topics and headlines
        is_recent_similar = False
        for entry in news_log[-40:]:
            logged_topic = entry.get("topic", "").strip()
            logged_headline = entry.get("headline", "").strip()
            if _are_similar(title, logged_topic) or _are_similar(title, logged_headline):
                is_recent_similar = True
                break
        if is_recent_similar:
            continue

        score = 0
        source = item.get("source", "")
        text_lower = _text(item)
        
        # Indian Defence & National Security gets highest score
        if _has(INDIAN_DEFENCE_KEYWORDS, text_lower):
            score += 30
        if _has(CORE_KEYWORDS, title.lower()):
            score += 20
        # Tier 1 sources bonus
        if source in TIER_1_SOURCES or item.get("priority", 2) == 1:
            score += 15
        if item.get("description"):
            score += 3
        if item.get("url"):
            score += 1
        # stale news loses its edge: prefer the last 2 days
        pub = _parse_date(item.get("pubDate", ""))
        if pub != datetime.min:
            age_days = (datetime.now(timezone.utc).replace(tzinfo=None) - pub).days
            if age_days > 2:
                score -= min(90, 15 * (age_days - 2))
        candidates.append((score, pub, item))

    # Sort by score DESC, then by date DESC
    candidates.sort(key=lambda x: (x[0], x[1]), reverse=True)

    selected = []
    for _, _, item in candidates:
        title = item.get("title", "").strip()
        
        # Check similarity against already selected items in this batch
        is_duplicate = False
        for sel in selected:
            if _are_similar(title, sel["title"]):
                is_duplicate = True
                break
        if is_duplicate:
            continue

        selected.append({
            "title": title,
            "description": item.get("description", ""),
            "url": item.get("url", ""),
            "source": item.get("source", "News"),
            "pubDate": item.get("pubDate", ""),
        })
        if len(selected) >= max(8, count):
            break
    selected = _most_interesting(selected)[:count]

    return selected


def build_plan(require_new=False, news_only=False, heroes_only=False, news_count=None, hero_count=HERO_COUNT):
    import sys
    if heroes_only:
        hero_assignments = []
        if hero_count > 0:
            try:
                from hero_stories import pick_heroes
                hero_assignments = pick_heroes(hero_count)
            except Exception as e:
                print(f"[plan_daily_posts] Hero stories unavailable: {e}")
        post_types = ["HeroCard"] * len(hero_assignments)
        plan = {
            "num_posts": len(post_types),
            "post_types": post_types,
            "news_assignments": [],
            "hero_assignments": hero_assignments,
            "ssb_topics": [],
            "has_new_content": bool(hero_assignments),
            "reasoning": f"Selected {len(hero_assignments)} hero bravery stories. (Heroes Only)",
        }
        with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
            json.dump(plan, f, indent=2)
        print(f"[plan_daily_posts] {plan['reasoning']}")
        print(f"[plan_daily_posts] Post types: {post_types}")
        return plan

    news_data = _load_json(NEWS_PATH, [])
    news_log = _load_json(NEWS_LOG_PATH, [])

    count = news_count if news_count is not None else int(os.environ.get("NEWS_COUNT", MIN_NEWS_CARDS))
    news_assignments = _pick_top_news(news_data, news_log, count)
    
    if require_new and len(news_assignments) == 0:
        empty_plan = {
            "num_posts": 0,
            "post_types": [],
            "news_assignments": [],
            "has_new_content": False,
            "reasoning": "No fresh updates found since last run."
        }
        with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
            json.dump(empty_plan, f, indent=2)
        print("[plan_daily_posts] ℹ️ No fresh defence/current affairs news found since last run.")
        sys.exit(2)

    hero_assignments = []
    if not news_only and hero_count > 0:
        try:
            from hero_stories import pick_heroes
            hero_assignments = pick_heroes(hero_count)
        except Exception as e:
            print(f"[plan_daily_posts] Hero stories unavailable: {e}")

    if news_only:
        post_types = ["NewsCard"] * len(news_assignments)
        plan_desc = f"Selected {len(news_assignments)} GKToday news cards from {len(news_data)} feed items. (News Only)"
    else:
        # Hero stories first: they get the most likes on the page.
        post_types = ["HeroCard"] * len(hero_assignments) + ["NewsCard"] * len(news_assignments) + ["SSBCard"] * len(SSB_TOPICS)
        plan_desc = (f"Selected {len(hero_assignments)} hero stories, {len(news_assignments)} news cards from {len(news_data)} feed items"
                     f" and {' + '.join(SSB_TOPICS)} practice.")

    plan = {
        "num_posts": len(post_types),
        "post_types": post_types,
        "news_assignments": news_assignments,
        "hero_assignments": hero_assignments,
        "ssb_topics": [] if news_only else SSB_TOPICS,
        "has_new_content": True,
        "reasoning": plan_desc,
    }

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2)

    print(f"[plan_daily_posts] {plan['reasoning']}")
    print(f"[plan_daily_posts] Post types: {post_types}")
    return plan


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--require-new", action="store_true", help="Only plan if fresh/unposted news is found")
    parser.add_argument("--news-only", action="store_true", help="Only post news cards, omit SSB card")
    parser.add_argument("--heroes-only", action="store_true", help="Only plan hero bravery-story reels")
    parser.add_argument("--count", type=int, default=None, help="Total number of posts (e.g. 6 = 2 news + 2 heroes + WAT + SRT)")
    parser.add_argument("--heroes", type=int, default=HERO_COUNT, help="Number of bravery-story posts (default 1)")
    parser.add_argument("--news-count", type=int, default=None, help="Number of news posts")
    args = parser.parse_args()

    news_cnt = args.news_count
    if news_cnt is None and args.count is not None and not args.heroes_only:
        news_cnt = max(1, args.count if args.news_only else args.count - len(SSB_TOPICS) - args.heroes)

    build_plan(require_new=args.require_new, news_only=args.news_only, heroes_only=args.heroes_only, news_count=news_cnt, hero_count=args.heroes)

