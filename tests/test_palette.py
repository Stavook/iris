import re
import tempfile
import unittest
from pathlib import Path

from iris.color import contrast, parse_hex
from iris.palette import KEYS, from_toml, generate, to_toml
from tests.helpers import image

HEX = re.compile(r"^#[0-9a-f]{6}$")


class PaletteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.img = image(Path(cls.tmp.name) / "a.png")
        cls.grey = image(Path(cls.tmp.name) / "g.png", colors=((30, 30, 30), (200, 200, 200)))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def check(self, p):
        c = p["colors"]
        self.assertEqual(list(c), KEYS)
        for k, v in c.items():
            self.assertRegex(v, HEX, k)
        bg = parse_hex(c["background"])
        self.assertGreaterEqual(contrast(parse_hex(c["foreground"]), bg), 7)
        for k in ("accent", "red", "green", "yellow", "blue", "magenta", "cyan", "orange"):
            self.assertGreaterEqual(contrast(parse_hex(c[k]), bg), 4.4, k)

    def test_dark(self):
        p = generate(self.img)
        self.assertEqual(p["mode"], "dark")
        self.check(p)
        self.assertTrue(p["accents"])

    def test_light(self):
        p = generate(self.img, "light")
        self.assertEqual(p["mode"], "light")
        self.check(p)

    def test_grey_image(self):
        self.check(generate(self.grey))

    def test_accent_override(self):
        self.assertEqual(generate(self.img, accent="#123456")["colors"]["accent"], "#123456")

    def test_toml_roundtrip(self):
        p = generate(self.img)
        self.assertEqual(from_toml(to_toml(p))["colors"], p["colors"])

    def test_deterministic(self):
        self.assertEqual(generate(self.img), generate(self.img))


if __name__ == "__main__":
    unittest.main()
