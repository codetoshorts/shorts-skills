# Install, update, remove

## The normal way

Paste the install box of the [README](README.md) into Claude Code. Or do it by hand: download this folder (**Code > Download ZIP**), unzip it (double-click it; on Windows, right-click > Extract All), open a
terminal inside it and run `python3 install.py` (on Windows, `python install.py`).

It copies the four skills to `.claude/skills` in your home folder and makes one private folder (`~/.cache/shorts-skills`, or
`%LOCALAPPDATA%\shorts-skills` on Windows) with the free Python packages, a free ffmpeg and, only if you do not have it, the official Blender (about 400 MB).
No administrator password. If a skill with the same name is already there, the old one is moved to `.claude/skills-backup`, not deleted.

## Other ways

| I want | Do this |
|---|---|
| only one skill | `python3 install.py --only relief-map` |
| the skills in one project, not everywhere | `python3 install.py --project /path/to/my/project` |
| the word times of my voice | `python3 install.py --voice` (free; its speech model, about 480 MB, downloads the first time you use it) |
| no installer | copy one folder from `skills/` to `.claude/skills/` in your home folder. Then ask Claude: "run setup.py from the tools folder of that skill" |
| to see what is missing, installing nothing | `python3 install.py --check` |
| to update | download again and run `python3 install.py` again |
| to remove | delete the four folders from `.claude/skills` and the private folder above |

## If something fails

- **Blender not found**: run the installer again, it downloads it. If you already have it in an unusual place, you can also say where: Set `BLENDER` to the full path of the program (on a Mac it ends in `Blender.app/Contents/MacOS/Blender`).
- **python3 not found**: on a Mac run `xcode-select --install`; on Windows install it from python.org and tick "Add to PATH".
- **The packages could not be downloaded**: check the connection and run the installer again.
- **A render is very slow**: ask for a still first, then a small rough video. Close other heavy programs. Render one thing at a time.
- **Claude asks before it runs a command**: that is its permission system. Read what it wants to run, then answer.
