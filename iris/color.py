import math

import numpy as np


def parse_hex(value):
    v = value.strip().lstrip("#")
    if len(v) == 3:
        v = "".join(c * 2 for c in v)
    if len(v) != 6:
        raise ValueError(f"not a hex color: {value!r}")
    return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))


def to_hex(rgb):
    return "#" + "".join(f"{max(0, min(255, round(c))):02x}" for c in rgb)


def _to_linear(c):
    c = np.asarray(c, dtype=float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _from_linear(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055) * 255.0


_M1 = np.array([
    [0.4122214708, 0.5363325363, 0.0514459929],
    [0.2119034982, 0.6806995451, 0.1073969566],
    [0.0883024619, 0.2817188376, 0.6299787005],
])
_M2 = np.array([
    [0.2104542553, 0.7936177850, -0.0040720468],
    [1.9779984951, -2.4285922050, 0.4505937099],
    [0.0259040371, 0.7827717662, -0.8086757660],
])
_M1_INV = np.linalg.inv(_M1)
_M2_INV = np.linalg.inv(_M2)


def rgb_to_oklab(rgb):
    lin = _to_linear(rgb)
    lms = lin @ _M1.T
    return np.cbrt(lms) @ _M2.T


def oklab_to_rgb(lab):
    lms = np.asarray(lab, dtype=float) @ _M2_INV.T
    return _from_linear((lms ** 3) @ _M1_INV.T)


def to_oklch(rgb):
    L, a, b = rgb_to_oklab(rgb)
    return float(L), float(math.hypot(a, b)), math.degrees(math.atan2(b, a)) % 360


def _in_gamut(lab):
    lin = (np.asarray(lab, dtype=float) @ _M2_INV.T) ** 3 @ _M1_INV.T
    return bool(np.all(lin >= -1e-4) and np.all(lin <= 1 + 1e-4))


def from_oklch(L, C, h):
    L = min(max(L, 0.0), 1.0)
    rad = math.radians(h)
    lo, hi = 0.0, max(C, 0.0)
    if _in_gamut([L, hi * math.cos(rad), hi * math.sin(rad)]):
        lo = hi
    else:
        for _ in range(24):
            mid = (lo + hi) / 2
            if _in_gamut([L, mid * math.cos(rad), mid * math.sin(rad)]):
                lo = mid
            else:
                hi = mid
    return tuple(float(c) for c in oklab_to_rgb([L, lo * math.cos(rad), lo * math.sin(rad)]))


def luminance(rgb):
    r, g, b = _to_linear(rgb)
    return float(0.2126 * r + 0.7152 * g + 0.0722 * b)


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def scale(rgb, f):
    return tuple(c * f for c in rgb)


def hue_distance(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)


def hue_toward(h, target, t):
    d = ((target - h + 180) % 360) - 180
    return (h + d * t) % 360
