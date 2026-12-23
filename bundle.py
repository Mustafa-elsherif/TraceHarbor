"""Build a portable Python MCP application from an explicit allowlist."""
from pathlib import Path
import hashlib
import tempfile
import zipapp

ROOT=Path(__file__).resolve().parent
BUNDLE=ROOT/'TraceHarbor.pyz'
with tempfile.TemporaryDirectory() as tmp:
    dest=Path(tmp)
    for name in ('server.py','pipeline.py','investigate.py','LICENSE','requirements.txt'):
        (dest/name).write_bytes((ROOT/name).read_bytes())
    (dest/'__main__.py').write_text('from server import mcp\nmcp.run(transport="stdio")\n')
    zipapp.create_archive(dest,target=BUNDLE,compressed=True)
digest=hashlib.sha256(BUNDLE.read_bytes()).hexdigest()
(ROOT/'TraceHarbor.pyz.sha256').write_text(f'{digest}  TraceHarbor.pyz\n')
