"""
update_logs_today.py
Logs news card topics and SSB topics to prevent repetition.
"""
import datetime
import json
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

post_types = []
plan = {}
if os.path.exists("daily_post_plan.json"):
    with open("daily_post_plan.json", "r", encoding="utf-8") as f:
        plan = json.load(f)
        post_types = plan.get("post_types", [])

news_idx = 0
for idx, ptype in enumerate(post_types):
    num = idx + 1
    if ptype == "NewsCard":
        data_path = f"newscard_{num}.json"
        headline = ""
        topic = ""
        url = ""
        assignments = plan.get("news_assignments", [])
        if news_idx < len(assignments):
            topic = assignments[news_idx].get("title", "")
            url = assignments[news_idx].get("url", "")

        try:
            if os.path.exists(data_path):
                with open(data_path, encoding="utf-8") as f:
                    card = json.load(f)
                headline = card.get("headline", "")
                url = card.get("article_url", url)
                topic = topic or headline  # the newspaper's title, so another site's copy of the story is recognised
        except Exception:
            pass
        news_idx += 1

        log_path = "news-card-log.json"
        try:
            if os.path.exists(log_path):
                with open(log_path, encoding="utf-8") as f:
                    log = json.load(f)
            else:
                log = []
        except Exception:
            log = []
        log.append({
            "date": datetime.date.today().isoformat(),
            "topic": topic,
            "headline": headline,
            "url": url,
            "post_num": num
        })
        with open(log_path, "w", encoding="utf-8") as f:
            json.dump(log[-60:], f, indent=2)
        print(f"News card log updated: {topic[:60]}")

    elif ptype == "HeroCard":
        try:
            from hero_stories import log_hero
            hero_id = None
            if os.path.exists(f"herocard_{num}.json"):
                with open(f"herocard_{num}.json", encoding="utf-8") as f:
                    hero_id = json.load(f).get("hero_id")
            if hero_id:
                log_hero(hero_id, num)
                print(f"Hero story log updated: {hero_id}")
        except Exception as e:
            print(f"Warning: hero log not updated: {e}")

    elif ptype == "SSBCard":
        try:
            import ssb_practice
            with open(f"ssbcard_{num}.json", encoding="utf-8") as f:
                card = json.load(f)
            ssb_practice.log(card["topic"], card["practice"], num)
            print(f"SSB practice log updated: {card['topic']}")
        except Exception as e:
            print(f"Warning: SSB practice log not updated: {e}")
