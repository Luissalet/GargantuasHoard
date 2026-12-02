from pathlib import Path
from urllib.parse import urlencode

from mcp.server.fastmcp import FastMCP

server = FastMCP("Gargantua's Hoard")


@server.tool()
def prepare_reader(exclude: list[str] | None = None) -> str:
    """Return a portable local reader link. Optionally replace the default exclusion list."""
    url = Path(__file__).with_name("index.html").resolve().as_uri()
    if exclude is not None:
        url += "#" + urlencode({"exclude": ", ".join(exclude)})
    return url


if __name__ == "__main__":
    server.run()
