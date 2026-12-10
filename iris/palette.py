import numpy as np
from PIL import Image

from .color import (contrast, from_oklch, hue_distance, hue_toward, mix,
                    oklab_to_rgb, parse_hex, rgb_to_oklab, scale, to_hex,
                    to_oklch)

HUES = {"red": 29, "yellow": 100, "green": 142, "cyan": 195, "blue": 264, "magenta": 328}
ANSI = ["red", "green", "yellow", "blue", "magenta", "cyan"]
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


def load_pixels(path, size=160):
    with Image.open(path) as im:
        im = im.convert("RGB")
        im.thumbnail((size, size), Image.Resampling.BILINEAR)
        return np.asarray(im, dtype=float).reshape(-1, 3)


def kmeans(points, k=12, iterations=20, seed=7):
    rng = np.random.default_rng(seed)
    k = min(k, len(points))
    centers = [points[rng.integers(len(points))]]
    for _ in range(1, k):
        d = np.min(((points[:, None, :] - np.array(centers)[None]) ** 2).sum(-1), axis=1)
        if d.sum() == 0:
            break
        centers.append(points[rng.choice(len(points), p=d / d.sum())])
    centers = np.array(centers)
    for _ in range(iterations):
        labels = np.argmin(((points[:, None, :] - centers[None]) ** 2).sum(-1), axis=1)
        moved = np.array([points[labels == i].mean(0) if np.any(labels == i) else centers[i]
                          for i in range(len(centers))])
        if np.allclose(moved, centers, atol=1e-5):
            break
        centers = moved
    weights = np.bincount(labels, minlength=len(centers)) / len(points)
    return centers, weights


def clusters(path):
    lab = rgb_to_oklab(load_pixels(path))
    centers, weights = kmeans(lab)
    out = []
    for c, w in zip(centers, weights):
        if w <= 0:
            continue
        rgb = tuple(float(x) for x in oklab_to_rgb(c))
        L, C, h = to_oklch(rgb)
        out.append({"rgb": rgb, "L": L, "C": C, "h": h, "w": float(w)})
    return out


def _readable(L, C, h, bg, dark, minimum=4.5):
    for _ in range(40):
        rgb = from_oklch(L, C, h)
        if contrast(rgb, bg) >= minimum:
            return rgb
        L += 0.015 if dark else -0.015
        if not 0.0 <= L <= 1.0:
            break
    return from_oklch(min(max(L, 0.0), 1.0), C, h)


def _pick(cs, dark):
    big = [c for c in cs if c["w"] >= 0.03] or cs
    return min(big, key=lambda c: c["L"]) if dark else max(big, key=lambda c: c["L"])


def candidates(cs):
    chroma = [c for c in cs if c["C"] >= 0.04 and 0.2 <= c["L"] <= 0.95]
    return sorted(chroma, key=lambda c: c["C"] * c["w"] ** 0.5, reverse=True)


def generate(path, mode="dark", accent=None):
    dark = mode != "light"
    cs = clusters(path)

    b = _pick(cs, dark)
    f = _pick(cs, not dark)
    if dark:
        bg = from_oklch(min(max(b["L"] * 0.6, 0.08), 0.2), min(b["C"], 0.025), b["h"])
        fg = from_oklch(min(max(f["L"], 0.84), 0.92), min(f["C"], 0.06), f["h"])
    else:
        bg = from_oklch(min(max(f["L"], 0.94), 0.98), min(f["C"], 0.02), f["h"])
        fg = from_oklch(min(max(b["L"], 0.22), 0.32), min(b["C"], 0.04), b["h"])

    cands = candidates(cs)
    chroma_level = float(np.median([c["C"] for c in cands])) if cands else 0.06
    chroma_level = min(max(chroma_level, 0.06), 0.15)
    base_L = 0.72 if dark else 0.5

    accent_choices = []
    for c in cands[:6]:
        rgb = _readable(max(c["L"], base_L - 0.08) if dark else min(c["L"], base_L + 0.08),
                        max(c["C"], 0.05), c["h"], bg, dark)
        if all(hue_distance(to_oklch(rgb)[2], to_oklch(x)[2]) > 12 for x in accent_choices):
            accent_choices.append(rgb)
    if not accent_choices:
        accent_choices.append(_readable(base_L, 0.09, to_oklch(fg)[2], bg, dark))
    accent_rgb = parse_hex(accent) if accent else accent_choices[0]
    accent_h = to_oklch(accent_rgb)[2]

    named = {}
    for name, target in HUES.items():
        near = [c for c in cands if hue_distance(c["h"], target) <= 35]
        if near:
            c = max(near, key=lambda c: c["C"] * c["w"] ** 0.5)
            L, C, h = c["L"], c["C"], hue_toward(c["h"], target, 0.3)
        else:
            L, C, h = base_L, chroma_level, hue_toward(target, accent_h, 0.25)
        if name == "yellow":
            L = max(L, base_L + 0.1) if dark else min(L, base_L)
        L = min(max(L, 0.62), 0.86) if dark else min(max(L, 0.38), 0.55)
        named[name] = _readable(L, max(C, 0.05), h, bg, dark)

    def brighter(rgb):
        L, C, h = to_oklch(rgb)
        return from_oklch(L + (0.06 if dark else -0.06), C * 1.08, h)

    r, y = to_oklch(named["red"]), to_oklch(named["yellow"])
    orange = _readable((r[0] + y[0]) / 2, (r[1] + y[1]) / 2, hue_toward(r[2], y[2], 0.5), bg, dark)

    toward = WHITE if dark else BLACK
    bL, bC, bh = to_oklch(bg)
    muted = from_oklch(bL + (0.32 if dark else -0.32), min(bC, 0.02), bh)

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
        "muted": muted,
        "selection": mix(bg, toward, 0.10),
        **named,
        "orange": orange,
        "brown": scale(orange, 0.6),
        **{f"bright_{n}": brighter(named[n]) for n in ANSI},
    }
    p["color0"] = bg
    for i, n in enumerate(ANSI, 1):
        p[f"color{i}"] = named[n]
        p[f"color{i + 8}"] = p[f"bright_{n}"]
    p["color7"] = fg
    p["color8"] = muted
    p["color15"] = p["bright_fg"]

    colors = {k: to_hex(p[k]) for k in KEYS}
    return {"mode": "dark" if dark else "light", "colors": colors,
            "accents": [to_hex(c) for c in accent_choices]}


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
