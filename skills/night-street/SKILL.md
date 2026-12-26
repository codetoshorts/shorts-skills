---
name: night-street
description: "Makes night street Shorts in free Blender: a street seen from high up and drawn like a board game (navy and purple, cream lit windows, thin ink line), a small character with a lime disc under the feet, footprints that show the right move, a see-through red copy with an X on the mistake, and two lines of text on top. It measures a reference frame with a script, draws the user's own character and street with those numbers, overlays, fixes, then animates the signs to the voice. Use when the user types /night-street or asks for a night street story, a video about what to do if somebody follows you, a safety tip with footprints and a red X, or an isometric city at night. Not for sunny flat cartoons, block toys or maps."
---

# Night street

Tools folder: `${CLAUDE_SKILL_DIR}/tools`, called `TOOLS` below. If you still see the braces, it is the `tools` folder next to this file.
All commands are in `TOOLS/TOOLS.md`. On Windows write `python` instead of `python3`.

## What it makes
A vertical Short (1080x1920, 30 fps, about 15 s): a street corner at night from above, one small person, and signs that explain what to do.
What carries the style is the **angle of the street** and the **signs**. The usual trap: all the colors are right, the street is too flat, and it still looks wrong.
Needs: Claude Code (paid plan), Blender (free), Python 3.9+. No views or income are promised.

## Rules
1. **Measure, do not guess.** Every size, angle and color comes from `measurements.md` or from `numbers.json`. Never "make it better": one number at a time.
2. **Look at every picture you make** and say first what is wrong.
3. **The look is measured, the content is the user's own.** Own characters, places, objects, sentences, jokes and ending. If the user asks for a known
   character, a brand or somebody's sentences, say why not and offer an own version. Shop signs are invented; cars have no make and no plate.
4. **The reference is only for measuring.** Never put `reference.png` or an overlay in the finished video, a thumbnail or a public folder.
5. **One still, then a small rough video, then full quality.** Stop and show the user after the still, after the story and after the rough video.
6. **Voice first.** Shots and captions follow `words.json`, never times written by hand once there is a voice.
7. **Nothing that costs money or uploads something without a clear yes.** Everything here is local and free apart from Claude Code itself.
8. **One render at a time.** Say how long it will take: time one frame, multiply. Long renders go in the background; finished frames are kept.
9. **Delete nothing.** New version, new folder (`renders/draft_2`).
10. **Advice needs a public source.** This style tells people what to do in danger. For every "do this" find a police, campus, fire or health page, read it,
    and write the link in `story.md`. Say nothing that no page supports, ask the user to check it too, and offer the links for the description.

## Step 0. Start
`python3 TOOLS/setup.py --check`; if something is MISSING, `python3 TOOLS/setup.py` and explain to the user what only they can install.
`python3 TOOLS/new_project.py my_short`, then work inside `my_short`. Ask three things at most: the idea, the character and the place, is there a reference.
No reference: say that the starting values of `numbers.json` are used, skip steps 1 and 3, and compare with those values.

## Step 1. Measure the reference
`measure.py start reference.png`, open `measure/grid.png`, and read positions there. The coordinates below are examples: use those of your frame.
**Use these names**: `take_numbers.py` knows them.

| What | Command (`python3 TOOLS/measure.py ...`) | Goes to |
|---|---|---|
| angle of the street | `angle street --box 100,700,900,1400` (an area with a long curb) | `street_angle` |
| angle of what crosses it | `angle crossline --box 330,980,860,1200` (long sides of the zebra, or joints of the sidewalk; it is negative) | `crossing_angle` |
| the person, soles to top of the skull, no hat or bun | `box person 530,905,590,1090` | `person_height` |
| big street lamp | `box lamp 340,450,425,945` | `lamp_tall` (divided by the person) |
| disc under the feet, without its shadow | `box disc 522,1070,582,1098` | `disc_width` (divided by the person) |
| the X | `box x 836,918,1062,1144` | `x_size` |
| thickness of the X, straight across one bar | `strokes x_bar --from 880,1000 --to 920,960` | `x_stroke` |
| text, one command per line, with the color of that line | `text title1 --box 0,180,1080,320 --color "#D6FF3A"`, `text title2 --box 0,320,1080,430 --color "#F1EFE9"` | `text_row_1`, `text_row_2`, `text_size` |
| colors, away from the pools of light and below the dark veil of the text | `zone asphalt --box ..`, `zone sidewalk --box ..`, `zone zebra --box ..`, `zone window --box ..` | the same names (`zebra` = `crossing`) |
| row where the dark rooftops start | `box rooftops 0,1430,1080,1920` | `rooftops_from` |
| line of a house | `strokes outline --from .. --to ..` | `ink_width` |

`angle` gives up to three angles: the script takes the first that climbs for `street` and the first that falls for `crossline`. If they are not the lines you
see on the grid, use a smaller box. `strokes` gives the parts it crosses: the thing you want must be `part2`; if not, move the points. Check each value against the
picture before you copy it: a wrong number is worse than a starting value.
The trail is seen at an angle and covered with footprints, so its width stays a starting value: judge it in the overlay.
What cannot be measured: `measure.py missing NAME "why"`.
Then `python3 take_numbers.py --look`, read it aloud, and `python3 take_numbers.py`. It copies the values and lists what is still a starting value.

## Step 2. Draw with those numbers
Edit only `"mine"` in `numbers.json`:
- `hero`: `skin`; `hair.style` bun, short, bob, curls, none; `hat.style` cap, beanie or `null`; `glasses`, `beard` = a color; `top.style` coat or jacket;
  `shoes.style` boots or shoes; `carry.what` bread_bag, bag, backpack, case, none; `size` 1 = adult (a child, .72). Every part has its own `color`.
- `ghost` = the copy that makes the mistake; if the story has none, delete it, point `x_on` to somebody else and take `ghost` out of `shots.json` too. `follower.kind`: van, car, person, none.
- `others`: more people, each with `name`, `at`, `facing` and the same clothes as `hero`.
- `trails`: any names; `points` in meters. `x_on`: who gets the X.
- `place.houses`: from left to right, each one starting where the one before ends (a hole looks black: `WARN`); `ground` laundromat, shop, closed, plain; `sign`, `awning`, `door`, `low_windows`, `lit`.
- `place.things`: lamp, bench, mailbox, hydrant, bin, tree, bus_stop, parked_car.

Where things go, in meters: x along the street (0 to 7 is the middle of the picture), y across it: -1 near sidewalk, 0 to 5 asphalt, 6 far sidewalk, 8.5 houses.
```
python3 TOOLS/blender.py run scene.py -- --still renders/still_1.png
```
It prints the camera, warns with `WARN` (a hole between houses, a line of text that is too long), and writes `renders/still_1.json` with the box of every person in pixels. Open the picture. Name what is wrong before you say that it is ready.
Need something that is not in the list? Add a function to `night_place.py` next to `bench` and its name to `THINGS`; use the helpers of `night_look.py`.

## Step 3. Lay it over
```
python3 TOOLS/measure.py compare renders/still_1.png
python3 TOOLS/overlay.py reference.png renders/still_1.png
```
Boxes made by hand are not compared: read `person` and `x` in `still_1.json`. List everything that does not line up, in pixels or degrees.

## Step 4. Fix, one number at a time
| What you see | What to measure | Which number to change |
|---|---|---|
| **The colors match and it still looks wrong**: the street is flat | `angle street`. In the lesson it was 17 degrees and the reference 34 | `street_angle`, `crossing_angle`. Not a new drawing: the scene works out the camera from them (17/43 is a camera turned 30 and 33 from above; 34/18 is turned 55 and 28 from above) |
| The person is too big or small | `still_1.json`: about 10% of the frame, 184 px without hair | `person_height` (it scales the whole scene) |
| The X covers everything | `strokes x_bar`: 14 px, not 21 | `x_stroke`, `x_size` |
| It looks foggy | glow around the lamps, cones in front of the car: there are none in this style | `pool_strength` down; add no glows |
| The lamps look like toys | `lamp` / `person`: 2.6 times, not 1.4 | `lamp_tall` |
| The trail has the wrong meaning | lime = what to do; orange = the mistake or the one who follows | `trails.*.color` |
| The clothes look like plastic | shadow divided by light: about 0.7, two clear tones | `person_middle` |
| The text is hard to read | what is behind it: a lit window? | `lit` of that house to `0`, or `veil_strength` |
| A sign or a shop is cut by the text or the edge | its box in the picture | `sign_x`, `shop`, `camera.look_at` |

Repeat step 3 until nothing says **fix** except what is different on purpose; write those down. **Stop and show the still.**

## Step 5. The story
Ask for the transcript of a Short that worked. List its beats in order, one line each, in your own words, without quoting it. Write THREE new stories on
those beats with the user's own characters, objects and jokes. The first sentence speaks to "you". Then
`python3 TOOLS/same_words.py script.txt transcript.txt` and rewrite every line it prints.
No transcript: the beats of this style are in `story.md`: you are in the situation; the mistake that comes naturally; why it is one; the right move;
what to check; where it ends well; a joke of your own that leads back to the first picture. The idea underneath: *the worst move is the one that comes naturally*.
It also works without danger: a wet dog, the last bus, ice on the sidewalk. Fill in the sources (rule 10). **Stop and show the three stories.**

## Step 6. Motion
The user records the script on a phone; `python3 TOOLS/transcribe.py voice.m4a --script script.txt` makes `voice.wav` and `words.json`.
`shots.json`: each shot has `start`, `end`, `camera` and `actions`. Times are seconds, or `"word 12"`, `"word 12 end"`, `"word 12 + 0.2"` (first word = 0).

| Action | Example |
|---|---|
| a trail draws itself | `{"do": "draw", "what": "trail right", "start": "word 19", "end": "word 23"}` |
| the X stamps down, or a `!` appears over the hero | `{"do": "stamp", "what": "x", "start": 0.9}` · `"alert"` |
| walk, run | `{"do": "walk", "who": "hero", "along": "right", "from": [1.3, 0], "to": [1.55, 3.1], "start": .45, "end": 2.6}` (or `from`, `to` without `along`) |
| drive, straight or along a trail | `{"do": "drive", "who": "follower", "from": [-4.2, 1.35], "to": [-3.6, 1.35], "start": 0, "end": 2.6}` |
| appear, vanish, jump, turn the head | `show`, `hide`, `place` (`at`, `facing`), `look` (`"camera"`, `"ahead"`, degrees) |

- **Animate the signs, not the people**: the trail runs ahead, the X stamps, the words come in one by one. People only walk, 1.3 m per second.
- The mistake comes first, then the X, then the right trail. Never both trails growing at once for long.
- Camera: `{"look_at": [3.3, 4.2], "zoom": 1}`, or `from` / `to`, or `"follow": "hero"` (then `look_at` is the distance to them). Drift slowly. `turn` and `tilt`
  can change per shot: turn 40-65 and tilt 25-60 are safe. A new view every 2 to 4 seconds; move it with `zoom` 1 to 2.2.
- What stays put: houses, lamps, rooftops, disc on its owner.
- Everything is a function of the time: any frame can be rendered alone and looks the same.

Small and rough first, then look at the sheet:
```
python3 TOOLS/blender.py run scene.py -- --frames renders/look_1 --every 10 --scale 0.3
python3 TOOLS/sheet.py renders/look_1
python3 TOOLS/blender.py run scene.py -- --frames renders/draft_1 --scale 0.35
```
**Stop and show the rough video** (step 7 with `--rough`).

## Step 7. Finish
`captions.json`: `"line": 1` or `2`, colors `[lime]` for the right thing and `[orange]` for the wrong one, one or two words in color per screen, lowercase,
three words per line at most. With a voice use `"from_word"`, `"to_word"`. Then full quality in the background, `join.py`, `sheet.py`, and watch it whole with the sound.

## Checks
1. Does the street climb at the measured angle (34 degrees, margin 2)? `measure.py angle`
2. Is the person 9-12% of the frame height, and alone enough to be found in one second?
3. Is the X stroke 14 px (margin 2), and is the mistake visible under it?
4. Lime only on the right thing, orange only on the wrong one?
5. No glow around the street lamps, no cones of light on the asphalt?
6. Two lines of text at most, baselines at 300 and 396, no lit window behind them?
7. Do the feet stay on the ground, without sliding?
8. Does it make sense with the sound off?
9. Does every piece of advice have a public page in `story.md`, and did the user read it?
10. Are all shop names, sentences and people the user's own?

## Commands
| What | Command |
|---|---|
| start | `python3 TOOLS/new_project.py my_short` |
| measure, copy | `python3 TOOLS/measure.py start reference.png` ... `python3 take_numbers.py` |
| still (at another moment: `--time 1.2`) | `python3 TOOLS/blender.py run scene.py -- --still renders/still_1.png` |
| still at full size | the same with `--scale 1 --samples 64` |
| compare | `python3 TOOLS/measure.py compare renders/still_1.png` |
| word times | `python3 TOOLS/transcribe.py voice.m4a --script script.txt` |
| quick look | `python3 TOOLS/blender.py run scene.py -- --frames renders/look_1 --every 10 --scale 0.3` |
| rough frames | `python3 TOOLS/blender.py run scene.py -- --frames renders/draft_1 --scale 0.35` |
| text, one picture per frame | `python3 TOOLS/captions.py captions.json --words words.json --style caption_style.json --out captions_png --seconds 15` |
| rough video | `python3 TOOLS/join.py renders/draft_1 --voice voice.wav --captions captions_png --rough --out rough.mp4` |
| final frames | `python3 TOOLS/blender.py run scene.py -- --frames renders/final_1 --scale 1 --samples 64` |
| final video | `python3 TOOLS/join.py renders/final_1 --voice voice.wav --captions captions_png --out short.mp4` |

No voice yet: leave out `--words` and `--voice`. `caption_style.json` is written by `scene.py` from `numbers.json`, so render first.

## Example
Odile, baker of the night shift, with two loaves, on her way past a 24-hour laundromat; a grey van behind her. Everything about her is ours: use it to learn, then make your own.
`python3 TOOLS/new_project.py demo --example`, then the still. Times and commands: `${CLAUDE_SKILL_DIR}/example/README.md`. Change first: `hero`, then `houses`.

First prompts to paste:
1. `/night-street Run the example, show me the still, and then change Odile for a tall man with a yellow beanie and a guitar case.`
2. `/night-street Measure reference.png with your script and show me the numbers. Then draw my own street with them: a flower shop and a bus stop. One still only.`
3. `/night-street Three stories about the last bus of the night, with my character. Check the advice on public pages and give me the links.`

## Files
| File | What it is |
|---|---|
| `numbers.json` | `mine` = character, place, signs, camera; below, the measured look |
| `shots.json`, `captions.json` | when things move; the text on top |
| `story.md` | beats, script, sources |
| `take_numbers.py` | copies the measurements into `numbers.json` |
| `scene.py` | builds and renders; asks the others |
| `night_look.py`, `night_people.py`, `night_place.py`, `night_signs.py` | ink and light; bodies and poses; street, houses, cars; trail, X, text |
| `night_time.py` | the state of everything at second t |
| `night_check.py` | reads `numbers.json` first: one clear sentence when something is wrong, `WARN` when it will look wrong |
