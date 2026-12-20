"""Render the firmware's mock display trace. Requires ImageMagick 7 and DejaVu Sans Mono."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[1]
rows = (root / "results/screen-trace.tsv").read_text().splitlines()
with TemporaryDirectory() as tmp:
    frames = []
    for i, row in enumerate(rows):
        top, move, note, bottom = row.split("\t")
        frame = str(Path(tmp) / f"{i}.png")
        args = ["magick", "-size", "640x320", "xc:#071419",
                "-fill", "#ffdf5a", "-draw", "rectangle 0,0 639,60",
                "-gravity", "North", "-font", "DejaVu-Sans-Mono-Bold"]
        for s, y, size, color in [(top, 9, 33, "#071419"),
                                  (move, 80, min(72, 945 // len(move)), "#53e7ff"),
                                  (note, 194, 32, "#53e7ff"),
                                  (bottom, 264, 28, "#53e7ff")]:
            args += ["-fill", color, "-pointsize", str(size), "-annotate", f"+0+{y}", s]
        run(args + [frame], check=True)
        delay = 260 if i in (10, 13, len(rows)-1) else 110
        frames += ["-delay", str(delay), frame]
    run(["magick", *frames, "-loop", "0", "-layers", "Optimize",
         str(root / "docs/images/round.gif")], check=True)
