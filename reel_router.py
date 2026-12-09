"""
reel_router.py
Content-Aware Intelligent Reel Router:
Automatically analyzes the news story / SSB topic and assigns the optimal video production format:
1. '3d_map': 3D Tactical Map & Globe Arcs (Paper Atlas / Globe) for Geopolitics, Borders (LAC/LOC), Navy, Territorial Standoffs
2. '3d_cutaway': 3D Hardware & Science Cutaway (Deep Dive) for Weapons, Jets, Radars, Aerospace, Physics, Defense Tech
3. 'studio_desk': Hybrid 3D Studio Desk with Stickman News Anchor for Breaking Bulletins, Policy, General News, and SSB Prep
"""

import os
import re
import json


def classify_story_format(card_data):
    """
    Analyzes card data dictionary (headline, topic, spoken_script, badge, card_type)
    and returns: '3d_map' | '3d_cutaway' | 'studio_desk'
    """
    card_type = card_data.get("card_type", "")
    if card_type == "SSBCard":
        # SSB tips are best delivered by the mentor at the studio desk
        return "studio_desk"

    text = " ".join([
        str(card_data.get("headline", "")),
        str(card_data.get("topic", "")),
        str(card_data.get("badge", "")),
        str(card_data.get("spoken_script", ""))
    ]).lower()

    # 1. Hardware, Weapons, Radars, Jets, Submarines, Cutaway Mechanics
    hardware_keywords = [
        "radar", "engine", "missile", "warhead", "hypersonic", "stealth",
        "fighter jet", "tejas", "rafale", "su-30", "brahmos", "akash", "pinaka",
        "tank", "zorawar", "t-90", "submarine", "scorpene", "torpedo", "propulsion",
        "satellite", "isro", "drdo", "semiconductor", "payload", "drone", "uav"
    ]
    hw_hits = sum(1 for k in hardware_keywords if re.search(r"\b" + re.escape(k) + r"\b", text))

    # 2. Geopolitics, Borders, Maritime, Territorial, Deployment Routes
    map_keywords = [
        "border", "lac", "loc", "tewang", "ladakh", "arunachal", "navy", "sea",
        "ocean", "strait", "red sea", "malacca", "south china sea", "patrol",
        "carrier", "deploy", "corridor", "galwan", "pangong", "depsang", "doklam", "tawang", "china", "pakistan", "heliport", "airbase", "chabahar", "brics", "quad", "taiwan",
        "standoff", "territory", "maritime", "coastal", "island", "andaman"
    ]
    map_hits = sum(1 for k in map_keywords if re.search(r"\b" + re.escape(k) + r"\b", text))
    # the stronger signal wins; a tie goes to hardware (a named weapon is the more specific subject)
    if hw_hits and hw_hits >= map_hits:
        return "3d_cutaway"
    if map_hits:
        return "3d_map"

    # 3. Default to the dynamic studio news desk anchor
    return "studio_desk"


def get_format_display_name(format_key):
    names = {
        "3d_map": "🗺️ 3D Tactical Map (Paper Atlas / Globe)",
        "3d_cutaway": "🔬 3D Hardware Cutaway (Deep Dive)",
        "studio_desk": "🎙️ Hybrid Studio Desk (Anchor Mascot)"
    }
    return names.get(format_key, "Studio Desk")
