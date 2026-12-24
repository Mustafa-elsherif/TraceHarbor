"""Create a self-contained, hash-restricted static desk for disconnected classrooms."""

from pathlib import Path
import base64
import hashlib
import json


def package(source):
    template = (source / "recheck.html").read_text()
    payload = json.dumps(
        json.loads((source / "recheck.json").read_text()),
        allow_nan=False,
        separators=(",", ":"),
    ).replace("<", r"\u003c")
    module = (source / "desk.mjs").read_text()
    assert module.startswith("import {evaluate} from './review.mjs'")
    script = (source / "review.mjs").read_text() + "\n" + module.split("\n", 1)[1]
    target = "await (await fetch('recheck.json')).json()"
    assert script.count(target) == 1
    script = script.replace(target, payload)
    digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    template = template.replace(
        "default-src 'self'",
        f"default-src 'none'; script-src 'sha256-{digest}'; connect-src 'none'",
    )
    template = template.replace(
        'href="./"', 'href="https://mustafa-elsherif.github.io/TraceHarbor/"'
    )
    template = template.replace(
        '<a href="recheck-offline.html" download>Offline copy ↓</a>', ""
    )
    font = base64.b64encode((source / "newsreader.woff2").read_bytes()).decode()
    terms = (source / "newsreader-LICENSE.txt").read_text()
    template = template.replace(
        "url(newsreader.woff2)", f"url(data:font/woff2;base64,{font})"
    ).replace("connect-src \x27none\x27", "font-src data:; connect-src \x27none\x27")
    template = template.replace("</html>", f"<!-- {terms} -->\n</html>")
    return template.replace(
        '<script type="module" src="desk.mjs"></script>',
        f'<script type="module">{script}</script>',
    )


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1] / "web"
    (root / "recheck-offline.html").write_bytes(package(root).encode())
