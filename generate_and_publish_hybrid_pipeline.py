import os
import sys
import json
import time
import subprocess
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

HYBRID_POSTS = [
    {
        "num": 1,
        "badge": "METRO CLAMPDOWN",
        "headline": "OVER 50 METRO STATIONS RESTRICTED ACROSS CENTRAL DELHI AS PROTESTS SPREAD",
        "spoken_script": "Delhi Metro aur traffic par aayi hai ek bohot badi emergency update! Jantar Mantar aur New Delhi area mein protest ko dekhte hue 50 se zyada metro stations par entry aur exit restrict kar di gayi hai. Connaught Place aur India Gate ke aas paas massive barricading aur traffic diversions lagaye gaye hain jisse daily commuters ko kaafi pareshani ho rahi hai. Kya security measures ke naam par poore shehar ko rokna sahi hai? Comments mein apni raye share kijiye aur follow kijiye SSB Connect!",
        "topic": "Delhi Metro & Traffic Restrictions",
        "highlights": ["Over 50 Metro Stations Restricted", "Central Delhi Border Diversions", "Commuter Disruption"],
        "bg_image": "assets/metro_barricade.jpg",
        "caption": """OVER 50 METRO STATIONS RESTRICTED IN CENTRAL DELHI! 🇮🇳🚇
📍 Connaught Place & Barakhamba, New Delhi

Jantar Mantar aur Lutyens' Delhi mein ongoing protest ke chalte Delhi Metro Rail Corporation aur Delhi Police ne major travel restrictions impose kar di hain.

Current Ground Situation:
• Entry and exit restricted across key central stations including Rajiv Chowk, Patel Chowk aur Central Secretariat.
• Heavy traffic diversions around Connaught Place, India Gate & Mandi House.
• Delhi Police enforcing Section 144/163 around high-security zones.
• Office goers aur general public ko major delays ka samna karna pad raha hai.

Kya peaceful protests ke dauran traffic aur metro band karna justified hai? Share your thoughts below! 👇

Follow @ssb.connect for daily SSB prep & defence updates.

#DelhiMetro #JantarMantar #DelhiPolice #DelhiTraffic #BarakhambaRoad #CurrentAffairs #SSBConnect"""
    },
    {
        "num": 2,
        "badge": "ECI STATEMENT",
        "headline": "ELECTION COMMISSION BREAKS SILENCE ON SPECIAL INTENSIVE REVISION & DEMANDS",
        "spoken_script": "Jantar Mantar protest ke beech Election Commission of India ne aakhirkar apni clarification de di hai! Commission ne saaf kiya hai ki Special Intensive Revision ka poora process statutory aur transparent framework ke tahat conduct ho raha hai, aur kisi bhi legitimate voter ka naam nahi hataya jayega. Halanki opposition aur protest groups iss safai se bilkul satisfied nahi hain. Kya ECI ko all-party consultation bulana chahiye? Comments mein share kijiye aur follow kijiye SSB Connect!",
        "topic": "Election Commission Clarification on SIR",
        "highlights": ["ECI Breaks Silence", "Special Intensive Revision", "Demands All-Party Meet"],
        "bg_image": "assets/jantar_mantar_2.jpg",
        "caption": """ELECTION COMMISSION ISSUES FORMAL CLARIFICATION ON SIR! 🇮🇳🗳️
📍 Nirvachan Sadan, New Delhi

Jantar Mantar aur Parliament Street par chal rahe widespread agitation ke baad Election Commission of India ne electoral roll revision par apna official statement release kiya hai.

Key Points from ECI Clarification:
• Special Intensive Revision (SIR) standard legal provisions aur verification protocols follow karta hai.
• Genuine voters ke deletion ke allegations ko Commission ne baseless bataya.
• Citizens aur political parties ko claims & objections file karne ka full window diya gaya hai.
• Protesting youth aur student groups ne formal audit ki maang repeat ki hai.

Aapke anusaar kya electoral roll revision mein aur transparency ki zaroorat hai? Let us know below! 👇

Follow @ssb.connect for daily SSB prep & defence updates.

#ElectionCommission #ECI #SIR2026 #ElectoralRolls #DemocracyInAction #NationalAffairs #SSBConnect"""
    },
    {
        "num": 3,
        "badge": "STUDENT SOLIDARITY",
        "headline": "STUDENT UNIONS & OPPOSITION MARCH TOWARDS PARLIAMENT STREET IN SOLIDARITY",
        "spoken_script": "Jantar Mantar protest ab poori Delhi mein failta ja raha hai! DU, JNU aur Jamia ke student groups ke sath opposition leaders ne Connaught Place se Parliament Street ki taraf massive solidarity march nikali hai. Detained students aur youth leaders ki immediate release ki demand ki ja rahi hai, jabki police ne water cannons aur tear gas units ko standby par rakha hai. Yeh protest ab kis disha mein jayega? Comment karke zaroor batayein aur follow kijiye SSB Connect!",
        "topic": "Student & Opposition Solidarity March",
        "highlights": ["Student Unions March", "Connaught Place Solidarity", "Demand Immediate Release"],
        "bg_image": "assets/jantar_mantar_3.jpg",
        "caption": """STUDENTS & OPPOSITION LEADERS JOIN SOLIDARITY MARCH! 🇮🇳✊
📍 Parliament Street, New Delhi

Delhi ke prominent universities ke students aur opposition representatives ne Jantar Mantar par detained youth leaders ke support mein ek bada solidarity march organize kiya.

March Highlights:
• Demonstration demanding prompt release of activists detained over the weekend.
• Chants and banners calling for fair institutional governance.
• Rapid Action Force (RAF) and riot-control units stationed around Parliament Street.
• Peaceful dispersal urged by senior Delhi Police officials.

Desh ke youth aur democratic protests par aapka kya viewpoint hai? Comment box mein zaroor likhein! 👇

Follow @ssb.connect for daily SSB prep & defence updates.

#StudentProtest #DelhiUniversity #JNU #ParliamentStreet #NationalSecurity #IndiaNews #SSBConnect"""
    },
    {
        "num": 4,
        "badge": "DRDO MISSILE TEST",
        "headline": "DRDO SUCCESSFULLY FLIGHT-TESTS LONG-RANGE LAND ATTACK CRUISE MISSILE (LRLACM)",
        "spoken_script": "Indian Defence ke liye aayi hai ek bohot badi breaking update! DRDO ne Dr APJ Abdul Kalam Island se indigenously developed Long-Range Land Attack Cruise Missile ka successful flight test kiya hai. Iss missile ne pinpoint accuracy ke sath apne target ko hit kiya, jo Bharat ki deep-strike capabilities ko aur bhi deadly banata hai. Bharat ke indigenous defence par aapka kya kehna hai? Follow kijiye SSB Connect daily defence updates ke liye!",
        "topic": "DRDO LRLACM Cruise Missile Flight Test",
        "highlights": ["DRDO Flight-Tests LRLACM", "Long-Range Cruise Missile", "Deep-Strike Precision"],
        "bg_image": "assets/drdo_missile_launch.jpg",
        "caption": """DRDO FLIGHT-TESTS INDIGENOUS LONG-RANGE CRUISE MISSILE! 🇮🇳🚀
📍 Dr APJ Abdul Kalam Island, Odisha

India's Defence Research and Development Organisation (DRDO) has successfully conducted the maiden flight trials of the indigenous Long-Range Land Attack Cruise Missile (LRLACM).

Strategic Highlights:
• Launched from Dr APJ Abdul Kalam Island off the coast of Odisha.
• Sub-sonic cruise speed with terrain hugging and waypoint navigation capabilities.
• Tracked by multiple radar and electro-optical sensors deployed along the flight corridor.
• Designed for precision strikes against high-value strategic targets deep inside enemy lines.

Atmanirbhar Bharat defence innovation par aapko kitna garv hai? Share your pride below! 👇

Follow @ssb.connect for daily SSB prep & defence updates.

#DRDO #LRLACM #CruiseMissile #MakeInIndia #AtmanirbharBharat #IndianDefence #SSBConnect"""
    },
    {
        "num": 5,
        "badge": "STEALTH COMBAT DRONE",
        "headline": "INDIA'S GHATAK STEALTH UCAV TAKES MAJOR LEAP: ADE & L&T PARTNER FOR FULL-SCALE TESTING",
        "spoken_script": "Bharat ke 6th-gen Ghatak stealth combat drone par aayi hai ek shaandar update! DRDO ki Aeronautical Development Establishment aur Larsen & Toubro ne Ghatak ke full-scale Ground Test Vehicle aur static testing ke liye partnership ki hai. Yeh unmanned flying-wing stealth bomber dushman ke radar ko chakma dekar andar ghusne mein saksham hoga. Kya Ghatak drone Bharat ka sabse lethal weapon banega? Comments mein batayein aur follow kijiye SSB Connect!",
        "topic": "Ghatak Stealth Drone Testing Acceleration",
        "highlights": ["Ghatak Stealth UCAV", "ADE & L&T Partnership", "Unmanned Stealth Bomber"],
        "bg_image": "assets/defence_drone.png",
        "caption": """INDIA'S GHATAK STEALTH DRONE PROGRAM ACCELERATES! 🇮🇳🦅
📍 ADE Bengaluru, Karnataka

India's classified Ghatak Stealth Unmanned Combat Aerial Vehicle (UCAV) has crossed a monumental milestone as DRDO's ADE partners with Larsen & Toubro for full-scale prototype testing.

Program Highlights:
• Flying-wing stealth design offering extremely low radar cross-section (RCS).
• Development of Ground Test Vehicles (GTV) and full-scale static airframes underway.
• Capable of penetrating contested airspace with precision guided munitions in internal bays.
• Powered by indigenous dry Kaveri derivative engines for deep-strike strike missions.

Kya unmanned stealth drones hi modern air combat ka future hain? Tell us below! 👇

Follow @ssb.connect for daily SSB prep & defence updates.

#GhatakDrone #ADE #DRDO #StealthUCAV #IndianAirForce #DefenceTech #SSBConnect"""
    },
    {
        "num": 6,
        "badge": "AIR FORCE SUPERIORITY",
        "headline": "IAF TO INTEGRATE INDIGENOUS RUDRAM-1 ANTI-RADIATION MISSILE ON TEJAS MK1A & MIRAGE 2000",
        "spoken_script": "Indian Air Force ke strike power mein hone ja raha hai ek bada izafa! Bharat ki indigenous Rudram-1 anti-radiation missile ko ab Tejas Mk1A aur Mirage 2000 fighter jets par integrate kiya ja raha hai. Dushman ke air defence radars aur communication systems ko tabah karne ke liye yeh missile ek master weapon hai. Hamari air superiority par aapki kya raye hai? Comments mein zaroor batayein aur follow kijiye SSB Connect!",
        "topic": "Rudram-1 Anti-Radiation Integration on Tejas Mk1A",
        "highlights": ["Rudram-1 Anti-Radiation", "Tejas Mk1A Integration", "IAF Radar Suppression"],
        "bg_image": "assets/defence_jet.png",
        "caption": """IAF EXPANDS RUDRAM-1 ANTI-RADIATION MISSILE FLEET! 🇮🇳⚡
📍 IAF Operational Command, India

Indian Air Force is expanding the operational deployment of its indigenous Rudram-1 Next Generation Anti-Radiation Missile (NGARM) across frontline fighter fleets.

Operational Advantages:
• SEAD (Suppression of Enemy Air Defences) missile designed to take down adversary radar stations.
• Integration expanding to Tejas Mk1A light combat aircraft and Mirage 2000 multirole fighters.
• Dual-pulse rocket motor delivering high terminal engagement speeds up to Mach 2+.
• Millimeter wave (MMW) seeker enabling pinpoint tracking even after enemy radar shut-off.

How crucial is indigenous electronic warfare & SEAD capability for the IAF? Share your thoughts below! 👇

Follow @ssb.connect for daily SSB prep & defence updates.

#IndianAirForce #Rudram1 #TejasMk1A #IAF #SEAD #DefenceNews #NationalSecurity #SSBConnect"""
    }
]


def setup_hybrid_files():
    print(f"\n--- Preparing 6 Articles (3 Jantar Mantar Protest + 3 Defence Updates) ---")
    plan = {
        "num_posts": len(HYBRID_POSTS),
        "post_types": ["NewsCard"] * len(HYBRID_POSTS),
        "topic": "3 Protest Developments + 3 Major Defence Updates"
    }
    with open("daily_post_plan.json", "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2)

    posts_txt = []
    for item in HYBRID_POSTS:
        n = item["num"]
        card_data = {
            "card_type": "NewsCard",
            "badge": item["badge"],
            "headline": item["headline"],
            "spoken_script": item["spoken_script"],
            "highlight_phrases": item["highlights"],
            "image_source": "Source: Ground Reports & MoD | @ssb.connect",
            "topic": item["topic"],
            "background_image": item["bg_image"]
        }
        with open(f"newscard_{n}.json", "w", encoding="utf-8") as f:
            json.dump(card_data, f, indent=2)

        posts_txt.append(f"{'='*50}\n{n}. NEWS CARD\n{'='*50}\nCAPTION:\n{item['caption']}\n")

    with open("instagram_posts_today.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(posts_txt))
    print("✅ Created all 6 newscard_*.json and instagram_posts_today.txt files")


def render_all_visuals_and_reels():
    print("\n--- Building 6 PNG Cards with Chrome Headless ---")
    try:
        build_instagram_visuals.main()
    except Exception as e:
        print(f"Warning in visual build: {e}")

    print("\n--- Rendering 6 AI Kinetic Video Reels with hi-IN-MadhurNeural Voice ---")
    rendered = generate_news_reel.render_all_daily_reels()
    print(f"✅ Rendered {len(rendered)} Reels in output/!")
    return rendered


def publish_to_platforms(stagger_sec=30, skip_telegram=False):
    print(f"\n--- Publishing 6 Reels to Instagram (Immediate mode, {stagger_sec}s stagger) ---")
    publish_args = ["publish_to_instagram.py", "--immediate", "--stagger-sec", str(stagger_sec)]
    subprocess.run([sys.executable] + publish_args, check=False)

    if not skip_telegram and os.environ.get("TELEGRAM_BOT_TOKEN"):
        print("\n--- Delivering 6 Reels to Telegram Channel/Chat ---")
        subprocess.run([sys.executable, "publish_to_telegram.py"], check=False)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Hybrid 6 Articles Reels Pipeline")
    parser.add_argument("--generate-only", action="store_true", help="Only generate cards and reels, do not publish")
    parser.add_argument("--publish-only", action="store_true", help="Only publish existing rendered reels")
    parser.add_argument("--stagger-sec", type=int, default=30, help="Seconds between Instagram posts")
    parser.add_argument("--skip-telegram", action="store_true", help="Skip Telegram delivery")
    args = parser.parse_args()

    if not args.publish_only:
        setup_hybrid_files()
        render_all_visuals_and_reels()

    if not args.generate_only:
        publish_to_platforms(stagger_sec=args.stagger_sec, skip_telegram=args.skip_telegram)

    print("\n🎉 All 6 Articles Pipeline completed successfully!")


if __name__ == "__main__":
    main()
