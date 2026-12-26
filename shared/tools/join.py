#!/usr/bin/env python3
"""Frames + captions + voice -> an MP4 ready to upload (1080x1920, H.264, AAC).

    python3 join.py renders/shot_1 [renders/shot_2 ...] --voice voice.wav [--captions captions_png] [--sounds sounds.json]
                    [--fps 30] [--out short.mp4] [--rough]

Shots are joined in the order you give them. No voice: leave --voice out. Small drafts are enlarged to 1080x1920; --rough = quick and light file.
sounds.json   [{"file": "sounds/step.wav", "t": 1.25, "gain_db": -8}, {"file": "music.mp3", "t": 0, "gain_db": -22}]
Only use sounds and music that you made or whose license lets you use them. An older short.mp4 is kept as short_old1.mp4."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from _common import H, W, ffmpeg, keep_old, need

need("PIL")
from PIL import Image  # noqa: E402

from sheet import pictures  # noqa: E402


def seconds(p):
    t = subprocess.run([ffmpeg(), "-hide_banner", "-i", p], capture_output=True, text=True, errors="replace").stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", t)
    if not m:
        sys.exit(f"cannot read the sound file {p}")
    return int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])


def put(a, b):
    try:
        os.link(a, b)
    except OSError:
        shutil.copyfile(a, b)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("shots", nargs="+"); p.add_argument("--voice"); p.add_argument("--captions"); p.add_argument("--sounds")
    p.add_argument("--fps", type=float, default=30); p.add_argument("--out", default="short.mp4"); p.add_argument("--rough", action="store_true")
    a = p.parse_args()
    A, sizes = [], set()
    for s in a.shots:
        L = pictures(s)
        if not L:
            sys.exit(f"no frames in {s}")
        n = [k for k, _ in L]
        gone = sorted(set(range(n[0], n[-1] + 1)) - set(n))
        if gone or len(set(n)) != len(n):
            sys.exit(f"{s}: " + (f"{len(gone)} frames are missing ({', '.join(map(str, gone[:8]))}...). Render again: finished frames are kept" if gone else "two pictures have the same number"))
        A += [f for _, f in L]
        sizes.add(Image.open(L[0][1]).size)
    if len(sizes) > 1:
        print("NOTE: the shots have different sizes:", sizes)
    w0, h0 = sizes.pop()
    if abs(w0 / h0 - W / H) > .01:
        sys.exit(f"the frames are {w0}x{h0}, not vertical 9:16")
    dur = len(A) / a.fps
    sounds = [(a.voice, 0., 0.)] if a.voice else []
    if a.sounds:
        base = os.path.dirname(os.path.abspath(a.sounds))
        for s in json.load(open(a.sounds, encoding="utf-8")):
            f = s["file"] if os.path.exists(s["file"]) else os.path.join(base, s["file"])
            sounds.append((f, float(s.get("t", 0)), float(s.get("gain_db", 0))))
    for f, t, _ in sounds:
        if not os.path.exists(f):
            sys.exit(f"no sound file {f}")
        if t >= dur:
            print(f"NOTE: {f} starts at {t} s, after the end")
    if a.voice and seconds(a.voice) > dur + .05:
        print(f"WARN: the voice lasts {seconds(a.voice):.2f} s and the picture {dur:.2f} s: the end of the voice is cut")
    with tempfile.TemporaryDirectory(dir=os.path.dirname(os.path.abspath(A[0]))) as tmp:
        if len({os.path.splitext(f)[1].lower() for f in A}) > 1:
            sys.exit("all the frames must be the same kind of file")
        e = os.path.splitext(A[0])[1].lower()
        for i, f in enumerate(A):
            put(f, f"{tmp}/v_{i:05d}{e}")
        cmd = [ffmpeg(), "-v", "error", "-y", "-framerate", str(a.fps), "-i", f"{tmp}/v_%05d{e}"]
        fil, k = [f"[0:v]scale={W}:{H}:flags=lanczos,format=gbrp[v]"], 1
        if a.captions:
            C = dict(pictures(a.captions))
            if not C:
                sys.exit(f"no captions in {a.captions}")
            Image.new("RGBA", (W, H), (0, 0, 0, 0)).save(tmp + "/none.png")
            if max(C) + 1 > len(A):
                print(f"NOTE: the captions have {max(C) + 1} frames and the picture {len(A)}")
            for i in range(len(A)):
                put(C.get(i, tmp + "/none.png"), f"{tmp}/c_{i:05d}.png")
            cmd += ["-framerate", str(a.fps), "-i", f"{tmp}/c_%05d.png"]
            fil, k = fil + ["[v][1:v]overlay=format=gbrp[v]"], 2
        fil.append("[v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709[out]")
        for i, (f, t, g) in enumerate(sounds):
            cmd += ["-i", f]
            d = round(1000 * t)
            fil.append(f"[{k + i}:a]aresample=48000,aformat=channel_layouts=stereo,volume={g}dB,adelay={d}|{d}[a{i}]")
        if sounds:
            fil.append("".join(f"[a{i}]" for i in range(len(sounds))) + f"amix=inputs={len(sounds)}:normalize=0:duration=longest,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,apad[aout]")
        new = a.out + ".part.mp4"
        cmd += ["-filter_complex", ";".join(fil), "-map", "[out]"] + (["-map", "[aout]", "-c:a", "aac", "-b:a", "192k"] if sounds else [])
        cmd += ["-c:v", "libx264", "-preset", "veryfast" if a.rough else "slow", "-crf", "24" if a.rough else "16", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-t", f"{dur:.4f}", "-movflags", "+faststart", new]
        if subprocess.run(cmd).returncode:
            sys.exit("ffmpeg could not join them (see above)")
    keep_old(a.out)
    os.replace(new, a.out)
    print(f"{len(A)} frames, {seconds(a.out):.2f} s, {os.path.getsize(a.out) / 1e6:.1f} MB -> {a.out}")
    if sounds:
        print("Listen to it from start to end before you publish it.")


if __name__ == "__main__":
    main()
