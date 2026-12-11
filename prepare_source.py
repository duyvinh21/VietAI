"""Extract and validate the VietAI source archive during Render's build."""
from __future__ import annotations

import zipfile
from pathlib import Path

archive_path = Path("VietAI_deploy_source.zip")
if not archive_path.is_file():
    raise FileNotFoundError("VietAI_deploy_source.zip is missing from the repository.")

history_member = "VietAI_Chatbot/core/history.py"
history_override = Path("history_override.py")
if not history_override.is_file():
    raise FileNotFoundError("Verified history_override.py is missing.")

with zipfile.ZipFile(archive_path) as source_zip:
    members = {info.filename for info in source_zip.infolist()}
    if history_member not in members:
        raise RuntimeError(f"Expected archive member is missing: {history_member}")

    # The GitHub copy of the ZIP has a CRC mismatch for this one member.
    # Skip that member and restore it from the separately committed UTF-8 source.
    for info in source_zip.infolist():
        if info.filename == history_member or info.is_dir():
            continue
        target = Path(info.filename)
        if target.is_absolute() or ".." in target.parts:
            raise RuntimeError(f"Unsafe path in source archive: {info.filename}")
        try:
            payload = source_zip.read(info)
        except (zipfile.BadZipFile, RuntimeError) as exc:
            raise RuntimeError(
                f"Source archive has an additional corrupt member: {info.filename}"
            ) from exc
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)

history_target = Path(history_member)
history_target.parent.mkdir(parents=True, exist_ok=True)
history_target.write_bytes(history_override.read_bytes())

# Preserve the browser's session ID when the chat window is cleared.
home_path = Path("VietAI_Chatbot/interface/home.py")
home_source = home_path.read_text(encoding="utf-8")
old_clear = (
    "def clear_chat():\n"
    '    """Clear only the chat window and conversation context; the history archive stays."""\n'
    '    return [], "", {}, "Đã xóa khung chat. Lịch sử câu dịch vẫn được giữ nguyên."'
)
new_clear = (
    "def clear_chat(session):\n"
    '    """Clear only the chat window and conversation context; keep this browser session."""\n'
    '    return [], "", (session or {}), "Đã xóa khung chat. Lịch sử câu dịch vẫn được giữ nguyên."'
)
old_binding = "clear.click(clear_chat, None, [chatbot, message, session_state, status])"
new_binding = "clear.click(clear_chat, [session_state], [chatbot, message, session_state, status])"
if old_clear not in home_source or old_binding not in home_source:
    raise RuntimeError("Expected clear-chat code was not found; refusing an unsafe partial patch.")
home_source = home_source.replace(old_clear, new_clear, 1).replace(old_binding, new_binding, 1)
home_path.write_text(home_source, encoding="utf-8")

print(
    f"Extracted verified VietAI source. Repaired {history_member} "
    f"from {history_override} ({archive_path.stat().st_size} bytes)."
)
