import codecs
import math
import os
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlencode

from mcp.server.fastmcp import FastMCP

server = FastMCP("Gargantua's Hoard")

DEFAULT_EXCLUSIONS = {".git", ".github", "node_modules", ".venv", "__pycache__", "dist", "build", ".env", ".env.local"}


def _interval_milliseconds(seconds: float) -> int:
    if not math.isfinite(seconds) or not 0.1 <= seconds <= (2**53 - 1) / 1000:
        raise ValueError("Choose a finite interval of at least 0.1 seconds.")
    return math.floor(seconds * 1000 + 0.5)


def _sample_file(path: Path, columns: int):
    chunk = 4096
    with path.open("rb") as stream:
        size = os.fstat(stream.fileno()).st_size
        sampled = size > 3 * chunk
        head = stream.read(chunk if sampled else 3 * chunk)
        if head.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
            encoding = "utf-16-le" if head.startswith(codecs.BOM_UTF16_LE) else "utf-16-be"
        elif any(b < 9 or 13 < b < 32 for b in head):
            return None
        else:
            encoding = "utf-8"
        starts = (0, (size // 4) * 2, size - chunk) if sampled else (0,)
        breaks = wraps = byte_count = 0
        for start in starts:
            if encoding != "utf-8":
                start -= start % 2
            raw = head
            if start:
                stream.seek(start)
                raw = stream.read(chunk)
            decoder = codecs.getincrementaldecoder(encoding)(errors="replace" if start else "strict")
            text = decoder.decode(raw, final=start + len(raw) >= size)
            lines = re.split(r"\r\n|\r|\n", text.removeprefix("\ufeff") if not start else text)
            breaks += len(lines) - 1
            wraps += sum(max(0, math.ceil(len(line.replace("\t", "    ")) / columns) - 1) for line in lines)
            byte_count += len(raw)
    scale = size / byte_count if byte_count else 1
    lines = 1 + math.floor(breaks * scale + .5)
    return lines, lines + math.floor(wraps * scale + .5)


@server.tool()
def estimate_repository(root: str, exclude: list[str] | None = None, exclude_paths: list[str] | None = None,
                        columns: int = 100, rows_per_screen: int = 30, seconds_per_screen: float = 2) -> dict:
    """Estimate lines and screens, ranking files and folders by lines and wrapped rows without generating pages."""
    interval_ms = _interval_milliseconds(seconds_per_screen)
    base = Path(root).resolve(strict=True)
    if not base.is_dir() or columns < 1 or rows_per_screen <= 5:
        raise ValueError("Choose a directory, positive column count and at least six rows per screen.")
    names = DEFAULT_EXCLUSIONS if exclude is None else set(exclude)
    blocked = set(exclude_paths or [])
    files, folders = {}, {}
    omitted = 0

    def on_error(_):
        nonlocal omitted
        omitted += 1

    for folder, dirs, filenames in os.walk(base, onerror=on_error):
        parent = Path(folder)
        children = []
        for name in dirs:
            path = parent / name
            if name in names or path.relative_to(base).as_posix() in blocked:
                continue
            try:
                if path.resolve(strict=True) == path:
                    children.append(name)
            except (OSError, RuntimeError):
                omitted += 1
        dirs[:] = children
        for name in filenames:
            path = parent / name
            relative = path.relative_to(base)
            key = relative.as_posix()
            if name in names or key in blocked or path.is_symlink() or not path.is_file():
                continue
            try:
                sampled = _sample_file(path, columns)
            except (OSError, UnicodeError):
                sampled = None
            if sampled is None:
                omitted += 1
                continue
            lines, rows = sampled
            counts = {"lines": lines, "rows": rows + math.ceil(len(key) / columns)}
            files[key] = counts
            for ancestor in relative.parents:
                if ancestor != Path("."):
                    folders.setdefault(ancestor.as_posix(), Counter()).update(counts)

    def rankings(table):
        def top(metric):
            paths = sorted(table, key=lambda path: (-table[path][metric], -table[path]["rows"], path))[:10]
            return [{"path": path, **table[path]} for path in paths]
        return {"by_lines": top("lines"), "by_rows": top("rows")}

    rows = sum(item["rows"] for item in files.values())
    screens = 1 + math.ceil(max(0, rows - rows_per_screen) / (rows_per_screen - 5)) if rows else 0
    return {"files": len(files), "omitted": omitted, "estimated_lines": sum(item["lines"] for item in files.values()),
            "estimated_screens": screens, "estimated_duration_seconds": max(0, screens - 1) * interval_ms / 1000,
            "top_files": rankings(files), "top_folders": rankings(folders)}


@server.tool()
def prepare_reader(exclude: list[str] | None = None, exclude_paths: list[str] | None = None,
                   seconds_per_screen: float | None = None) -> str:
    """Prepare a reader link with global exclusion names and exact repo-relative paths."""
    url = Path(__file__).with_name("index.html").resolve().as_uri()
    options = [("exclude_name", name) for name in exclude or []]
    if exclude == []:
        options.append(("exclude", ""))
    options.extend(("exclude_path", path) for path in exclude_paths or [])
    if seconds_per_screen is not None:
        options.append(("seconds_per_screen", str(_interval_milliseconds(seconds_per_screen) / 1000)))
    if options:
        url += "#" + urlencode(options)
    return url


if __name__ == "__main__":
    server.run()
