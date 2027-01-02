"""
generate_instagram_posts.py
Writes today's captions and reel scripts from daily_post_plan.json (see reel_script.py for how a script is made).
Saves one card per post (herocard_1.json, newscard_2.json, ...) and every caption in instagram_posts_today.txt.
"""
import datetime
import glob
import json
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
except Exception:
    pass

from brand_utils import clean_article_text
from hero_stories import get_hero
from reel_script import hero_post, news_post, ssb_post

NAMES = {"NewsCard": ("NEWS CARD", "newscard"), "HeroCard": ("HERO CARD", "herocard"), "SSBCard": ("SSB CARD", "ssbcard")}


def recent_openings(limit=10):
    """First caption lines of the last few days, so new reels don't open the same way."""
    out = []
    for path in sorted(glob.glob("instagram_posts_2*.txt"))[-5:]:
        try:
            with open(path, encoding="utf-8") as f:
                out += [m.group(1).strip()[:90] for m in re.finditer(r"CAPTION:\s*\n(.+)", f.read())]
        except OSError:
            continue
    return "\nDon't open like these recent reels:\n- " + "\n- ".join(out[-limit:]) if out else ""


def main():
    try:
        with open("daily_post_plan.json", encoding="utf-8") as f:
            plan = json.load(f)
    except OSError:
        print("Error: daily_post_plan.json not found. Run plan_daily_posts.py first.")
        sys.exit(1)
    avoid, blocks = recent_openings(), []
    news, heroes, topics = iter(plan.get("news_assignments", [])), iter(plan.get("hero_assignments", [])), iter(plan.get("ssb_topics", []))
    for num, ptype in enumerate(plan.get("post_types", []), 1):
        print(f"\n--- Post {num}: {ptype} ---")
        if ptype == "NewsCard":
            article = next(news)
            article = {**article, "title": clean_article_text(article.get("title", "")), "description": clean_article_text(re.sub(r"<[^>]+>", " ", article.get("description", "")))}
            caption, card = news_post(article, avoid)
        elif ptype == "HeroCard":
            caption, card = hero_post(get_hero(next(heroes)))
        else:
            caption, card = ssb_post(next(topics, "WAT"))
            card["background_image"] = plan.get("ssb_background_image", "")
        card["caption"] = caption
        title, prefix = NAMES[ptype]
        with open(f"{prefix}_{num}.json", "w", encoding="utf-8") as f:
            json.dump(card, f, indent=2, ensure_ascii=False)
        blocks.append(f"{'=' * 50}\n{num}. {title}\n{'=' * 50}\nCAPTION:\n{caption}")
        print(f"  {len(card['spoken_script'].split())} words: {card['spoken_script'][:110]}...")
    text = "\n\n".join(blocks)
    for path in ("instagram_posts_today.txt", f"instagram_posts_{datetime.date.today():%Y%m%d}.txt"):
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    print("\nCaptions saved.")


if __name__ == "__main__":
    main()
