import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from iris.config import default_wallpapers


class DefaultWallpapersTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        env = {"HOME": str(self.home), "XDG_CONFIG_HOME": "", "XDG_PICTURES_DIR": ""}
        self.patch = mock.patch.dict(os.environ, env)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def test_falls_back_to_home_wallpapers(self):
        self.assertEqual(default_wallpapers(), [self.home / "Wallpapers"])

    def test_uses_pictures_wallpapers(self):
        (self.home / "Pictures" / "Wallpapers").mkdir(parents=True)
        self.assertEqual(default_wallpapers(), [self.home / "Pictures" / "Wallpapers"])

    def test_reads_user_dirs(self):
        (self.home / ".config").mkdir()
        (self.home / ".config" / "user-dirs.dirs").write_text('XDG_PICTURES_DIR="$HOME/Bilder"\n')
        (self.home / "Bilder" / "Wallpapers").mkdir(parents=True)
        self.assertEqual(default_wallpapers(), [self.home / "Bilder" / "Wallpapers"])

    def test_prefers_home_wallpapers(self):
        (self.home / "Wallpapers").mkdir()
        (self.home / "Pictures" / "Wallpapers").mkdir(parents=True)
        self.assertEqual(default_wallpapers(), [self.home / "Wallpapers"])
