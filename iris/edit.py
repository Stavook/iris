import fcntl
import json
import os
import re
from contextlib import contextmanager
from pathlib import Path

from .config import Config

COMMENT = {"/*": ("/* ", " */")}


@contextmanager
def _locked():
    state = Config().state
    state.mkdir(parents=True, exist_ok=True)
    with open(state / "edit.lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def write(path, text):
    path = Path(path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.iris-tmp")
    tmp.write_text(text)
    if path.exists():
        os.chmod(tmp, path.stat().st_mode & 0o7777)
    os.replace(tmp, path)


def change(path, fn):
    path = Path(path)
    with _locked():
        old = path.read_text() if path.exists() else ""
        new = fn(old)
        if new != old:
            write(path, new)
        return old


def _without_block(text, comment):
    a, b = COMMENT.get(comment, (comment + " ", ""))
    start, end = re.escape(f"{a}iris start{b}"), re.escape(f"{a}iris end{b}")
    return re.sub(rf"^{start}\n.*?^{end}(?:\n|\Z)", "", text, flags=re.M | re.S)


def put_block(path, body, comment="#", top=False):
    a, b = COMMENT.get(comment, (comment + " ", ""))
    block = f"{a}iris start{b}\n{body.rstrip()}\n{a}iris end{b}\n"

    def fn(text):
        rest = _without_block(text, comment)
        if top:
            return block + rest
        return rest + ("\n" if rest and not rest.endswith("\n") else "") + block

    change(path, fn)


def drop_block(path, comment="#"):
    path = Path(path)
    if not path.exists():
        return
    change(path, lambda text: _without_block(text, comment))
    if not path.is_symlink() and path.stat().st_size == 0:
        path.unlink()


def ini_set(path, section, key, value):
    previous = []

    def fn(text):
        lines = text.splitlines()
        header = f"[{section}]"
        start = next((i for i, line in enumerate(lines) if line.strip() == header), None)
        if start is None:
            if value is None:
                return text
            return "\n".join(lines + ([""] if lines else []) + [header, f"{key}={value}"]) + "\n"
        end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("[")), len(lines))
        at = next((i for i in range(start + 1, end) if lines[i].split("=", 1)[0].strip() == key and "=" in lines[i]), None)
        if at is not None:
            previous.append(lines[at].split("=", 1)[1].strip())
            lines[at:at + 1] = [] if value is None else [f"{key}={value}"]
        elif value is not None:
            lines.insert(start + 1, f"{key}={value}")
        return "\n".join(lines) + "\n"

    change(path, fn)
    return previous[0] if previous else None


def json_update(path, fn):
    def run(text):
        data = json.loads(text) if text.strip() else {}
        before = json.dumps(data)
        fn(data)
        return text if json.dumps(data) == before else json.dumps(data, indent=2, ensure_ascii=False) + "\n"

    change(path, run)


def _memory(name):
    return Path(os.environ.get("IRIS_STATE_DIR") or Config().state) / "previous" / f"{name}.json"


def remember(name, data):
    path = _memory(name)
    if not path.exists():
        write(path, json.dumps(data))


def recall(name):
    path = _memory(name)
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    path.unlink()
    return data
