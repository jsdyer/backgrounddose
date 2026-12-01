"""Exercise the published search and a saved result at the project subpath."""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import shutil
import tempfile
import threading
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SLUG = "backgrounddose"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    screenshots = ROOT / "browser-checks"
    screenshots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as api:
        shutil.copytree(ROOT / "dist", Path(tmp) / SLUG)
        server = ThreadingHTTPServer(
            ("127.0.0.1", 0), partial(QuietHandler, directory=tmp)
        )
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = api.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        try:
            for width in (1280, 390):
                page = browser.new_page(viewport={"width": width, "height": 844})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                base = f"http://127.0.0.1:{server.server_port}/{SLUG}/"
                page.goto(base)
                page.screenshot(path=str(screenshots / f"{width}.png"))
                expect(page.locator("#summary")).to_contain_text("Dartmouth")
                expect(page.locator("#table")).to_contain_text("25,863")
                page.select_option("#a", "regional-whitehorse")
                page.select_option("#b", "regional-yellowknife")
                page.select_option("#year", "2026")
                page.get_by_role("button", name="Compare readings").click()
                expect(page.locator("#summary")).to_contain_text("Yellowknife")
                expect(page.locator("#table")).to_contain_text("No published value")
                page.reload()
                expect(page.locator("#a")).to_have_value("regional-whitehorse")
                page.select_option("#measure", "0")
                page.get_by_role("button", name="Compare readings").click()
                expect(page.locator("#table")).to_contain_text("Below detection")
                page.get_by_role("link", name="Monthly background radiation in Victoria and Nanaimo").click()
                expect(page.locator("h1")).to_contain_text("Victoria and Nanaimo")
                expect(page.locator("table")).to_contain_text("December")
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= window.innerWidth"
                )
                assert not errors, errors
                page.close()
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()
