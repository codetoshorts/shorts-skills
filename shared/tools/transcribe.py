#!/usr/bin/env python3
"""The time of every word of your recording, found on this computer, free.

    python3 transcribe.py voice.m4a [--script script.txt] [--lang en] [--model small]

-> voice.wav (48 kHz) and words.json  [{"word": "One", "t0": 0.42, "t1": 0.61}, ...]  seconds.
--script: keeps the spelling of your script and only takes the times. Words it had to guess are listed: listen to them.
Needs faster-whisper (setup.py --voice). The first time it downloads its speech model (about 480 MB); your voice is never uploaded."""
import argparse
import difflib
import json
import os
import re
import subprocess
import sys

from _common import ffmpeg, keep_old, need

need("faster_whisper")


def norm(w):
    return re.sub(r"[^\w]", "", w.lower())


def match(ref, heard):
    a, b = [norm(w) for w in ref], [norm(w[0]) for w in heard]
    T = [None] * len(a)
    for tag, i0, i1, j0, j1 in difflib.SequenceMatcher(None, a, b, False).get_opcodes():
        if tag == "equal" or (tag == "replace" and i1 - i0 == j1 - j0):
            for i, j in zip(range(i0, i1), range(j0, j1)):
                T[i] = heard[j][1:]
        elif tag == "replace":
            t0, t1 = heard[j0][1], heard[j1 - 1][2]
            for i in range(i0, i1):
                T[i] = (t0 + (t1 - t0) * (i - i0) / (i1 - i0), t0 + (t1 - t0) * (i - i0 + 1) / (i1 - i0))
    lost = [i for i, t in enumerate(T) if t is None]
    for i in lost:
        p = next((T[k][1] for k in range(i - 1, -1, -1) if T[k]), 0.)
        q = next((T[k][0] for k in range(i + 1, len(T)) if T[k]), p + .3)
        T[i] = (p, max(p + .05, min(q, p + .3)))
    return T, lost


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("audio"); p.add_argument("--script"); p.add_argument("--lang", default="en"); p.add_argument("--model", default="small")
    a = p.parse_args()
    if not os.path.exists(a.audio):
        sys.exit(f"no recording {a.audio}")
    from faster_whisper import WhisperModel
    if os.path.abspath(a.audio) != os.path.abspath("voice.wav"):
        if subprocess.run([ffmpeg(), "-v", "error", "-y", "-i", a.audio, "-vn", "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", "voice_new.wav"]).returncode:
            sys.exit(f"there is no sound I can read in {a.audio}")
        keep_old("voice.wav"); os.rename("voice_new.wav", "voice.wav")
    text = open(a.script, encoding="utf-8").read() if a.script else None
    seg, _ = WhisperModel(a.model, device="cpu", compute_type="int8").transcribe("voice.wav", language=a.lang, word_timestamps=True, initial_prompt=text[:800] if text else None)
    heard = [(w.word.strip(), float(w.start), float(w.end)) for s in seg for w in s.words]
    if not heard:
        sys.exit("no words heard in that recording")
    ref, T, lost = [w[0] for w in heard], [w[1:] for w in heard], []
    if text:
        ref = [w for w in text.split() if norm(w)]
        T, lost = match(ref, heard)
    keep_old("words.json")
    json.dump([dict(word=w, t0=round(t[0], 3), t1=round(max(t[1], t[0] + .04), 3)) for w, t in zip(ref, T)], open("words.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(ref)} words, {T[-1][1]:.2f} s -> words.json, voice.wav")
    if lost:
        print("times that are a guess, listen to them: " + ", ".join(ref[i] for i in lost))


if __name__ == "__main__":
    main()
