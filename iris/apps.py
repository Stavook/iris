import json
import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from . import edit

BUILTIN = Path(__file__).parent / "builtin"


@dataclass
class App:
    name: str
    path: Path
    builtin: bool
    conf: dict = field(default_factory=dict)
    error: str = None

    @property
    def template(self):
        return self.path / self.conf["template"] if self.path.is_dir() else self.path

    def output(self, cfg):
        if self.path.is_dir():
            return cfg.theme / self.conf.get("output", f"{self.name}-{self.conf['template']}")
        return cfg.theme / self.path.name

    @property
    def destination(self):
        dest = self.conf.get("destination")
        return Path(os.path.expanduser(dest)) if dest else None

    @property
    def block(self):
        return self.conf.get("block")

    @property
    def hook(self):
        for name in ("hook.py", "post-apply.sh"):
            if self.path.is_dir() and (self.path / name).is_file():
                return self.path / name
        return None


def _scan(root, builtin):
    if not root.is_dir():
        return []
    out = []
    for entry in sorted(root.iterdir()):
        if entry.name.startswith((".", "__")):
            continue
        if entry.is_dir() and (entry / "config.json").is_file():
            app = App(entry.name, entry, builtin)
            try:
                app.conf = json.loads((entry / "config.json").read_text())
                if "template" not in app.conf:
                    app.error = "config.json has no template"
            except (OSError, ValueError) as e:
                app.error = str(e)
            out.append(app)
        elif entry.is_file():
            out.append(App(entry.name.split(".")[0], entry, builtin))
    return out


def discover(cfg):
    mine = _scan(cfg.templates, False)
    names = {a.name for a in mine}
    return mine + [a for a in _scan(BUILTIN, True) if a.name not in names]


def _choices(cfg):
    try:
        data = json.loads(cfg.apps.read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def choose(cfg, name, on):
    data = _choices(cfg)
    data[name] = on
    edit.write(cfg.apps, json.dumps(data, indent=2, sort_keys=True) + "\n")


def setup(cfg, names):
    unknown = set(names) - {a.name for a in discover(cfg)}
    if unknown:
        raise ValueError(f"no app named {', '.join(sorted(unknown))}")
    off = {a["name"]: False for a in listing(cfg) if a["offer"]}
    data = {**off, **_choices(cfg), **{n: True for n in names}}
    edit.write(cfg.apps, json.dumps(data, indent=2, sort_keys=True) + "\n")


def _linked(app, cfg):
    dest = app.destination
    return bool(dest and dest.is_symlink() and os.readlink(dest) == str(app.output(cfg)))


def enabled(app, cfg, choices=None):
    choices = _choices(cfg) if choices is None else choices
    if app.name in choices:
        return bool(choices[app.name])
    return not app.builtin or (not app.error and _linked(app, cfg))


def _found(app):
    checks = app.conf.get("detect", [])
    return not checks or any(
        os.path.exists(os.path.expanduser(c)) if c.startswith(("~", "/")) else shutil.which(c) for c in checks)


def _met(need):
    if "env" in need:
        values = [os.environ.get(need["env"])]
    else:
        files = need["file"] if isinstance(need["file"], list) else [need["file"]]
        paths = [Path(os.path.expanduser(f)) for f in files]
        if "contains" not in need:
            return any(p.exists() for p in paths)
        values = [p.read_text(errors="replace") for p in paths if p.is_file()]
    return any(v is not None and any(c in v for c in need.get("contains", [""])) for v in values)


def _needs(app):
    out = []
    for need in app.conf.get("needs", []):
        try:
            if not _met(need):
                out.append(need["text"])
        except (OSError, KeyError, TypeError):
            continue
    return out


def listing(cfg):
    choices = _choices(cfg)
    first = not cfg.apps.exists()
    info = {a.name: a.conf for a in _scan(BUILTIN, True)}
    out = {}
    for app in discover(cfg):
        if app.name in out:
            continue
        known = info.get(app.name, {})
        target = app.conf.get("destination") or (app.block or {}).get("file") or app.conf.get("target", "")
        on, installed = enabled(app, cfg, choices), bool(_found(app))
        out[app.name] = {
            "name": app.name,
            "label": app.conf.get("label") or known.get("label") or app.name,
            "note": app.conf.get("note", ""),
            "needs": _needs(app),
            "target": target,
            "builtin": app.builtin,
            "installed": installed,
            "enabled": on,
            "offer": first and app.builtin and installed and not on and not app.error,
        }
    return sorted(out.values(), key=lambda a: (not a["installed"], a["label"].lower()))


def find(cfg, name):
    found = [a for a in discover(cfg) if a.name == name]
    if not found:
        raise ValueError(f"no app named {name!r}")
    return found
