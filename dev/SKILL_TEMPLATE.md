---
name: SKILL-NAME
description: "WHAT it makes, in one sentence, with the look. How: measures a reference frame with a script, draws the user's own characters with those numbers in free Blender, overlays, fixes, then animates to the voice. Use when the user types /SKILL-NAME or asks for WORDS A BEGINNER WOULD SAY."
---

# TITLE

Tools folder: `${CLAUDE_SKILL_DIR}/tools`, called `TOOLS` below. If you still see the braces, it is the `tools` folder next to this file.
All commands are in `TOOLS/TOOLS.md`. On Windows write `python` instead of `python3`.

## What it makes
Two or three lines: the look, the length (about 15 s, vertical 1080x1920, 30 fps), what carries this style and its usual trap.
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
10. Facts need a source before they are said. (Say here what that means in this style.)

## Step 0. Start
`python3 TOOLS/setup.py --check`; if something is MISSING, `python3 TOOLS/setup.py` and explain to the user what only they can install.
`python3 TOOLS/new_project.py my_short`, then work inside `my_short`. Ask three things at most: the idea, the character or place, is there a reference.
No reference: say that the starting values of `numbers.json` are used, skip steps 1 and 3 and compare with those values.

## Step 1. Measure the reference
The exact list of what THIS style needs, each with its command and the name it gets, and the line that copies each result into `numbers.json`.
What cannot be measured is written with `measure.py missing`.

## Step 2. Draw with those numbers
Which file to change, which command to run, which picture appears. One still.

## Step 3. Lay it over
`measure.py compare` and `overlay.py`; list everything that does not line up, in pixels or degrees.

## Step 4. Fix, one number at a time
The usual mistakes of this style, as a table: what you see | what to measure | which number to change. Repeat step 3 until nothing says **fix** except
what is different on purpose; write those down.

## Step 5. The story
Ask for the transcript of a Short that worked. List its beats in order, one line each, in your own words, without quoting it. Write THREE new stories on
those beats with the user's own characters, objects and jokes. The first sentence speaks to "you". Then
`python3 TOOLS/same_words.py script.txt transcript.txt` and rewrite every line it prints. No transcript: use the beats of this style, here below.

## Step 6. Motion
Voice, `transcribe.py`, `shots.json` (each shot: start and end words, what moves, camera, sound), then a small rough video.
How things move in THIS style and what must stay still.

## Step 7. Finish
Captions (`--style ...`), full quality in the background, `join.py`, `sheet.py`, and watch it.

## Checks
A list of yes/no questions with numbers: 6 to 10 of them, the ones that go wrong in this style.

## Commands
A table: what | command. Copy and paste, in order, for a whole Short.

## Example
Who is in `example/`, how to run it (`new_project.py demo --example`), how long it took, what to change first, and three first prompts to paste.

## Files
What each file of the project folder is.
