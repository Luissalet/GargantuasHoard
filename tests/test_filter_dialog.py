import asyncio
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]


def test_pattern_help_and_live_tree(tmp_path):
    files = ["src/logs/z-run.csv", "src/logs/z-keep.csv", "src/logs/keep.txt", "manual.txt"]
    files.extend(f"src/logs/a{i}.txt" for i in range(110))
    for path in files:
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(path)
    with sync_playwright() as pw:
        edge = Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
        browser = pw.chromium.launch(executable_path=str(edge) if edge.exists() else None)
        p = browser.new_page(viewport={"width":1200, "height":800}, has_touch=True)
        p.goto((ROOT / "index.html").as_uri())
        p.locator("#picker").set_input_files(tmp_path)
        p.locator("#generate:enabled").wait_for()
        p.locator("#open-tree").click()
        rules = p.locator("#rules")
        examples = p.locator("#rule-examples")
        tip = p.get_by_role("tooltip")
        initial = rules.input_value()
        assert examples.bounding_box()["y"] >= rules.bounding_box()["y"] + rules.bounding_box()["height"]
        examples.get_by_text("informe*", exact=True).hover()
        assert "asterisco" in tip.inner_text()
        examples.get_by_text("run_?.txt", exact=True).focus()
        assert "un solo carácter" in tip.inner_text()
        p.keyboard.press("Escape")
        assert tip.count() == 0 and p.get_by_role("dialog").is_visible()
        examples.get_by_text("*.log", exact=True).tap()
        assert "salida.log" in tip.inner_text() and rules.input_value() == initial

        def box(path):
            return p.get_by_role("checkbox", name="Excluir " + path, exact=True)

        box("manual.txt").check()
        rules.fill("*.csv\n!z-keep.csv")
        assert box("src").evaluate("box=>box.indeterminate")
        p.get_by_role("button", name="Expandir src", exact=True).click()
        assert box("src/logs").evaluate("box=>box.indeterminate")
        p.get_by_role("button", name="Expandir src/logs", exact=True).click()
        assert box("src/logs/z-run.csv").is_checked()
        p.get_by_label("Solo excluidos").check()
        assert box("src/logs/z-run.csv").is_checked() and box("src/logs/z-keep.csv").count() == 0
        rules.fill("z-keep*")
        assert box("src/logs/z-run.csv").count() == 0 and box("src/logs/z-keep.csv").is_checked()
        rules.fill("")
        assert box("src").count() == 0 and box("manual.txt").is_checked()
        p.get_by_label("Solo excluidos").uncheck()
        assert not box("src").evaluate("box=>box.indeterminate")
        browser.close()


def test_ranked_exclusions_are_visible_and_reversible(tmp_path):
    repo = tmp_path / "example"
    logs = repo / "logs"
    logs.mkdir(parents=True)
    for i in range(110):
        (logs / f"part{i}.txt").write_text("x")
    (logs / "z-large.txt").write_text("line\n" * 800)
    (repo / "keep.txt").write_text("ok")
    with sync_playwright() as pw:
        edge = Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
        browser = pw.chromium.launch(executable_path=str(edge) if edge.exists() else None)
        p = browser.new_page(viewport={"width": 1200, "height": 800})
        p.goto((ROOT / "index.html").as_uri())
        p.locator("#picker").set_input_files(repo)
        rank = p.get_by_role("button", name="Excluir del recorrido logs/z-large.txt", exact=True)
        rank.click()
        assert rank.count() == 0
        p.get_by_role("button", name="Exclusiones", exact=True).click()
        dialog = p.get_by_role("dialog")
        assert dialog.evaluate("d => d.matches(':modal') && d.clientHeight > innerHeight * .8")
        check = p.get_by_role("checkbox", name="Excluir logs/z-large.txt", exact=True)
        assert check.is_checked()
        assert check.evaluate("box => { const r=box.getBoundingClientRect(), t=document.querySelector('#tree').getBoundingClientRect(); return r.top >= t.top && r.bottom <= t.bottom; }")
        p.get_by_label("Solo excluidos").check()
        assert p.get_by_role("checkbox", name="Excluir keep.txt").count() == 0
        check.click()
        check.wait_for(state="hidden")
        p.keyboard.press("Escape")
        rank.wait_for()
        p.get_by_role("button", name="Excluir del recorrido logs", exact=True).click()
        p.locator("#open-tree").click()
        folder = p.get_by_role("checkbox", name="Excluir logs", exact=True)
        assert folder.is_checked()
        child = p.get_by_role("checkbox", name="Excluir logs/part0.txt", exact=True)
        assert child.is_checked() and child.is_disabled()
        folder.click()
        p.locator("#apply").click()
        p.locator("#generate:enabled").wait_for()
        assert rank.is_visible()
        browser.close()


def test_patterns_match_in_mcp_browser_and_export(tmp_path):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    paths = ["informe_a.log", "out/informe_b.csv", "informe/child.md", "out/keep.log",
             "logs/x.txt", "logs/sub/y.txt", "logs/keep.txt", "logs/sub/b.png", "leaf/a1.md",
             "leaf/a12.md", "#literal.txt", "anchored", "leaf/anchored"]
    for path in paths:
        file = tmp_path / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("test " + path)
    rules = [r"informe\*", r"logs\**\*.txt", "!logs/keep.txt", "a?.md", "/anchored"]
    expected = {"out/keep.log", "logs/keep.txt", "logs/sub/b.png", "leaf/a12.md", "leaf/anchored"}

    async def tools():
        params = StdioServerParameters(command=sys.executable, args=[str(ROOT / "mcp_server.py")])
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            options = {"exclude": ["#literal.txt"], "exclude_patterns": rules}
            response = await session.call_tool("estimate_repository", {"root": str(tmp_path), **options})
            assert not response.isError
            files = json.loads(response.content[0].text)["top_files"]["by_lines"]
            assert {item["path"] for item in files} == expected
            link = await session.call_tool("prepare_reader", options)
            assert not link.isError
            return link.content[0].text

    url = asyncio.run(tools())
    with sync_playwright() as pw:
        edge = Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
        browser = pw.chromium.launch(executable_path=str(edge) if edge.exists() else None)
        p = browser.new_page(viewport={"width":390, "height":720})
        p.goto(url)
        p.locator("#picker").set_input_files(tmp_path)
        p.locator("#generate:enabled").wait_for()
        assert set(p.locator("#topFiles strong").all_text_contents()) == expected
        p.locator("#open-tree").click()
        assert p.get_by_role("checkbox",name="Excluir informe_a.log", exact=True).is_checked()
        assert p.get_by_role("dialog").evaluate("d => d.scrollWidth <= d.clientWidth + 1")
        p.locator("#rules").fill("informe*")
        p.locator("#apply").click()
        p.locator("#generate").click()
        p.locator("#save:enabled").wait_for()
        assert set(p.locator("article h2").all_text_contents()) == {s for s in paths if "informe" not in s}
        with p.expect_download() as downloaded:
            p.locator("#save").click()
        assert "informe" not in Path(downloaded.value.path()).read_text(encoding="utf-8")
        browser.close()
