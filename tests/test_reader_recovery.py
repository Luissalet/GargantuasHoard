import asyncio
import sys
from contextlib import contextmanager
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def reader_browser():
    with sync_playwright() as pw:
        edge = Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
        browser = pw.chromium.launch(executable_path=str(edge) if edge.exists() else None)
        try:
            yield browser
        finally:
            browser.close()


def test_reader_keeps_files_when_a_subfolder_becomes_unreadable():
    with reader_browser() as browser:
        page = browser.new_page(accept_downloads=True)
        entry = ROOT / "index.html"
        page.goto(entry.as_uri())
        page.evaluate("""() => {
          const file = (name, content) => ({
            name, kind: "file", getFile: async () => new File([content], name)
          });
          const interrupted = {
            name: "interrupted", kind: "directory",
            async *values() {
              yield file("before.txt", "read before the failure");
              throw new DOMException("Synthetic read failure", "NotReadableError");
            }
          };
          const root = {
            name: "sample", kind: "directory",
            async *values() {
              yield interrupted;
              yield file("sibling.txt", "read after the failure");
            }
          };
          window.showDirectoryPicker = async () => root;
        }""")
        page.locator("#open").click()
        page.locator("#apply:enabled").wait_for(state="attached")
        page.locator("#generate").click()
        page.locator("#save:enabled").wait_for()
        assert page.locator("article h2").all_text_contents() == [
            "interrupted/before.txt", "sibling.txt"
        ]
        assert page.locator("#status").inner_text() == "2 archivos de texto · Omitidos: 1"
        with page.expect_download() as downloaded:
            page.locator("#save").click()
        output = Path(downloaded.value.path()).read_text(encoding="utf-8")
        assert "interrupted/before.txt\nread before the failure" in output
        assert "sibling.txt\nread after the failure" in output


def test_mcp_reader_preserves_literal_global_names(tmp_path):
    pytest.importorskip("mcp")
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def prepare_reader():
        params = StdioServerParameters(command=sys.executable, args=[str(ROOT / "mcp_server.py")])
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(
                    "prepare_reader",
                    {"exclude": ["archive, old.txt", "cache"],
                     "exclude_paths": ["a/one, path.txt"]},
                )
                assert not result.isError
                return result.content[0].text

    repo = tmp_path / "example"
    (repo / "a").mkdir(parents=True)
    (repo / "b").mkdir()
    for path in [
        "a/archive, old.txt", "b/archive, old.txt", "a/one, path.txt",
        "a/archive", "a/old.txt", "a/cache", "b/one, path.txt",
    ]:
        (repo / path).write_text(path, encoding="utf-8")
    url = asyncio.run(prepare_reader())
    with reader_browser() as browser:
        page = browser.new_page()
        page.goto(url)
        page.locator("#picker").set_input_files(repo)
        page.locator("#apply:enabled").wait_for(state="attached")
        page.locator("#generate").click()
        page.locator("#save:enabled").wait_for()
        assert page.locator("article h2").all_text_contents() == [
            "a/archive", "a/old.txt", "b/one, path.txt"
        ]
        page.locator("#open-tree").click()
        page.get_by_role("button", name="Expandir a", exact=True).click()
        page.get_by_role("checkbox", name="Excluir a/archive, old.txt", exact=True).uncheck()
        page.locator("#apply").click()
        page.locator("#apply:enabled").wait_for(state="attached")
        page.locator("#generate").click()
        page.locator("#save:enabled").wait_for()
        assert page.locator("article h2").all_text_contents() == [
            "a/archive", "a/archive, old.txt", "a/old.txt", "b/one, path.txt"
        ]
