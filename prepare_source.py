"""Rebuild, verify and extract the VietAI application source during Render build."""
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
    # The fifth text chunk was copied with one additional character.
    # Find the one removal that restores the exact, CRC-valid ZIP archive.
    if len(parts[4]) != 5001:
        raise original_error
    archive = None
    chunk = parts[4]
    for index in range(len(chunk)):
        repaired = parts.copy()
        repaired[4] = chunk[:index] + chunk[index + 1:]
        try:
            archive = open_verified("".join(repaired))
            print(f"Recovered extra character in source chunk 5 at offset {index}.")
            break
        except Exception:
            continue
    if archive is None:
        raise RuntimeError("Could not reconstruct a valid VietAI source archive.") from original_error

with zipfile.ZipFile(io.BytesIO(archive)) as source_zip:
    source_zip.extractall(".")

# Preserve the browser's session ID when the chat window is cleared.
home_path = Path("VietAI_Chatbot/interface/home.py")
home_source = home_path.read_text(encoding="utf-8")
old_clear = """def clear_chat():
    \"\"\"Clear only the chat window and conversation context; the history archive stays.\"\"\"
    return [], \"\", {}, \"Đã xóa khung chat. Lịch sử câu dịch vẫn được giữ nguyên.\""""
new_clear = """def clear_chat(session):
    \"\"\"Clear only the chat window and conversation context; keep this browser session.\"\"\"
    return [], \"\", (session or {}), \"Đã xóa khung chat. Lịch sử câu dịch vẫn được giữ nguyên.\""""
old_binding = "clear.click(clear_chat, None, [chatbot, message, session_state, status])"
new_binding = "clear.click(clear_chat, [session_state], [chatbot, message, session_state, status])"
if old_clear not in home_source or old_binding not in home_source:
    raise RuntimeError("Expected clear-chat code was not found; refusing an unsafe partial patch.")
home_source = home_source.replace(old_clear, new_clear, 1).replace(old_binding, new_binding, 1)
home_path.write_text(home_source, encoding="utf-8")

print(f"Extracted and patched verified VietAI source ({len(archive)} bytes).")
