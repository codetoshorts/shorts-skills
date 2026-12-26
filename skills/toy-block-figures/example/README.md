# Example: The Red Number

Our own characters: a man in an orange cap and a green striped shirt, his boss in a grey suit, and a pigeon. Everyone has a red number over the head.
The boss has just reached zero. `still.png` was made by this very code, with the commands below.

```
python3 TOOLS/new_project.py demo --example
cd demo
python3 TOOLS/run.py draw.py                                                     draws the faces and the numbers (open cards/faces_hero.png)
python3 TOOLS/blender.py run scene.py -- --still renders/still_1.png             the still
python3 TOOLS/run.py draw.py --caption renders/still_1.png                       the still with its caption
python3 TOOLS/blender.py run scene.py --timeout 3600 -- --frames renders/draft_1 --scale 0.35 --samples 8
python3 TOOLS/captions.py captions.json --style caption_style.json --out captions_png --seconds 3
python3 TOOLS/join.py renders/draft_1 --captions captions_png --rough --out demo.mp4
```

`TOOLS` is the `tools` folder of this skill. On Windows write `python` instead of `python3`.

| File | What to look at |
|---|---|
| `numbers.json` | the look (sizes, light, colors), the two characters, the street, the caption |
| `shots.json` | 3 seconds, two shots: 0.0-1.5 the boss reaches zero and something lands on him; 1.5-3.0 you look up and yours says three |
| `captions.json` | two captions, one red word each |
| `story.md` | the beats and the 42 words of the whole 15 seconds |

**Time.** Measured on a recent Apple Silicon Mac with Blender 5.3 and the fast engine: the still, 1 second (2 at full size); the 90 frames of the rough video,
10 seconds; with `--engine cycles` the still takes 4 seconds. An older computer can need many times more: time one frame first.

**Change one thing and render again:** the color of `shirt`, `"hat": {"kind": "chef", "color": "#FBFAF5"}`, `"face": "smug"`, `"sign": "7"` (then draw.py
again), or `"kind": "park"` in `place`.

**Another one:** `../example.png`, a librarian and a late reader, was made only by changing `characters`, `place` and `caption` in `numbers.json`.
