import unittest

from iris.render import render, yaru

PALETTE = {"mode": "dark", "colors": {"accent": "#ac6768", "background": "#040405"}}


class RenderTest(unittest.TestCase):
    def test_transforms(self):
        out = render("{accent} {accent.strip} {accent.rgb} {accent.rgba:0.5} {accent.rgba} {mode}", PALETTE)
        self.assertEqual(out, "#ac6768 ac6768 172,103,104 172,103,104,0.5 172,103,104,1 dark")

    def test_unknown_left_alone(self):
        text = "{nope} {6} {accent.weird} ${{x}} {{y}}"
        self.assertEqual(render(text, PALETTE), text)

    def test_yaru(self):
        self.assertEqual(yaru("#ac6768"), "Yaru-red")
        self.assertEqual(yaru("#3366ee"), "Yaru-blue")
        self.assertEqual(yaru("#e95420"), "Yaru")
        self.assertIn(yaru("#777777"), ("Yaru-sage", "Yaru-wartybrown"))


if __name__ == "__main__":
    unittest.main()
