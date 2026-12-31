"""Automatic Notepad++-style session persistence."""

from __future__ import annotations

import json
from pathlib import Path

from chordpages.session import SESSION_FORMAT, SessionManager, SessionRecord


def test_session_round_trips_clean_dirty_and_untitled_tabs(tmp_path):
    manager = SessionManager(tmp_path / "session")
    clean = tmp_path / "clean.pro"
    dirty = tmp_path / "dirty.pro"
    clean.write_text("clean", encoding="utf-8")
    dirty.write_text("disk", encoding="utf-8")
    manager.save(
        [
            SessionRecord(clean, "clean", "utf-8", "\n", "chordpro", False),
            SessionRecord(dirty, "dirty unsaved", "utf-8", "\r\n", "chordpro", True),
            SessionRecord(None, "untitled unsaved", "utf-8", "\n", "text", True),
        ],
        current_index=2,
    )

    snapshot = manager.load()

    assert snapshot.current_index == 2
    assert len(snapshot.entries) == 3
    assert snapshot.entries[0].text is None
    assert snapshot.entries[0].modified is False
    assert snapshot.entries[1].path == dirty.resolve(strict=False)
    assert snapshot.entries[1].text == "dirty unsaved"
    assert snapshot.entries[1].modified is True
    assert snapshot.entries[2].path is None
    assert snapshot.entries[2].text == "untitled unsaved"
    assert snapshot.entries[2].modified is True


def test_session_manifest_uses_expected_format_and_cleans_old_backups(tmp_path):
    manager = SessionManager(tmp_path / "session")
    manager.save([SessionRecord(None, "first", "utf-8", "\n", "text", True)])
    first_backups = list((tmp_path / "session").glob("backup-*.txt"))
    assert len(first_backups) == 1
    payload = json.loads(manager.manifest_path.read_text(encoding="utf-8"))
    assert payload["format"] == SESSION_FORMAT
    assert payload["version"] == 1

    manager.save([SessionRecord(None, "second", "utf-8", "\n", "text", True)])

    backups = list((tmp_path / "session").glob("backup-*.txt"))
    assert len(backups) == 1
    assert backups[0] != first_backups[0]
    assert not first_backups[0].exists()
    assert manager.load().entries[0].text == "second"


def test_invalid_session_manifest_is_ignored(tmp_path):
    manager = SessionManager(tmp_path / "session")
    manager.directory.mkdir(parents=True)
    manager.manifest_path.write_text("not json", encoding="utf-8")

    assert manager.load().entries == ()
