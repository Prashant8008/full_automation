"""
generate_news_reel.py
Renders today's reels: each card in daily_post_plan.json becomes output/reel_N.mp4 (see faceless_reel.py).

  python generate_news_reel.py --all        every planned post
  python generate_news_reel.py --post 2     only post 2
A reel that can't be made is left out, and the publishers skip it: better no post than a broken one.
"""
import argparse
import json
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
except Exception:
    pass

from faceless_reel import try_faceless_reel

PREFIX = {"NewsCard": "newscard", "HeroCard": "herocard", "SSBCard": "ssbcard"}


def main():
    ap = argparse.ArgumentParser(description="Render today's reels")
    ap.add_argument("--all", action="store_true", help="every planned post (the default)")
    ap.add_argument("--post", type=int, help="only this post number")
    args = ap.parse_args()
    with open("daily_post_plan.json", encoding="utf-8") as f:
        types = json.load(f).get("post_types", [])
    done, wanted = 0, 0
    for num, ptype in enumerate(types, 1):
        if args.post and num != args.post:
            continue
        wanted += 1
        out = f"output/reel_{num}.mp4"
        if os.path.exists(out):
            os.remove(out)  # yesterday's reel must never go out under today's caption
        try:
            with open(f"{PREFIX.get(ptype, 'ssbcard')}_{num}.json", encoding="utf-8") as f:
                card = json.load(f)
        except (OSError, ValueError) as e:
            print(f"Skipping post {num}: {e}")
            continue
        done += bool(try_faceless_reel(card, out))
    print(f"\n🎉 {done} of {wanted} reels ready in output/")
    sys.exit(0 if done else 1)


if __name__ == "__main__":
    main()
