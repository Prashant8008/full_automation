import os
import sys
import json
import time
import subprocess
import requests
from dotenv import load_dotenv

try:
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
except Exception:
    pass

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)
load_dotenv(os.path.join(BASE_DIR, ".env"))

import generate_news_reel
import build_instagram_visuals
import publish_to_instagram
import publish_to_telegram

JANTAR_MANTAR_POSTS = [
    {
        "num": 1,
        "badge": "DELHI PROTEST ALERT",
        "headline": "HIGH TENSION AT JANTAR MANTAR: 30,000+ SECURITY FORCES DEPLOYED, MAJOR PROTEST SITES SEALED",
        "spoken_script": "Delhi ke Jantar Mantar par iss waqt zabardast tension bani hui hai! Election Commission aur Special Intensive Revision ke mudde par ho rahe protest ko rokne ke liye, 30,000 se zyada police aur paramilitary forces तैनात kar di gayi hain. Jantar Mantar ko charo taraf se barricade karke seal kar diya gaya hai, aur hazaron demonstrators ko detain kiya gaya hai. Kya peaceful protest har citizen ka constitutional haq hai? Ispar aapka kya manna hai? Follow kijiye SSB Connect daily updates ke liye!",
        "topic": "Jantar Mantar Delhi Protest Standoff",
        "highlights": ["High Tension At Jantar Mantar", "30,000+ Security Forces", "Protest Sites Sealed"],
        "bg_image": "assets/jantar_mantar_1.jpg",
        "caption": """HIGH TENSION & HEAVY SECURITY AT JANTAR MANTAR! 🇮🇳🚨
📍 Jantar Mantar, New Delhi

Delhi ke historic protest site Jantar Mantar par security forces ka kaisa pehra hai, aaiye jaante hain. Election Commission of India ke electoral roll revision (SIR) ke khilaf bhed ikattha hone se rokne ke liye Delhi Police ne poore area ko heavily barricade kar diya hai.

Ground Reality & Updates:
• Over 30,000 security personnel deployed across Central Delhi.
• Key metro stations aur connecting roads par strict vigil.
• Protesters aur student leaders ko detention mein liya gaya.
• Section 163 enforce karke gatherings par rok lagayi gayi hai.

Kya peaceful protest democracy ka sabse zaroori hissa hai? Share your thoughts below! 👇

Follow @ssb.connect for daily SSB prep & defence updates.

#JantarMantar #DelhiPolice #DelhiProtest #CurrentAffairs #NationalSecurity #IndiaNews #SSBConnect"""
    },
    {
        "num": 2,
        "badge": "POLICE ULTIMATUM",
        "headline": "PROTESTERS ISSUE 24-HOUR ULTIMATUM TO DELHI POLICE: DEMAND OFFICIAL PERMISSION FOR PEACEFUL PROTEST",
        "spoken_script": "Jantar Mantar protest mein ek naya decisive mod aa gaya hai! Detention se release hone ke baad protest leaders ne Parliament Street Police Station pahunch kar Delhi Police ko 24 ghante ka ultimatum de diya hai. Unki maang hai ki Jantar Mantar par peaceful agitation ke liye formal date aur permission turant di jaye. Agar permission nahi mili toh aage kya hoga? Apni raye comment box mein zaroor batayein aur follow kijiye SSB Connect!",
        "topic": "Ultimatum to Delhi Police at Parliament Street",
        "highlights": ["24-Hour Ultimatum", "Delhi Police", "Demand Official Permission"],
        "bg_image": "assets/jantar_mantar_2.jpg",
        "caption": """24-HOUR ULTIMATUM ISSUED TO DELHI POLICE! 🇮🇳⚖️
📍 Parliament Street, New Delhi

Detention se release hone ke baad protest leadership ne Parliament Street police station pahunch kar Delhi Police ko ek bada ultimatum diya hai.

Key Demands & Current Situation:
• Jantar Mantar par peaceful protest ke liye formal date aur permission ki maang.
• Alleged irregularities in Special Intensive Revision (SIR) par jawabtalabi.
• Opposition leaders aur student unions ne support extend kiya hai.
• Police administration situation ko actively monitor kar rahi hai.

Aapke hisaab se is standoff ka kya solution hona chahiye? Apni raye comment box mein share karein! 👇

Follow @ssb.connect for daily SSB prep & defence updates.

#JantarMantar #ParliamentStreet #DelhiUpdates #DemocraticRights #IndiaCurrentAffairs #SSBConnect"""
    },
    {
        "num": 3,
        "badge": "LEGAL BATTLE",
        "headline": "SUPREME COURT & HIGH COURT STEP IN OVER JANTAR MANTAR CLOSURE & RIGHT TO PROTEST",
        "spoken_script": "Jantar Mantar ka standoff ab desh ki sabse badi adalaton tak pahunch chuka hai! Delhi High Court aur Supreme Court mein Jantar Mantar ki closure aur mass detentions ke khilaf petitions file hui hain. Court ne observe kiya hai ki peaceful protesters ki movement ko arbitrary tareeqe se nahi roka jaana chahiye. Fundamental rights aur law and order ke beech ka yeh balance kitna zaroori hai? Apni raye comment kijiye aur follow kijiye SSB Connect!",
        "topic": "Supreme Court & High Court on Jantar Mantar Protest",
        "highlights": ["Supreme Court & High Court", "Jantar Mantar Closure", "Right To Protest"],
        "bg_image": "assets/jantar_mantar_3.jpg",
        "caption": """LEGAL BATTLE REACHES SUPREME COURT & HIGH COURT! 🇮🇳🏛️
📍 Supreme Court of India, New Delhi

Jantar Mantar par protest site band karne aur demonstrators ke mass detention ke khilaf matter ab Delhi High Court aur Supreme Court of India tak pahunch chuka hai.

Constitutional & Legal Highlights:
• Article 19(1)(b) - Right to assemble peacefully without arms.
• Delhi High Court to hear plea on shrinking spaces for public protests.
• Apex Court observes that peaceful citizens should not be unduly restricted.
• Law & Order authorities balancing public convenience with civil liberties.

Democratic rights aur public security ke beech ka balance kaise maintain hona chahiye? Let us know below! 👇

Follow @ssb.connect for daily SSB prep & defence updates.

#SupremeCourt #DelhiHighCourt #IndianConstitution #LawAndOrder #NationalAffairs #SSBConnect"""
    }
]


def setup_jantar_mantar_files():
    print("\n--- Preparing Jantar Mantar Protest Cards & Captions ---")
    plan = {
        "num_posts": len(JANTAR_MANTAR_POSTS),
        "post_types": ["NewsCard"] * len(JANTAR_MANTAR_POSTS),
        "topic": "Jantar Mantar Delhi Protest Special"
    }
    with open("daily_post_plan.json", "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2)

    posts_txt = []
    for item in JANTAR_MANTAR_POSTS:
        n = item["num"]
        card_data = {
            "card_type": "NewsCard",
            "badge": item["badge"],
            "headline": item["headline"],
            "spoken_script": item["spoken_script"],
            "highlight_phrases": item["highlights"],
            "image_source": "Source: Ground Reports | @ssb.connect",
            "topic": item["topic"],
            "background_image": item["bg_image"]
        }
        with open(f"newscard_{n}.json", "w", encoding="utf-8") as f:
            json.dump(card_data, f, indent=2)

        posts_txt.append(f"{'='*50}\n{n}. NEWS CARD\n{'='*50}\nCAPTION:\n{item['caption']}\n")

    with open("instagram_posts_today.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(posts_txt))
    print("✅ Created all newscard_*.json and instagram_posts_today.txt for Jantar Mantar protest")


def render_all_visuals_and_reels():
    print("\n--- Building PNG Cards with Chrome Headless ---")
    try:
        build_instagram_visuals.main()
    except Exception as e:
        print(f"Warning in visual build: {e}")

    print("\n--- Rendering AI Video Reels with hi-IN-MadhurNeural Voice ---")
    rendered = generate_news_reel.render_all_daily_reels()
    print(f"✅ Rendered {len(rendered)} Jantar Mantar Reels in output/!")
    return rendered


def publish_to_platforms(stagger_sec=30, skip_telegram=False):
    print(f"\n--- Publishing Reels to Instagram (Immediate mode, {stagger_sec}s stagger) ---")
    # Call Instagram publisher
    publish_args = ["publish_to_instagram.py", "--immediate", "--stagger-sec", str(stagger_sec)]
    subprocess.run([sys.executable] + publish_args, check=False)

    if not skip_telegram and os.environ.get("TELEGRAM_BOT_TOKEN"):
        print("\n--- Delivering Reels to Telegram Channel/Chat ---")
        subprocess.run([sys.executable, "publish_to_telegram.py"], check=False)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Jantar Mantar Protest Hinglish Reels Pipeline")
    parser.add_argument("--generate-only", action="store_true", help="Only generate cards and reels, do not publish")
    parser.add_argument("--publish-only", action="store_true", help="Only publish existing rendered reels")
    parser.add_argument("--stagger-sec", type=int, default=30, help="Seconds between Instagram posts")
    parser.add_argument("--skip-telegram", action="store_true", help="Skip Telegram delivery")
    args = parser.parse_args()

    if not args.publish_only:
        setup_jantar_mantar_files()
        render_all_visuals_and_reels()

    if not args.generate_only:
        publish_to_platforms(stagger_sec=args.stagger_sec, skip_telegram=args.skip_telegram)

    print("\n🎉 Jantar Mantar Protest Pipeline finished successfully!")


if __name__ == "__main__":
    main()
