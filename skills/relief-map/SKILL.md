---
name: relief-map
description: "Makes vertical Shorts with a 3D relief map between any two real places: two tinted lands, a sea that drains away, thin contour lines, one yellow measuring line with one number, and country names on the map. How: measures a reference frame with a script, builds the map from open coastline data in free Blender with those numbers, overlays, fixes one number at a time, then animates to the voice. Use when the user types /relief-map or asks for a map Short, a geography or 'why is there no bridge' video, two countries almost touching, draining a strait or the ocean, a distance between two coasts, or an animated map of a place. Not for cartoon characters, toy figures or streets at night."
---

# Relief map Shorts

Tools folder: `${CLAUDE_SKILL_DIR}/tools`, called `TOOLS` below. If you still see the braces, it is the `tools` folder next to this file.
All commands are in `TOOLS/TOOLS.md`. On Windows write `python` instead of `python3`.

## What it makes
About 15 seconds, vertical 1080x1920, 30 fps: a map in relief seen almost from straight above. Two lands get a color when they are named, one yellow line
measures the gap, the sea drains and answers a question. No characters: **one true thing about a real place that sounds impossible** carries it.
The usual trap: two small islands floating in open sea, seen from a tilted camera. In this style both lands are big and run off the frame.
Needs: Claude Code (paid plan), Blender (free), Python 3.9+. No views or income are promised.

**What is real and what is not.** The coasts are real but simplified (Natural Earth 1:50m, public domain, no credit needed). **The seabed is an invented
illustration, not depth data**, and the colors of the lands are not satellite pictures. Tell the user, and never call the seabed a chart. Only the numbers
written on the map are facts, and they need a source.

## Rules
1. **Measure, do not guess.** Every size, angle and color comes from `measurements.md` or from `numbers.json`. Never "make it better": one number at a time.
2. **Look at every picture you make** and say first what is wrong.
3. **The look is measured, the content is the user's own.** Own place, question, sentences, icons and ending. If the user asks for the same strait, question
   and sentences as the reference, say why not and offer another place.
4. **The reference is only for measuring.** Never put `reference.png` or an overlay in the finished video, a thumbnail or a public folder.
5. **One still, then a small rough video, then full quality.** Stop and show the user after the still, after the story and after the rough video.
6. **Voice first.** Shots and captions follow `words.json`, never times written by hand once there is a voice.
7. **Nothing that costs money or uploads something without a clear yes.** Everything here is local and free apart from Claude Code itself.
8. **One render at a time.** Say how long it will take: time one frame, multiply. Long renders go in the background; finished frames are kept.
9. **Delete nothing.** New version, new folder (`renders/draft_2`).
10. **Every number said or written on the map has its line in `sources.md` first**: the link, what the page says, the date you opened it. Look for two sources.
    If they disagree, say "about" or leave it out. Never invent a source, and never take a number from the drawing of the seabed. New data files
    (satellite, elevation, sounds) also need a line with their license, and tell the user which ones ask for a credit in the description.

## Step 0. Start
`python3 TOOLS/setup.py --check`; if something is MISSING, `python3 TOOLS/setup.py` and explain to the user what only they can install.
`python3 TOOLS/new_project.py my_short`, then work inside `my_short`. Ask three things at most: the two places, the question, is there a reference.
No reference: say that the starting values of `numbers.json` are used, skip steps 1 and 3 and compare with those values.

## Step 1. Measure the reference
Best frame: both lands tinted, sea drained, line and names visible. `python3 TOOLS/measure.py start reference.png`, open `measure/grid.png` and read the
positions there. The x,y and colors below are examples: use those of the reference. Open the check picture after each one.

| Command after `python3 TOOLS/measure.py` | Goes to `numbers.json` |
|---|---|
| `share land_a --color "#565CBB" --tol 45` (`area_pct`, `piece1_edges`) | `land_a_share`. The edges must not be `none` |
| `share land_b --color "#CF5980" --tol 45` | `land_b_share` |
| `zone land_a_color --box 60,1300,180,1450`, the same for b | `land_a_colors`, `land_b_colors`: the measured one in the middle, plus a darker and a lighter one |
| `zone seabed --box 480,1100,760,1500` (`color`, `lightness`; one dark area and one light area) | `seabed_colors`, `seabed_spread` |
| `zone sea --box 0,340,90,560` | `sea_colors` |
| `angle line --box 340,860,680,1010` | `line_angle` |
| `strokes line_cut --from 500,900 --to 530,990` (straight across the line) | `line_width`, `line_edge`, `line_color` |
| `text name_a --box 20,1130,340,1260 --color "#FFFFFF"` (`line1_capital`) | `label_capital`. A turned name can count as two lines: use the bigger one |
| `strokes name_edge --from x,y --to x,y` across one thick letter | `label_edge`: a dark strip on BOTH sides of the white = its px; none = 0. Do not use the `edge` of `text`: land texture fools it |
| `box name_slope x0,y0,x1,y1` (from the foot of the first letter to the foot of the last) | `label_turn` = atan(height / width) |
| `text distance --box 360,820,620,898 --color "#FCE150"` (box without the line) | `number_capital` |
| `strokes coast --from 680,680 --to 760,690` (across a coast) | `coast_width` |
| `strokes stripes --from 100,1300 --to 160,1300` | `stripe_every`, `stripe_width`; not visible: `stripe_opacity` 0 |
| `text caption --box 0,1300,1080,1480 --color "#FFFFFF"` (`line1_capital`, `line1_baseline`) | `caption_style.json`: `size` = capital / 0.71, `baselines` |
| `missing camera_tilt "one frame does not say it; estimated"` | `cameras.top.angle`: 85-88 if you see no sides of the lands; about 45 if you do |

After each one, change `value` and set `"from": "measurements: land_a.area_pct"`. What you could not measure stays `"starting value"`.
A tinted land with texture is not one even color: use `share` with a high `--tol` and check that the pink part is the land and only the land.

## Step 2. Draw with those numbers
1. The place, in `numbers.json`: `place_a` (left or top) and `place_b` (right or bottom). Codes: `python3 TOOLS/run.py make_map.py --find denmark`.
   `countries` are the lands that get the color; `main` is a lon,lat point on the piece where the line must end (without it, islands under 2% of that land are ignored and the line may still end on an island).
   West and south are negative. Texts go in `signs`, extra lines in `lines`.
2. `python3 TOOLS/run.py make_map.py` (about 10 seconds; `--quick` to try places). It finds the shortest crossing, the turn and the zoom by itself and prints
   the distance. If that distance and the source differ by more than about 10%, look for the reason. Open `map/preview.png`.
3. Write the numbers of the user's place in `signs` (a new project still has those of Dover: `~21 mi`, `~220 ft`) or take those signs out, also from `shots.json`.
   `python3 TOOLS/run.py make_signs.py`, read every WARN (old number, number that does not match the line, letters the font lacks), and look at one file in `signs/`.
4. `python3 TOOLS/blender.py run scene.py -- --still renders/still_1.png`. Open it, and `renders/still_1.json` (place of every sign, ends of the line).

Which numbers need what: place, zoom, colors, coast, contours: `make_map.py` again. Texts and their size: `make_signs.py`. Light, line, cameras, sea: only `scene.py`.

## Step 3. Lay it over
`python3 TOOLS/measure.py compare renders/still_1.png`. Your place has another shape, so tell it where your things are:
`--at NAME=x,y` moves a `region`; for boxes, measure again on your own still. Then `python3 TOOLS/overlay.py reference.png renders/still_1.png` and list
what does not line up, in px, % or degrees. The coasts are different on purpose. Compare: how much each land covers, height of the names, thickness of the line,
lightness of the seabed, row of the caption. To see the caption in the still:
`python3 TOOLS/captions.py still_caption.json --style caption_style.json --out still_caption --only 0`, then add `--caption still_caption/cap_00000.png` to the still.

## Step 4. Fix, one number at a time

| What you see | What to measure | Which number to change |
|---|---|---|
| **Two small islands in open sea** (the mistake we really made: together under 8% of the frame, and the reference had almost 30%) | `share` of both lands, their edges | smaller `km_wide` (closer) until both run off the frame, 12-16% each; or `crossing_at` |
| The map looks like a landscape, the lands have tall sides | the angle of the camera | `cameras.top.angle` 85-88, `land_height` 0.03 |
| Seabed too pale (ours: lightness 135, reference 93) | `zone seabed` | bigger numbers in the middle of `seabed_spread`, or darker `seabed_colors` |
| Long hard shadows on the seabed | look at the coast | none should appear: `scene.py` turns them off. Do not turn them on |
| The names have a dark outline | `strokes name_edge` | `label_edge` 0; only the short soft `label_shadow` |
| The names are small or straight | `text`, `box` | `label_capital`, `label_turn` |
| A name covers a coast, the line or the caption | the `.json` of the still | `"at": [lon, lat]` or `"move": [right, down]` in that sign |
| The coast looks nervous, full of teeth | look | `coast_smooth` and `coast_corner` up; for a real fjord or bay, down |
| A bay or island that people know has disappeared | compare with an atlas | `coast_smooth`, `smallest_island` down, or `extra_islands` by hand (write it in `sources.md`) |
| The map looks upside down or very turned | `turn` printed by make_map.py | `turn` 0, `most_turn`, or swap `place_a` and `place_b` |
| WARN: the camera sees beyond the edge | the camera of that shot | smaller `distance`, `angle` closer to 90, or `look` closer to 540,960 |

Repeat step 3 until nothing says **fix** except what is different on purpose; write those down. **Stop: show the still to the user.**

If the coastline lacks an island that matters (Key West, for Florida to Cuba): draw it in `extra_islands` and give the two ends of the line in `crossing`.

## Step 5. The story
Ask for the transcript of a Short that worked. List its beats in order, one line each, in your own words, without quoting it. Write THREE new stories on those
beats, each with another place or another question. The first sentence speaks to "you". Then
`python3 TOOLS/same_words.py script.txt transcript.txt` and rewrite every line it prints. No transcript: use these beats (also in `story.md`):

1. You are here: two lands with names. 2. How little separates them: one line, one number. 3. The strange fact: nobody did the obvious thing. Why?
4. The sea drains: the answer everybody expects. 5. The turn: that is not the reason. 6. The real obstacle, moving on the map. 7. The last fact, and back to
the first frame.

40-50 words for 15 seconds. One new number for each sentence at most. Look up every fact NOW and fill in `sources.md` (rule 10); a fact without a source goes
out, even a good one. Beware of "the distance between two countries": small islands in the middle can make it false; say "mainland" or name the capes.
**Stop: show the three stories and their sources; the user chooses.**

## Step 6. Motion
1. The user records the voice. `python3 TOOLS/transcribe.py voice.m4a --script script.txt` -> `voice.wav`, `words.json`.
2. `shots.json`: 4 to 6 shots. Times are seconds, or words: `"w12"` = word 12 starts (the first is w0), `"w12e"` = it ends, `"w12-0.2"` = a bit before.
   Each shot goes from one camera of `numbers.json` to another; if the next shot starts with a different camera, that is a cut.
3. `actions`: `tint` and `grow` (`what` = a, b or a line; `gone` = when it goes away again, so that the end joins the start), `show` (`what` = a sign; `end` = it leaves), `sea_drains`, `sea_returns`, `ice`.
   Put each one on the word that names it, never before.
4. Look at moments first: `python3 TOOLS/blender.py run scene.py -- --still renders/look.png --time 1.2,4,7,10`.
5. Rough video, one of every frame but small: `python3 TOOLS/blender.py run scene.py -- --frames renders/draft_1 --scale .25 --samples 8`,
   `python3 TOOLS/sheet.py renders/draft_1 --count 12`, `python3 TOOLS/join.py renders/draft_1 --voice voice.wav --out draft_1.mp4 --rough`.

**What moves:** one thing at a time: the color of a land, the line, the sea, one sign. The camera drifts slowly or tips down once, for the drain.
**What stays still:** the lands, the coast, the contour lines, the sea (no waves, no shine), and names once they have popped in.
Every picture is a pure function of the frame (`motion.py`), so a stopped render goes on where it was. A new version needs a new folder.
**Stop: show the rough video to the user.**

## Step 7. Finish
`python3 TOOLS/captions.py words.json --style caption_style.json --out captions_png --seconds 15`
Full quality in the background: `python3 TOOLS/blender.py run scene.py -- --frames renders/final_1 --scale 1 --samples 32`
`python3 TOOLS/join.py renders/final_1 --voice voice.wav --captions captions_png --out short.mp4`, then `sheet.py short.mp4`, and watch it from start to end.
Give the user the text for the description: the links of `sources.md`, the credits that a license asks for, and "The seabed is an illustration, not to scale".

## Checks
1. Does each land cover 12-16% of the key frame, and does each one touch an edge (`land_a_edges`, `land_b_edges` in `map/map.json`)?
2. Is the camera at 85-88 degrees in the tinted shots, and at 40-50 only for the drain?
3. Is the seabed as light as the reference, plus or minus 8 (`zone seabed`)?
4. Are the names 56 px high (or as measured), turned 6 degrees, and with no outline?
5. Is there one solid yellow line of 14 px that starts and ends exactly on the coasts, with one number next to it?
6. Do names, numbers and the caption (row 1399) not touch each other in any shot, and is everything inside x 30-1050?
7. Does every number have its line in `sources.md`, with the date it was opened? Is the distance of `make_map.py` within 10% of the source?
8. Is the first word "you" or "your", or does "you" come in the first sentence?
9. Did you tell the user, and write in the description, that the seabed is an illustration?
10. Did `make_map.py` and `scene.py` finish with no WARN?

## Commands

| What | Command |
|---|---|
| start | `python3 TOOLS/new_project.py my_short` |
| code of a land | `python3 TOOLS/run.py make_map.py --find NAME` |
| the map | `python3 TOOLS/run.py make_map.py` |
| the signs | `python3 TOOLS/run.py make_signs.py` |
| the still | `python3 TOOLS/blender.py run scene.py -- --still renders/still_1.png` |
| moments of the video | `python3 TOOLS/blender.py run scene.py -- --still renders/look.png --time 1.2,4,7` |
| rough video | `python3 TOOLS/blender.py run scene.py -- --frames renders/draft_1 --scale .25 --samples 8` |
| part of it | add `--from 156 --to 246` (frames) |
| full quality | `python3 TOOLS/blender.py run scene.py -- --frames renders/final_1 --scale 1 --samples 32` |
| captions | `python3 TOOLS/captions.py words.json --style caption_style.json --out captions_png --seconds 15` |
| the MP4 | `python3 TOOLS/join.py renders/final_1 --voice voice.wav --captions captions_png --out short.mp4` |

## Example
`${CLAUDE_SKILL_DIR}/example/README.md`: the Bering Strait, Alaska and mainland Russia, "~50 mi", with story, sources and 15 seconds of motion.
`python3 TOOLS/new_project.py demo --example`, then the map, signs and still commands above. Measured on a Mac with an M5 Pro: map 9 s, full-size still 2 s, 90 small frames 8 s, all 450 small frames 32 s.
A new project starts with another place (the Strait of Dover), so that you see two. To change first: `place_a`, `place_b`, then the texts in `signs`.
First prompts to paste:
- "/relief-map Show me the example still, and then the same map with Denmark and Sweden. One still only."
- "/relief-map Measure reference.png with your script and show me the numbers. Then draw the gap between Tunisia and Sicily with them."
- "/relief-map Give me three questions about real straits, with two sources for each number. Do not draw anything yet."

## Files

| In the project folder | What it is |
|---|---|
| `numbers.json` | the place, every size, angle and color, the cameras, lines and signs: the file you change |
| `shots.json` | the key picture, shots, cameras and actions in time |
| `make_map.py` -> `map/` | coastline + invented seabed -> pictures, heights, `map.json`, `preview.png` |
| `make_signs.py` -> `signs/` | names, numbers and icons as see-through pictures |
| `scene.py` | builds the map in Blender and renders stills or frames |
| `motion.py` | where everything is at any frame |
| `caption_style.json`, `still_caption.json` | size and row of the captions; one word to try them on the still |
| `story.md`, `sources.md` | beats and script; every fact with its link |
| `data/lands_50m.json`, `data/SOURCE.md` | outlines of all the countries, where they come from and their license |
