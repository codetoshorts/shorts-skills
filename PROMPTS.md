# The prompts from the video

In the same order as in the video. Copy, paste, and look at the result before you go to the next one. **The characters, places and numbers are our example: change them to yours.**

Not installed yet? [Start here](README.md#start-in-2-steps).

- [Voice first](#voice-first)
- [Style 1: flat character in a 3D world](#style-1-flat-character-in-a-3d-world)
- [Style 2: toy block figures](#style-2-toy-block-figures)
- [Style 3: 3D relief map](#style-3-3d-relief-map)
- [Style 4: night street stories](#style-4-night-street-stories)

## Voice first

Copy this and paste it. Claude makes the voice and finds the second of every word. You only sign in to your ElevenLabs account and say yes to the price, which is paid with your credits. **No voice in your Short? Skip it.**

```text
Make the voice of my Short with ElevenLabs. The text is:
[paste the text of your Short here]

1. If there is already an audio file with that text in this folder, use
   it and go to step 4.
2. If ElevenLabs is not connected, connect it yourself with its official
   MCP server, https://api.elevenlabs.io/v1/mcp, and tell me step by
   step what to click to sign in to my account. If the session has to
   restart, tell me. Never ask me for keys or passwords.
3. Choose a voice that fits the text. Tell me which one it is, how many
   credits it costs and whether my plan lets me use it on YouTube, and
   wait for my yes. Make one single take, download it and save it in
   this folder as voice.mp3. If you can't download it, tell me which
   button to click.
4. Claude Code can't listen to audio by itself, so install a free
   speech-to-text tool that runs on this computer. Transcribe the audio,
   use my text to fix any word it hears wrong, and save the start and
   end of every word in words.json.
5. Show me the list of words with their seconds, and stop. From now on,
   every shot and every caption must match it.
```

## Style 1: flat character in a 3D world

### Step 1 · Measure

Screenshot one frame of a Short in this style, save it in your folder as `reference.png`, and paste this. Claude takes the measurements. (P1A)

```text
reference.png is one frame of a Short whose look I want to learn. Scale
it to 1080x1920 and measure it with a Python script that reads the
pixels, not by eye. Trace the outline of the character's head as a list
of points. Give me, in pixels: the width and height of the head, the
body and the legs, the thickness of the outline and of the limbs, how
tall the whole character is, and where the horizon and the middle of the
caption sit. Then the main colors as hex codes: line, skin, sky, far
grass, near grass, shadow. Save it all in measurements.md and mark
anything you could not measure. Don't draw anything yet.
```

### Step 2 · Draw and overlay

Draws your character with those numbers and lays it over the screenshot, to see what does not line up. The details are our example: put yours. (P1B)

```text
Draw my own character as a flat 2D picture with the numbers in
measurements.md: same head outline, same proportions, same line weight.
The rest is mine: a sky-blue bucket hat, a red padded vest, yellow
boots. Lay my drawing over reference.png, same size, at 50% opacity,
save it as overlay.png, open it yourself, and list everything that
doesn't line up, with the difference in pixels.
```

### Step 3 · Fix the list

This is our real list from the video. Yours will have other numbers: use the list Claude gave you in the step before, and fix it one number at a time. (P1C)

```text
Fix only these, one at a time, and show me the overlay again after each.
1. The head: use the traced outline points, don't redraw it from a
description. 2. The body is 124 px wide at the top and 144 at the
bottom: make it 133 and 134, and end it at y 1006, not 1025. 3. The legs
are 65 px apart: make it 42. 4. The horizon is at y 710, with hills: put
it at 650, flat. 5. The shadows are short and fall away from the camera:
make them long, toward the camera and to the left. 6. The sky is too
dark and too saturated: lightness 200 and saturation 0.04, not 103 and
0.73.
```

### Step 4 · Your story

Paste this together with the transcript of a Short that worked. You get its order, and a new story of your own. (H1)

```text
Here's the transcript of a Short that worked. List its beats in order,
one line each, in your own words, without quoting it. Then help me write
a new story on those beats, with my own characters, objects and jokes:
three versions.
```

Then check that you did not copy any sentence. (H2)

```text
Compare my script with that transcript. List any four words in a row
that both share, and rewrite those lines.
```

### Step 5 · Shot by shot

Ask for one shot at a time, with its start and its end. The details are our example: put yours. (P1E)

```text
Shot 6, from 17.5 to 19.4 seconds: wide view, with a small camera shake
on the hit. Three cyclists curve in from three sides and hit the cow at
once. Three sandwiches fly out on the same side, and a helmet lands on
the cow. She keeps chewing. Everything is a flat card: no skeletons.
Caption: three. Render it small and rough first.
```

## Style 2: toy block figures

### Step 1 · Measure the ratios

Screenshot one frame of a Short in this style, save it in your folder as `reference.png`, and paste this. Claude takes the measurements. (P2A)

```text
reference.png is one frame of a toy-block Short. Scale it to 1080x1920
and measure it with a Python script, not by eye. I need ratios: head
width divided by torso width, head height divided by head width, how
round the head's corners are, whether there is a neck, arm width and
hand width divided by torso width, and torso height and leg height
divided by torso width. Then: how much of the frame width the head
fills, how much of the frame height the figure fills, where the horizon
sits, the height of a capital letter in the caption and where its lines
sit, and the sky, ground and red-word colors as hex codes. Save it in
measurements.md.
```

### Step 2 · Build

Builds your figure with those ratios. The details are our example: put yours. (P2B)

```text
Build my own toy-block figure in Blender from simple shapes, using the
ratios in measurements.md. Mine came out as: a rounded head 0.6 times
the torso width and as tall as it is wide, no neck, arms almost half the
torso width, plain block hands with no fingers. He wears an orange cap,
a green striped shirt and dark blue trousers. No logos, nothing from any
real toy or game. Draw the face as a flat picture on the front of the
head. Render one still from the front, lay it over reference.png at 50%
opacity, same size, and list what doesn't line up.
```

### Step 3 · Overlay and fix

This is our real list from the video. Yours will have other numbers: use the list Claude gave you in the step before, and fix it one number at a time. (P2C)

```text
1. The head is 0.92 of the torso width: make it 0.61, and as tall as it
is wide. 2. Remove the neck: the chin sits on the torso. 3. The arms are
0.32 of the torso width: make them 0.46, and replace the fingers with a
plain block hand. 4. The sky is too dark, #2395E2 at the top: make it
#84DAFB. 5. The caption is too big: capitals 30 px high, not 52, in up
to two lines, white, with one word in red.
```

### Step 4 · Six faces

Makes all the faces at once. To act, he only swaps them. (P2D)

```text
Make six faces for him as flat pictures: neutral, puzzled, sly grin,
panic with eyes up and a zigzag mouth, smug, and soaked. Show me all six
in one picture.
```

## Style 3: 3D relief map

### Step 1 · Measure

Screenshot one frame of a Short in this style, save it in your folder as `reference.png`, and paste this. Claude takes the measurements. (P3A)

```text
reference.png is one frame of a 3D map Short. Scale it to 1080x1920 and
measure it with a Python script, not by eye: what share of the frame
each tinted land covers, whether the lands run off the edges, the tilt
of the camera (say so if it's an estimate), how light the drained seabed
is, the height, slant and edge of the country labels, the width and
color of the measuring line, and the size and height of the caption.
Save it in measurements.md.
```

### Step 2 · Real coastlines

Downloads the real coastlines of your place and builds the map. Keep the last sentence: some data asks for a credit. The details are our example: put yours. (P3B)

```text
Download free, open coastline data for the Bering Strait, from Alaska to
mainland Russia (Natural Earth, 1:50m, is public domain). Build both
lands as raised plates and a simple seabed between them as a 3D mesh in
Blender. The seabed is an illustration, not depth data: say so in the
file. Save every source and its license in a file called LICENSES.md,
and tell me which ones ask for a credit.
```

### Step 3 · The look

Adds the colors, the names and the line with the distance. Check that distance yourself before you publish. The details are our example: put yours. (P3C)

```text
Use measurements.md. Almost top-down view. Both lands run off the frame:
Russia on the left, tinted blue with light diagonal stripes; Alaska on
the right, tinted pink. A flat, smooth teal sea. Thick white italic
labels with no outline, turned 6 degrees: RUSSIA, USA. One solid yellow
line from coast to coast, with a dark edge and the label ~50 mi. Render
one still, lay it over reference.png at 50% opacity, same size, and list
what doesn't line up.
```

### Step 4 · Overlay and fix

This is our real list from the video. Yours will have other numbers: use the list Claude gave you in the step before, and fix it one number at a time. (P3D)

```text
1. The lands are two small islands, 6% and 1.5% of the frame: move the
camera in until both run off the edges and each covers 12 to 16%. 2. The
camera is tilted 45 degrees: for the tinted shot, make it almost
straight down. 3. The seabed is too pale: bring its middle lightness
from 135 down to 93. 4. The land throws long hard shadows on the seabed:
turn those cast shadows off. 5. The labels have a black outline: remove
it and add a short soft shadow.
```

## Style 4: night street stories

### Step 1 · Measure

Screenshot one frame of a Short in this style, save it in your folder as `reference.png`, and paste this. Claude takes the measurements. (P4A)

```text
reference.png is one frame of a night-street Short. Scale it to
1080x1920 and measure it with a Python script, not by eye: the angle of
the street on screen and of the lines that cross it, how tall the person
is in pixels, the stroke of the red X, the size of the colored disc
under the feet, where the two lines of text sit, the thickness of the
outline, the size of the pattern on the walls and the asphalt, and the
hex colors of the asphalt, the sidewalk, the crossing, the lit windows
and each text color. Save it in measurements.md.
```

### Step 2 · The street

Builds your street with those numbers. The details are our example: put yours. (P4B)

```text
Use measurements.md. A street corner at night, vertical frame, seen from
high up, the street climbing the frame on the diagonal. Muted navy and
dark purple. Cream-yellow lit windows, a 24-hour laundromat with its
lights on, a closed bakery, a bench, two tall street lamps with pools of
light and no glow, a zebra crossing. Thin comic outline, a halftone
pattern in the shadows. Dark rooftops across the bottom of the frame.
Render one still, lay it over reference.png at 50% opacity, same size,
and list what doesn't line up.
```

### Step 3 · The signs

Adds the character, the trail for what to do, the X on the mistake, and the text. The details are our example: put yours. (P4C)

```text
A small character, about a tenth of the frame height, halfway across the
zebra crossing: sky-blue raincoat, eggplant-purple bun, red boots, two
baguettes, a lime disc at her feet. A trail of lime footprints that
crosses the street and bends back along the far sidewalk. On the near
sidewalk, a see-through red copy of her running straight ahead, with a
red X on it, and behind it the nose of a grey van. Text on top,
centered, two lines, bold lowercase: cross over (in lime) / and walk
back (in white).
```

### Step 4 · Overlay and fix

This is our real list from the video. Yours will have other numbers: use the list Claude gave you in the step before, and fix it one number at a time. (P4D)

```text
1. The street runs at 17 degrees on screen and it should climb at 34:
turn the camera from 30 to 55 degrees and lower its angle from 33 to 28.
2. The X is too heavy: a 14 px stroke, not 21. 3. Remove the headlight
cones on the asphalt and the glow around the street lamps. 4. The street
lamps are too short: 2.6 times the person, not 1.4. 5. The trail of the
person being followed is lime, not yellow.
```

### Step 5 · Animate the signs

The signs move, not the people. The video explains this step out loud; this is the prompt that does it. (P4E)

```text
Shot 4, from 6.0 to 8.0 seconds: the lime trail draws itself over the
crossing and back along the far sidewalk, and she follows it. The text
comes in word by word, rising, from grey to color. Animate the signs
first; she only needs a walk cycle. Render it small and rough first.
```

This is a cartoon, not professional safety advice. If you feel in danger, call your local emergency number.
