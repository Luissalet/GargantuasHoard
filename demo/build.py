"""Rebuild the portable demo from the working copies of tracked source files."""

import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "demo" / "Gargantua.html"
SLOT = '<script id="demo-files" type="application/json">'


def build():
    paths = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    files = []
    for raw in paths.split(b"\0"):
        if not raw:
            continue
        path = ROOT / raw.decode("utf-8")
        if path == OUTPUT or path.is_symlink() or not path.is_file():
            continue
        try:
            content = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            continue
        if "\0" not in content:
            files.append({"path": path.relative_to(ROOT).as_posix(), "content": content})

    template = (ROOT / "index.html").read_text(encoding="utf-8")
    marker = SLOT + "</script>"
    if template.count(marker) != 1:
        raise ValueError("Missing or duplicated demo slot in index.html")
    payload = json.dumps(files, ensure_ascii=False).replace("<", "\\u003c")
    OUTPUT.write_text(template.replace(marker, SLOT + payload + "</script>"),
                      encoding="utf-8", newline="\n")


if __name__ == "__main__":
    build()
