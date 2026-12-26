---
name: toy-block-figures
description: "Makes vertical cartoon Shorts with blocky toy people: plain block bodies, no neck, a flat face drawn on the head that does all the acting, a red number or word floating over them, capitals with one red word. How: measures a reference frame with a script, builds the user's own characters with those ratios in free Blender, overlays, fixes, then animates to the voice. Use when the user types /toy-block-figures or asks for a short with toy block people, block figures, blocky characters, a character made of blocks with a drawn face, or a story with something floating over people's heads. Not for flat paper-like characters, maps or night streets seen from above."
---

# Toy block figures

Tools folder: `${CLAUDE_SKILL_DIR}/tools`, called `TOOLS` below. If you still see the braces, it is the `tools` folder next to this file.
All commands are in `TOOLS/TOOLS.md`. On Windows write `python` instead of `python3`.

## What it makes
A Short of about 15 s (vertical 1080x1920, 30 fps) with people made of plain toy blocks in bright daylight or in a simple room.
The FACE carries it: a flat drawing on the head that is swapped on the right frame. The body barely moves and the camera is level with the face.
The usual trap: a head that is far too big, on a neck. Measured, it is about 0.61 of the torso width, and the chin sits on the torso.
Needs: Claude Code (paid plan), Blender (free), Python 3.9+. No views or income are promised.

## Rules
1. **Measure, do not guess.** Every size, angle and color comes from `measurements.md` or from `numbers.json`. Never "make it better": one number at a time.
2. **Look at every picture you make** and say first what is wrong.
3. **The look is measured, the content is the user's own.** Own characters, places, objects, sentences, jokes and ending. If the user asks for a known
   character, a brand or somebody's sentences, say why not and offer an own version. No logos, no studs, nothing from a real toy or game.
4. **The reference is only for measuring.** Never put `reference.png` or an overlay in the finished video, a thumbnail or a public folder.
5. **One still, then a small rough video, then full quality.** Stop and show the user after the still, after the story and after the rough video.
6. **Voice first.** Shots and captions follow `words.json`, never times written by hand once there is a voice.
7. **Nothing that costs money or uploads something without a clear yes.** Everything here is local and free apart from Claude Code itself.
8. **One render at a time.** Say how long it will take: time one frame, multiply. Long renders go in the background; finished frames are kept.
9. **Delete nothing.** New version, new folder (`renders/draft_2`).
10. Facts need a source before they are said. These stories are invented, and that is fine; but if a line sounds like a real fact (health, money, animals,
    history), find a public source, save its address in `story.md`, or make the line clearly a joke.

## Step 0. Start
`python3 TOOLS/setup.py --check`; if something is MISSING, `python3 TOOLS/setup.py` and explain to the user what only they can install.
`python3 TOOLS/new_project.py my_short`, then work inside `my_short`. Ask three things at most: the idea, the character or place, is there a reference.
No reference: say that the starting values of `numbers.json` are used, skip steps 1 and 3 and compare with those values.

## Step 1. Measure the reference
A good frame: daylight, one figure from the front, whole body, caption visible. Copy it into the project as `reference.png`.

`python3 TOOLS/measure.py start reference.png`, then open `measure/grid.png` and read the positions for the commands below (X,Y are yours).
`region` needs an even color: if the shade under the chin is not pink in `measure/head.png`, the height is wrong; raise `--tol` or use `box`. For a striped shirt or a head with hair, read the edges on the grid and use `box`.

| Command (`python3 TOOLS/measure.py ...`) | Goes to `numbers.json` |
|---|---|
| `region head --at X,Y` (or `box head x0,y0,x1,y1`, without hat and hair) | `head_height_over_width` = its `height_over_width` |
| `region torso --at X,Y` (or `box torso ...`) | `torso_width`, `torso_height_over_width` |
| `ratio head_to_torso head.width torso.width` | `head_over_torso` |
| `box neck x0,y0,x1,y1` from the chin to the torso; no neck: `missing neck "the chin sits on the torso"` | `neck_gap` = its height / torso width, or 0 |
| `box arm ...` and `ratio arm_to_torso arm.width torso.width` | `arm_over_torso` |
| `box hand ...` and `ratio hand_to_torso hand.width torso.width` | `hand_over_torso` |
| `box legs ...` from the torso to the ground, shoes included; `ratio legs_to_torso legs.height torso.width` | `leg_height_over_torso` |
| `box one_eye ...`, `box mouth ...`, `ratio eye_to_head one_eye.width head.width` | `eye_width`, `eye_height`, `mouth_width` (all divided by the head width) |
| `strokes mouth_line --from X,Y --to X,Y` straight across the line of the mouth | `face_line` = dark part / head width |
| `box horizon 0,Y,1080,Y+4` | `horizon_row` |
| `zone sky_top --box 0,0,1080,80`, `zone sky_middle ...`, `zone sky_low ...` (no clouds inside) | `sky_top`, `sky_middle`, `sky_low` |
| `zone ground --box ...`, `zone grass --box ...` in the sun; `zone shade --box ...` on the same ground in the shadow | `place` colors; `shade_color` if the shadow is too dark or too light |
| `text number --box ... --color "#E1010C"` | `sign_height`, `sign_color`; gap to the head: `sign_gap` |
| `text caption --box ... --color "#FFFFFF" --tol 25`, a tight box around the white words (pale ground inside the box spoils it); the red word apart, with its color | `caption_capital`, `caption_row_1`, `caption_row_2`, `caption_edge` |

Head corner: `width_at_10%` against `width`, or by eye on the overlay; write "estimate". The lens cannot be measured in one frame:
`missing camera_distance "one frame does not tell it"`. Open every picture in `measure/`: the pink part must be the thing you wanted.
Copy each result: change `value` and set `"from": "measurements: head_to_torso"`. Leave everything else at its starting value and say so.

## Step 2. Draw with those numbers
1. In `numbers.json`, `characters`: the user's own person. Colors, `hat` (cap, hard_hat, chef, beanie), `hair` (short, long to the chin, bald, bun), `outfit` (suit,
   apron, overalls), `holds` (briefcase, mug, phone), `face_extras` (moustache, glasses, lashes, freckles). `x` is the pixel column where he stands;
   `depth` 1 = the main person, 2 = twice as far, so half as big. Each person gets a name of their own: `shots.json` still says `hero`, put the new name there too.
2. `place`: `kind` street, park or room, its colors, `houses`, `props` (bush, tree, lamp_post, bench, mailbox, counter, shelf, window, table, pigeon).
   Something else is needed: add a short function to `blocks.py` or `place.py`, made of `block`, `rounded`, `disc`, `dome`.
3. `python3 TOOLS/run.py draw.py` draws the faces. **Open `cards/faces_NAME.png` and show it**: neutral, puzzled, grin, panic, smug and soaked are the
   basic set. Change or add faces in `faces.json` (one line each) and run it again.
4. `python3 TOOLS/blender.py run scene.py -- --still renders/still_1.png`
5. `python3 TOOLS/run.py draw.py --caption renders/still_1.png` puts the caption on it: `renders/still_1_caption.png`. Open it.

`renders/still_1.json` says where every part ended up, in pixels, and the ratios that are really seen. Check them before you say that it matches.

## Step 3. Lay it over
`python3 TOOLS/overlay.py reference.png renders/still_1_caption.png` and open `overlay.png` and `overlay_side.png`.
`python3 TOOLS/measure.py compare renders/still_1_caption.png --at head=X,Y --at torso=X,Y` (the points of YOUR picture). Values made with `box` are not
found again by themselves: compare those with `renders/still_1.json`.
List everything that does not line up, in pixels or as a ratio. His clothes, his pose and his place are different on purpose: write those down once.
**Stop here and show the user** the still, the overlay and the list.

## Step 4. Fix, one number at a time

| What you see | What to measure | Which number to change |
|---|---|---|
| He looks like a bobblehead | head width / torso width. The real first try of this style had 0.92; measured, it was 0.61 | `head_over_torso` |
| There is a neck, or a strip of light under the chin | `gap_chin_to_torso` in `still_1.json`, must be 0 or less | `neck_gap` to 0 |
| Head like a brick, or like a ball | corner / head width, about 0.21; height / width, about 1 | `head_corner`, `head_height_over_width` |
| Thin arms, a doll and not a toy block | sleeve / torso. First try 0.32, measured 0.39 to 0.46 | `arm_over_torso` |
| Hands with fingers or like a claw | nothing: one plain block, about a third of the torso | `hand_over_torso`; never model fingers |
| The scene looks heavy, like evening | `zone` on the top of the sky. First try #2395E2, measured #84DAFB | `sky_top`, `sky_middle`, `sky_low` |
| Shadows almost black | shade / sunny ground, lightness: 0.55 to 0.8 | `shade_color` brighter |
| He is too small, or cut | torso in px; whole body about two thirds of the frame height | `torso_width` |
| It looks filmed from a drone, or from the floor | the horizon goes through the chin | `horizon_row`; never tilt the camera |
| The caption shouts | capital height: about 30 px, not 52 | `caption_capital` |
| The face is too thin on a phone | line / head width, about 0.02 | `face_line` |
| `WARN`: a word is cut by the frame, or two numbers cover each other | `sign_card` in `still_1.json` | a shorter word, `sign_height`, or `x` of that person |
| Noise on the clothes | `fine_detail` of `zone`, below 1 | keep plain colors; no fabric texture |

After each change: draw.py if it is about faces, numbers or captions; then the still; then step 3. Repeat until only the things that are different on purpose are left.

## Step 5. The story
Ask for the transcript of a Short that worked. List its beats in order, one line each, in your own words, without quoting it. Write THREE new stories on
those beats with the user's own characters, objects and jokes. The first sentence speaks to "you". Then
`python3 TOOLS/same_words.py script.txt transcript.txt` and rewrite every line it prints. No transcript: use the beats of this style, here below.

Beats that suit this style (about 45 words, 15 s):
1. **The rule.** You can see one impossible thing about everybody. Said in the first sentence, seen in the first second.
2. **Three quick odd cases,** one shot each. They make no sense yet.
3. **It comes true** for somebody we know, right in front of you.
4. **You understand it.** Only the face changes.
5. **Your turn:** look up, there is one for you too.
6. **You try to be clever.**
7. **It gets you anyway,** from the side you were not watching. Cut on the face.

Why it works here: each beat is one face plus one thing over a head, and both can be read without sound. Prefer stories with few people, one place and one
object. Each story gets: the beats, the words, the face of each beat (a name of `faces.json`) and the last picture. Save them in `story.md`; the chosen
words, alone, in `script.txt`. **Stop and let the user choose.**

## Step 6. Motion
1. The user records the voice (a phone is fine). `python3 TOOLS/transcribe.py voice.m4a --script script.txt` writes `voice.wav` and `words.json`.
2. `shots.json`: 5 to 8 shots in 15 s. Each shot: `from_word`, `to_word`, `view` (set = the still, full, waist, face) and `on` (who). `zoom_to` 1.03 to 1.08
   is a slow push. Before there is a voice use `start` and `end` in seconds.
3. `actions`: `do`, `who`, `at_word` (or `at` in seconds). All are explained at the top of `motion.py`: face, head, arm, turn, sign, walk, hop, drop, shake.
4. Put each face **on the word** that causes it. Order of a reaction: eyes first (face), then the head 0.1 s later, then an arm, if any.
5. Run draw.py again if there are new numbers or faces. Test the difficult instants together:
   `python3 TOOLS/blender.py run scene.py -- --still renders/a.png,renders/b.png --time 0.9,2.4`
6. Rough: `python3 TOOLS/blender.py run scene.py --timeout 3600 -- --frames renders/draft_1 --scale 0.35 --samples 8`, then
   `python3 TOOLS/join.py renders/draft_1 --voice voice.wav --rough --out draft_1.mp4` and `python3 TOOLS/sheet.py renders/draft_1 --count 12`. Open the sheet.

What moves: the face (swapped, never blended), the head a few degrees, one arm at a time, the number that pops in, the thing that falls.
What stays still: the feet (unless he walks), the horizon, the houses, the light. Breathing and blinking are automatic.
At most one thing happens at a time. Hold a new face at least 0.4 s. No spinning camera, no cartoon stretching of the head.
**Stop and show the user the rough video.** A new version of the movement needs a new folder: finished frames are skipped.

## Step 7. Finish
1. `captions.json`: 2 to 6 words, capitals, **one red word at most**, the one that carries the idea. `|` = second line.
   `python3 TOOLS/captions.py captions.json --style caption_style.json --words words.json --out captions_png --seconds 15`
   (`caption_style.json` is written by draw.py from your numbers).
2. Time one frame at `--scale 1 --samples 32`, multiply, tell the user, then in the background:
   `python3 TOOLS/blender.py run scene.py --timeout 40000 -- --frames renders/final_1 --scale 1 --samples 32`
   `--engine cycles` gives softer light and takes several times longer: compare one still first.
3. `python3 TOOLS/join.py renders/final_1 --voice voice.wav --captions captions_png --out short.mp4` (own sounds: `--sounds sounds.json`).
4. `python3 TOOLS/sheet.py short.mp4 --count 16`, open it, and ask the user to watch the whole video with sound.

## Checks
1. Is the head between 0.58 and 0.66 of the torso width in `still_1.json`, or within 0.03 of the reference?
2. Is `gap_chin_to_torso` 0 or less?
3. Are the hands plain blocks, with no fingers?
4. Does the horizon cross the chin (within 15 px), with the camera level?
5. Can you name the feeling from the face alone, in a picture 200 px wide?
6. Is the number 25 to 45 px over the head and not cut by the frame in any shot?
7. Is there one red word at most in each caption, and are the capitals 28 to 32 px high?
8. Does the first face change arrive before second 1?
9. Does every face stay at least 0.4 s?
10. Is everything the user's own: no logo, no known character, and does `same_words.py` print nothing?

## Commands

| What | Command |
|---|---|
| start | `python3 TOOLS/new_project.py my_short` |
| measure | `python3 TOOLS/measure.py start reference.png`, then the table of step 1 |
| faces, numbers, caption style | `python3 TOOLS/run.py draw.py` |
| still | `python3 TOOLS/blender.py run scene.py -- --still renders/still_1.png` |
| still with its caption | `python3 TOOLS/run.py draw.py --caption renders/still_1.png` |
| lay it over | `python3 TOOLS/overlay.py reference.png renders/still_1_caption.png` |
| compare | `python3 TOOLS/measure.py compare renders/still_1_caption.png` |
| own words? | `python3 TOOLS/same_words.py script.txt transcript.txt` |
| times of the words | `python3 TOOLS/transcribe.py voice.m4a --script script.txt` |
| one instant of the video | `python3 TOOLS/blender.py run scene.py -- --still renders/t.png --time 2.5` |
| rough video | `python3 TOOLS/blender.py run scene.py --timeout 3600 -- --frames renders/draft_1 --scale 0.35 --samples 8` |
| captions | `python3 TOOLS/captions.py captions.json --style caption_style.json --words words.json --out captions_png --seconds 15` |
| final frames | `python3 TOOLS/blender.py run scene.py --timeout 40000 -- --frames renders/final_1 --scale 1 --samples 32` |
| the MP4 | `python3 TOOLS/join.py renders/final_1 --voice voice.wav --captions captions_png --out short.mp4` |

## Example
`${CLAUDE_SKILL_DIR}/example/README.md`: a man in an orange cap who sees a red number over everyone, and his boss, who has just reached zero.
One still and 3 seconds of movement (two shots). `python3 TOOLS/new_project.py demo --example`, then the commands of that file.
Measured on a recent Apple Silicon Mac with Blender 5.3 and the fast engine: the still, 1 second (2 at full size); the 90 frames of the rough video,
10 seconds; with `--engine cycles` the still takes 4 seconds. An older computer can need many times more: time one frame first.
Change first: the colors and the hat in `characters`, then `sign`, then `place`.

Three first prompts:
- `/toy-block-figures Measure reference.png with your script, not by eye, and give me the head, arms and hands as ratios of the torso, and whether there is a neck. Then build my own character with them: a baker with a tall white hat and a red apron. One still.`
- `/toy-block-figures I have no reference. Make a gardener with a green beanie in a park, show me his six faces in one picture, and then one still.`
- `/toy-block-figures Write three 15-second stories where I can see one impossible thing over everybody's head. My characters: a bus driver and her twin.`

## Files
| File in your project | What it is |
|---|---|
| `numbers.json` | everything about the picture: measured sizes and colors, characters, place, caption |
| `faces.json` | the expressions, one line each |
| `shots.json` | the movement: shots, views and actions |
| `captions.json` | the captions of the video |
| `draw.py` | draws faces and floating numbers into `cards/`, and the caption on a still |
| `scene.py` | builds the scene in Blender and renders stills or frames |
| `look.py`, `blocks.py`, `place.py`, `motion.py` | sizes; the person, hats, clothes; places and props; movement as a function of the second |
