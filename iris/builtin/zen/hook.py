import os
from pathlib import Path
from urllib.parse import quote

from iris import edit

css = Path(os.environ["IRIS_THEME_DIR"]) / "zen-iris.css"
pref = 'user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);'

for root in (Path.home() / ".zen", Path.home() / ".config/zen"):
    for prefs in root.glob("*/prefs.js"):
        chrome, user = prefs.parent / "chrome/userChrome.css", prefs.parent / "user.js"
        if os.environ["IRIS_ACTION"] == "apply":
            edit.put_block(chrome, f'@import url("{quote(os.path.relpath(css, chrome.parent))}");', "/*", top=True)
            edit.put_block(user, pref, "//")
        else:
            edit.drop_block(chrome, "/*")
            edit.drop_block(user, "//")
