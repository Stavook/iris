import re

from .color import hue_distance, parse_hex, to_oklch

PLACEHOLDER = re.compile(r"\{([a-z_][a-z0-9_]*)(?:\.(strip|rgb|rgba|yaru)(?::([0-9.]+))?)?\}")

YARU = {
    "Yaru": "#e95420",
    "Yaru-red": "#da3450",
    "Yaru-magenta": "#b34cb3",
    "Yaru-purple": "#7764d8",
    "Yaru-blue": "#0073e5",
    "Yaru-prussiangreen": "#308280",
    "Yaru-olive": "#4b8501",
    "Yaru-yellow": "#c88800",
    "Yaru-sage": "#657b69",
    "Yaru-wartybrown": "#b39169",
}
YARU_GREY = ["Yaru-sage", "Yaru-wartybrown"]


def yaru(hex_color):
    L, C, h = to_oklch(parse_hex(hex_color))
    if C < 0.035:
        warm = hue_distance(h, 70) < 90
        return "Yaru-wartybrown" if warm else "Yaru-sage"
    choices = {n: to_oklch(parse_hex(v)) for n, v in YARU.items() if n not in YARU_GREY}
    return min(choices, key=lambda n: hue_distance(h, choices[n][2]))


def value(colors, mode, key, transform=None, arg=None):
    if key == "mode":
        return mode if transform is None else None
    if key not in colors:
        return None
    hex_color = colors[key]
    if transform is None:
        return hex_color
    if transform == "strip":
        return hex_color.lstrip("#")
    if transform == "yaru":
        return yaru(hex_color)
    r, g, b = parse_hex(hex_color)
    if transform == "rgb":
        return f"{r},{g},{b}"
    if transform == "rgba":
        return f"{r},{g},{b},{arg if arg is not None else 1}"
    return None


def render(text, palette):
    colors, mode = palette["colors"], palette["mode"]

    def sub(m):
        out = value(colors, mode, m.group(1), m.group(2), m.group(3))
        return m.group(0) if out is None else out

    return PLACEHOLDER.sub(sub, text)
