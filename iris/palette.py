import math

import numpy as np
from PIL import Image

from .color import (contrast, from_oklch, hue_distance, hue_toward, mix,
                    oklab_to_rgb, parse_hex, rgb_to_oklab, scale, to_hex,
                    to_oklch)

ANSI = ["red", "green", "yellow", "blue", "magenta", "cyan"]
ANSI_HUES = [29.2, 139.1, 111.3, 266.7, 326.4, 194.8]
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

KEYS = [
    "accent", "cursor", "foreground", "background", "selection_foreground",
    "selection_background", "bg", "lighter_bg", "dark_bg", "darker_bg", "fg",
    "light_fg", "bright_fg", "dark_fg", "muted", "selection", "red", "green",
    "yellow", "blue", "magenta", "cyan", "orange", "brown", "bright_red",
    "bright_green", "bright_yellow", "bright_blue", "bright_magenta",
    "bright_cyan",
] + [f"color{i}" for i in range(16)]


def sample(path, size=400, max_pixels=50000):
    with Image.open(path) as im:
        im = im.convert("RGB")
        w, h = im.size
        f = size / max(w, h)
        im = im.resize((max(1, round(w * f)), max(1, round(h * f))), Image.Resampling.BICUBIC)
        px = np.asarray(im, dtype=float)
    step = max(1, (px.shape[0] * px.shape[1]) // max_pixels)
    return px[::step, ::step].reshape(-1, 3)


def boost(lab):
    chroma = np.hypot(lab[:, 1], lab[:, 2])
    extra = np.where(chroma > 0.04, np.clip(np.round((chroma - 0.04) / 0.16 * 3), 1, 3), 0).astype(int)
    return np.concatenate([lab] + [lab[extra >= k] for k in (1, 2, 3)])


def median_cut(lab, n=48):
    buckets = [lab]

    def volume(b):
        r = b.max(0) - b.min(0)
        return r[0] * r[1] * r[2] * len(b)

    while len(buckets) < n:
        splittable = [i for i, b in enumerate(buckets) if len(b) > 1]
        if not splittable:
            break
        i = max(splittable, key=lambda i: volume(buckets[i]))
        b = buckets.pop(i)
        r = b.max(0) - b.min(0)
        r[0] *= 1.2
        b = b[np.argsort(b[:, int(np.argmax(r))], kind="stable")]
        mid = len(b) // 2
        buckets += [b[:mid], b[mid:]]
    total = sum(len(b) for b in buckets)
    out = []
    for b in buckets:
        rgb = tuple(float(x) for x in oklab_to_rgb(b.mean(0)))
        L, C, h = to_oklch(rgb)
        out.append({"rgb": rgb, "L": L, "C": C, "h": h, "w": len(b) / total})
    return sorted(out, key=lambda c: c["w"], reverse=True)


def dominant(path):
    return median_cut(boost(rgb_to_oklab(sample(path))))


def _salient_chroma(colors):
    chroma = [c for c in colors if c["C"] >= 0.04]
    if not chroma:
        return 0.0
    return sum(c["C"] * c["w"] for c in chroma) / sum(c["w"] for c in chroma)


LADDER_DARK = [0.68, 0.76, 0.84, 0.68, 0.72, 0.78]
LADDER_LIGHT = [0.46, 0.46, 0.50, 0.43, 0.46, 0.48]
FIDELITY = 1.0
SEMANTIC = 0.12
DISTINCT = 16.0
PAIR = 2.5


def _readable_range(bg, dark, minimum=4.8):
    bL, _, bh = to_oklch(bg)
    steps = np.arange(0.2, 0.97, 0.01)
    ok = [L for L in steps if contrast(from_oklch(L, 0.0, bh), bg) >= minimum]
    if dark:
        return (max(0.6, min(ok) if ok else 0.6), 0.9)
    return (0.25, min(0.55, max(ok) if ok else 0.55))


def _candidates(refs, s, target_c, dark, bounds):
    canon = ANSI_HUES[s]
    lo, hi = bounds
    ladder = min(max((LADDER_DARK if dark else LADDER_LIGHT)[s], lo), hi)
    out = [(min(max(ladder + dl, lo), hi), target_c, canon) for dl in (0.0, 0.07, -0.07)]
    for r in refs:
        for t in (0.0, 0.2, 0.4, 0.6, 0.8):
            h = hue_toward(r["h"], canon, t)
            C = min(max(r["C"] * (1 - t) + target_c * t, 0.05), 0.2)
            for dl in (0.0, 0.07, -0.07):
                L = min(max((ladder + r["L"]) / 2 + dl, lo), hi)
                out.append((L, C, h))
                out.append((L, max(C, 0.12), h))
    return out


def _assign(colors, dark, bounds):
    refs = [c for c in colors if c["w"] >= 0.005 and c["C"] >= 0.03]
    target_c = min(max(_salient_chroma(colors) * 0.9, 0.05), 0.16)
    if refs:
        ref_ab = np.array([rgb_to_oklab(r["rgb"])[1:] for r in refs])
        ref_w = np.array([r["w"] for r in refs])
    else:
        target_c = 0.1
    pools = []
    for s in range(6):
        cands = _candidates(refs, s, target_c, dark, bounds)
        labs = np.array([rgb_to_oklab(from_oklch(*c)) for c in cands])
        sem = np.array([hue_distance(c[2], ANSI_HUES[s]) for c in cands]) / 1.8
        if refs:
            d = np.linalg.norm(labs[:, None, 1:] - ref_ab[None], axis=2) * 100
            fid = np.min(d + 2.0 / np.sqrt(ref_w)[None] * 0.1, axis=1)
        else:
            fid = np.zeros(len(cands))
        pools.append((cands, labs, FIDELITY * fid + SEMANTIC * sem))

    choice = [int(np.argmin(cost)) for _, _, cost in pools]
    for _ in range(8):
        changed = False
        for s in range(6):
            cands, labs, cost = pools[s]
            others = np.array([pools[o][1][choice[o]] for o in range(6) if o != s])
            dist = np.linalg.norm(labs[:, None, :] - others[None], axis=2) * 100
            pen = PAIR * np.clip(DISTINCT - dist, 0, None).sum(axis=1)
            best = int(np.argmin(cost + pen))
            if best != choice[s]:
                choice[s], changed = best, True
        if not changed:
            break
    return [list(pools[s][0][choice[s]]) for s in range(6)]


def _accents(colors, bg, dark):
    pool = [c for c in colors if c["C"] >= 0.05 and c["w"] >= 0.003]
    pool.sort(key=lambda c: c["w"] ** 0.5 * c["C"], reverse=True)
    out = []
    for c in pool:
        L = min(max(c["L"], 0.62), 0.82) if dark else min(max(c["L"], 0.4), 0.55)
        rgb = _toward_contrast(from_oklch(L, min(max(c["C"], 0.08), 0.2), c["h"]), bg, dark)
        if all(hue_distance(to_oklch(rgb)[2], to_oklch(x)[2]) > 15 for x in out):
            out.append(rgb)
        if len(out) == 6:
            break
    return out


def _lab(rgb):
    return rgb_to_oklab(rgb)


def _toward_contrast(rgb, bg, dark, minimum=4.6):
    L, C, h = to_oklch(rgb)
    while contrast(rgb, bg) < minimum and (L < 0.95 if dark else L > 0.05):
        L = min(0.95, L + 0.03) if dark else max(0.05, L - 0.03)
        rgb = from_oklch(L, C, h)
    return rgb


def _bright(rgb, dark=True):
    L, C, h = to_oklch(rgb)
    if not dark:
        return from_oklch(max(0.2, L - 0.06), min(0.3, C * 1.1), h)
    if L >= 0.78:
        return from_oklch(min(0.94, L + 0.04), min(0.32, max(C + 0.04, C * 1.3)), h)
    lift = max(0.04, min(0.12, (0.92 - L) * 0.6))
    return from_oklch(min(0.92, L + lift), min(0.30, C * 1.1), h)


def _comment(bg, dark):
    L, C, h = to_oklch(bg)
    target = min(1.0, L + 0.30) if dark else max(0.0, L - 0.30)
    rgb = from_oklch(target, 0.01, h)
    while contrast(rgb, bg) < 3.0 and (target < 0.95 if dark else target > 0.05):
        target = min(0.95, target + 0.05) if dark else max(0.05, target - 0.05)
        rgb = from_oklch(target, 0.01, h)
    return rgb


def generate(path, mode="dark", accent=None):
    dark = mode != "light"
    colors = dominant(path)

    top = colors[:12]
    bi = max(range(len(top)), key=lambda i: ((1 - top[i]["L"]) if dark else top[i]["L"]) + 0.6 * top[i]["w"])
    b = top[bi]
    if dark and b["L"] > 0.20:
        bg = from_oklch(0.12, min(b["C"], 0.05), b["h"])
    elif not dark and b["L"] < 0.85:
        bg = from_oklch(0.94, min(b["C"], 0.04), b["h"])
    else:
        bg = b["rgb"]

    order = sorted((i for i in range(len(colors)) if i != bi),
                   key=lambda i: (colors[i]["L"] if dark else 1 - colors[i]["L"]) + 0.6 * colors[i]["w"],
                   reverse=True)
    fi = next((i for i in order if contrast(colors[i]["rgb"], bg) >= 7.0), None)
    if fi is None:
        fi = next((i for i in order if contrast(colors[i]["rgb"], bg) >= 4.5), None)
    if fi is None:
        lab = _lab(colors[order[0]]["rgb"])
        fg = tuple(float(x) for x in oklab_to_rgb([0.97 if dark else 0.05, lab[1], lab[2]]))
    else:
        fg = colors[fi]["rgb"]
    fg = _toward_contrast(fg, bg, dark, 7.2)

    slots = _assign(colors, dark, _readable_range(bg, dark))

    named = {}
    for s, n in enumerate(ANSI):
        named[n] = _toward_contrast(from_oklch(*slots[s]), bg, dark)
    brights = {n: _toward_contrast(_bright(named[n], dark), bg, dark) for n in ANSI}
    comment = _comment(bg, dark)

    seen = _accents(colors, bg, dark) or [named["blue"]]
    accent_rgb = parse_hex(accent) if accent else seen[0]

    r, y = to_oklch(named["red"]), to_oklch(named["yellow"])
    orange = _toward_contrast(from_oklch((r[0] + y[0]) / 2, (r[1] + y[1]) / 2, hue_toward(r[2], y[2], 0.5)), bg, dark)
    toward = WHITE if dark else BLACK

    p = {
        "accent": accent_rgb,
        "cursor": fg,
        "foreground": fg,
        "background": bg,
        "selection_foreground": bg,
        "selection_background": fg,
        "bg": bg,
        "lighter_bg": mix(bg, toward, 0.10),
        "dark_bg": scale(bg, 0.75) if dark else mix(bg, BLACK, 0.04),
        "darker_bg": scale(bg, 0.5) if dark else mix(bg, BLACK, 0.08),
        "fg": fg,
        "light_fg": mix(fg, toward, 0.15),
        "bright_fg": mix(fg, toward, 0.25),
        "dark_fg": scale(fg, 0.75) if dark else mix(fg, WHITE, 0.25),
        "muted": comment,
        "selection": mix(bg, toward, 0.10),
        **named,
        "orange": orange,
        "brown": scale(orange, 0.6),
        **{f"bright_{n}": brights[n] for n in ANSI},
    }
    p["color0"] = bg
    for i, n in enumerate(ANSI, 1):
        p[f"color{i}"] = named[n]
        p[f"color{i + 8}"] = brights[n]
    p["color7"] = fg
    p["color8"] = comment
    p["color15"] = _bright(fg, dark)

    colors_hex = {k: to_hex(p[k]) for k in KEYS}
    return {"mode": "dark" if dark else "light", "colors": colors_hex, "accents": [to_hex(c) for c in seen]}


def to_toml(palette):
    c = palette["colors"]
    lines = [f'mode = "{palette["mode"]}"', ""]
    lines += [f'{k} = "{c[k]}"' for k in KEYS]
    return "\n".join(lines) + "\n"


def from_toml(text):
    import tomllib
    data = tomllib.loads(text)
    colors = {k: data[k] for k in KEYS if k in data}
    missing = [k for k in KEYS if k not in colors]
    if missing:
        raise ValueError(f"palette is missing: {', '.join(missing)}")
    return {"mode": data.get("mode", "dark"), "colors": colors, "accents": [colors["accent"]]}
