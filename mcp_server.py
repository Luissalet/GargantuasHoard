from pathlib import Path
from urllib.parse import urlencode

from mcp.server.fastmcp import FastMCP

server = FastMCP("Gargantua's Hoard")


@server.tool()
def prepare_reader(exclude: list[str] | None = None, exclude_paths: list[str] | None = None) -> str:
    """Prepare a reader link with global exclusion names and exact repo-relative paths."""
    url = Path(__file__).with_name("index.html").resolve().as_uri()
    options = [("exclude_name", name) for name in exclude or []]
    if exclude == []:
        options.append(("exclude", ""))
    options.extend(("exclude_path", path) for path in exclude_paths or [])
    if options:
        url += "#" + urlencode(options)
    return url


if __name__ == "__main__":
    server.run()
