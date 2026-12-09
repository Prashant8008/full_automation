# Defence Brief (data-driven style)

Animated news reels for @ssb.connect, rendered fully in code: dark tactical HUD, real map outlines
(Natural Earth 1:10m, India point-of-view edition, so J&K and Arunachal follow India's official borders),
blueprint hardware cutaways, spec panels, number counters, word-synced captions.

Unlike the other styles, nothing here is hand-animated per video. `src/shots.js` turns each script line's
`scene` object into a shot, so the daily pipeline can make a reel without anyone writing code.
`faceless_reel.py` (repo root) writes `script.json`, the voice (edge-tts) and timings, then renders.

Scene types: title · map · hardware · stat · quote · points · outro (see the top of `src/shots.js`).
Accent colour follows the router format: 3d_map = green, 3d_cutaway = cyan, studio_desk = saffron.
Hardware kinds: jet, missile, ship, submarine, tank, drone, radar, satellite, helicopter.

Try one:  python faceless_reel.py newscard_1.json output/test.mp4 [--format 3d_map] [--no-gemini]
Needs Node 22+, Google Chrome, ffmpeg, numpy + scipy, edge-tts.
