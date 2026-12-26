#!/usr/bin/env python3
"""Lists every run of words that your script shares with somebody else's transcript, so that you can rewrite it.

    python3 same_words.py script.txt their_transcript.txt [--words 4]

Exit code 1 if there is something to rewrite. An empty list does not make a story yours by itself: the characters, objects,
jokes and ending have to be yours too."""
import re
import sys


def words(p):
    t = open(p, encoding="utf-8", errors="replace").read().lower().replace("\u2019", "'").replace("'", "")
    return re.findall(r"[^\W_]+", t)


def shared(a, b, n):
    B = {tuple(b[i:i + n]) for i in range(len(b) - n + 1)}
    hit = [i for i in range(len(a) - n + 1) if tuple(a[i:i + n]) in B]
    out = []
    for i in hit:                                             # runs that overlap are one longer run
        if out and i <= out[-1][1] - n + 1:
            out[-1][1] = i + n
        else:
            out.append([i, i + n])
    return [" ".join(a[p:q]) for p, q in out]


def main():
    a = sys.argv[1:]
    n = 4
    if "--words" in a:
        i = a.index("--words"); n = int(a[i + 1]); del a[i:i + 2]
    if len(a) != 2:
        sys.exit(__doc__)
    A, B = words(a[0]), words(a[1])
    if len(A) < n or len(B) < n:
        sys.exit("one of the texts is empty")
    L = shared(A, B, n)
    for t in L:
        print("rewrite:", t)
    print(f"{len(L)} runs of {n} or more words shared ({len(A)} words in my script, {len(B)} in theirs)")
    sys.exit(1 if L else 0)


if __name__ == "__main__":
    main()
