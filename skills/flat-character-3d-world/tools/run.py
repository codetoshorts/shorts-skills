#!/usr/bin/env python3
"""Runs a drawing script (Pillow, numpy; no Blender) with the right Python and with these tools within reach.

    python3 run.py draw.py [anything draw.py reads]

Inside draw.py you can write:  from _common import W, H, font, rgb"""
import os
import subprocess
import sys

from _common import HERE, need

if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
    sys.exit(__doc__)
if not os.path.exists(sys.argv[1]):
    sys.exit(f"no script {sys.argv[1]}")
need("numpy", "PIL")
env = dict(os.environ, PYTHONPATH=HERE + os.pathsep + os.environ.get("PYTHONPATH", ""))
sys.exit(subprocess.run([sys.executable, *sys.argv[1:]], env=env).returncode)
