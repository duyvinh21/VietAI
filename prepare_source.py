"""Rebuild and extract the application source from public text chunks during Render build."""
from __future__ import annotations

import base64
import io
import zipfile
from pathlib import Path

PARTS = [Path("source_parts") / f"part{i:02d}.txt" for i in range(1, 9)]
encoded = "".join(path.read_text(encoding="ascii").strip() for path in PARTS)
archive = base64.b64decode(encoded, validate=True)
with zipfile.ZipFile(io.BytesIO(archive)) as source_zip:
    source_zip.extractall(".")
print(f"Extracted VietAI source ({len(archive)} bytes).")
