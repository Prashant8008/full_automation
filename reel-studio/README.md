# Reel Studio

Only what is needed to make and post the daily defence reels
(a hero story, a news reel, a WAT practice reel and an SRT practice reel). Copied from the main
`automation` folder on 10 Dec 2026; the old folder is untouched.

## Run
```
pip install -r requirements.txt
run_reels.bat                 # generate + post to Instagram and YouTube
run_reels.bat --generate      # build reels into .\output only, post nothing
run_reels.bat --publish       # post what is already in .\output
```
Reels need Node 22+ and Google Chrome. On the PC Telegram is off: add `--telegram` to post there too.

## How a reel is made
English only, 30 to 65 seconds: hook, facts, a quiz with a countdown, the answer, one question for the comments.
1. `plan_daily_posts.py` keeps defence stories only and picks the one most worth watching.
2. `reel_script.py` reads the whole article and writes the script. Numbers and quiz answers must be in the article,
   and a second check looks for added facts. A script that fails is rewritten, then replaced by a plain one.
3. `real_photos.py` finds free photos on Wikimedia Commons (credit shown on screen). No honest photo: a text card.
4. `reel_voice.py` records one natural Indian English voice (Gemini, free, about 10 recordings a day) and times each word.
   If Gemini is used up, Microsoft's Indian English voice reads it.
5. `faceless_reel.py` draws the video.

SSB reels are practice only: words and situations with a sample answer from `ssb_practice.json`. No tips, no advice, no judging.
Hero reels use the checked scripts in `assets/heroes/scripts/`. Each line carries the sentence of the source that proves it.
`src/core/story.js` holds the cartoon scenes; the script names one for every line.
Every reel is labelled as AI: on the picture, in the caption, and in the Instagram and YouTube upload settings.

## Automatic posting
GitHub Actions makes and posts the Instagram reels every day, with the PC off: `.github/workflows/reel_studio_daily.yml`
in the GitHub repo. It reads the keys from the repo's secrets and saves the logs back, so nothing repeats.
It also sends them to Telegram, and to YouTube when `YOUTUBE_POSTING` in that file is `on`.
Until then the PC posts to YouTube (`run_reels.bat --publish --skip-instagram`).

## Credentials
`.env`, `client_secret.json` and `youtube_token.pickle` were copied from the
main folder. They are gitignored here: never commit them. `.env.example` lists
the keys. If you rotate a key, update it in this folder's `.env`.
If YouTube asks you to log in again, run `python auth_youtube.py`.

## Safety change
The old pipeline served the whole folder (including `.env` and the YouTube
token) on port 8000 through ngrok. Here `serve_output.py` serves only
png/jpg/mp4 files inside `.\output`, on 127.0.0.1. Reels upload straight to
Meta and need no public URL at all.

## What is where
| File | Job |
|---|---|
| run.py | the one entry point |
| fetch_ai_news_rss.py, fetch_additional_sources.py | pull defence news |
| plan_daily_posts.py | pick the day's mix (NEWS_COUNT, HERO_COUNT) |
| generate_instagram_posts.py, reel_script.py | captions and scripts |
| gemini_api.py, reel_voice.py, real_photos.py | writing, voice, photos |
| build_instagram_visuals.py + *-template.html | cover cards |
| generate_news_reel.py, faceless_reel.py, reel_router.py | render reels |
| faceless-shorts/styles/defence-brief | animated reel style (photos, quiz, maps, timelines, hero stories, music) |
| hero_stories.py, hero_stories.json | bravery stories (facts only) |
| publish_to_instagram/youtube/telegram.py | posting |
| *-log.json | what was already posted, so nothing repeats |
