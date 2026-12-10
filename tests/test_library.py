import unittest
from pathlib import Path

from iris.library import import_image, listing
from tests.helpers import image, sandbox


class LibraryTest(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root, self.cfg = sandbox()

    def tearDown(self):
        self.tmp.cleanup()

    def test_import_and_dedupe(self):
        src = image(self.root / "a.png")
        first = import_image(self.cfg, str(src))
        self.assertEqual(first.parent, self.cfg.wallpapers[0])
        self.assertEqual(import_image(self.cfg, str(src)), first)
        (self.root / "b").mkdir()
        other = image(self.root / "b" / "a.png", colors=((1, 2, 3), (9, 9, 9)))
        self.assertEqual(import_image(self.cfg, str(other)).name, "a-2.png")

    def test_rejects_non_image(self):
        bad = self.root / "x.png"
        bad.write_text("nope")
        with self.assertRaises(ValueError):
            import_image(self.cfg, str(bad))

    def test_exclude(self):
        walls = self.cfg.wallpapers[0]
        (walls / "skip").mkdir(parents=True)
        image(walls / "skip" / "a.png")
        image(walls / "keep.png")
        image(walls / "x-8k.jpg")
        self.cfg.exclude = [str(walls / "skip"), "*-8k.jpg"]
        self.assertEqual([i["name"] for i in listing(self.cfg)], ["keep.png"])

    def test_listing_makes_thumbs(self):
        import_image(self.cfg, str(image(self.root / "a.png", size=(1200, 800))))
        items = listing(self.cfg)
        self.assertEqual(len(items), 1)
        self.assertTrue(items[0]["thumb"].endswith(".jpg"))

    def test_listing_prunes_stale_thumbs(self):
        a = import_image(self.cfg, str(image(self.root / "a.png")))
        import_image(self.cfg, str(image(self.root / "b.png", colors=((1, 2, 3), (9, 9, 9)))))
        thumbs = {i["path"]: i["thumb"] for i in listing(self.cfg)}
        legacy = self.cfg.cache / "thumbs" / "old.jpg"
        legacy.write_bytes(b"x")
        a.unlink()
        items = listing(self.cfg)
        self.assertEqual(len(items), 1)
        self.assertFalse(Path(thumbs[str(a)]).exists())
        self.assertTrue(Path(items[0]["thumb"]).exists())
        self.assertFalse(legacy.exists())


if __name__ == "__main__":
    unittest.main()
