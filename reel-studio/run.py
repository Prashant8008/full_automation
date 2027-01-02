"""Reel Studio: one command to generate and post the daily defence reels.

Daily mix (default): 1 hero bravery-story reel, 1 news reel, 1 WAT and 1 SRT practice reel.
Run by Windows Task Scheduler (ReelStudio_Generate 11:00, ReelStudio_Publish 12:30 IST).
  python run.py              # generate + publish (Instagram and YouTube)
  python run.py --generate   # build reels only, nothing is posted
  python run.py --publish    # post what is already in ./output
"""
import argparse
import os
import subprocess
import sys
import time

from dotenv import load_dotenv

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
load_dotenv(os.path.join(ROOT, ".env"))
PY = sys.executable


def step(cmd, desc, required=True):
    print(f"\n{'=' * 50}\n▶ {desc}\n  {' '.join(cmd)}\n{'=' * 50}", flush=True)
    rc = subprocess.run(cmd, cwd=ROOT).returncode
    if rc != 0 and required:
        print(f"❌ {desc} failed (exit {rc})")
        sys.exit(rc)
    return rc


def generate(args):
    plan = [PY, "plan_daily_posts.py", "--count", str(args.count)]
    if args.require_new:
        plan.append("--require-new")
    if args.news_only:
        plan.append("--news-only")
    if args.heroes_only:
        plan.append("--heroes-only")
    if args.heroes is not None:
        plan.extend(["--heroes", str(args.heroes)])

    if not args.heroes_only:
        step([PY, "fetch_ai_news_rss.py"], "Fetch defence news (RSS)", required=False)
        step([PY, "fetch_additional_sources.py"], "Fetch extra news sources", required=False)
    rc = subprocess.run(plan, cwd=ROOT).returncode
    if rc == 2:
        print("ℹ️ No new news since the last run: nothing to post.")
        sys.exit(0)
    if rc != 0:
        print("❌ Post planning failed")
        sys.exit(rc)
    if not args.heroes_only:
        step([PY, "fetch_card_images.py"], "Fetch card background images", required=False)
    step([PY, "generate_instagram_posts.py"], "Write captions + scripts (Gemini)")
    step([PY, "build_instagram_visuals.py"], "Render still cards", required=False)
    step([PY, "generate_news_reel.py", "--all"], "Render reels")
    step([PY, "update_logs_today.py"], "Update run logs", required=False)


def publish(args):
    if not args.skip_youtube and os.path.exists("youtube_token.pickle"):
        step([PY, "publish_to_youtube.py", "--all"], "YouTube Shorts", required=False)

    # before Instagram, which waits between posts
    if args.telegram and os.environ.get("TELEGRAM_BOT_TOKEN", "").strip() and os.environ.get("TELEGRAM_CHAT_ID", "").strip():  # never guess the chat
        step([PY, "publish_to_telegram.py"], "Telegram", required=False)

    if not args.skip_instagram:
        server = subprocess.Popen([PY, "serve_output.py", "8000"], cwd=ROOT)
        time.sleep(2)
        try:
            cmd = [PY, "publish_to_instagram.py", "--immediate", "--stagger-sec", str(args.stagger_sec)]
            step(cmd, "Instagram", required=False)
        finally:
            server.terminate()
            server.wait()

    step([PY, "cleanup_pipeline.py", "--stage", "after_publish"], "Clean up", required=False)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--generate", action="store_true", help="only build reels")
    ap.add_argument("--publish", action="store_true", help="only post what is in ./output")
    ap.add_argument("--count", type=int, default=4, help="posts to plan (default 4: hero + news + WAT + SRT)")
    ap.add_argument("--require-new", action="store_true", help="exit if there is no new news")
    ap.add_argument("--news-only", action="store_true", help="skip SSB/hero posts")
    ap.add_argument("--heroes-only", action="store_true", help="only generate/post hero bravery-story reels")
    ap.add_argument("--heroes", type=int, default=None, help="number of hero stories to plan")
    ap.add_argument("--stagger-sec", type=int, default=5400, help="gap between Instagram posts (default 90 min, keeps posts in the daytime)")
    ap.add_argument("--skip-youtube", action="store_true")
    ap.add_argument("--skip-instagram", action="store_true", help="used on the PC: GitHub posts to Instagram")
    ap.add_argument("--telegram", action="store_true", help="also post to Telegram (off by default)")
    ap.add_argument("--skip-telegram", action="store_true", help=argparse.SUPPRESS)  # old name, already the default
    args = ap.parse_args()

    both = not args.generate and not args.publish
    print("🚀 REEL STUDIO")
    if both or args.generate:
        generate(args)  # no cleanup here: --publish later needs the captions + card JSON
    if both or args.publish:
        publish(args)
    print("\n✅ DONE")


if __name__ == "__main__":
    main()
