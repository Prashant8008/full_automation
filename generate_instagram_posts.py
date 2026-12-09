"""
generate_instagram_posts.py
Generates captions + card layout JSON for 3 news cards and 1 SSB prep card.
"""
import datetime
import json
import os
import re
import ssl
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
except Exception:
    pass
import time
import urllib.error
import urllib.request

from brand_utils import sanitize_brand_text, clean_article_text

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

gemini_key = None
env_path = "./.env"
if os.path.exists(env_path):
    with open(env_path) as f:
        for line in f:
            if line.startswith("GEMINI_API_KEY="):
                gemini_key = line.strip().split("=", 1)[1]
                break
if not gemini_key:
    gemini_key = os.environ.get("GEMINI_API_KEY")

if not os.path.exists("daily_post_plan.json"):
    print("Error: daily_post_plan.json not found. Run plan_daily_posts.py first.")
    sys.exit(1)

with open("daily_post_plan.json", "r", encoding="utf-8") as f:
    plan = json.load(f)

post_types = plan.get("post_types", [])
news_assignments = plan.get("news_assignments", [])
ssb_topic = plan.get("ssb_topic", "TAT")

banned_news_topics = []
try:
    if os.path.exists("news-card-log.json"):
        with open("news-card-log.json", encoding="utf-8") as f:
            banned_news_topics = [e.get("topic", "") for e in json.load(f)[-14:]]
except Exception as e:
    print(f"Warning loading news-card-log.json: {e}")

MODELS = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash", "gemini-flash-latest"]

CAPTION_RULES = """
CAPTION RULES:
1. LANGUAGE: Write the entire caption in conversational, engaging Hinglish (Hindi flow in Roman English alphabet with technical/defence terms in English, e.g., 'Kya aapko pata hai...', 'Yeh Bharat ki security ke liye ek bada kadam hai...', 'Ispar aapka kya manna hai?').
2. Conversational and relatable tone. Speak directly to the viewer (use "aap", "hum", "you").
3. Short punchy sentences. Line breaks between ideas. Use emojis naturally.
4. Hook in caps. Ask for the viewer's opinion early on to drive engagement. End with 5-8 relevant hashtags.
5. No em-dashes.
6. BRAND CTA (REQUIRED): End every caption with this exact line on its own line:
   Follow @ssb.connect for daily SSB prep & defence updates.
7. NEVER mention Founders Wing, founderswing, @founderswing, or "daily frameworks".
8. BANNED WORDS: delve, underscore, vibrant, tapestry, pivotal, showcase, foster,
   landscape, leverages, game-changer, revolutionary, groundbreaking, empower, unlock,
   journey, ecosystem, passionate, excited to share.
9. LOCATION (REQUIRED): Immediately below the top HOOK line, always include a location line starting with 📍, e.g. '📍 India' or specific Indian city/station (e.g. '📍 New Delhi, India', '📍 Pokhran, Rajasthan', '📍 Bengaluru, India', '📍 NDA Khadakwasla, Pune').
10. NEVER mention or cite where the article was originally published (e.g. 'This article was originally published on...', 'Read more on...').
"""

def make_call(system_p, user_p, max_t=3000):
    if not gemini_key:
        return None
    time.sleep(2)
    payload = {
        "contents": [{"role": "user", "parts": [{"text": user_p}]}],
        "systemInstruction": {"parts": [{"text": system_p}]},
        "generationConfig": {
            "maxOutputTokens": max_t,
        },
    }

    for model in MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={gemini_key}"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        for attempt in range(1, 4):
            try:
                print(f"  Calling Gemini ({model}, attempt {attempt}/3)...")
                with urllib.request.urlopen(req, context=ctx, timeout=35) as res:
                    resp = json.loads(res.read().decode("utf-8"))
                if resp.get("candidates"):
                    return resp["candidates"][0]["content"]["parts"][0]["text"]
                print(f"  Unexpected response: {resp}")
            except urllib.error.HTTPError as e:
                print(f"  HTTP {e.code} ({model}): {e.reason}")
                if e.code == 429:
                    wait_time = 5 * attempt
                    print(f"  Rate limited. Backing off for {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    break
            except Exception as e:
                print(f"  Error ({model}): {e}")
                time.sleep(3)
    return None


def extract_json_block(response):
    match = re.search(r"```json\s*([\s\S]*?)\s*```", response)
    if match:
        return match.group(1).strip()
    start, end = response.find("{"), response.rfind("}")
    if start != -1 and end != -1:
        return response[start : end + 1].strip()
    return None


def extract_caption_text(response, caption_key):
    label_idx = response.find("VISUAL LAYOUT JSON")
    text = response[:label_idx] if label_idx != -1 else response
    if caption_key in text:
        return text.split(caption_key, 1)[1].split("=" * 20)[0].strip()
    return text.strip()


def save_card_json(num, ptype, data):
    if isinstance(data, dict):
        for k in ("spoken_script", "headline", "header", "detail", "topic"):
            if k in data and isinstance(data[k], str):
                data[k] = clean_article_text(data[k])
    filename = f"./{ptype.lower()}_{num}.json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"  Saved {filename}")


def generate_fallback_post(ptype, num, article=None, ssb_topic="TAT", bg="./assets/card-bg_1.jpg"):
    print(f"  [Fallback Engine] Generating post {num} ({ptype}) via structured template...")
    if ptype == "NewsCard" and article:
        title = clean_article_text(article.get("title", "Defence & Security Update").strip())
        desc = clean_article_text(article.get("description", article.get("summary", "")).strip())
        clean_title = re.sub(r"<[^>]+>", "", title).replace("\n", " ")
        clean_desc = re.sub(r"<[^>]+>", "", desc).replace("\n", " ")
        if len(clean_desc) < 30:
            clean_desc = clean_title

        txt_lower = f"{clean_title} {clean_desc}".lower()
        if any(w in txt_lower for w in ("ai ", "artificial intelligence", "tech", "semiconductor", "quantum", "cyber", "robot")):
            badge = "TECH PULSE"
            category_tag = "TECH & AI UPDATE"
        elif any(w in txt_lower for w in ("space", "isro", "nasa", "satellite", "orbit", "moon", "rocket")):
            badge = "SPACE WATCH"
            category_tag = "SPACE UPDATE"
        elif any(w in txt_lower for w in ("economy", "gdp", "inflation", "trade", "rbi", "budget", "export")):
            badge = "ECONOMY BRIEF"
            category_tag = "ECONOMY UPDATE"
        elif any(w in txt_lower for w in ("pentagon", "nato", "us navy", "global", "carrier", "conflict", "international")):
            badge = "GLOBAL DEFENCE"
            category_tag = "GLOBAL SECURITY"
        else:
            badge = "DEFENCE FLASH"
            category_tag = "DEFENCE UPDATE"

        headline = clean_title.upper()[:120]
        spoken = f"Indian defence update! {clean_title}. {clean_desc[:140]}. Ispar aapki kya raye hai? Daily updates ke liye follow kijiye SSB Connect!"
        caption = (
            f"🔴 {category_tag}: {clean_title.upper()}\n"
            f"📍 India\n\n"
            f"{clean_desc[:250]}\n\n"
            f"Yeh strategic development hamari security aur global capabilities ke liye kaafi important hai.\n\n"
            f"Ispar aapka kya manna hai? Comment karke zaroor batayein!\n\n"
            f"Follow @ssb.connect for daily SSB prep & defence updates.\n\n"
            f"#CurrentAffairs #IndianDefence #GlobalAffairs #TechNews #SSBPrep #SSBConnect"
        )
        card_data = {
            "card_type": "NewsCard",
            "badge": badge,
            "headline": headline,
            "spoken_script": spoken,
            "highlight_phrases": [clean_title[:30]],
            "image_source": f"Source: {article.get('source', 'News')} | @ssb.connect",
            "topic": clean_title[:40],
            "background_image": bg,
            "article_url": article.get("url", "")
        }
        return caption, card_data
    else:
        topic_info = {
            "TAT": ("THEMATIC APPERCEPTION TEST", "OBSERVE THE HERO & PLOT", "Characters ko dhyan se observe karein, age, gender aur mood note karke ek logical 12-line story likhein jisme positive action dikhe."),
            "WAT": ("WORD ASSOCIATION TEST", "WRITE NATURAL RESPONSES", "Har word par 15 seconds me natural aur brief positive sentence likhein jo Officer Like Qualities reflect kare."),
            "SRT": ("SITUATION REACTION TEST", "PROACTIVE LEADERSHIP", "Crisis situation me practical, step-by-step actions likhein bina panic kiye."),
            "PPDT": ("PICTURE PERCEPTION TEST", "ACCURATE PERCEPTION & GD", "Characters ko accurately perceive karein, 1 minute me clear narration dein aur group discussion me support karein."),
            "OIR": ("OFFICER INTELLIGENCE RATING", "SPEED & ACCURACY", "Screening me OIR 1 score karne ke liye non-verbal reasoning aur dice questions ki daily practice karein."),
            "GTO": ("GROUP TESTING OFFICER TASKS", "TEAMWORK & INITIATIVE", "Group ke saath milkar kaam karein, workable ideas dein aur high stamina & determination show karein.")
        }
        name, hdr, tip = topic_info.get(ssb_topic, (ssb_topic, "KEY PREPARATION TIP", f"Focus on core principles and structured practice for {ssb_topic}."))
        spoken = f"SSB preparation tip for {ssb_topic}! {tip}. Yeh reel save kar lijiye aur daily preparation ke liye follow kijiye SSB Connect!"
        caption = (
            f"🎯 SSB MASTERCLASS: {name}\n"
            f"📍 SSB Centre, India\n\n"
            f"{ssb_topic} ACE KARNE KE TIPS:\n"
            f"• {hdr}: {tip}\n"
            f"• Apne thought process me calm confidence aur clarity banaye rakhein.\n"
            f"• Consistently genuine Officer Like Qualities (OLQs) demonstrate karein.\n\n"
            f"Yeh reel apne SSB aspirants dosto ke saath zaroor share karein!\n\n"
            f"Follow @ssb.connect for daily SSB prep & defence updates.\n\n"
            f"#SSBInterview #SSBPreparation #IndianArmy #IndianAirForce #IndianNavy #NDA #CDS #SSBConnect"
        )
        card_data = {
            "card_type": "SSBCard",
            "topic": ssb_topic,
            "badge": "SSB TIP",
            "header": hdr,
            "header_highlight": hdr.split()[0] if hdr else "KEY",
            "headline": f"Master {ssb_topic}: {tip[:80]}",
            "spoken_script": spoken,
            "detail": tip,
            "detail_highlights": [ssb_topic, "Officer", "Preparation"],
            "background_image": bg
        }
        return caption, card_data


post_contents = []
news_idx = 0
hero_idx = 0
hero_assignments = plan.get("hero_assignments", [])

for idx, ptype in enumerate(post_types):
    num = idx + 1
    print(f"\n--- Generating Post {num}/{len(post_types)} ({ptype}) ---")

    if ptype == "HeroCard":
        # bravery story: script + caption only from the sourced facts in hero_stories.json
        from hero_stories import build_hero_post
        hero_id = hero_assignments[hero_idx] if hero_idx < len(hero_assignments) else None
        hero_idx += 1
        if not hero_id:
            print(f"Error: No hero assignment for post {num}")
            continue
        caption_block, card_data = build_hero_post(hero_id, num, make_call)
        # (not sanitize_brand_text: it collapses the caption's line breaks)
        post_contents.append(f"{'=' * 50}\n{num}. HERO CARD\n{'=' * 50}\nCAPTION:\n{caption_block}")
        save_card_json(num, "herocard", card_data)
        continue

    if ptype == "NewsCard":
        if news_idx >= len(news_assignments):
            print(f"Error: No news assignment for post {num}")
            sys.exit(1)
        article = news_assignments[news_idx]
        news_idx += 1
        bg = article.get("background_image", f"./assets/card-bg_{num}.svg")

        article_title = clean_article_text(article.get('title', ''))
        article_desc = clean_article_text(article.get('description', ''))

        system_prompt = f"""You are SSB Connect's Instagram video and post creator covering Indian Defence, Geopolitics relevant to India, Strategic Innovation & Space (ISRO/DRDO/Semiconductor Mission), and National Security Affairs.
Create a NEWS CARD and REEL post grounded ONLY in the article below, emphasizing why this matters to Indian national interest or strategic capabilities.
{CAPTION_RULES}
Also generate a 'spoken_script' for a 20-second short-form Reel video:
- LANGUAGE OF SPOKEN SCRIPT: Conversational Hinglish in Roman script (Hindi grammar & energetic storytelling flow, while keeping defence & technical terms in clear English).
- 0-3s Hook: Energetic Hindi/Hinglish hook speaking directly to the viewer (e.g. 'Indian Air Defence ke liye aayi hai ek badi khabar!' or 'Kya aapko pata hai IAF me kya bada update hua hai?').
- 3-15s Story: 2 core facts from the article in engaging conversational Hinglish (like talking to a friend).
- 15-20s CTA: 'Ispar aapka kya manna hai? Comment karke batayein aur daily defence updates ke liye follow kijiye SSB Connect!'
Highlight 1-3 key phrases in the headline. Do NOT invent facts."""

        user_prompt = f"""Article:
Title: {article_title}
Description: {article_desc}
Source: {article.get('source', '')}
URL: {article.get('url', '')}
Date: {article.get('pubDate', '')}

Output format:

==================================================
{num}. NEWS CARD
==================================================
CAPTION:
[Instagram caption]

==================================================
VISUAL LAYOUT JSON
==================================================
```json
{{
  "card_type": "NewsCard",
  "badge": "[Contextual badge matching the topic: DEFENCE FLASH | GLOBAL DEFENCE | TECH PULSE | AI INSIGHT | SPACE WATCH | GEO ALERT | ECONOMY BRIEF]",
  "headline": "[Full headline in ALL CAPS, max 20 words]",
  "spoken_script": "[Punchy 20-second spoken script with hook, 2 facts, and follow CTA]",
  "highlight_phrases": ["[phrase1]", "[phrase2]"],
  "image_source": "Source: {article.get('source', 'News')} | @ssb.connect",
  "topic": "[short topic label]",
  "background_image": "{bg}"
}}
```"""

    else:  # SSBCard
        bg = plan.get("ssb_background_image", f"./assets/card-bg_{num}.svg")
        system_prompt = f"""You are SSB Connect's SSB preparation expert.
Create one practical SSB prep post and short video script about {ssb_topic}.
{CAPTION_RULES}
Also generate a 'spoken_script' for a 20-second Reel video:
- LANGUAGE OF SPOKEN SCRIPT: Conversational Hinglish in Roman script (natural Hindi flow, keeping SSB terms in English).
- 0-3s Hook: 'Kya aapko bhi {ssb_topic} me problem aati hai? Toh yeh tips dhyan se suniye...' or a relatable Hindi/Hinglish question.
- 3-15s Practical advice: 2 clear, actionable tips delivered in an encouraging conversational Hinglish tone.
- 15-20s CTA: 'Yeh reel apne SSB aspirants dosto ke saath share kijiye aur follow kijiye SSB Connect!'"""

        topic_guides = {
            "TAT": "Thematic Apperception Test — how to read the picture and write a positive 8-12 line story.",
            "WAT": "Word Association Test — how to respond in 15 seconds with OLQ-aligned associations.",
            "SRT": "Situation Reaction Test — how to write practical, leader-like responses.",
            "PPDT": "Picture Perception & Discussion Test — how to observe the picture, write a story, and contribute in GD.",
            "OIR": "Officer Intelligence Rating — reasoning approach and time management.",
            "GTO": "Group Testing Officer tasks — planning, coordination, and initiative in outdoor tasks.",
        }
        guide = topic_guides.get(ssb_topic, f"Practical tips for {ssb_topic}.")

        user_prompt = f"""Topic: {ssb_topic}
Focus: {guide}

Output format:

==================================================
{num}. SSB CARD
==================================================
CAPTION:
[Instagram caption with actionable tips]

==================================================
VISUAL LAYOUT JSON
==================================================
```json
{{
  "card_type": "SSBCard",
  "topic": "{ssb_topic}",
  "badge": "SSB TIP",
  "header": "[Header line, e.g. HOW TO APPROACH THE PICTURE]",
  "header_highlight": "[1-3 words to highlight in yellow]",
  "headline": "[Main tip headline, max 18 words]",
  "spoken_script": "[Actionable 20-second spoken script with hook, tips, and follow CTA]",
  "detail": "[2-3 sentence practical advice]",
  "detail_highlights": ["[keyword1]", "[keyword2]", "[keyword3]"],
  "background_image": "{bg}"
}}
```"""

    response = make_call(system_prompt, user_prompt)
    if not response:
        print(f"Warning: Gemini unavailable for post {num}. Engaging fallback template...")
        caption_block, card_data = generate_fallback_post(ptype, num, article if ptype == "NewsCard" else None, ssb_topic, bg)
        header = f"{'=' * 50}\n{num}. {ptype.upper().replace('CARD', ' CARD')}\n{'=' * 50}\nCAPTION:\n{caption_block}"
        post_contents.append(header)
        prefix = "newscard" if ptype == "NewsCard" else "ssbcard"
        save_card_json(num, prefix, card_data)
        continue

    caption_key = "CAPTION:"
    caption_block = sanitize_brand_text(extract_caption_text(response, caption_key))
    header = f"{'=' * 50}\n{num}. {ptype.upper().replace('CARD', ' CARD')}\n{'=' * 50}\n{caption_key}\n{caption_block}"
    post_contents.append(header)

    json_str = extract_json_block(response)
    if not json_str:
        print(f"Warning: No JSON for post {num}. Using fallback.")
        _, card_data = generate_fallback_post(ptype, num, article if ptype == "NewsCard" else None, ssb_topic, bg)
        prefix = "newscard" if ptype == "NewsCard" else "ssbcard"
        save_card_json(num, prefix, card_data)
        continue
    try:
        card_data = json.loads(json_str)
        if ptype == "NewsCard":
            card_data["background_image"] = article.get("background_image", card_data.get("background_image"))
            card_data["article_url"] = article.get("url", "")
        else:
            card_data["background_image"] = plan.get("ssb_background_image", card_data.get("background_image"))
        prefix = "newscard" if ptype == "NewsCard" else "ssbcard"
        save_card_json(num, prefix, card_data)
    except json.JSONDecodeError as e:
        print(f"JSON parse error post {num}: {e}")
        _, card_data = generate_fallback_post(ptype, num, article if ptype == "NewsCard" else None, ssb_topic, bg)
        prefix = "newscard" if ptype == "NewsCard" else "ssbcard"
        save_card_json(num, prefix, card_data)

combined = "\n\n".join(post_contents)
date_compact = datetime.date.today().isoformat().replace("-", "")
with open("./instagram_posts_today.txt", "w", encoding="utf-8") as f:
    f.write(combined)
with open(f"./instagram_posts_{date_compact}.txt", "w", encoding="utf-8") as f:
    f.write(combined)
print(f"\nAll captions saved to instagram_posts_{date_compact}.txt")
