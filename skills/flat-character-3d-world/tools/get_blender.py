#!/usr/bin/env python3
"""Downloads the official Blender (free, from download.blender.org, about 400 MB) into the private folder of these skills. setup.py calls
it only when Blender is missing. No administrator password, nothing else on the computer is touched. Cut off? Run it again: it continues.

    python3 get_blender.py"""
import hashlib
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile

import _common as c
import blender

VERSION = "5.3.0"                                    # the one these skills are tested with
FILES = {("Darwin", "arm64"): ("macos-arm64.dmg", "2d802b54766741e612cead50b03ebbc8eb64dadc71eda932573d256b8a784720"),
         ("Linux", "x86_64"): ("linux-x64.tar.xz", "dacb8264197a3f7fda6001285a5a506fc97ee943881261c2c3bd63c882f22e05"),
         ("Windows", "AMD64"): ("windows-x64.zip", "3ac567a63d59d9934f7b9213bfb27ba05760e1fb366f8f55c381573ec3eabfa8"),
         ("Windows", "ARM64"): ("windows-arm64.zip", "c2e2ec602356fe2a33325538dc58c5a0c0ae068dfd0b3874d65de933df918452")}


def download(url, to):
    if shutil.which("curl"):
        return subprocess.run(["curl", "-fL", "--retry", "3", "-C", "-", "-sS", "-o", to, url]).returncode == 0
    try:
        with urllib.request.urlopen(url, timeout=60) as r, open(to, "wb") as f:
            shutil.copyfileobj(r, f)
        return True
    except OSError as e:
        print(e)
        return False


def main():
    have = blender.find()[0]
    if have:
        print("Blender is already there:", have)
        return
    kind = FILES.get((platform.system(), platform.machine()))
    if not kind:
        sys.exit(f"There is no Blender 5 download for this computer ({platform.system()} {platform.machine()}). See https://www.blender.org/download/")
    name, want = f"blender-{VERSION}-{kind[0]}", kind[1]
    home = c.home()
    os.makedirs(home, exist_ok=True)
    if shutil.disk_usage(home).free < 4 * 2 ** 30:
        sys.exit("Blender needs about 4 GB of free disk to install. Free some space and run this again")
    part = os.path.join(home, name + ".part")
    print(f"Blender is missing: downloading the official one (free, about 400 MB) to {home} ...", flush=True)
    if not download(f"https://download.blender.org/release/Blender{VERSION.rsplit('.', 1)[0]}/{name}", part):
        sys.exit("The download was cut off. Check your internet connection and run this again: it continues where it was")
    h = hashlib.sha256()
    with open(part, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    if h.hexdigest() != want:
        os.remove(part)
        sys.exit("The downloaded file is not the official one (wrong checksum), so it was thrown away. Run this again")
    new = os.path.join(home, "unpacking")
    shutil.rmtree(new, ignore_errors=True)
    os.makedirs(new)
    if name.endswith(".dmg"):
        disk = os.path.join(new, "disk")
        os.makedirs(disk)
        subprocess.run(["hdiutil", "attach", "-nobrowse", "-readonly", "-quiet", "-mountpoint", disk, part], check=True)
        try:
            subprocess.run(["ditto", os.path.join(disk, "Blender.app"), os.path.join(new, "Blender.app")], check=True)
        finally:
            subprocess.run(["hdiutil", "detach", "-quiet", disk])
        os.rename(os.path.join(new, "Blender.app"), os.path.join(home, "Blender.app"))
    else:
        if name.endswith(".zip"):
            with zipfile.ZipFile(part) as z:
                z.extractall(new)
        else:
            with tarfile.open(part) as t:
                t.extractall(new, **({"filter": "tar"} if hasattr(tarfile, "tar_filter") else {}))
        os.rename(os.path.join(new, os.listdir(new)[0]), os.path.join(home, "blender"))
    shutil.rmtree(new, ignore_errors=True)
    os.remove(part)
    b = blender.find()[0]
    if not b:
        sys.exit("Blender was downloaded but does not appear. Install it from https://www.blender.org/download/")
    print("Blender is ready:", b)


if __name__ == "__main__":
    main()
