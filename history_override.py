"""Persistent translation history (JSON metadata + one mp3 file per Vietnamese sentence)."""
from __future__ import annotations

import base64
import binascii
import json
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from core import config
from core.parsing import clean_vietnamese, fold_text
from core.tts import audio_filename


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def new_item(source: str, vietnamese: str, translation: str = "",
             source_lang: str = "", target_lang: str = "", audio: str = "",
             notes: str = "") -> dict:
    return {
        "id": uuid.uuid4().hex[:12],
        "created_at": _now(),
        "source": source,
        "source_lang": source_lang,
        "target_lang": target_lang,
        "translation": translation or vietnamese,
        "vietnamese": vietnamese,
        "audio": audio,
        "notes": notes,
    }


def filter_items(items: list[dict], query: str) -> list[dict]:
    """Accent-insensitive search over source, translation and Vietnamese text."""
    needle = fold_text(query).strip()
    if not needle:
        return list(items)
    return [
        it for it in items
        if needle in fold_text(" ".join(
            str(it.get(k, "")) for k in ("source", "translation", "vietnamese")
        ))
    ]


class HistoryStore:
    """Thread-safe store. Every change is read-modify-write on the JSON file."""

    def __init__(self, path: Path | None = None, audio_dir: Path | None = None):
        self.path = Path(path or config.HISTORY_FILE)
        self.audio_dir = Path(audio_dir or config.AUDIO_DIR)
        self._lock = threading.RLock()

    def _read(self) -> list[dict]:
        try:
            if not self.path.exists():
                return []
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []
        if not isinstance(data, list):
            return []
        return [
            it for it in data
            if isinstance(it, dict) and isinstance(it.get("source"), str)
            and isinstance(it.get("vietnamese"), str)
        ]

    def _write(self, items: list[dict]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)

    def all(self) -> list[dict]:
        with self._lock:
            return self._read()

    def add(self, item: dict) -> list[dict]:
        with self._lock:
            items = self._read() + [item]
            self._write(items)
            return items

    def update(self, item_id: str, **fields) -> list[dict]:
        with self._lock:
            items = self._read()
            for it in items:
                if it.get("id") == item_id:
                    it.update(fields)
            self._write(items)
            return items

    def delete(self, ids) -> list[dict]:
        ids = set(ids)
        with self._lock:
            items = self._read()
            kept = [it for it in items if it.get("id") not in ids]
            if len(kept) != len(items):
                self._write(kept)
            return kept

    def clear(self) -> list[dict]:
        with self._lock:
            self._write([])
            return []

    def migrate(self) -> bool:
        """Upgrade old files in place. Returns True if the file was changed."""
        with self._lock:
            if not self.path.exists():
                return False
            items = self._read()
            changed = False
            for it in items:
                if not it.get("id"):
                    it["id"] = uuid.uuid4().hex[:12]
                    changed = True
                for key, default in (("created_at", ""), ("source_lang", ""),
                                     ("target_lang", ""), ("audio", ""), ("notes", "")):
                    if key not in it:
                        it[key] = default
                        changed = True
                original = it["vietnamese"]
                cleaned = clean_vietnamese(original)
                legacy_audio = it["audio"].startswith("data:")
                if cleaned and cleaned != original:
                    extra = original.replace(cleaned, "", 1).strip(" \n\t()[]")
                    it["notes"] = it.get("notes") or extra
                    it["translation"] = cleaned
                    it["vietnamese"] = cleaned
                    it["audio"] = ""
                    changed = True
                elif legacy_audio:
                    it["audio"] = self._save_legacy_audio(cleaned or original, it["audio"])
                    changed = True
                if "translation" not in it or not it["translation"]:
                    it["translation"] = it["vietnamese"]
                    changed = True
            if changed:
                backup = self.path.with_name("translation_history.pre-v4.json")
                if not backup.exists():
                    try:
                        backup.write_bytes(self.path.read_bytes())
                    except OSError:
                        pass
                self._write(items)
            return changed

    def _save_legacy_audio(self, text: str, data_uri: str) -> str:
        try:
            payload = data_uri.split(",", 1)[1]
            raw = base64.b64decode(payload, validate=False)
            if len(raw) < 200:
                return ""
            name = audio_filename(text)
            self.audio_dir.mkdir(parents=True, exist_ok=True)
            target = self.audio_dir / name
            if not target.exists():
                tmp = target.with_suffix(".tmp")
                tmp.write_bytes(raw)
                os.replace(tmp, target)
            return name
        except (IndexError, binascii.Error, OSError):
            return ""
