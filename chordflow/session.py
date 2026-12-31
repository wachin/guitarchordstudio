"""Automatic document-session storage for ChordFlow.

Open tabs are remembered across runs. Dirty or untitled tabs get a backup;
clean saved tabs are reopened from disk. This follows Notepad++'s automatic
session/backup model without a recovery confirmation dialog.
"""

from __future__ import annotations

import contextlib
import json
import os
import tempfile
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

from guitarchordstudio_paths import app_data_dir


DEFAULT_SESSION_INTERVAL_MS = 7_000
SESSION_FORMAT = "guitarchordstudio-chordflow-session"
SESSION_VERSION = 1
SESSION_MANIFEST = "session.json"


@dataclass(frozen=True, slots=True)
class SessionRecord:
    path: Path | None
    text: str
    encoding: str
    line_ending: str
    modified: bool
    pinned: bool = False
    disk_mtime_ns: int | None = None
    disk_size: int | None = None


@dataclass(frozen=True, slots=True)
class SessionEntry:
    path: Path | None
    text: str | None
    encoding: str
    line_ending: str
    modified: bool
    pinned: bool = False
    disk_mtime_ns: int | None = None
    disk_size: int | None = None


@dataclass(frozen=True, slots=True)
class SessionSnapshot:
    entries: tuple[SessionEntry, ...]
    current_index: int


class SessionManager:
    def __init__(self, directory: str | Path | None = None):
        self.directory = (
            Path(directory)
            if directory is not None
            else default_session_directory()
        )

    @property
    def manifest_path(self) -> Path:
        return self.directory / SESSION_MANIFEST

    def save(
        self,
        records: Sequence[SessionRecord],
        current_index: int = 0,
    ) -> Path:
        self.directory.mkdir(parents=True, exist_ok=True)
        entries: list[dict[str, Any]] = []
        backup_names: list[str] = []
        for record in records:
            backup_name: str | None = None
            if record.modified or record.path is None:
                backup_name = f"backup-{uuid.uuid4().hex}.txt"
                _write_text_atomic(self.directory / backup_name, record.text)
                backup_names.append(backup_name)
            entries.append(
                {
                    "path": (
                        str(Path(record.path).expanduser().resolve(strict=False))
                        if record.path is not None
                        else None
                    ),
                    "encoding": record.encoding,
                    "line_ending": record.line_ending,
                    "modified": bool(record.modified),
                    "pinned": bool(record.pinned),
                    "disk_mtime_ns": record.disk_mtime_ns,
                    "disk_size": record.disk_size,
                    "backup": backup_name,
                }
            )
        payload = {
            "format": SESSION_FORMAT,
            "version": SESSION_VERSION,
            "current_index": max(0, int(current_index)),
            "entries": entries,
        }
        _write_text_atomic(
            self.manifest_path,
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        )
        for old_backup in self.directory.glob("backup-*.txt"):
            if old_backup.name not in backup_names:
                with contextlib.suppress(OSError):
                    old_backup.unlink()
        return self.manifest_path

    def load(self) -> SessionSnapshot:
        try:
            payload = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            return SessionSnapshot(entries=(), current_index=0)
        if (
            not isinstance(payload, dict)
            or payload.get("format") != SESSION_FORMAT
            or payload.get("version") != SESSION_VERSION
            or not isinstance(payload.get("entries"), list)
        ):
            return SessionSnapshot(entries=(), current_index=0)
        entries: list[SessionEntry] = []
        for raw in payload["entries"]:
            if not isinstance(raw, dict):
                continue
            path_value = raw.get("path")
            path = Path(path_value) if path_value else None
            text: str | None = None
            backup = raw.get("backup")
            if isinstance(backup, str) and backup:
                with contextlib.suppress(OSError, UnicodeError):
                    text = (self.directory / Path(backup).name).read_text(
                        encoding="utf-8"
                    )
            entries.append(
                SessionEntry(
                    path=path,
                    text=text,
                    encoding=str(raw.get("encoding") or "utf-8"),
                    line_ending=str(raw.get("line_ending") or "Unix (LF)"),
                    modified=bool(raw.get("modified")),
                    pinned=bool(raw.get("pinned")),
                    disk_mtime_ns=_optional_int(raw.get("disk_mtime_ns")),
                    disk_size=_optional_int(raw.get("disk_size")),
                )
            )
        try:
            index = max(0, int(payload.get("current_index", 0)))
        except (TypeError, ValueError):
            index = 0
        return SessionSnapshot(entries=tuple(entries), current_index=index)

    def clear(self) -> None:
        with contextlib.suppress(OSError):
            self.manifest_path.unlink()
        for backup in self.directory.glob("backup-*.txt"):
            with contextlib.suppress(OSError):
                backup.unlink()


def default_session_directory() -> Path:
    return app_data_dir("chordflow") / "session"


def _optional_int(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _write_text_atomic(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temp_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent
    )
    temp = Path(temp_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
        _sync_directory(path.parent)
    except Exception:
        with contextlib.suppress(FileNotFoundError):
            temp.unlink()
        raise


def _sync_directory(path: Path) -> None:
    if os.name != "posix":
        return
    try:
        descriptor = os.open(path, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


__all__ = [
    "DEFAULT_SESSION_INTERVAL_MS",
    "SessionEntry",
    "SessionManager",
    "SessionRecord",
    "SessionSnapshot",
    "default_session_directory",
]
