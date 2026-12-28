import contextlib
import io
import json
import os
import unittest
from unittest import mock

from iris import apps, edit
from iris.apply import apply, disable, enable
from iris.cli import main
from iris.palette import generate
from iris.render import PLACEHOLDER, render
from tests.helpers import image, sandbox

SAFE_HOOKS = ["zen", "obsidian", "herdr", "qt6ct", "kde-colors", "btop"]


class AppsTest(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root, self.cfg = sandbox()
        self.home = self.root / "home"
        self.home.mkdir()
        fake = self.root / "bin/pkill"
        fake.parent.mkdir()
        fake.write_text("#!/bin/sh\n")
        fake.chmod(0o755)
        env = {k: v for k, v in os.environ.items() if not k.startswith("XDG_")}
        env["PATH"] = f"{fake.parent}:{env['PATH']}"
        self.patch = mock.patch.dict(os.environ, {**env, "HOME": str(self.home)}, clear=True)
        self.patch.start()
        self.palette = generate(image(self.root / "wall.png"))
        self.colors = self.palette["colors"]

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def put(self, path, text):
        p = self.home / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        return p

    def snapshot(self):
        return {str(p.relative_to(self.home)): p.read_text() for p in self.home.rglob("*")
                if p.is_file() and ".local/state" not in str(p)}

    def state(self):
        return {a["name"]: a["enabled"] for a in apps.listing(self.cfg)}

    def test_builtins_start_off_and_touch_nothing(self):
        self.assertFalse(any(self.state().values()))
        res = apply(self.palette, self.cfg, hooks=False)
        self.assertEqual(res.rendered, [])
        self.assertEqual(self.snapshot(), {})

    def test_builtin_templates_render_fully(self):
        for app in apps.discover(self.cfg):
            self.assertIsNone(app.error, app.name)
            left = PLACEHOLDER.findall(render(app.template.read_text(), self.palette))
            self.assertEqual(left, [], app.name)

    def test_user_template_starts_on_and_replaces_builtin(self):
        (self.cfg.templates / "kitty.conf").write_text("mine {accent}\n")
        self.assertTrue(self.state()["kitty"])
        self.assertEqual(len([a for a in apps.discover(self.cfg) if a.name == "kitty"]), 1)
        apply(self.palette, self.cfg, hooks=False)
        self.assertEqual((self.cfg.theme / "kitty.conf").read_text(), f"mine {self.colors['accent']}\n")
        self.assertFalse((self.home / ".config/kitty").exists())
        disable(self.cfg, "kitty", hooks=False)
        self.assertFalse((self.cfg.theme / "kitty.conf").exists())
        apply(self.palette, self.cfg, hooks=False)
        self.assertFalse((self.cfg.theme / "kitty.conf").exists())

    def test_existing_link_counts_as_on(self):
        dest = self.home / ".config/vesktop/themes/iris.theme.css"
        dest.parent.mkdir(parents=True)
        dest.symlink_to(self.cfg.theme / "vencord.theme.css")
        self.assertTrue(self.state()["vencord"])
        disable(self.cfg, "vencord", hooks=False)
        self.assertFalse(dest.is_symlink())
        self.assertFalse(self.state()["vencord"])

    def test_enable_before_any_theme_only_saves_the_choice(self):
        res = enable(self.cfg, "kitty", hooks=False)
        self.assertEqual(res.rendered, [])
        self.assertTrue(self.state()["kitty"])
        self.assertEqual(self.snapshot(), {})

    def test_enable_then_disable_restores_files(self):
        self.put(".config/kitty/kitty.conf", "font_size 12")
        self.put(".config/gtk-4.0/gtk.css", "mine")
        self.put(".config/cava/config", "[general]\nbars = 4\n")
        self.put(".config/MangoHud/MangoHud.conf", "fps\n")
        self.put(".config/btop/btop.conf", 'color_theme = "nord"\ntruecolor = true\n')
        self.put(".config/hypr/hyprland.lua", "local a = 1\n")
        self.put(".config/qt6ct/qt6ct.conf", "[Appearance]\ncustom_palette=false\nstyle=Fusion\n")
        self.put(".config/kdeglobals", "[General]\nColorScheme=BreezeDark\n\n[Colors:View]\nBackgroundNormal=1,2,3\n")
        self.put(".config/dolphinrc", "[UiSettings]\nColorScheme=BreezeDark\n")
        self.put(".config/herdr-app/settings.json", json.dumps({"theme": "nord"}, indent=2) + "\n")
        self.put(".config/zen/abc.default/prefs.js", "x\n")
        self.put(".config/zen/abc.default/chrome/userChrome.css", "a {}\n")
        self.put(".config/obsidian/obsidian.json", json.dumps({"vaults": {"1": {"path": str(self.home / "vault")}}}))
        self.put("vault/.obsidian/appearance.json", json.dumps({"enabledCssSnippets": ["x"]}, indent=2) + "\n")
        before = self.snapshot()
        before[".config/kitty/kitty.conf"] += "\n"
        apply(self.palette, self.cfg, hooks=False)
        names = [a.name for a in apps.discover(self.cfg)]
        for _ in range(2):
            for name in names:
                res = enable(self.cfg, name, hooks=name in SAFE_HOOKS)
                self.assertEqual(res.errors, [], name)
                self.assertTrue(all(s == 0 for s in res.hooks.values()), res.hooks)
        on = self.snapshot()
        accent = self.colors["accent"]
        self.assertIn(f"include {self.cfg.theme}/kitty.conf", on[".config/kitty/kitty.conf"])
        self.assertEqual(on[".config/kitty/kitty.conf"].count("iris start"), 1)
        self.assertIn(accent, on[".config/gtk-4.0/gtk.css"])
        self.assertIn("gpu_color=" + self.colors["green"][1:], on[".config/MangoHud/MangoHud.conf"])
        self.assertEqual(on[".config/btop/btop.conf"], 'color_theme = "iris"\ntruecolor = true\n')
        self.assertIn(f'theme[hi_fg]="{accent}"', on[".config/btop/themes/iris.theme"])
        self.assertIn("ColorScheme=Iris", on[".config/kdeglobals"])
        self.assertNotIn("1,2,3", on[".config/kdeglobals"])
        self.assertIn("custom_palette=true", on[".config/qt6ct/qt6ct.conf"])
        self.assertEqual(json.loads(on[".config/herdr-app/settings.json"])["theme"], "iris")
        zen = on[".config/zen/abc.default/chrome/userChrome.css"]
        self.assertTrue(zen.startswith("/* iris start */\n@import"))
        target = self.home / ".config/zen/abc.default/chrome" / zen.split('url("')[1].split('")')[0]
        self.assertTrue(target.resolve().samefile(self.cfg.theme / "zen-iris.css"))
        self.assertEqual(json.loads(on["vault/.obsidian/appearance.json"])["enabledCssSnippets"], ["x", "iris"])
        self.assertIn(accent, on["vault/.obsidian/snippets/iris.css"])
        for name in names:
            res = disable(self.cfg, name, hooks=name in SAFE_HOOKS)
            self.assertEqual(res.errors, [], name)
            self.assertTrue(all(s == 0 for s in res.hooks.values()), res.hooks)
        self.assertEqual(self.snapshot(), before)

    def offered(self):
        return {a["name"] for a in apps.listing(self.cfg) if a["offer"]}

    def test_first_run_offers_installed_builtins_until_chosen(self):
        self.put(".config/hypr/hyprland.lua", "local a = 1\n")
        self.put(".config/zen/abc.default/prefs.js", "x\n")
        (self.cfg.templates / "kitty.conf").write_text("mine {accent}\n")
        with mock.patch("iris.apps.shutil.which", return_value=None):
            offered = self.offered()
            self.assertTrue({"hyprland-lua", "zen"} <= offered)
            self.assertFalse({"kitty", "vencord", "cava"} & offered)
            apps.setup(self.cfg, ["hyprland-lua"])
            self.assertEqual(self.offered(), set())
        self.assertTrue(self.state()["hyprland-lua"])
        self.assertFalse(self.state()["zen"])
        self.assertTrue(self.state()["kitty"])
        self.assertFalse(json.loads(self.cfg.apps.read_text())["zen"])

    def test_first_run_with_nothing_picked_asks_once(self):
        self.put(".config/hypr/hyprland.lua", "local a = 1\n")
        apps.setup(self.cfg, [])
        self.assertEqual(self.offered(), set())
        self.assertFalse(any(self.state().values()))

    def test_toggling_an_app_ends_the_first_run(self):
        self.put(".config/hypr/hyprland.lua", "local a = 1\n")
        self.assertIn("hyprland-lua", self.offered())
        enable(self.cfg, "zen", hooks=False)
        self.assertEqual(self.offered(), set())

    def test_setup_rejects_unknown_apps(self):
        with self.assertRaises(ValueError):
            apps.setup(self.cfg, ["nope"])
        self.assertFalse(self.cfg.apps.exists())

    def test_apply_with_apps_themes_them_in_one_go(self):
        self.put(".config/hypr/hyprland.lua", "local a = 1\n")
        with mock.patch("iris.cli.config.load", return_value=self.cfg), contextlib.redirect_stdout(io.StringIO()) as out:
            main(["apply", str(self.root / "wall.png"), "--apps", "hyprland-lua,kitty", "--no-hooks", "--json"])
        self.assertEqual(json.loads(out.getvalue())["errors"], [])
        self.assertIn("dofile", (self.home / ".config/hypr/hyprland.lua").read_text())
        self.assertTrue((self.home / ".config/kitty/kitty.conf").exists())
        self.assertFalse((self.home / ".config/gtk-4.0").exists())

    def needs(self, name):
        return next(a["needs"] for a in apps.listing(self.cfg) if a["name"] == name)

    def test_setup_steps_shown_until_done(self):
        for name in ("localsend", "vencord", "qt6ct"):
            with mock.patch.dict(os.environ, {"QT_QPA_PLATFORMTHEME": "kde"}):
                self.assertEqual(len(self.needs(name)), 1, name)
        self.put(".local/share/org.localsend.localsend_app/shared_preferences.json", "{}")
        settings = self.put(".config/vesktop/settings/settings.json", json.dumps({"enabledThemes": []}))
        self.assertEqual(self.needs("localsend"), [])
        self.assertEqual(len(self.needs("vencord")), 1)
        settings.write_text(json.dumps({"enabledThemes": ["iris.theme.css"]}))
        self.assertEqual(self.needs("vencord"), [])
        with mock.patch.dict(os.environ, {"QT_QPA_PLATFORMTHEME": "qt6ct"}):
            self.assertEqual(self.needs("qt6ct"), [])
        self.assertEqual(self.needs("kitty"), [])

    def test_missing_config_is_an_error_not_a_new_file(self):
        apply(self.palette, self.cfg, hooks=False)
        res = enable(self.cfg, "hyprland-lua", hooks=False)
        self.assertTrue(res.errors)
        self.assertFalse((self.home / ".config/hypr").exists())

    def test_block_written_through_symlink(self):
        real = self.put("dotfiles/kitty.conf", "a\n")
        link = self.home / "kitty.conf"
        link.symlink_to(real)
        edit.put_block(link, "b")
        self.assertTrue(link.is_symlink())
        self.assertIn("b\n", real.read_text())
        edit.drop_block(link)
        self.assertEqual(real.read_text(), "a\n")

    def test_blocks_name_no_user_when_the_theme_is_in_home(self):
        self.cfg.theme = self.home / ".config/iris/theme"
        kitty = self.put(".config/kitty/kitty.conf", "")
        hypr = self.put(".config/hypr/hyprland.lua", "")
        self.put(".config/zen/abc.default/prefs.js", "")
        apply(self.palette, self.cfg, hooks=False)
        for name in ("kitty", "hyprland-lua", "zen"):
            self.assertEqual(enable(self.cfg, name, hooks=name == "zen").errors, [])
        zen = self.home / ".config/zen/abc.default/chrome/userChrome.css"
        self.assertIn("\ninclude ~/.config/iris/theme/kitty.conf\n", kitty.read_text())
        self.assertIn('\ndofile(os.getenv("HOME") .. "/.config/iris/theme/hyprland-lua-iris.lua")\n', hypr.read_text())
        self.assertIn('\n@import url("../../../iris/theme/zen-iris.css");\n', zen.read_text())
        for path in (kitty, hypr, zen):
            self.assertNotIn(str(self.home), path.read_text())

    def test_unknown_app(self):
        with self.assertRaises(ValueError):
            enable(self.cfg, "nope")


if __name__ == "__main__":
    unittest.main()
