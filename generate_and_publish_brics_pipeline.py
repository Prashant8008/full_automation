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

BRICS_POSTS = [
    {
        "num": 1,
        "badge": "BRICS DIPLOMACY",
        "headline": "PM MODI FIRMLY TELLS XI JINPING: BORDER PEACE MUST PRECEED NORMAL BILATERAL TIES",
        "spoken_script": "BRICS Summit se aayi hai ek bohot badi geopolitical khabar! Prime Minister Narendra Modi ne Chinese President Xi Jinping se bilaterals mein saaf kaha ki borders par peace aur tranquility hi normal relations ki essential foundation hai. LAC par disengagement aur stability sabse pehle zaroori hai. Ispar aapki kya raye hai? Follow kijiye SSB Connect daily updates ke liye!",
        "topic": "Modi-Xi Bilateral at BRICS",
        "highlights": ["Border Peace Must Preceed Normal Bilateral Ties", "PM Modi to Xi Jinping"],
        "bg_image": "./assets/defence_soldiers.png",
        "caption": """BIG GEOPOLITICAL UPDATE FROM BRICS SUMMIT! 🇮🇳🇨🇳
📍 New Delhi, India

PM Narendra Modi firmly conveyed to Chinese President Xi Jinping that mutual respect, mutual sensitivity, and peace along the Line of Actual Control (LAC) remain the non-negotiable foundation of bilateral ties.

Key Takeaways:
• Complete disengagement & de-escalation are prerequisite for normalized ties.
• India will not compromise on national sovereignty & territorial integrity.
• Peace on the borders is essential for broader Asian & global stability.

What is your take on India's firm stance? Share your thoughts below! 👇

Follow @ssb.connect for daily SSB prep & defence updates.

#BRICS #PMModi #IndiaChina #IndianArmy #LAC #NationalSecurity #DefenceNews #SSBConnect"""
    },
    {
        "num": 2,
        "badge": "BRICS ECONOMY",
        "headline": "INDIA REJECTS COMMON BRICS CURRENCY, BETS ON INDIAN RUPEE & LOCAL TRADE",
        "spoken_script": "Kya BRICS ki apni alag currency aayegi? India ne diya bada jhatka! India ne common BRICS currency ke proposal ko reject kar diya hai. India ka poora focus hai Indian Rupee aur bilateral local currencies mein trade settlement karna, jisse hamari economy aur currency aur mazboot bane. Kya aapko lagta hai Rupee global level par dominate karega? Share your thoughts below aur follow kijiye SSB Connect!",
        "topic": "India Rejects BRICS Currency",
        "highlights": ["Rejects Common BRICS Currency", "Bets on Indian Rupee"],
        "bg_image": "./assets/defence_tank.png",
        "caption": """MAJOR STRATEGIC DECISION AT BRICS! 🇮🇳💰
📍 New Delhi, India

India has firmly rejected the creation of a common BRICS currency, choosing instead to focus on promoting national sovereignty and bilateral local currency trade settlements.

Strategic Highlights:
• Promoting the Indian Rupee (INR) for cross-border transactions & UPI linkages.
• Protecting national monetary policy from external influence.
• Strengthening multilateral trade through bilateral currency mechanisms.

Do you think internationalizing the Rupee is the best move? Tell us below! 👇

Follow @ssb.connect for daily SSB prep & defence updates.

#BRICS #IndianRupee #Economy #TradeSettlement #Geopolitics #MakeInIndia #SSBConnect"""
    },
    {
        "num": 3,
        "badge": "GLOBAL STRATEGY",
        "headline": "PM MODI AT BRICS WARNS AGAINST WEAPONISATION OF CRITICAL MINERALS & TECHNOLOGY",
        "spoken_script": "BRICS Summit mein PM Modi ne world leaders ko ek bohot badi warning di hai! PM Modi ne kaha ki technology aur critical minerals ki global supply chains ko weaponise nahi kiya jaana chahiye. Open, resilient aur transparent global cooperation hi future security ki chaabi hai. Aapko kya lagta hai critical minerals par India ko kaise lead leni chahiye? Follow kijiye SSB Connect for strategic insights!",
        "topic": "Critical Minerals & Tech",
        "highlights": ["Warns Against Weaponisation", "Critical Minerals & Technology"],
        "bg_image": "./assets/defence_drone.png",
        "caption": """CRITICAL STRATEGIC WARNING AT BRICS SUMMIT! 🇮🇳⚡
📍 New Delhi, India

Prime Minister Narendra Modi addressed world leaders, cautioning that weaponizing critical minerals and high-tech supply chains threatens global stability and green transition.

Key Highlights:
• Transparent, resilient supply chains for semiconductors, lithium, and rare earths.
• Preventing geopolitical monopolies over emerging tech and AI infrastructure.
• Championing the Global South's right to technological sovereignty.

How can India accelerate its critical minerals dominance? Let us know below! 👇

Follow @ssb.connect for daily SSB prep & defence updates.

#BRICS #PMModi #CriticalMinerals #Semiconductors #DefenceTech #GlobalStrategy #SSBConnect"""
    },
    {
        "num": 4,
        "badge": "DELHI DECLARATION",
        "headline": "BRICS ADOPTS HISTORIC NEW DELHI DECLARATION: ZERO TOLERANCE ON TERRORISM",
        "spoken_script": "BRICS Summit mein pass hua historic New Delhi Declaration! Sabhi member nations ne unanimously agree kiya hai terrorism ke khilaf zero tolerance policy par. Cross-border terrorism, terrorist financing aur safe havens par strict global action lene ka sankalp liya gaya hai. Yeh India ke liye ek bohot badi diplomatic jeet hai! Follow kijiye SSB Connect daily defence news ke liye!",
        "topic": "New Delhi Declaration",
        "highlights": ["New Delhi Declaration", "Zero Tolerance on Terrorism"],
        "bg_image": "./assets/defence_jet.png",
        "caption": """HISTORIC DIPLOMATIC WIN AT BRICS! 🇮🇳🕊️
📍 New Delhi, India

The 18th BRICS Summit adopted the landmark New Delhi Declaration, establishing a clear consensus on zero tolerance against terrorism in all its forms and manifestations.

Major Declarations:
• Complete condemnation of cross-border terrorism & terror funding networks.
• Commitment to reforming global multilateral institutions (UNSC, WTO).
• Joint cybersecurity and counter-terrorism operational frameworks.

A major strategic success for Indian diplomacy! What are your thoughts? 👇

Follow @ssb.connect for daily SSB prep & defence updates.

#BRICS #NewDelhiDeclaration #Diplomacy #CounterTerrorism #NationalSecurity #SSBConnect"""
    },
    {
        "num": 5,
        "badge": "DEFENCE DIPLOMACY",
        "headline": "INDIA & VIETNAM HOLD HIGH LEVEL DEFENCE TALKS ON SIDELINES OF BRICS SUMMIT",
        "spoken_script": "BRICS Summit ke sidelines par hui ek bohot crucial defence meeting! India aur Vietnam ke top defence officials ke beech bilateral military ties aur Indo-Pacific maritime security ko boost karne par decisive talks hui hain. Defence manufacturing aur training partnership ab aur solid ho rahi hai. Kya India Indo-Pacific ka sabse bada anchor ban raha hai? Follow kijiye SSB Connect for SSB & Defence prep!",
        "topic": "India-Vietnam Defence Talks",
        "highlights": ["High Level Defence Talks", "India & Vietnam Strategic Ties"],
        "bg_image": "./assets/defence_navy.png",
        "caption": """STRATEGIC DEFENCE PARTNERSHIP ACCELERATES! 🇮🇳🇻🇳
📍 New Delhi, India

On the sidelines of the BRICS Summit, India and Vietnam conducted high-level bilateral defence dialogues to strengthen Indo-Pacific maritime security and military training cooperation.

Key Areas:
• Joint maritime exercises and domain awareness across the South China Sea.
• Co-development and export of indigenous defence equipment (BrahMos & radars).
• Enhanced training of naval & air force personnel.

How vital is Vietnam to India's Act East Policy? Share your thoughts below! 👇

Follow @ssb.connect for daily SSB prep & defence updates.

#IndianNavy #Vietnam #IndoPacific #MaritimeSecurity #ActEast #DefenceNews #SSBConnect"""
    }
]


def setup_brics_files():
    print("\n--- Preparing BRICS Summit Cards & Captions ---")
    plan = {
        "num_posts": len(BRICS_POSTS),
        "post_types": ["NewsCard"] * len(BRICS_POSTS),
        "topic": "BRICS Summit 2026 Special"
    }
    with open("daily_post_plan.json", "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2)

    posts_txt = []
    for item in BRICS_POSTS:
        n = item["num"]
        card_data = {
            "card_type": "NewsCard",
            "badge": item["badge"],
            "headline": item["headline"],
            "spoken_script": item["spoken_script"],
            "highlight_phrases": item["highlights"],
            "image_source": "Source: BRICS Summit 2026 | @ssb.connect",
            "topic": item["topic"],
            "background_image": item["bg_image"]
        }
        with open(f"newscard_{n}.json", "w", encoding="utf-8") as f:
            json.dump(card_data, f, indent=2)

        posts_txt.append(f"{'='*50}\n{n}. NEWS CARD\n{'='*50}\nCAPTION:\n{item['caption']}\n")

    with open("instagram_posts_today.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(posts_txt))
    print("✅ Created all newscard_*.json and instagram_posts_today.txt")


def render_all_visuals_and_reels():
    print("\n--- Building PNG Cards with Chrome Headless ---")
    try:
        build_instagram_visuals.main()
    except Exception as e:
        print(f"Warning in visual build: {e}")

    print("\n--- Rendering 5 AI Video Reels with hi-IN-MadhurNeural Voice ---")
    rendered = generate_news_reel.render_all_daily_reels()
    print(f"✅ Rendered {len(rendered)} BRICS Reels!")
    return rendered


def publish_brics_to_instagram():
    print("\n--- Publishing BRICS Reels to Instagram (3-min / 180s interval) ---")
    publish_to_instagram.main()


if __name__ == "__main__":
    setup_brics_files()
    render_all_visuals_and_reels()
    publish_brics_to_instagram()
