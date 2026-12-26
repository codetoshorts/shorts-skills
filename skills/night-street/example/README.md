# Example: Odile crosses over and walks back

Odile, baker of the night shift, on her way home with two loaves. A grey van rolls behind her. A see-through copy of her runs straight ahead and gets the X;
the lime trail crosses the street and bends back, and she follows it. She, the street, the shop and the sentences were made for this repository (MIT).
`story.md` has the plan of the whole Short and the public safety pages behind the advice. Only beat 4 is animated here: 2.6 seconds, no sound.

`TOOLS` is the `tools` folder of this skill. Run the first command where you keep your projects and the others inside `demo`:
```
python3 TOOLS/new_project.py demo --example
cd demo
python3 TOOLS/blender.py run scene.py -- --still renders/still_1.png
python3 TOOLS/blender.py run scene.py -- --frames renders/draft_1
python3 TOOLS/captions.py captions.json --style caption_style.json --out captions_png --seconds 2.6
python3 TOOLS/join.py renders/draft_1 --captions captions_png --rough --out rough.mp4
```
Inside `demo`, the path of `TOOLS` must still be right: use the full path.

Measured on one Apple Silicon Mac with Blender 5.3, once Blender could use the whole computer: the still 2.5 seconds; the still at full size (`--scale 1 --samples 64`)
3 seconds; the 78 draft frames at half size 32 seconds. Other computers can take several times longer.

`still.png` is that full-size still. The numbers of the look were measured on a frame that is not included; the picture was made only with this code.

Change first, in `numbers.json`: the clothes of `hero`, then `place.houses`, then the points of `trails`.
