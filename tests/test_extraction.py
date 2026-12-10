import tempfile
import unittest
from itertools import combinations
from pathlib import Path

import numpy as np
from PIL import Image

from iris.color import contrast, parse_hex, rgb_to_oklab
from iris.palette import generate


def gradient(path, top, bottom, size=(240, 135), noise=0):
    t = np.linspace(0, 1, size[1])[:, None, None]
    arr = np.array(top)[None, None] * (1 - t) + np.array(bottom)[None, None] * t
    arr = np.repeat(arr, size[0], axis=1)
    if noise:
        arr += np.random.default_rng(1).normal(0, noise, arr.shape)
    Image.fromarray(np.clip(arr, 0, 255).astype("uint8")).save(path)
    return path


def stripes(path, colors, size=(240, 135)):
    arr = np.zeros((size[1], size[0], 3))
    w = size[0] // len(colors)
    for i, c in enumerate(colors):
        arr[:, i * w:(i + 1) * w] = c
    Image.fromarray(arr.astype("uint8")).save(path)
    return path


class ExtractionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        cls.images = {
            "sunset": gradient(d / "sunset.png", (40, 10, 30), (250, 150, 60), noise=8),
            "ocean": gradient(d / "ocean.png", (5, 15, 40), (60, 140, 220), noise=6),
            "grey": gradient(d / "grey.png", (10, 10, 10), (230, 230, 230)),
            "neon": stripes(d / "neon.png", [(10, 10, 20), (255, 0, 120), (0, 255, 200), (255, 230, 0), (90, 0, 255)]),
            "forest": stripes(d / "forest.png", [(12, 20, 12), (40, 70, 35), (90, 120, 60), (160, 170, 120)]),
        }

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def check(self, name, mode):
        c = generate(self.images[name], mode)["colors"]
        bg = parse_hex(c["color0"])
        self.assertGreaterEqual(contrast(parse_hex(c["color7"]), bg), 7, f"{name} {mode} fg")
        for i in list(range(1, 7)) + list(range(9, 15)):
            self.assertGreaterEqual(contrast(parse_hex(c[f"color{i}"]), bg), 4.5, f"{name} {mode} color{i}")
        self.assertGreaterEqual(contrast(parse_hex(c["accent"]), bg), 4.5, f"{name} {mode} accent")
        slots = [rgb_to_oklab(parse_hex(c[f"color{i}"])) for i in range(1, 7)]
        closest = min(float(np.linalg.norm(a - b)) * 100 for a, b in combinations(slots, 2))
        self.assertGreaterEqual(closest, 8, f"{name} {mode} slots too close ({closest:.1f})")

    def test_all(self):
        for name in self.images:
            for mode in ("dark", "light"):
                with self.subTest(image=name, mode=mode):
                    self.check(name, mode)


if __name__ == "__main__":
    unittest.main()
