# Example: the farmer, the cow and the sandwich

Our own characters and our own story, drawn and rendered by the code of this folder. You may use and change them (MIT).

![still](still.png)

| File | What it shows |
|---|---|
| `still.png` | the still at full size, with its caption |
| `numbers.json` | the farmer, the cow, the rider, the meadow and all the sizes |
| `shots.json` | 2.8 s of movement: the rider bumps into the cow, the sandwich flies and lands on her back; she keeps chewing |
| `captions.json` | three captions for those 2.8 s |
| `story.md` | beats, script and shots of the whole 15 s |
| `other_place.json`, `other_place.png` | the same code with other settings: a baker in the snow. Only the settings changed |

## Run it
`TOOLS` is the `tools` folder of the skill. On Windows, `python` instead of `python3`.

```
python3 TOOLS/new_project.py demo --example
cd demo
python3 TOOLS/run.py draw.py
python3 TOOLS/blender.py run scene.py -- --still renders/still_1.png --scale 1 --samples 48
python3 TOOLS/run.py draw.py caption renders/still_1.png "one cow"
python3 TOOLS/run.py motion.py
python3 TOOLS/blender.py run scene.py -- --frames renders/draft_1
python3 TOOLS/run.py draw.py style
python3 TOOLS/captions.py captions.json --style caption_style.json --out captions_png --seconds 2.8
python3 TOOLS/join.py renders/draft_1 --captions captions_png --out draft.mp4 --rough
```

The baker: copy `other_place.json` over `numbers.json` and repeat `draw.py` and the still (`shots.json` belongs to the cow).

## How long it took
On one Mac with an M5 Pro chip and Blender 5.3; a computer without a good graphics card can need many times more.

| Step | Time |
|---|---|
| all the drawings and the sky | 3 s |
| the still, 1080x1920, 48 samples | 2 s |
| 84 rough frames, 540x960 | 15 s |
| 84 frames, 1080x1920, 48 samples | 54 s |

## Change first
1. In `numbers.json`, at the end, `farmer`: hat, colors, what he holds.
2. `still`: who stands where.
3. `place`: grass 0 and other `ground_rows` make snow or sand.

There is no voice and no sound here: record yours.
