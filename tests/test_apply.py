import json
import os
import unittest

from iris.apply import apply, current
from iris.palette import generate
from tests.helpers import image, sandbox


class ApplyTest(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root, self.cfg = sandbox()
        self.img = image(self.root / "wall.png")
        self.palette = generate(self.img)
        app = self.cfg.templates / "demo"
        app.mkdir()
        (app / "config.json").write_text(json.dumps({"template": "t.conf", "destination": str(self.root / "out" / "demo.conf")}))
        (app / "t.conf").write_text("bg={background} fg={foreground.strip}\n")
        (app / "post-apply.sh").write_text(f'echo "$IRIS_MODE" > "{self.root}/hook-ran"\n')
        (self.cfg.templates / "kitty.conf").write_text("background {background}\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_apply(self):
        res = apply(self.palette, self.cfg, wallpaper=self.img)
        self.assertEqual(res.errors, [])
        out = self.root / "out" / "demo.conf"
        self.assertTrue(out.is_symlink())
        c = self.palette["colors"]
        self.assertEqual(out.read_text(), f"bg={c['background']} fg={c['foreground'][1:]}\n")
        self.assertEqual((self.cfg.theme / "kitty.conf").read_text(), f"background {c['background']}\n")
        self.assertTrue((self.cfg.theme / "backgrounds" / "wall.png").is_file())
        self.assertEqual(res.hooks, {"demo": 0})
        self.assertEqual((self.root / "hook-ran").read_text().strip(), "dark")
        self.assertEqual(current(self.cfg)["colors"], c)

    def test_backs_up_real_file(self):
        out = self.root / "out" / "demo.conf"
        out.parent.mkdir()
        out.write_text("mine")
        res = apply(self.palette, self.cfg, hooks=False)
        self.assertEqual((self.root / "out" / "demo.conf.bak").read_text(), "mine")
        self.assertEqual(len(res.backed_up), 1)
        self.assertEqual(res.hooks, {})

    def test_user_file_overrides_builtin(self):
        (self.cfg.templates / "vencord.theme.css").write_text("x {accent}\n")
        apply(self.palette, self.cfg, hooks=False)
        self.assertEqual((self.cfg.theme / "vencord.theme.css").read_text(), f"x {self.palette['colors']['accent']}\n")

    def test_old_backgrounds_replaced(self):
        apply(self.palette, self.cfg, wallpaper=self.img, hooks=False)
        other = image(self.root / "other.png")
        apply(self.palette, self.cfg, wallpaper=other, hooks=False)
        self.assertEqual(os.listdir(self.cfg.theme / "backgrounds"), ["other.png"])

    def test_same_name_new_image_replaced(self):
        apply(self.palette, self.cfg, wallpaper=self.img, hooks=False)
        (self.root / "b").mkdir()
        other = image(self.root / "b" / "wall.png", colors=((9, 9, 9), (250, 250, 250), (1, 2, 3), (4, 5, 6)))
        apply(self.palette, self.cfg, wallpaper=other, hooks=False)
        self.assertEqual((self.cfg.theme / "backgrounds" / "wall.png").read_bytes(), other.read_bytes())

    def test_failed_hook_reports_its_last_line(self):
        hook = self.cfg.templates / "demo" / "post-apply.sh"
        hook.write_text("echo first\necho open it once\nexit 3\n")
        self.assertEqual(apply(self.palette, self.cfg).failed, {"demo": "open it once"})
        hook.write_text("exit 3\n")
        self.assertEqual(apply(self.palette, self.cfg).failed, {"demo": "exited 3"})

    def test_bad_app_reported(self):
        (self.cfg.templates / "broken").mkdir()
        (self.cfg.templates / "broken" / "config.json").write_text("{}")
        res = apply(self.palette, self.cfg, hooks=False)
        self.assertTrue(any(e.startswith("broken") for e in res.errors))


if __name__ == "__main__":
    unittest.main()
