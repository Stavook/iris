import os
import secrets
import shutil
import subprocess
import urllib.parse

PATTERNS = ["*.jpg", "*.jpeg", "*.png", "*.webp", "*.bmp", "*.JPG", "*.JPEG", "*.PNG", "*.WEBP"]


def _portal(title):
    import gi
    gi.require_version("Gio", "2.0")
    gi.require_version("GLib", "2.0")
    from gi.repository import Gio, GLib

    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    token = "iris" + secrets.token_hex(6)
    sender = bus.get_unique_name().lstrip(":").replace(".", "_")
    handle = f"/org/freedesktop/portal/desktop/request/{sender}/{token}"
    loop = GLib.MainLoop()
    result = {"uris": None}

    def on_response(_conn, _sender, _path, _iface, _signal, params):
        code, results = params.unpack()
        result["uris"] = results.get("uris", []) if code == 0 else []
        loop.quit()

    sub = bus.signal_subscribe("org.freedesktop.portal.Desktop", "org.freedesktop.portal.Request", "Response",
                               handle, None, Gio.DBusSignalFlags.NO_MATCH_RULE, on_response)
    filters = GLib.Variant("a(sa(us))", [("images", [(0, p) for p in PATTERNS])])
    options = {
        "handle_token": GLib.Variant("s", token),
        "multiple": GLib.Variant("b", True),
        "filters": filters,
        "current_folder": GLib.Variant("ay", (os.path.expanduser("~") + "\0").encode()),
    }
    bus.call_sync("org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop",
                  "org.freedesktop.portal.FileChooser", "OpenFile",
                  GLib.Variant("(ssa{sv})", ("", title, options)), None, Gio.DBusCallFlags.NONE, -1, None)
    loop.run()
    bus.signal_unsubscribe(sub)
    return [urllib.parse.unquote(urllib.parse.urlparse(u).path) for u in result["uris"] or []]


def _zenity(title):
    r = subprocess.run(["zenity", "--file-selection", "--multiple", "--separator=\n", f"--title={title}",
                        "--file-filter=images | " + " ".join(PATTERNS)], capture_output=True, text=True)
    return [line for line in r.stdout.splitlines() if line]


def pick(title="import wallpapers"):
    try:
        return _portal(title)
    except Exception:
        if shutil.which("zenity"):
            return _zenity(title)
        raise RuntimeError("no file picker: install xdg-desktop-portal-gtk or zenity")
