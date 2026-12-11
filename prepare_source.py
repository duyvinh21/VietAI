"""Rebuild and extract the app source from the public text chunks."""
from __future__ import annotations

import base64
import io
import zipfile
from pathlib import Path

parts = [
    (Path("source_parts") / f"part{i:02d}.txt").read_text(encoding="ascii").strip()
    for i in range(1, 9)
]

def open_verified(encoded: str):
    archive = base64.b64decode(encoded, validate=True)
    with zipfile.ZipFile(io.BytesIO(archive)) as source_zip:
        bad_file = source_zip.testzip()
        if bad_file is not None:
            raise zipfile.BadZipFile(f"CRC check failed: {bad_file}")
    return archive

encoded = "".join(parts)
try:
    archive = open_verified(encoded)
except Exception as original_error:
    # One source chunk was copied with one extra character. Recover only this
    # known single-character insertion by testing the possible removals in part 5.
    if len(parts[4]) != 5001:
        raise original_error
    archive = None
    chunk = parts[4]
    for index in range(len(chunk)):
        repaired = parts.copy()
        repaired[4] = chunk[:index] + chunk[index + 1:]
        try:
            archive = open_verified("".join(repaired))
            print(f"Recovered one extra character in source chunk 5 at offset {index}.")
            break
        except Exception:
            continue
    if archive is None:
        raise RuntimeError("Could not reconstruct a valid VietAI source archive.") from original_error

with zipfile.ZipFile(io.BytesIO(archive)) as source_zip:
    source_zip.extractall(".")
print(f"Extracted verified VietAI source ({len(archive)} bytes).")
