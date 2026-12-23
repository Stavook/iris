import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from . import apps, config, crop, library, themes
from .apply import apply, current, disable, enable
from .palette import from_toml, generate, to_toml
from . import pick

GUI = Path(__file__).resolve().parent.parent / "gui"
SWITCHER = GUI / "switcher.qml"


def _palette(args):
    if getattr(args, "palette", None):
        return from_toml(Path(args.palette).expanduser().read_text())
    return generate(args.image, "light" if args.light else "dark", args.accent)


def cmd_extract(args, cfg):
    p = _palette(args)
    print(json.dumps(p, indent=2) if args.json else to_toml(p), end="" if not args.json else "\n")


def cmd_apply(args, cfg):
    pos = crop.position(args.crop) if args.crop is not None else None
    screen = crop.parse_screen(args.screen) if args.screen else crop.screen()
    if args.theme:
        p, image, saved = themes.load(cfg, args.theme)
        if pos is None:
            pos = saved
        themes.recrop(cfg, args.theme, pos)
    else:
        if not args.image and not args.palette:
            sys.exit("iris apply: give an image, --palette, --theme, or both")
        image = None
        if args.image:
            image = library.import_image(cfg, args.image) if args.save else Path(args.image).expanduser()
        p = _palette(argparse.Namespace(**{**vars(args), "image": str(image) if image else None}))
        key = Path(image).resolve() if image else None
        if pos is None:
            pos = crop.remembered(cfg).get(str(key), crop.CENTER)
        elif key:
            crop.remember(cfg, key, pos)
        if args.name:
            themes.save(cfg, args.name, p, image, pos)
    if args.apps is not None:
        apps.setup(cfg, [n for n in args.apps.split(",") if n])
    report(apply(p, cfg, wallpaper=image, hooks=not args.no_hooks, set_wall=not args.no_wallpaper,
                 crop=pos, screen=screen), args.json)


def cmd_themes(args, cfg):
    items = themes.listing(cfg)
    if args.json:
        now = themes.applied(items, current(cfg))
        print(json.dumps([{**t, "current": t["slug"] == now} for t in items]))
    else:
        for t in items:
            print(f"{t['name']}\t{t['mode']}\t{t['colors']['accent']}")


def cmd_remove(args, cfg):
    themes.remove(cfg, args.name)


def cmd_rename(args, cfg):
    print(themes.rename(cfg, args.name, args.new))


def cmd_pick(args, cfg):
    try:
        paths = pick.pick()
    except RuntimeError as e:
        sys.exit(f"iris pick: {e}")
    for p in paths:
        print(p)


def cmd_reapply(args, cfg):
    state = current(cfg)
    if not state.get("colors"):
        sys.exit("iris reapply: nothing applied yet")
    p = {"mode": state.get("mode", "dark"), "colors": state["colors"], "accents": state.get("accents", [])}
    report(apply(p, cfg, hooks=not args.no_hooks), args.json)


def report(result, as_json):
    if as_json:
        print(json.dumps(vars(result)))
        return
    print(f"rendered {len(result.rendered)} file(s), linked {len(result.linked)}")
    for b in result.backed_up:
        print(f"  backed up {b}")
    for name, why in sorted(result.failed.items()):
        print(f"  hook {name} failed: {why}, see {config.load().state / 'hooks' / (name + '.log')}")
    for e in result.errors:
        print(f"  error: {e}", file=sys.stderr)
    if result.wallpaper:
        print(f"wallpaper {result.wallpaper}")
    if result.errors:
        sys.exit(1)


def cmd_import(args, cfg):
    for src in args.sources:
        try:
            print(library.import_image(cfg, src))
        except (OSError, ValueError) as e:
            print(f"iris import: {e}", file=sys.stderr)
            sys.exit(1)


def cmd_list(args, cfg):
    items = library.listing(cfg)
    if args.json:
        print(json.dumps(items))
    else:
        for i in items:
            print(i["path"])


def cmd_current(args, cfg):
    state = current(cfg)
    if args.json:
        print(json.dumps(state))
    elif state:
        print(f"wallpaper  {state.get('wallpaper')}\nmode       {state.get('mode')}\naccent     {state['colors']['accent']}")


def cmd_apps(args, cfg):
    items = apps.listing(cfg)
    if args.json:
        print(json.dumps(items))
    else:
        for a in items:
            print(f"{'on ' if a['enabled'] else 'off'}  {a['name']}{'' if a['installed'] else '  (not installed)'}")


def cmd_toggle(args, cfg):
    report(args.toggle(cfg, args.name, hooks=not args.no_hooks), args.json)


def _quickshell(args):
    qs = shutil.which("qs") or shutil.which("quickshell")
    if not qs:
        sys.exit(f"iris {args.cmd}: quickshell (qs) is not installed")
    return qs


def _open(qs, path):
    env = {**os.environ, "IRIS_BIN": str(Path(sys.argv[0]).resolve())}
    os.execve(qs, [qs, "-n", "-p", str(path)], env)


def cmd_gui(args, cfg):
    _open(_quickshell(args), GUI)


def cmd_switch(args, cfg):
    qs = _quickshell(args)
    toggle = [qs, "ipc", "-p", str(SWITCHER), "call", "switcher", "toggle"]
    if subprocess.run(toggle, capture_output=True).returncode != 0:
        _open(qs, SWITCHER)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="iris", description="themes from a wallpaper")
    sub = ap.add_subparsers(dest="cmd")

    def palette_args(p, image_required):
        p.add_argument("image", nargs=None if image_required else "?")
        p.add_argument("--light", action="store_true", help="light palette")
        p.add_argument("--accent", metavar="HEX", help="use this accent")
        p.add_argument("--palette", metavar="TOML", help="use a colors.toml instead of extracting")
        p.add_argument("--json", action="store_true")

    p = sub.add_parser("extract", help="print the palette for an image")
    palette_args(p, True)
    p.set_defaults(func=cmd_extract)

    p = sub.add_parser("apply", help="extract and apply a theme")
    palette_args(p, False)
    p.add_argument("--save", action="store_true", help="import the image into the wallpaper folder first")
    p.add_argument("--name", help="save the theme under this name")
    p.add_argument("--theme", metavar="NAME", help="apply a saved theme")
    p.add_argument("--apps", metavar="A,B", help="turn these apps on first, the other offered ones stay off")
    p.add_argument("--crop", type=float, metavar="0-1", help="which part to keep when the image doesn't match the screen, 0 is the top or left")
    p.add_argument("--screen", metavar="WxH", help="crop for this screen instead of the focused one")
    p.add_argument("--no-hooks", action="store_true")
    p.add_argument("--no-wallpaper", action="store_true", help="don't set the wallpaper")
    p.set_defaults(func=cmd_apply)

    p = sub.add_parser("themes", help="list saved themes")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_themes)

    p = sub.add_parser("remove", help="delete a saved theme")
    p.add_argument("name")
    p.set_defaults(func=cmd_remove)

    p = sub.add_parser("rename", help="rename a saved theme")
    p.add_argument("name")
    p.add_argument("new")
    p.set_defaults(func=cmd_rename)

    p = sub.add_parser("pick", help="choose images with the system file picker")
    p.set_defaults(func=cmd_pick)

    p = sub.add_parser("reapply", help="render the templates again with the current palette")
    p.add_argument("--no-hooks", action="store_true")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_reapply)

    p = sub.add_parser("import", help="copy images or URLs into the wallpaper folder")
    p.add_argument("sources", nargs="+")
    p.set_defaults(func=cmd_import)

    p = sub.add_parser("list", help="list wallpapers")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("current", help="show the applied theme")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_current)

    p = sub.add_parser("apps", help="list the apps iris can theme")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_apps)

    for name, toggle, text in (("enable", enable, "theme an app"), ("disable", disable, "stop theming an app and undo it")):
        p = sub.add_parser(name, help=text)
        p.add_argument("name")
        p.add_argument("--no-hooks", action="store_true")
        p.add_argument("--json", action="store_true")
        p.set_defaults(func=cmd_toggle, toggle=toggle)

    p = sub.add_parser("gui", help="open the window")
    p.set_defaults(func=cmd_gui)

    p = sub.add_parser("switch", help="flip through the saved themes over the desktop, again to close")
    p.set_defaults(func=cmd_switch)

    args = ap.parse_args(argv)
    if args.cmd is None:
        args.cmd, args.func = "gui", cmd_gui
    try:
        args.func(args, config.load())
    except (FileNotFoundError, ValueError) as e:
        sys.exit(f"iris {args.cmd}: {e}")
