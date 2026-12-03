import asyncio
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]


def test_large_selection_is_sampled_before_generation(tmp_path):
    repo = tmp_path / "example"
    logs = repo / "logs"
    logs.mkdir(parents=True)
    (logs / "batch.txt").write_bytes(b"record\r\n" * 250_000)
    compact = ("Áb🐾" * 230_000 + "\r\nEND").encode()
    (repo / "minified.txt").write_bytes(compact)
    (repo / "unicode.txt").write_bytes(("línea🐾\r\n" * 12_000).encode("utf-16"))
    with sync_playwright() as pw:
        edge = Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
        browser = pw.chromium.launch(executable_path=str(edge) if edge.exists() else None)
        page = browser.new_page(viewport={"width": 1000, "height": 700})
        page.add_init_script("""const read = Blob.prototype.arrayBuffer;
          window.bytesRead = window.maxRead = 0;
          Blob.prototype.arrayBuffer = function() {
            window.bytesRead += this.size;
            window.maxRead = Math.max(window.maxRead,this.size);
            return read.call(this);
          };""")
        page.goto((ROOT / "index.html").as_uri())
        page.locator("#picker").set_input_files(repo)
        page.locator("#generate:enabled").wait_for()
        assert page.evaluate("window.bytesRead") <= 3 * 12 * 1024
        assert page.locator("#paper").inner_text() == ""
        assert page.locator("#play").is_disabled()
        assert page.locator("#topFiles strong").first.inner_text() == "logs/batch.txt"
        assert page.locator("#topDirs strong").first.inner_text() == "logs"
        before = page.locator("#totals").inner_text()
        page.get_by_role("button", name="Excluir del recorrido logs", exact=True).click()
        assert before != page.locator("#totals").inner_text()
        page.locator("#sort").select_option("rows")
        assert "logs/batch.txt" not in page.locator("#topFiles strong").all_text_contents()
        assert page.evaluate("window.bytesRead") <= 3 * 12 * 1024
        page.locator("#generate").click()
        page.locator("#next:enabled").wait_for()
        assert page.evaluate("window.maxRead") <= 65536
        assert page.locator("#paper").evaluate("paper => paper.textContent.length") < 100_000
        assert page.locator("#route").inner_text() == "minified.txt"
        old = page.locator("#range").inner_text()
        page.locator("#next").click()
        page.wait_for_function("document.querySelector('#prev').disabled === false")
        assert old != page.locator("#range").inner_text()
        # Inspect the final screen, including the last partial block.
        page.evaluate("async () => { page=pageCount()-1; await displayPage(); }")
        assert page.locator("#route").inner_text() == "unicode.txt"
        with page.expect_download() as downloaded:
            page.locator("#save").click()
        output = Path(downloaded.value.path()).read_bytes()
        assert output == (b"minified.txt\n" + compact + b"\n\nunicode.txt\n" +
                          ("línea🐾\r\n" * 12_000).encode() + b"\n\n")
        page.locator("#review").click()
        assert page.locator("#paper").inner_text() == ""
        browser.close()


def test_mcp_estimate_ranks_filtered_repository(tmp_path):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "rows.txt").write_bytes(b"a\n" * 30_000)
    (tmp_path / "packed.txt").write_bytes(b"x" * 250_000)
    (tmp_path / "private.txt").write_text("skip")

    async def run():
        params = StdioServerParameters(command=sys.executable, args=[str(ROOT / "mcp_server.py")])
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool("estimate_repository", {
                "root": str(tmp_path), "exclude_paths": ["private.txt"], "columns": 5,
                "rows_per_screen": 15, "seconds_per_screen": 2.5})
            assert not result.isError
            return json.loads(result.content[0].text)

    info = asyncio.run(run())
    assert info["files"] == 2 and info["estimated_screens"] > 6000
    assert info["estimated_duration_seconds"] == (info["estimated_screens"] - 1) * 2.5
    assert info["top_files"]["by_lines"][0]["path"] == "src/rows.txt"
    assert info["top_files"]["by_rows"][0]["path"] == "packed.txt"
    assert info["top_folders"]["by_lines"][0]["path"] == "src"
