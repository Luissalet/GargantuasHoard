import re
from io import BytesIO
from pathlib import Path

from playwright.sync_api import sync_playwright
from PIL import Image, ImageChops


def test_capture_sequence(tmp_path):
    repo = tmp_path / "example"
    repo.mkdir()
    (repo / ".github").mkdir()
    (repo / ".github" / "hidden.yml").write_text("ignored")
    (repo / "first.txt").write_text("\n".join(f"row {i}" for i in range(63)))
    (repo / "last.txt").write_text("wrapped " * 120 + "\nEND")
    (repo / "binary").write_bytes(b"\0\xff")
    with sync_playwright() as pw:
        edge = Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
        browser = pw.chromium.launch(executable_path=str(edge) if edge.exists() else None)
        page = browser.new_page(viewport={"width": 900, "height": 640})
        page.goto((Path(__file__).resolve().parents[1] / "index.html").as_uri())
        page.locator("#picker").set_input_files(repo)
        page.wait_for_selector("#play:enabled")
        assert page.locator("article h2").all_text_contents() == ["first.txt", "last.txt"]
        assert "Omitidos: 1" in page.locator("#status").inner_text()
        page.clock.install()
        page.locator("#play").click()
        page.clock.pause_at(page.evaluate("new Date(Date.now() + 50).toISOString()"))
        first = page.locator("#range").inner_text()
        def capture():
            return page.locator("#clip").screenshot()
        before = capture()
        page.clock.run_for(1800)
        assert first == page.locator("#range").inner_text()
        page.clock.run_for(200)
        def label():
            return [int(n) for n in re.findall(r"\d+", page.locator("#range").inner_text())]
        number, pages, start, end = label()
        assert number == 2 and int(first.split("–")[-1]) - start + 1 == 5
        # Inspect actual pixels, including whitespace, rather than only the counter.
        old, new = (Image.open(BytesIO(img)).convert("RGB") for img in (before, capture()))
        offset = (start - 1) * 24
        assert ImageChops.difference(old.crop((0, offset, old.width, offset + 120)),
                                     new.crop((0, 0, new.width, 120))).getbbox() is None
        while number < pages:
            page.clock.run_for(2000)
            number, pages, next_start, next_end = label()
            assert next_start == end - 4
            end = next_end
        assert page.locator("#play").inner_text() == "Iniciar recorrido"
        assert page.locator("#next").is_disabled()
        assert page.locator("#paper pre").last.inner_text().rstrip("\u200b").endswith("END")
        with page.expect_download() as downloaded:
            page.locator("#save").click()
        output = Path(downloaded.value.path()).read_text(encoding="utf-8")
        assert output.startswith("first.txt\nrow 0") and output.endswith("END\n\n")
        page.locator("summary").click()
        page.locator("#rules").fill("first.txt")
        page.locator("#apply").click()
        page.wait_for_selector("#apply:enabled")
        assert "first.txt" not in page.locator("article h2").all_text_contents()
        browser.close()


def test_portable_demo_plays_its_own_sources():
    root = Path(__file__).resolve().parents[1]
    with sync_playwright() as pw:
        edge = Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
        browser = pw.chromium.launch(executable_path=str(edge) if edge.exists() else None)
        page = browser.new_page(viewport={"width": 900, "height": 640}, offline=True)
        page.clock.install(time="2026-01-01T10:00:00Z")
        page.clock.pause_at("2026-01-01T10:01:00Z")
        page.goto((root / "demo" / "Gargantua.html").as_uri())
        page.wait_for_function("document.querySelector('#play').textContent === 'Pausar'")
        paths = page.locator("article h2").all_text_contents()
        assert {"Gargantua.cmd", "index.html", "server.py", "tests/test_reader.py"} <= set(paths)
        assert "demo/Gargantua.html" not in paths
        for item, content in zip(paths, page.locator("article pre").all_text_contents(), strict=True):
            assert content == (root / item).read_text(encoding="utf-8-sig") + "\u200b"

        def page_range():
            return list(map(int, re.findall(r"\d+", page.locator("#range").inner_text())))

        first = page_range()
        assert first[0] == 1
        page.clock.run_for(1999)
        assert page_range() == first
        page.clock.run_for(1)
        second = page_range()
        assert second[0] == 2 and second[2] == first[3] - 4
        page.clock.run_for(2000 * (second[1] - 2))
        assert page.locator("#next").is_disabled()
        assert page.locator("#play").inner_text() == "Iniciar recorrido"
        browser.close()
