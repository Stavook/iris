import os
import sys
from itertools import combinations

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np

from iris.color import contrast, hue_distance, parse_hex, rgb_to_oklab, to_oklch
from iris.palette import ANSI_HUES, dominant, generate


def de(a, b):
    return float(np.linalg.norm(rgb_to_oklab(a) - rgb_to_oklab(b))) * 100


def ab_distance(rgb, refs):
    lab = rgb_to_oklab(rgb)
    return min(float(np.linalg.norm(lab[1:] - rgb_to_oklab(r["rgb"])[1:])) * 100 for r in refs)


def score(colors, refs):
    rgb = [parse_hex(c) for c in colors]
    bg = rgb[0]
    slots = rgb[1:7]
    readable = [contrast(c, bg) for c in rgb[1:7] + rgb[9:15]]
    pairs = [de(a, b) for a, b in combinations(slots, 2)]
    return {
        "unreadable": sum(r < 4.5 for r in readable),
        "fg": contrast(rgb[7], bg),
        "min_de": min(pairs),
        "confusable": sum(p < 8 for p in pairs),
        "fidelity": float(np.mean([ab_distance(c, refs) for c in slots])),
        "semantic": float(np.mean([hue_distance(to_oklch(c)[2], h) for c, h in zip(slots, ANSI_HUES)])),
    }


def main(paths, light=False):
    rows = []
    fmt = lambda s: f"unread={s['unreadable']:2d} fg={s['fg']:4.1f} minDE={s['min_de']:5.1f} conf={s['confusable']} fid={s['fidelity']:4.1f} sem={s['semantic']:5.1f}"
    for p in paths:
        refs = [c for c in dominant(p) if c["w"] >= 0.01]
        colors = generate(p, "light" if light else "dark")["colors"]
        s = score([colors[f"color{i}"] for i in range(16)], refs)
        rows.append(s)
        print(f"{os.path.basename(p)[:28]:28s} {fmt(s)}")
    if rows:
        avg = {k: float(np.mean([r[k] for r in rows])) for k in rows[0]}
        print(f"{'AVG':28s} unread={avg['unreadable']:.2f} fg={avg['fg']:.1f} minDE={avg['min_de']:.1f} "
              f"conf={avg['confusable']:.2f} fid={avg['fidelity']:.1f} sem={avg['semantic']:.1f}")


if __name__ == "__main__":
    args = sys.argv[1:]
    light = "--light" in args
    files = [a for a in args if a != "--light"]
    if len(files) == 1 and files[0].endswith(".txt"):
        files = [l.strip() for l in open(files[0]) if l.strip()]
    main(files, light)
