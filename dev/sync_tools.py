#!/usr/bin/env python3
"""Copies shared/tools into every skill (each skill has to work alone). Run it after changing shared/tools.
    python3 dev/sync_tools.py [skill-name ...]"""
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "shared", "tools")
names = sys.argv[1:] or sorted(n for n in os.listdir(os.path.join(ROOT, "skills")) if os.path.isdir(os.path.join(ROOT, "skills", n)))
for n in names:
    shutil.copytree(SRC, os.path.join(ROOT, "skills", n, "tools"), dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
    print("tools ->", n)
