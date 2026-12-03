import re
from math import ceil
import pytest
from io import BytesIO
from pathlib import Path

from playwright.sync_api import sync_playwright
from PIL import Image, ImageChops


@pytest.mark.parametrize("native", [False, True])
def test_exclusion_explorer(tmp_path, native):
    repo = tmp_path / "example"
    files = ["a/shared.txt", "a/keep.txt", "b/shared.txt", "cache/nested/inside.txt",
             "b/cache/private.txt", "root, copy.txt"]
    for path in files:
        target = repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(path)
    with sync_playwright() as pw:
        edge = Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
        browser = pw.chromium.launch(executable_path=str(edge) if edge.exists() else None)
        page = browser.new_page()
        entry = Path(__file__).resolve().parents[1] / "index.html"
        url = entry.as_uri()
        if native:
            url = "http://localhost/reader"
            page.route(url, lambda route: route.fulfill(path=entry, content_type="text/html; charset=utf-8"))
        page.goto(url + "#exclude=cache&exclude_path=root%2C+copy.txt")
        if native:
            page.evaluate("""async paths => {
              const store = await navigator.storage.getDirectory();
              const root = await store.getDirectoryHandle("example", {create:true});
              for (const path of paths) {
                let dir = root;
                const parts = path.split("/");
                const name = parts.pop();
                for (const part of parts) dir = await dir.getDirectoryHandle(part, {create:true});
                const file = await dir.getFileHandle(name, {create:true});
                const writer = await file.createWritable();
                await writer.write(path);
                await writer.close();
              }
              window.showDirectoryPicker = options => {
                if (options.startIn === root) {
                  window.reopenedAtBase = true;
                  throw new DOMException("Cancelled", "AbortError");
                }
                return Promise.resolve(root);
              };
            }""", files)
            page.get_by_role("button", name="Elegir carpeta base…").click()
        else:
            page.evaluate("window.showDirectoryPicker = undefined")
            with page.expect_file_chooser() as chooser:
                page.get_by_role("button", name="Elegir carpeta base…").click()
            chooser.value.set_files(repo)
        page.locator("#apply:enabled").wait_for(state="attached")
        page.locator("#generate").click()
        page.locator("#save:enabled").wait_for()
        assert page.locator("#repo").inner_text() == "Carpeta base · example"
        if native:
            page.get_by_role("button", name="Cambiar carpeta base…").click()
            assert page.evaluate("window.reopenedAtBase")
            assert page.locator("#repo").inner_text() == "Carpeta base · example"
        page.locator("#open-tree").click()
        def box(path):
            if not page.locator("#tree-dialog").is_visible():
                page.locator("#open-tree").click()
            return page.get_by_role("checkbox", name="Excluir " + path, exact=True)
        def expand(path):
            page.get_by_role("button", name="Expandir " + path, exact=True).click()
        def apply():
            page.locator("#apply").click()
            page.locator("#apply:enabled").wait_for(state="attached")
            page.locator("#generate").click()
            page.locator("#save:enabled").wait_for()
        paths = page.locator("article h2")
        assert sorted(paths.all_text_contents()) == ["a/keep.txt", "a/shared.txt", "b/shared.txt"]
        assert box("root, copy.txt").is_checked() and box("cache").is_checked()
        expand("a")
        box("a/shared.txt").check()
        assert box("a").evaluate("box => box.indeterminate")
        box("root, copy.txt").uncheck()
        box("cache").uncheck()
        expand("cache")
        expand("cache/nested")
        box("cache/nested/inside.txt").wait_for()
        apply()
        assert sorted(paths.all_text_contents()) == ["a/keep.txt", "b/shared.txt", "cache/nested/inside.txt", "root, copy.txt"]
        box("a").check()
        apply()
        with page.expect_download() as downloaded:
            page.locator("#save").click()
        text = Path(downloaded.value.path()).read_text(encoding="utf-8")
        assert "a/keep.txt" not in text and "b/shared.txt" in text
        box("a").uncheck()
        expand("a")
        assert box("a/shared.txt").is_checked()
        box("a/shared.txt").uncheck()
        page.locator("#rules").fill("cache, shared.txt")
        apply()
        assert sorted(paths.all_text_contents()) == ["a/keep.txt", "cache/nested/inside.txt", "root, copy.txt"]
        another = tmp_path / "another"
        another.mkdir()
        (another / "cache").write_text("excluded by name again")
        (another / "visible.txt").write_text("ok")
        page.locator("#picker").set_input_files(another)
        page.wait_for_function("document.querySelector('#repo').textContent === 'Carpeta base · another' && !document.querySelector('#apply').disabled")
        page.locator("#generate").click()
        page.locator("#save:enabled").wait_for()
        assert paths.all_text_contents() == ["visible.txt"] and box("cache").is_checked()
        browser.close()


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
        page.locator("#generate").click()
        page.wait_for_selector("#play:enabled")
        assert page.locator("article h2").all_text_contents() == ["first.txt", "last.txt"]
        assert "Omitidos: 1" in page.locator("#status").inner_text()
        page.clock.install(time="2026-01-01T10:00:00Z")
        page.clock.pause_at("2026-01-01T10:01:00Z")
        page.locator("#play").click()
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
        page.locator("#open-tree").click()
        page.locator("#rules").fill("first.txt")
        page.locator("#apply").click()
        page.wait_for_selector("#apply:enabled", state="attached")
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
        page.locator("#generate").click()
        page.locator("#play").click()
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


@pytest.mark.parametrize("large", [False, True])
def test_playback_countdown_and_speed_changes(tmp_path, large):
    repo = tmp_path / "example"
    repo.mkdir()
    (repo / "data.txt").write_bytes(b"row\n" * 100)
    if large:
        (repo / "extra.txt").write_bytes(b"1234567890\n" * 100_000)
    with sync_playwright() as pw:
        edge = Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
        browser = pw.chromium.launch(executable_path=str(edge) if edge.exists() else None)
        p = browser.new_page(viewport={"width": 1500, "height": 700})
        p.clock.install(time="2026-01-01T10:00:00Z")
        p.clock.pause_at("2026-01-01T10:01:00Z")
        p.goto((Path(__file__).resolve().parents[1] / "index.html").as_uri() + "#seconds_per_screen=4")
        assert p.locator("#seconds").input_value() == "4"
        p.locator("#picker").set_input_files(repo)
        p.locator("#generate:enabled").wait_for()

        def seconds():
            digits = p.locator("#eta").inner_text().split(" · ")[1].split(":")
            value = 0
            for digit in digits:
                value = value * 60 + int(digit)
            return value

        estimate = seconds()
        p.locator("#seconds").fill("8")
        assert seconds() == 2 * estimate
        p.locator("#generate").click()
        p.locator("#play:enabled").wait_for()
        total = seconds()
        p.locator("#play").click()
        p.clock.run_for(2000)
        assert seconds() == total - 2
        p.locator("#play").click()
        p.clock.run_for(5000)
        assert seconds() == total - 2
        p.locator("#play").click()
        p.locator("#seconds").fill("3.5")
        p.locator("#seconds").press("Enter")
        p.clock.run_for(1499)
        assert p.locator("#range").inner_text().startswith("Pantalla 1/")
        p.clock.run_for(1)
        p.locator("#prev:enabled").wait_for()
        assert p.locator("#range").inner_text().startswith("Pantalla 2/")
        p.locator("#prev").click()
        p.locator("#prev:disabled").wait_for()
        assert seconds() == ceil((total // 8) * 3.5)
        if not large:
            p.locator("#play").click()
            p.clock.run_for((total // 8) * 3500)
            assert seconds() == 0 and p.locator("#next").is_disabled()
            p.goto((Path(__file__).resolve().parents[1] / "index.html").as_uri())
            p.reload()
            assert p.locator("#seconds").input_value() == "3.5"
        browser.close()
