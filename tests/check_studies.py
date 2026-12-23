from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from functools import partial
from playwright.sync_api import sync_playwright
from os import getenv

with ThreadingHTTPServer(
    ("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory="web")
) as http:
    Thread(target=http.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=getenv("CHROME_BIN"))
        for size in (390, 1280):
            page = b.new_page(viewport={"width": size, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            for name in ("recheck", "bell"):
                page.goto(
                    f"http://127.0.0.1:{http.server_port}/{name}.html",
                    wait_until="networkidle",
                )
                assert not errors, errors
                print(
                    name,
                    size,
                    page.evaluate("document.documentElement.scrollWidth"),
                    flush=True,
                )
                assert page.evaluate("document.documentElement.scrollWidth") <= size
                if size == 1280:
                    page.screenshot(
                        path="docs/" + name + ".jpg", quality=83, full_page=True
                    )
                if name == "bell":
                    assert page.locator("#fleet button").count() == 17
                    page.locator("#fleet button").nth(4).click()
                    page.select_option("#budget", "288")
                    assert page.inner_text("#sent") == "362"
                    page.click("#reset")
                    assert page.inner_text("#sent") == "203"
                    button = "#save"
                else:
                    assert page.locator("#queue button").count() == 216
                    page.click("#truth")
                    assert page.inner_text("#label")
                    page.select_option("#target", "0")
                    assert page.inner_text("#rate") == "5.49%"
                    page.select_option("#model", "Logistic")
                    page.select_option("#target", "10")
                    assert page.locator("#queue button").count() == 192
                    button = "#download"
                with page.expect_download():
                    page.click(button)
                assert not errors, errors
        b.close()
    http.shutdown()
