"""
plan_daily_posts.py
Plans daily Instagram output: 3 latest news reels + 2 bravery-story reels (hero_stories.py) + 1 SSB prep reel.
"""
import json
import os
import re
import sys
from datetime import datetime

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

NEWS_PATH = "ai_news_data.json"
NEWS_LOG_PATH = "news-card-log.json"
SSB_LOG_PATH = "ssb-topic-log.json"
OUTPUT_PATH = "daily_post_plan.json"

MIN_NEWS_CARDS = 3
HERO_COUNT = int(os.environ.get("HERO_COUNT", 2))  # bravery stories of Indian soldiers per day
SSB_TOPICS = ["TAT", "WAT", "SRT", "PPDT", "OIR", "GTO"]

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

# Keywords tied to Strategic Geopolitics & Indian Deep-Tech / Space Innovation
STRATEGIC_KEYWORDS = [
    # Geopolitics relevant to India's strategic interests
    "indo-pacific", "quad", "brics", "sco", "asean", "global south", "chabahar",
    "indian ocean", "ior", "south china sea", "taiwan strait", "china", "pakistan",
    "bangladesh", "myanmar", "maldives", "sri lanka", "nepal", "bhutan", "russia",
    "france", "israel", "red sea", "middle east", "bilateral exercise",
    "yudh abhyas", "malabar", "varuna", "garuda", "sampriti", "sanctions", "foreign policy",
    "geopolit", "strategic", "maritime security", "defence cooperation", "national security",
    "pentagon", "nato", "air force", "army", "navy", "military", "warfare", "missile", "stealth",

    # Indian Innovation, Space & Critical Tech
    "space", "gaganyaan", "chandrayaan", "aditya-l1", "in-space", "sslv", "pslv", "gslv",
    "semiconductor", "india semiconductor mission", "quantum mission", "hypersonic", "drone",
    "counter-drone", "cyber warfare", "cyber defence", "cert-in", "critical minerals",
    "lithium reserve", "nuclear submarine", "defence tech", "aerospace"
]

TOPIC_KEYWORDS = INDIAN_DEFENCE_KEYWORDS + STRATEGIC_KEYWORDS
DEFENCE_KEYWORDS = TOPIC_KEYWORDS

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


def _is_banned(item):
    text = f"{item.get('title', '')} {item.get('description', '')}".lower()
    return any(kw in text for kw in BANNED_KEYWORDS)


def _is_defence_relevant(item):
    if _is_banned(item):
        return False
    text = f"{item.get('title', '')} {item.get('description', '')}".lower()
    return any(kw in text for kw in DEFENCE_KEYWORDS)


def _are_similar(title1, title2):
    # Split into words of length > 3
    words1 = {w for w in re.findall(r"\b\w{4,}\b", (title1 or "").lower())}
    words2 = {w for w in re.findall(r"\b\w{4,}\b", (title2 or "").lower())}
    overlap = words1.intersection(words2)
    # If they share 3 or more significant words, they are similar
    return len(overlap) >= 3


def _pick_top_news(news_data, news_log, count=MIN_NEWS_CARDS, strict_new_only=False):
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
        if _is_banned(item):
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
        text_lower = f"{title} {item.get('description', '')}".lower()
        
        # Indian Defence & National Security gets highest score
        if any(kw in text_lower for kw in INDIAN_DEFENCE_KEYWORDS):
            score += 30
        if _is_defence_relevant(item):
            score += 20
        # Tier 1 sources bonus
        if source in TIER_1_SOURCES or item.get("priority", 2) == 1:
            score += 15
        if item.get("description"):
            score += 3
        if item.get("url"):
            score += 1
        candidates.append((score, _parse_date(item.get("pubDate", "")), item))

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
        if len(selected) >= count:
            break

    # If strict_new_only is True (e.g. evening check), never fallback to old/already logged news
    if strict_new_only:
        return selected

    # If not enough fresh defence news, fill with most relevant un-banned candidates
    if len(selected) < count:
        for item in news_data:
            if _is_banned(item):
                continue
            title = item.get("title", "").strip()
            norm = _normalize_title(title)
            
            # Check direct match
            if not title or norm in [ _normalize_title(s["title"]) for s in selected ]:
                continue
                
            # Check similarity against current selection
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
            if len(selected) >= count:
                break

    return selected


def _pick_ssb_topic(ssb_log):
    recent = [e.get("topic") for e in ssb_log[-4:] if e.get("topic")]
    for topic in SSB_TOPICS:
        if topic not in recent:
            return topic
    return SSB_TOPICS[len(ssb_log) % len(SSB_TOPICS)]


def build_plan(require_new=False, news_only=False, news_count=None, hero_count=HERO_COUNT):
    import sys
    news_data = _load_json(NEWS_PATH, [])
    news_log = _load_json(NEWS_LOG_PATH, [])
    ssb_log = _load_json(SSB_LOG_PATH, [])

    count = news_count if news_count is not None else int(os.environ.get("NEWS_COUNT", MIN_NEWS_CARDS))
    news_assignments = _pick_top_news(news_data, news_log, count, strict_new_only=require_new)
    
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

    ssb_topic = _pick_ssb_topic(ssb_log)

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
        post_types = ["NewsCard"] * len(news_assignments) + ["HeroCard"] * len(hero_assignments) + ["SSBCard"]
        plan_desc = f"Selected {len(news_assignments)} news cards from {len(news_data)} feed items, {len(hero_assignments)} hero stories and 1 SSB tip."

    plan = {
        "num_posts": len(post_types),
        "post_types": post_types,
        "news_assignments": news_assignments,
        "hero_assignments": hero_assignments,
        "ssb_topic": ssb_topic,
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
    parser.add_argument("--count", type=int, default=None, help="Total number of posts (e.g. 6 = 3 news + 2 heroes + 1 SSB)")
    parser.add_argument("--heroes", type=int, default=HERO_COUNT, help="Number of bravery-story posts (default 2)")
    parser.add_argument("--news-count", type=int, default=None, help="Number of news posts")
    args = parser.parse_args()

    news_cnt = args.news_count
    if news_cnt is None and args.count is not None:
        news_cnt = max(1, args.count if args.news_only else args.count - 1 - args.heroes)

    build_plan(require_new=args.require_new, news_only=args.news_only, news_count=news_cnt, hero_count=args.heroes)

