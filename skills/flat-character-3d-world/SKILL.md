---
name: flat-character-3d-world
description: "Makes a vertical animated Short with a flat 2D cartoon character, like a paper cut-out with a dark outline and stick limbs, standing in a sunny 3D world with depth, grass, sky and long shadows. How: measures a reference frame with a script, draws the user's own characters with those numbers, places them in free Blender, overlays, fixes, then animates to the voice. Use when the user types /flat-character-3d-world or asks for a 2D character in a 3D world, a stickman or cut-out cartoon in a 3D landscape, a bean-head cartoon story Short, or wants to learn the look of such a Short from a screenshot. Not for toy block figures, maps, or night streets seen from above."
---

# A flat character in a 3D world

Tools folder: `${CLAUDE_SKILL_DIR}/tools`, called `TOOLS` below. If you still see the braces, it is the `tools` folder next to this file.
All commands are in `TOOLS/TOOLS.md`. On Windows write `python` instead of `python3`.

## What it makes
A flat cartoon character, clearly drawn, in a world that is clearly 3D: hard sun, strong color, a huge place. About 15 s, vertical 1080x1920, 30 fps,
with a white caption of one or two words at about 70% of the height. The contrast flat/deep carries the style.
The usual trap: describing the face or the head by eye. Alone it looks fine; next to the reference it is another character. Use the traced points.
Needs: Claude Code (paid plan), Blender (free), Python 3.9+. No views or income are promised.

## Rules
1. **Measure, do not guess.** Every size, angle and color comes from `measurements.md` or from `numbers.json`. Never "make it better": one number at a time.
2. **Look at every picture you make** and say first what is wrong.
3. **The look is measured, the content is the user's own.** Own characters, places, objects, sentences, jokes and ending. If the user asks for a known
   character, a brand or somebody's sentences, say why not and offer an own version.
4. **The reference is only for measuring.** Never put `reference.png` or an overlay in the finished video, a thumbnail or a public folder.
5. **One still, then a small rough video, then full quality.** Stop and show the user after the still, after the story and after the rough video.
6. **Voice first.** Shots and captions follow `words.json`, never times written by hand once there is a voice.
7. **Nothing that costs money or uploads something without a clear yes.** Everything here is local and free apart from Claude Code itself.
8. **One render at a time.** Say how long it will take: time one frame, multiply. Long renders go in the background; finished frames are kept.
9. **Delete nothing.** New version, new folder (`renders/draft_2`).
10. **Facts need a source before they are said.** These stories are jokes: if a sentence sounds like a fact (an animal, a law, a record), find a public
    source and save its link in `story.md`, or rewrite it so that it is obviously a joke.

## Step 0. Start
`python3 TOOLS/setup.py --check`; if something is MISSING, `python3 TOOLS/setup.py` and explain to the user what only they can install.
`python3 TOOLS/new_project.py my_short`, then work inside `my_short`. Ask three things at most: the idea, the character or place, is there a reference.
No reference: say that the starting values of `numbers.json` are used, skip steps 1 and 3 and compare with those values.

`numbers.json` is the only settings file. Its top part is the measured look: change `value` and write where it came from, `"from": "measurements: head.width"`.
Its last part, `mine`, is the user's own: `cast` (who, clothes, colors, faces, poses), `still` (who stands where) and `place`.

## Step 1. Measure the reference
Open `measure/grid.png` first and read the points on it. The numbers below are only examples of where things may be.

| Command (`python3 TOOLS/measure.py ...`) | Goes to `numbers.json` |
|---|---|
| `start reference.png` | |
| `region head --at 380,760 --tol 60` (on the skin, away from the eyes; 60 = with its soft shadow) | `head_outline` = `"measure/head_points.json"`; `chin` = feet - `head.bottom` |
| `strokes head_across --from 240,740 --to 520,740` (widest row, from outside to outside) | `head_width` = skin + hair, without the two dark lines; those lines are `line_left` and `line_right`. `head_height` = `head.height` only if nothing covers the top; under a hat, 0.96 x `head_width` |
| `box hat 300,600,480,690`, by hand | `hat_brim` = feet - lower edge of the hat |
| `box figure 280,600,480,1231`, by hand: hat top to soles | `figure_height`; `feet` = lower row |
| `strokes body_40 --from .. --to ..` and `body_70`, across the body at 40% and 70% of its height | `body_width_top`, `body_width_bottom`; `body_low` = feet - lower end of the body; `body_height` |
| `strokes legs --from 330,1106 --to 500,1106` | `limb_width` (dark parts), `leg_gap` (from the middle of one leg to the middle of the other) |
| `box horizon 0,Y,1080,Y+2`, read on the grid | `horizon` |
| `zone sky_1 --box 0,0,1080,60`, then lower ones | `sky_rows`: `[[30, "#.."], ...]`, one pair for each zone: its middle row and its color |
| `zone ground_1 --box 0,700,200,740`, then lower ones, always in the sun | `ground_rows`, same idea, at least five zones down to the bottom |
| `zone front --box 0,1700,1080,1900` and `palette` | `blade_base`, `blade_middle`, `blade_tip`, `cloud_light`, `cloud_shadow` |
| `text caption --box 0,1250,1080,1480 --color "#FFFFFF"` | `caption_baseline`, `caption_edge`; `caption_size` in step 3: write the same word as the reference on my still, measure both, size x its height / my height |

After `region`, open `measure/head.png`: the pink part must be the whole face. If a hat bites the top, that is fine: the drawing completes it.
Shadow: `python3 TOOLS/run.py draw.py sun 390,1085 0,1480` with two px of one shadow, its start first, gives `sun_azimuth`; add the height in px of the
thing that throws it and it also gives `sun_elevation`.
What cannot be measured is written with `measure.py missing NAME "why"`. Camera height and lens cannot be read from one flat frame: keep the starting
values and mark them as missing.

## Step 2. Draw with those numbers
Write the user's character in `mine` > `cast`. What exists already:
- `draw`: `person`, `rider` (on a bicycle), `cow`, `sandwich`, `star`, `dust`, `picture` (the user's own transparent PNG)
- `hat`: bucket, cap, beanie, chef, helmet, none · `top`: shirt, vest, stripes, coat, apron · `shoes`: boots, shoes · `holds`: bell, bread, lantern, flag, null
- `face`: calm, happy, puzzled, angry, sleepy, shock · `pose`: stand, point, arms_up, walk_a, walk_b, sit
- `place` > `things`: fence, tree, pine, rock, house, sign, each with `at` [x, row], `size` in meters and `color`
- the rest of `place`: `grass`, `front_grass`, `flowers` (0 = none, 1 = as in the example) · `clouds` [middle x, lower row, half width, height, gray 0..1]
  · `patch` of bare soil [x, row, half width, half depth, color] · `cast_shadow`: "contact" (soft, under the feet) or "long" (the whole silhouette)
  · `unseen_posts` [x, row, width]: long shadows of things we do not see · `wind`, `cloud_drift`. Snow or sand = no grass + other `ground_rows`, `sky_rows`, `ambient_color`

Anything else (another animal, a new hat) is a new function in the user's `draw.py`, next to the similar one, with the same verbs: `fill`, `line`, `part`, `mass`.
Do not stay with the starting character: change hat, clothes, colors and object, so that it is the user's.

`python3 TOOLS/run.py draw.py`, open `cards/sheet.png` and `cards/sky.png`. Then:
`python3 TOOLS/blender.py run scene.py --timeout 600 -- --still renders/still_1.png`
`python3 TOOLS/run.py draw.py caption renders/still_1.png "one word"` makes `renders/still_1_caption.png`. Open it and say what is wrong.

Positions are px of the frame: `"at": [x, row of the feet]`. Size follows from the row by itself: higher in the frame = farther = smaller. `size` 1 = as measured.
Arms, objects in the hand, bicycle, cow and star grow with `chin`; hat and face grow with `head_width`. So a bigger reference needs only the measured numbers.

## Step 3. Lay it over
For this step put the main character where the reference has its own (same `at`), alone. `renders/still_1.json` says where every card came out.
`python3 TOOLS/measure.py compare renders/still_1_caption.png` (a shape that is elsewhere: `--at head=560,760`)
`python3 TOOLS/overlay.py reference.png renders/still_1_caption.png --outline head`
Open `overlay_side.png` and list everything that does not line up, in pixels or degrees. Clothes, hat, props, clouds and colors of the character are the
user's: different on purpose. Another hat covers another part of the head: then `head height` and `head top` differ on purpose. The row `head line` can count hair as line: trust `strokes` for the thickness.

## Step 4. Fix, one number at a time
| What you see | Measure | Change |
|---|---|---|
| "It is another character", although the face looks fine alone. This is the real mistake of our tutorial: the face was described, not traced | `region head`, the row "outline, distance" in `compare.md` | `head_outline` to the traced file; then `head_width`, `chin` |
| The body is a bean, wider below | `strokes` at 40% and 70% (ours: 124 / 144 px, it had to be 133 / 134) | `body_width_top`, `body_width_bottom` |
| Body too long, legs too short | row where the body ends (ours: 1025, it had to be 1006) | `body_low`, `body_height` |
| Legs too open | `strokes legs` (ours: 65 px, it had to be 42) | `leg_gap` |
| The line looks the same all around, "like a sticker" | `strokes` on both sides of the head | `line_left` thin, `line_right` thick |
| The world looks small | row of the horizon (ours: 710 with hills, it had to be 650 and flat) | `horizon` |
| Short shadows that go away from us | `draw.py sun` | `sun_azimuth` near 180, `sun_elevation` low |
| Sky too dark and blue, a "postcard" | `zone`: lightness and saturation (ours 103 and 0.73, it had to be 200 and 0.04) | `sky_rows` |
| Everything is one green | `zone` at five rows | `ground_rows`, `blade_*` |
| Caption too big or too low | `text caption` | `caption_size`, `caption_baseline` |

Repeat step 3 until nothing says **fix** except what is different on purpose; write those down.
**Stop. Show the still to the user** next to the measurements, and ask for a yes.

## Step 5. The story
Ask for the transcript of a Short that worked. List its beats in order, one line each, in your own words, without quoting it. Write THREE new stories on
those beats with the user's own characters, objects and jokes. The first sentence speaks to "you". Then
`python3 TOOLS/same_words.py script.txt transcript.txt` and rewrite every line it prints. No transcript: use the beats of this style, here below.

1. (0-2 s) "You" do something ordinary and one thing is already wrong. The picture shows it before the sentence ends.
2. (2-5 s) The sensible fix. It makes it worse.
3. (5-9 s) The clever fix. Worse in a new and funnier way.
4. (9-12 s) Giving up, or the true reason in one short sentence.
5. (12-15 s) The last picture pays off the first one. Cut on the last word: no lesson, no "follow".

35 to 45 words for 15 s. One place, two or three characters, one object that comes back. Save beats, script and shots in `story.md`.
**Stop. The user chooses** a story and changes the sentences until they sound like them.

## Step 6. Motion
1. The user records the script on a phone. `python3 TOOLS/transcribe.py voice.m4a --script script.txt` gives `voice.wav` and `words.json`.
   Claude Code cannot listen: never say that a voice or a sound is good, ask the user.
2. Write `shots.json`. Before the voice, seconds; with the voice, words: `"start": "w7"`, `"w7.end"`, `"w7+0.2"` (the first word is 0).
   All the actions are explained at the top of `motion.py`: move, draw, loop, hop, hit, lean, pop, show, hide, stick, shake.
3. `python3 TOOLS/run.py motion.py` makes `renders/plan.png` in seconds, without Blender. Fix the movement there first.
4. Rough video, 540x960: `python3 TOOLS/blender.py run scene.py -- --frames renders/draft_1`, then captions and `join.py --rough`.

How things move in this style:
- **Everything is a flat card, no skeletons.** The card always faces the camera. Acting = another drawing in ONE frame (`draw`), on the word.
- Walking = two drawings every 4 to 6 frames plus `hop`. Chewing, pedaling = `loop`.
- A hit lasts 3 or 4 frames: star (`pop`), `shake` of 6 to 10 px, `hit` 0.05 to 0.1 on whoever receives it. Then the thing that flies: `move` with `arc` and `spin`.
- **What stays still matters more.** One calm character while everybody else falls. Horizon, fence and houses never move; grass and clouds hardly.
- The camera only breathes: `zoom` 1 to 1.1 and `slide` of some centimeters in each shot. The slide shows that the world is 3D and the character is not.
- A new shot every 2 to 3 seconds; a new face or object at least every second.

**Stop. Show the rough video**, with the time of every change you propose.

## Step 7. Finish
`python3 TOOLS/run.py draw.py style` writes `caption_style.json` from the measured numbers.
`python3 TOOLS/captions.py captions.json --style caption_style.json --words words.json --out captions_png --seconds 15`
Full quality in the background: `python3 TOOLS/blender.py run scene.py --log final.log -- --frames renders/final_1 --scale 1 --samples 48`.
If it stops, the same command goes on where it was. After changing the movement, use a NEW folder.
`python3 TOOLS/join.py renders/final_1 --voice voice.wav --captions captions_png --out short.mp4`, `python3 TOOLS/sheet.py short.mp4 --count 12`, open the sheet.

## Checks
1. Is the head outline less than 4 px away from the traced one on average (`compare.md`)?
2. Does the main character measure what `figure_height` says (box in the still's `.json`, within 10 px; a tall hat adds more)?
3. Is the horizon on its row, within 4 px, and flat?
4. Do the shadows go the same way as in the reference, within 5 degrees?
5. Is the caption one or two words, at 69 to 72% of the height, over no face and no important object?
6. Do the feet touch the ground in every shot, with a soft shadow under them?
7. Does something odd happen before second 1, and does the first sentence say "you"?
8. Does at least one character stay calm while the rest moves?
9. Does `same_words.py` print nothing?
10. Is there no reference frame, known character, brand or borrowed sentence anywhere?

## Commands
| What | Command, inside the project folder |
|---|---|
| New project | `python3 TOOLS/new_project.py my_short` |
| Characters and sky | `python3 TOOLS/run.py draw.py` (one: `--only hero`) |
| Still | `python3 TOOLS/blender.py run scene.py -- --still renders/still_1.png` |
| Bigger still | the same with `--scale 1 --samples 48` |
| Caption on a still | `python3 TOOLS/run.py draw.py caption renders/still_1.png "one word"` |
| Plan of the movement | `python3 TOOLS/run.py motion.py --count 12` |
| One moment | `python3 TOOLS/blender.py run scene.py -- --still renders/look.png --time 1.2` |
| Rough frames | `python3 TOOLS/blender.py run scene.py -- --frames renders/draft_1` (part: `--from 0 --to 30`) |
| Captions | `python3 TOOLS/captions.py captions.json --style caption_style.json --out captions_png --seconds 15` |
| Video | `python3 TOOLS/join.py renders/draft_1 --captions captions_png --out draft.mp4 --rough` |

## Example
`python3 TOOLS/new_project.py demo --example`: our farmer and our cow in a meadow, and 2.8 s of movement: a rider bumps into her, his sandwich lands on her back,
she keeps chewing. `other_place.json` is the same code with a baker in the snow. How to run it and how long it took: `${CLAUDE_SKILL_DIR}/example/README.md`. The story: `${CLAUDE_SKILL_DIR}/example/story.md`.
Change first: hat, clothes and object of the farmer, then the place. Three first prompts:
- "Measure reference.png by script and show me the numbers. Then draw my own character with them: a baker with a tall green hat and a loaf. One still."
- "No reference. Put my character, a lighthouse keeper with a red beanie, in the snow, with a house and pines far away. One still."
- "Here is the transcript of a Short that worked. Give me its beats in your own words and three new stories with my baker."

## Files
| File | What it is |
|---|---|
| `numbers.json` | the only settings: measured look on top, the user's cast, still and place in `mine` |
| `draw.py` | draws characters, props and sky into `cards/`; caption on a still; direction of the sun |
| `scene.py` | the 3D world and the cards, inside Blender |
| `motion.py` | where everything is at each second (a pure function), and the plan without Blender |
| `shots.json` | shots and actions |
| `captions.json` | captions by hand; with a voice, `words.json` or `from_word` |
| `cards/`, `renders/`, `measure/` | made by the scripts |
