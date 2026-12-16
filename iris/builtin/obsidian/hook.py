import json
import os
from pathlib import Path

from iris import edit

apply = os.environ["IRIS_ACTION"] == "apply"
css = Path(os.environ["IRIS_THEME_DIR"]) / "obsidian-iris.css"
registry = Path.home() / ".config/obsidian/obsidian.json"
vaults = json.loads(registry.read_text()).get("vaults", {}) if registry.is_file() else {}


def add(data):
    names = data.setdefault("enabledCssSnippets", [])
    if "iris" not in names:
        names.append("iris")


def drop(data):
    if "iris" in data.get("enabledCssSnippets", []):
        data["enabledCssSnippets"].remove("iris")


for vault in vaults.values():
    folder = Path(vault["path"]) / ".obsidian"
    if not folder.is_dir():
        continue
    snippet = folder / "snippets" / "iris.css"
    if apply:
        edit.write(snippet, css.read_text())
        edit.json_update(folder / "appearance.json", add)
    else:
        if (folder / "appearance.json").is_file():
            edit.json_update(folder / "appearance.json", drop)
        snippet.unlink(missing_ok=True)
