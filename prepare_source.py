"""Extract and validate the VietAI source archive during Render's build."""
from __future__ import annotations

import zipfile
from pathlib import Path

archive_path = Path("VietAI_deploy_source.zip")
if not archive_path.is_file():
    raise FileNotFoundError("VietAI_deploy_source.zip is missing from the repository.")

with zipfile.ZipFile(archive_path) as source_zip:
    bad_file = source_zip.testzip()
    if bad_file is not None:
        raise zipfile.BadZipFile(f"Source archive CRC check failed: {bad_file}")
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

print(f"Extracted and patched verified VietAI source ({archive_path.stat().st_size} bytes).")
