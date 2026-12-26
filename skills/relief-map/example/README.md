# Example: the Bering Strait

`still.png` is what this code makes, without a caption: Russia in blue, Alaska in pink, the drained sea, one line, "~50 mi". The story asks why there is
no bridge, and answers that the depth is not the problem.

Real: the coasts (Natural Earth 1:50m, simplified) and the numbers written on the map (`sources.md`).
**Invented: the seabed, which is an illustration and not depth data** (the real strait is almost flat), the colors of the lands, and the shape of the
two small islands in the middle.

`example.png` is another map from the same code, made in a test: Florida and Cuba. What changed: the two places, their colors, one hand-drawn island
(the Florida Keys, approximate), `crossing` from Key West, and the distance (about 93 mi: https://en.wikipedia.org/wiki/Straits_of_Florida, opened 2026-12-25;
look for a second source before publishing it).

## Run it
`TOOLS` = the `tools` folder of this skill. On Windows write `python` instead of `python3`.

```
python3 TOOLS/new_project.py demo --example
cd demo
python3 TOOLS/run.py make_map.py
python3 TOOLS/run.py make_signs.py
python3 TOOLS/blender.py run scene.py -- --still renders/still_1.png
```

Three seconds of motion, the sea that drains (small and rough):

```
python3 TOOLS/blender.py run scene.py -- --frames renders/drain_1 --from 156 --to 246 --scale .25 --samples 8
python3 TOOLS/sheet.py renders/drain_1 --count 12
python3 TOOLS/join.py renders/drain_1 --out drain_1.mp4 --rough
```

Measured on a Mac with an M5 Pro and Blender 5.3: map 9 s, `still.png` in full size 2 s, the 90 small frames of the drain 8 s, the whole 15 seconds in
small 32 s. The full-size video was not timed; at about 0.7 s for each frame it should take 5-6 minutes. An older computer can need many times more.

## Files
`numbers.json` place, sizes, colors, cameras, lines and signs · `shots.json` 15 seconds of shots and actions · `story.md` beats and script ·
`sources.md` every fact with its page. The rest comes from `scripts/`.

## Change first
1. `place_a` and `place_b` in `numbers.json` (codes: `make_map.py --find NAME`), and the texts in `signs`.
2. `seed`: another invented seabed. 3. `sea_leaves_to`: the corner where the last water stays.
