import os
from pathlib import Path

from iris import edit

settings = Path.home() / ".config/herdr-app/settings.json"


def apply(data):
    if data.get("theme") != "iris":
        edit.remember("herdr", {"theme": data.get("theme")})
        data["theme"] = "iris"


def remove(data):
    if data.get("theme") == "iris":
        theme = edit.recall("herdr").get("theme")
        if theme:
            data["theme"] = theme
        else:
            del data["theme"]


if settings.is_file():
    edit.json_update(settings, apply if os.environ["IRIS_ACTION"] == "apply" else remove)
