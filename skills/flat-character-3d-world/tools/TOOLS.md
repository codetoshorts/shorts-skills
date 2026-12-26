# The shared tools

`TOOLS` = the folder of this file. `python3` = `python` on Windows. Run everything inside the user's project folder: files are read and written there.
Every tool prints its help with `-h`. Finished files are never overwritten: the old one becomes `NAME_old1`.

| I need | Command |
|---|---|
| first time on this computer | `python3 TOOLS/setup.py` · with a voice recording: `setup.py --voice` · only look: `--check` |
| start a Short with this skill's files | `python3 TOOLS/new_project.py my_short` (`--example`: the finished example) |
| run a drawing script (no Blender) | `python3 TOOLS/run.py draw.py` |
| find Blender | `python3 TOOLS/blender.py find` |
| run a scene with no window | `python3 TOOLS/blender.py run scene.py --timeout 600 -- ARGUMENTS` (log: `blender.log`) |
| start measuring | `python3 TOOLS/measure.py start reference.png` then open `measure/grid.png` |
| a flat shape (head, body): size, outline points, line thickness | `measure.py region head --at 380,700` |
| how much of the frame a color covers | `measure.py share land_left --color "#8FB4E8"` |
| color, light and texture of an area | `measure.py zone sky --box 0,0,1080,400` |
| thickness of a limb, an X, a border | `measure.py strokes leg --from 330,1100 --to 420,1100` |
| angle of a street or a horizon | `measure.py angle street --box 100,700,900,1500` |
| caption: capital height, row, edge | `measure.py text caption --box 0,1250,1080,1480 --color "#FFFFFF"` |
| main colors | `measure.py palette` |
| a size read on the grid by hand | `measure.py box hat 300,600,460,650` |
| divide two sizes | `measure.py ratio head_to_torso head.width torso.width` |
| say that something cannot be measured | `measure.py missing neck "hidden by the head"` |
| the same measurements on my picture | `measure.py compare still.png` (list of differences in `compare.md`); my shape is elsewhere: `--at head=560,700` |
| both pictures on top of each other | `overlay.py reference.png still.png --outline head,torso` · one part: `--box x0,y0,x1,y1` |
| words that my script shares with a transcript | `same_words.py script.txt transcript.txt` |
| time of every word | `transcribe.py voice.m4a --script script.txt` -> `voice.wav`, `words.json` |
| captions | `captions.py words.json --style flat --out captions_png --seconds 15` (styles: flat, blocks, map, night) |
| many frames in one picture | `sheet.py renders/draft_1 --count 12` |
| the MP4 | `join.py renders/final_1 --voice voice.wav --captions captions_png --out short.mp4` |

`bl_kit.py` is for scene scripts inside Blender: `import bl_kit as kit`. Its first lines show every function.

After `region`, `share` or `text`, open `measure/NAME.png`. The pink part must be the thing you wanted; if it is not, change `--at`, `--tol` or `--box`.
A number from the wrong shape is worse than no number.
