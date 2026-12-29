# 4 free skills to make animated Shorts with Claude Code

## Start in 2 steps

**1. Install.** Open [Claude Code](https://claude.com/claude-code) in an empty folder and paste this. It installs everything, Blender too:

```text
Install the four free skills from https://github.com/codetoshorts/shorts-skills: clone it into ./shorts-skills (if git is missing, download the ZIP and unzip it there), run python3 shorts-skills/install.py (python shorts-skills/install.py on Windows), help me fix anything it marks as MISSING, and tell me when the skills are ready.
```

**2. Make your Short.** Open **[the prompts from the video](PROMPTS.md)**, choose a style, and copy them one by one.

Everything is free except Claude Code: it needs a paid Claude plan or API credits. Works on Mac (Apple chip) and Windows. A finished Short can take hours.

<details>
<summary><b>I can't see the skill</b></summary>

Close Claude Code, open it again in the same folder and type `/`. More: [INSTALL.md](INSTALL.md).

</details>

<details>
<summary><b>The four styles</b></summary>

| Skill | The look | Type this |
|---|---|---|
| [flat-character-3d-world](skills/flat-character-3d-world/SKILL.md) | A flat paper-like cartoon character standing in a sunny 3D world | `/flat-character-3d-world` |
| [toy-block-figures](skills/toy-block-figures/SKILL.md) | Figures made of blocky toy pieces, with a face drawn on that does all the acting | `/toy-block-figures` |
| [relief-map](skills/relief-map/SKILL.md) | A 3D relief map: two tinted lands, the sea draining away, one line with one measurement | `/relief-map` |
| [night-street](skills/night-street/SKILL.md) | A street at night seen from above, drawn like a board game, with signs that explain what to do | `/night-street` |

They share one method: **measure, draw, lay it over, fix.** Claude measures one frame of a Short you like with a script, draws *your* character or place
with those numbers, puts both pictures on top of each other and fixes one number at a time. The story works the same way: you take the order of the
beats and write your own sentences, characters and jokes.

</details>

<details>
<summary><b>What these skills do not do</b></summary>

- They do not promise views, monetization or income. Nobody can.
- They do not copy a Short. A reference is for measuring sizes, light and colors: bring your own characters, places, sentences and ending. Do not publish
  the reference frame, or the overlays that contain it. A platform reviews your channel for what you added.
- No voices, music or sounds are included. Use your own, or files whose license lets you.
- No real toy brand, game or known character: the toy figures are plain blocks of our own.

</details>

<details>
<summary><b>What is inside</b></summary>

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

</details>

License: MIT ([LICENSE](LICENSE)). Fonts and data keep their own licenses: [THIRD_PARTY.md](THIRD_PARTY.md).
