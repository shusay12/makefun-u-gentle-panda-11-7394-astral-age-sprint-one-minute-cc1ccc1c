#!/usr/bin/env python3
"""Astral Age Sprint entrypoint (Python 3.13, standard library only).

Copies the entry's keyframes sheet (keyframes.jpg, made from
video.mp4 with the exact commands in RULES.txt) to
/output/entry.png and prints that path. The judge sees only this
sheet: 8 stills of the 60-second vertical pilot.
"""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    src = os.path.join(HERE, "keyframes.jpg")
    if not os.path.isfile(src):
        raise SystemExit(f"missing keyframes sheet: {src}")
    out = os.path.join(out_dir, "entry.png")
    shutil.copyfile(src, out)
    # Gate caps: at most 1024x1024 px and 1,048,576 bytes; the sheet
    # is 1004x886 by construction, so only the byte cap can bite.
    if os.path.getsize(out) > 1_048_576:
        raise SystemExit("entry.png exceeds the 1 MiB gate cap")
    print(out)


if __name__ == "__main__":
    main()
