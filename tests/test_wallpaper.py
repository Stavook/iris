import os
import time
import unittest
from unittest import mock

from iris.wallpaper import STILL, set_wallpaper
from tests.helpers import image, sandbox


class WallpaperTest(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root, self.cfg = sandbox()
        self.cfg.wallpaper_command = None
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.log = self.root / "log"
        self.img = image(self.root / "wall.png")
        self.stub("pgrep", '[ "$2" = hyprpaper ]')
        self.stub("hyprctl", f'echo "$@" >> {self.log}')
        env = {"PATH": str(self.bin), "WAYLAND_DISPLAY": "none"}
        patch = mock.patch.dict(os.environ, env)
        patch.start()
        self.addCleanup(patch.stop)

    def tearDown(self):
        self.tmp.cleanup()

    def stub(self, name, body):
        path = self.bin / name
        path.write_text(f"#!/bin/sh\n{body}\n")
        path.chmod(0o755)

    def calls(self):
        return self.log.read_text().splitlines()

    def test_covers_before_hyprpaper_swaps(self):
        self.stub("qs", f'echo "cover $IRIS_COVER" >> {self.log}; echo covered')
        self.assertIsNone(set_wallpaper(self.cfg, self.img))
        self.assertEqual(self.calls(), [f"eval {STILL}", f"cover {self.img}", f"hyprpaper wallpaper ,{self.img},cover"])

    def test_cover_failing_still_sets_it(self):
        self.stub("qs", "exit 1")
        start = time.monotonic()
        self.assertIsNone(set_wallpaper(self.cfg, self.img))
        self.assertLess(time.monotonic() - start, 1)
        self.assertEqual(self.calls(), [f"eval {STILL}", f"hyprpaper wallpaper ,{self.img},cover"])

    def test_without_quickshell(self):
        self.assertIsNone(set_wallpaper(self.cfg, self.img))
        self.assertEqual(self.calls(), [f"hyprpaper wallpaper ,{self.img},cover"])

    def test_no_cover_for_other_commands(self):
        self.stub("qs", f"echo cover >> {self.log}; echo covered")
        self.stub("other", f'echo "$1" >> {self.log}')
        self.cfg.wallpaper_command = ["other", "{path}"]
        self.assertIsNone(set_wallpaper(self.cfg, self.img))
        self.assertEqual(self.calls(), [str(self.img)])


if __name__ == "__main__":
    unittest.main()
