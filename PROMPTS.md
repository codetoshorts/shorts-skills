# The prompts from the video

Copy a box, paste it into Claude Code, press Enter. Look at the result, then go to the next one. The text is exactly the one on screen in the video, and so are the codes (P1A, P2C...). Change the characters, places and numbers to yours.

**The order is the same for every style:** Setup and voice → Measure → Build and overlay → Fix → One shot → The whole Short.

| Jump to | |
|---|---|
| Everyone starts here | [Install](#install-once), then [Setup and voice](#setup-and-voice) |
| Style 1 | [Flat character in a 3D world](#style-1-flat-character-in-a-3d-world) |
| Style 2 | [Toy block figures](#style-2-toy-block-figures) |
| Style 3 | [3D relief map](#style-3-3d-relief-map) |
| Style 4 | [Night street stories](#style-4-night-street-stories) |
| Your own story, any style | H1 and H2, inside [Style 1](#style-1-flat-character-in-a-3d-world) |
| Everyone finishes here | [The whole Short](#last-step-the-whole-short-every-style) |

`reference.png` is one screenshot of a Short whose look you want to learn. `measurements.md` is the file Claude writes when it measures it. The numbers in the build prompts are mine: use yours. The "fix" lists are my real mistakes, so yours will be different.

With the skills installed, Claude already knows this method: the prompts only tell it what you want.

## Install (once)

Open [Claude Code](https://claude.com/claude-code) in an empty folder and paste this. It installs the four skills, and Blender too:

```text
Install the four free skills from https://github.com/codetoshorts/shorts-skills: clone it into ./shorts-skills (if git is missing, download the ZIP and unzip it there), run python3 shorts-skills/install.py (python shorts-skills/install.py on Windows), help me fix anything it marks as MISSING, and tell me when the skills are ready.
```

Same thing as in the video, where I download the folder and ask Claude to run the installer: this box does both. The download can take a few minutes. All free, except Claude Code: it needs a paid Claude plan or API credits. Works on Mac (Apple chip) and Windows.

## Setup and voice

**P0 · Test Blender**

```text
Find Blender on this computer and tell me its version. Write a Python script that builds a grey floor, one cube and a sun. Run Blender in the background, with no window, render one vertical 1080x1920 still into this folder, open the picture yourself, and tell me what you see.
```

**PV · Voice first**

```text
voice.m4a is my recorded script. Claude Code can't listen to audio by itself, so install a free speech-to-text tool that runs on this computer, transcribe the recording, and save the start and end time of every word in words.json. Then time every shot and every caption to those words.
```

## Style 1: flat character in a 3D world

**P1A · Measure**

```text
reference.png is one frame of a Short whose look I want to learn. Scale it to 1080x1920 and measure it with a Python script that reads the pixels, not by eye. Trace the outline of the character's head as a list of points. Give me, in pixels: the width and height of the head, the body and the legs, the thickness of the outline and of the limbs, how tall the whole character is, and where the horizon and the middle of the caption sit. Then the main colors as hex codes: line, skin, sky, far grass, near grass, shadow. Save it all in measurements.md and mark anything you could not measure. Don't draw anything yet.
```

**P1B · Draw and overlay**

```text
Draw my own character as a flat 2D picture with the numbers in measurements.md: same head outline, same proportions, same line weight. The rest is mine: a sky-blue bucket hat, a red padded vest, yellow boots. Lay my drawing over reference.png, same size, at 50% opacity, save it as overlay.png, open it yourself, and list everything that doesn't line up, with the difference in pixels.
```

**P1C · Fix (my real list)**

```text
Fix only these, one at a time, and show me the overlay again after each. 1. The head: use the traced outline points, don't redraw it from a description. 2. The body is 124 px wide at the top and 144 at the bottom: make it 133 and 134, and end it at y 1006, not 1025. 3. The legs are 65 px apart: make it 42. 4. The horizon is at y 710, with hills: put it at 650, flat. 5. The shadows are short and fall away from the camera: make them long, toward the camera and to the left. 6. The sky is too dark and too saturated: lightness 200 and saturation 0.04, not 103 and 0.73.
```

**H1 · Your story**

```text
Here's the transcript of a Short that worked. List its beats in order, one line each, in your own words, without quoting it. Then help me write a new story on those beats, with my own characters, objects and jokes: three versions.
```

**H2 · Check your script**

```text
Compare my script with that transcript. List any four words in a row that both share, and rewrite those lines.
```

**P1D · One frame (extra, not on screen)**

```text
Vertical frame, 1080x1920, built in Blender. Use measurements.md for the character size, the line weight, the horizon, the colors and the caption. A huge, empty, flat green meadow under a low sun, long shadows toward the camera, a wooden fence far at the back. In the exact middle, one sleepy brown-and-white cow: a flat 2D card that always faces the camera. A cyclist, also a flat card, has just bounced off her side and sits on the grass. White caption with a black edge: one cow. Render one still, put it next to reference.png at the same size, and list what's different.
```

**P1E · One shot**

```text
Shot 6, from 17.5 to 19.4 seconds: wide view, with a small camera shake on the hit. Three cyclists curve in from three sides and hit the cow at once. Three sandwiches fly out on the same side, and a helmet lands on the cow. She keeps chewing. Everything is a flat card: no skeletons. Caption: three. Render it small and rough first.
```

## Style 2: toy block figures

**P2A · Measure ratios**

```text
reference.png is one frame of a toy-block Short. Scale it to 1080x1920 and measure it with a Python script, not by eye. I need ratios: head width divided by torso width, head height divided by head width, how round the head's corners are, whether there is a neck, arm width and hand width divided by torso width, and torso height and leg height divided by torso width. Then: how much of the frame width the head fills, how much of the frame height the figure fills, where the horizon sits, the height of a capital letter in the caption and where its lines sit, and the sky, ground and red-word colors as hex codes. Save it in measurements.md.
```

**P2B · Build and overlay**

```text
Build my own toy-block figure in Blender from simple shapes, using the ratios in measurements.md. Mine came out as: a rounded head 0.6 times the torso width and as tall as it is wide, no neck, arms almost half the torso width, plain block hands with no fingers. He wears an orange cap, a green striped shirt and dark blue trousers. No logos, nothing from any real toy or game. Draw the face as a flat picture on the front of the head. Render one still from the front, lay it over reference.png at 50% opacity, same size, and list what doesn't line up.
```

**P2C · Fix (my real list)**

```text
1. The head is 0.92 of the torso width: make it 0.61, and as tall as it is wide. 2. Remove the neck: the chin sits on the torso. 3. The arms are 0.32 of the torso width: make them 0.46, and replace the fingers with a plain block hand. 4. The sky is too dark, #2395E2 at the top: make it #84DAFB. 5. The caption is too big: capitals 30 px high, not 52, in up to two lines, white, with one word in red.
```

**P2D · Six faces**

```text
Make six faces for him as flat pictures: neutral, puzzled, sly grin, panic with eyes up and a zigzag mouth, smug, and soaked. Show me all six in one picture.
```

**P2E · One shot (extra, not on screen)**

```text
Shot 5, from 9.8 to 11.6 seconds: he looks up. A red number 3 floats just above his cap. Swap his face to panic. Behind him, smaller, his boss in a grey suit with a white block on his head and a red 0 above it. Caption in capitals, two lines: YOURS SAYS THREE, with THREE in red. Render it small and rough first.
```

## Style 3: 3D relief map

**P3A · Measure**

```text
reference.png is one frame of a 3D map Short. Scale it to 1080x1920 and measure it with a Python script, not by eye: what share of the frame each tinted land covers, whether the lands run off the edges, the tilt of the camera (say so if it's an estimate), how light the drained seabed is, the height, slant and edge of the country labels, the width and color of the measuring line, and the size and height of the caption. Save it in measurements.md.
```

**P3B · Real coastlines, illustrated seabed**

```text
Download free, open coastline data for the Bering Strait, from Alaska to mainland Russia (Natural Earth, 1:50m, is public domain). Build both lands as raised plates and a simple seabed between them as a 3D mesh in Blender. The seabed is an illustration, not depth data: say so in the file. Save every source and its license in a file called LICENSES.md, and tell me which ones ask for a credit.
```

**P3C · The look, and overlay**

```text
Use measurements.md. Almost top-down view. Both lands run off the frame: Russia on the left, tinted blue with light diagonal stripes; Alaska on the right, tinted pink. A flat, smooth teal sea. Thick white italic labels with no outline, turned 6 degrees: RUSSIA, USA. One solid yellow line from coast to coast, with a dark edge and the label ~50 mi. Render one still, lay it over reference.png at 50% opacity, same size, and list what doesn't line up.
```

**P3D · Fix (my real list)**

```text
1. The lands are two small islands, 6% and 1.5% of the frame: move the camera in until both run off the edges and each covers 12 to 16%. 2. The camera is tilted 45 degrees: for the tinted shot, make it almost straight down. 3. The seabed is too pale: bring its middle lightness from 135 down to 93. 4. The land throws long hard shadows on the seabed: turn those cast shadows off. 5. The labels have a black outline: remove it and add a short soft shadow.
```

**P3E · One shot (extra, not on screen)**

```text
Shot 4, from 6.4 to 9.4 seconds: the camera tilts down to about 45 degrees and the sea drains away, showing a brown seabed with thin contour lines. A white anchor on the crossing line, with the label ~180 ft. The seabed shape is an illustration, not measured depth; only the number is real. Render it small and rough first.
```

## Style 4: night street stories

**P4A · Measure**

```text
reference.png is one frame of a night-street Short. Scale it to 1080x1920 and measure it with a Python script, not by eye: the angle of the street on screen and of the lines that cross it, how tall the person is in pixels, the stroke of the red X, the size of the colored disc under the feet, where the two lines of text sit, the thickness of the outline, the size of the pattern on the walls and the asphalt, and the hex colors of the asphalt, the sidewalk, the crossing, the lit windows and each text color. Save it in measurements.md.
```

**P4B · The street, and overlay**

```text
Use measurements.md. A street corner at night, vertical frame, seen from high up, the street climbing the frame on the diagonal. Muted navy and dark purple. Cream-yellow lit windows, a 24-hour laundromat with its lights on, a closed bakery, a bench, two tall street lamps with pools of light and no glow, a zebra crossing. Thin comic outline, a halftone pattern in the shadows. Dark rooftops across the bottom of the frame. Render one still, lay it over reference.png at 50% opacity, same size, and list what doesn't line up.
```

**P4C · The signs**

```text
A small character, about a tenth of the frame height, halfway across the zebra crossing: sky-blue raincoat, eggplant-purple bun, red boots, two baguettes, a lime disc at her feet. A trail of lime footprints that crosses the street and bends back along the far sidewalk. On the near sidewalk, a see-through red copy of her running straight ahead, with a red X on it, and behind it the nose of a grey van. Text on top, centered, two lines, bold lowercase: cross over (in lime) / and walk back (in white).
```

**P4D · Fix (my real list)**

```text
1. The street runs at 17 degrees on screen and it should climb at 34: turn the camera from 30 to 55 degrees and lower its angle from 33 to 28. 2. The X is too heavy: a 14 px stroke, not 21. 3. Remove the headlight cones on the asphalt and the glow around the street lamps. 4. The street lamps are too short: 2.6 times the person, not 1.4. 5. The trail of the person being followed is lime, not yellow.
```

**P4E · One shot**

```text
Shot 4, from 6.0 to 8.0 seconds: the lime trail draws itself over the crossing and back along the far sidewalk, and she follows it. The text comes in word by word, rising, from grey to color. Animate the signs first; she only needs a walk cycle. Render it small and rough first.
```

## Last step: the whole Short (every style)

**END · Join it all (extra, not on screen)**

```text
Build the other shots the same way, one at a time, small and rough first, and show me each one before you go on. Then join them in order with my voice and with the captions timed to words.json, and render the final vertical 1080x1920 MP4. Open it, check it from start to finish, and tell me where the file is.
```

The night-street Short is a cartoon, not professional safety advice. If you feel in danger, call your local emergency number.
