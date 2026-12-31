"""Automatic document-session storage for ChordPages.

The session remembers every open tab. Dirty documents (including untitled tabs)
get a plain-text backup file; clean saved documents are reloaded from disk on
the next launch. This mirrors Notepad++'s "remember last session" behaviour
without a recovery confirmation dialog.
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
SESSION_FORMAT = "guitarchordstudio-chordpages-session"
SESSION_VERSION = 1
SESSION_MANIFEST = "session.json"


@dataclass(frozen=True, slots=True)
class SessionRecord:
    """One tab to write into the session manifest."""

    path: Path | None
    text: str
    encoding: str
    newline: str
    file_type: str
    modified: bool
    pinned: bool = False
    disk_mtime_ns: int | None = None
    disk_size: int | None = None


@dataclass(frozen=True, slots=True)
class SessionEntry:
    """One tab read back from the session manifest."""

    path: Path | None
    text: str | None
    encoding: str
    newline: str
    file_type: str
    modified: bool
    pinned: bool = False
    disk_mtime_ns: int | None = None
    disk_size: int | None = None


@dataclass(frozen=True, slots=True)
class SessionSnapshot:
    """All tabs and the active-tab index from the last session."""

    entries: tuple[SessionEntry, ...]
    current_index: int


class SessionManager:
    """Persist and restore the open tabs of ChordPages."""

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
        """Write a session manifest and backups for dirty/new documents."""
        self.directory.mkdir(parents=True, exist_ok=True)
        entries: list[dict[str, Any]] = []
        backup_names: list[str] = []

        for record in records:
            backup_name: str | None = None
            if record.modified or record.path is None:
                backup_name = f"backup-{uuid.uuid4().hex}.txt"
                backup_path = self.directory / backup_name
                _write_text_atomic(backup_path, record.text)
                backup_names.append(backup_name)
            path_text = (
                str(Path(record.path).expanduser().resolve(strict=False))
                if record.path is not None
                else None
            )
            entries.append(
                {
                    "path": path_text,
                    "encoding": record.encoding,
                    "newline": record.newline,
                    "file_type": record.file_type,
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
        manifest = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
        _write_text_atomic(self.manifest_path, manifest)

        for old_backup in self.directory.glob("backup-*.txt"):
            if old_backup.name not in backup_names:
                with contextlib.suppress(OSError):
                    old_backup.unlink()
        return self.manifest_path

    def load(self) -> SessionSnapshot:
        """Load the last session; return an empty session if none is valid."""
        try:
            payload = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            return SessionSnapshot(entries=(), current_index=0)

        if not isinstance(payload, dict):
            return SessionSnapshot(entries=(), current_index=0)
        if (
            payload.get("format") != SESSION_FORMAT
            or payload.get("version") != SESSION_VERSION
        ):
            return SessionSnapshot(entries=(), current_index=0)
        raw_entries = payload.get("entries")
        if not isinstance(raw_entries, list):
            return SessionSnapshot(entries=(), current_index=0)

        entries: list[SessionEntry] = []
        for raw in raw_entries:
            if not isinstance(raw, dict):
                continue
            path_value = raw.get("path")
            path = Path(path_value) if path_value else None
            backup_name = raw.get("backup")
            text: str | None = None
            if isinstance(backup_name, str) and backup_name:
                backup_path = self.directory / Path(backup_name).name
                with contextlib.suppress(OSError, UnicodeError):
                    text = backup_path.read_text(encoding="utf-8")
            entries.append(
                SessionEntry(
                    path=path,
                    text=text,
                    encoding=str(raw.get("encoding") or "utf-8"),
                    newline=str(raw.get("newline") or "\n"),
                    file_type=str(raw.get("file_type") or "text"),
                    modified=bool(raw.get("modified")),
                    pinned=bool(raw.get("pinned")),
                    disk_mtime_ns=_optional_int(raw.get("disk_mtime_ns")),
                    disk_size=_optional_int(raw.get("disk_size")),
                )
            )

        try:
            current_index = max(0, int(payload.get("current_index", 0)))
        except (TypeError, ValueError):
            current_index = 0
        return SessionSnapshot(entries=tuple(entries), current_index=current_index)

    def clear(self) -> None:
        """Remove the manifest and all generated backups."""
        with contextlib.suppress(OSError):
            self.manifest_path.unlink()
        for backup in self.directory.glob("backup-*.txt"):
            with contextlib.suppress(OSError):
                backup.unlink()


def default_session_directory() -> Path:
    """Return the platform-specific ChordPages session directory."""
    return app_data_dir("chordpages") / "session"


def _write_text_atomic(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    file_descriptor, temp_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=path.parent,
    )
    temp_path = Path(temp_name)
    try:
        with os.fdopen(file_descriptor, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, path)
        _sync_directory(path.parent)
    except Exception:
        with contextlib.suppress(FileNotFoundError):
            temp_path.unlink()
        raise


def _sync_directory(path: Path) -> None:
    if os.name != "posix":
        return
    try:
        directory_descriptor = os.open(path, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(directory_descriptor)
    finally:
        os.close(directory_descriptor)


def _optional_int(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


__all__ = [
    "DEFAULT_SESSION_INTERVAL_MS",
    "SessionEntry",
    "SessionManager",
    "SessionRecord",
    "SessionSnapshot",
    "default_session_directory",
]
