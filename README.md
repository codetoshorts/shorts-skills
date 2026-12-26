# Four free Claude Code skills for vertical animated Shorts

Four skills for [Claude Code](https://claude.com/claude-code), one for each drawing style. You describe a picture in plain words; Claude writes the scene
as code, free Blender renders it on your own computer, and Claude looks at the result and corrects it.

## Start in 2 steps

**1. Install.** Open [Claude Code](https://claude.com/claude-code) in an empty folder and paste this. It installs the four skills, and Blender too:

```text
Install the four free skills from https://github.com/codetoshorts/shorts-skills: clone it into ./shorts-skills (if git is missing, download the ZIP and unzip it there), run python3 shorts-skills/install.py (python shorts-skills/install.py on Windows), help me fix anything it marks as MISSING, and tell me when the skills are ready.
```

**2. Make your Short.** Open **[PROMPTS.md](PROMPTS.md)**, choose a style, and copy the prompts one by one. Claude does the rest.

All of it is free, except Claude Code: it needs a paid Claude plan or API credits. Works on Mac (Apple chip) and Windows. Your computer draws every
picture, so a finished Short can take hours.

If a skill does not appear when you type `/`, close Claude Code and open it again in the same folder. More: [INSTALL.md](INSTALL.md).

## The four styles

| Skill | The look | Type this |
|---|---|---|
| [flat-character-3d-world](skills/flat-character-3d-world/SKILL.md) | A flat paper-like cartoon character standing in a sunny 3D world | `/flat-character-3d-world` |
| [toy-block-figures](skills/toy-block-figures/SKILL.md) | Figures made of blocky toy pieces, with a face drawn on that does all the acting | `/toy-block-figures` |
| [relief-map](skills/relief-map/SKILL.md) | A 3D relief map: two tinted lands, the sea draining away, one line with one measurement | `/relief-map` |
| [night-street](skills/night-street/SKILL.md) | A street at night seen from above, drawn like a board game, with signs that explain what to do | `/night-street` |

They share one method: **measure, draw, lay it over, fix.** Claude measures one frame of a Short you like with a script, draws *your* character or place
with those numbers, puts both pictures on top of each other and fixes one number at a time. The story works the same way: you take the order of the
beats and write your own sentences, characters and jokes.

## What these skills do not do

- They do not promise views, monetization or income. Nobody can.
- They do not copy a Short. A reference is for measuring sizes, light and colors: bring your own characters, places, sentences and ending. Do not publish
  the reference frame, or the overlays that contain it. A platform reviews your channel for what you added.
- No voices, music or sounds are included. Use your own, or files whose license lets you.
- No real toy brand, game or known character: the toy figures are plain blocks of our own.

## What is inside

```
PROMPTS.md            every prompt from the video, to copy and paste
install.py            copies the skills to the place where Claude Code looks for them
skills/NAME/          one complete skill: it works alone, without the other three
  SKILL.md            what Claude reads (you can read it too)
  scripts/            the code of that style
  example/            a small finished example with our own characters
  tools/              the shared tools: find Blender, measure, overlay, captions, join with the voice
shared/, dev/         only for people who change the code
```

License: MIT ([LICENSE](LICENSE)). Fonts and data keep their own licenses: [THIRD_PARTY.md](THIRD_PARTY.md).
