# AI Agent Guide — Notepad++-Inspired Editor Features for PyQt6

This guide explains how to add, to a PyQt6 text editor, the session, file
workflow, tab-menu and command-line features that GuitarChordStudio adapted
from **Notepad++ v8.9.9.1**.

These are selected improvements, not a port or a reconstruction of the whole
program. The host application already existed; Notepad++ inspired the features
listed here. Most of the 13-action tab context menu is documented separately in
[the Ksnip guide](../ksnip/AI_AGENT_GUIDE_tab_context_menu.md). This guide
covers the additional tab-menu actions and the session/file mechanics.

The reference source is
[Notepad++ v8.9.9.1](https://github.com/notepad-plus-plus/notepad-plus-plus/releases/tag/v8.9.9.1).
Notepad++ is GPLv3 (with published clarifications and exceptions). Its source
was used as a behavioral reference only. All Python code and UI text in this
guide are an independent PyQt6 adaptation; do not copy Notepad++ source,
resources, menu identifiers or translated strings into your application.

> The local `8vo/notepad-plus-plus` study tree is ignored by this repository and
> is not required at runtime. The links below point to the released tag.

---

## 1. Feature map and source references

| Area | Notepad++ v8.9.9.1 reference | Behavior to implement |
|---|---|---|
| Session and periodic backups | [`Buffer.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/ScintillaComponent/Buffer.cpp#L1249) — snapshot/backup algorithm and `FileManager::backupCurrentBuffer()`; [`NppIO.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/NppIO.cpp#L2494) — `loadSession()`; [`Parameters.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/Parameters.cpp#L4832) — `writeSession()` | Remember clean, modified and untitled tabs; write periodic backups; restore without a recovery dialog |
| Backup schedule and mode | [`Parameters.h`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/Parameters.h#L870) — `isSnapshotMode()`; [`Parameters.h`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/Parameters.h#L872) — 7 000 ms default; [`Notepad_plus.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/Notepad_plus.cpp#L8978) — `launchDocumentBackupTask()` / `backupDocument()` | Snapshot mode is enabled by default, lasts 7 s between saves, and is disabled by `-nosession` |
| External edits and Reload | [`Buffer.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/ScintillaComponent/Buffer.cpp#L436) — `checkFileState()`; [`Notepad_plus.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/Notepad_plus.cpp#L2650) — `doReloadOrNot()`; [`NppIO.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/NppIO.cpp#L2427) — `fileReload()` | Detect a file changed by another program, prompt, and reload on request |
| Encoding and line endings | [`NppCommands.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/NppCommands.cpp#L2974) — EOL conversion (`IDM_FORMAT_TODOS`, `IDM_FORMAT_TOUNIX`, `IDM_FORMAT_TOMAC`); [`NppCommands.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/NppCommands.cpp#L3203) — encoding conversion (`IDM_FORMAT_CONV2_*`) | Change codec/EOL for the current document; write the chosen form on save |
| Save a Copy As | [`NppIO.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/NppIO.cpp#L1994) — `fileSaveAs(..., isSaveCopy)`; [`Buffer.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/ScintillaComponent/Buffer.cpp#L1794) — copy returns without changing the buffer path | Save a copy without changing the current path, tab name or recent files |
| Pin/Unpin and Close All Unchanged | [`NppNotification.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/NppNotification.cpp#L1128) — default tab menu; [`NppNotification.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/NppNotification.cpp#L890) — `TCN_TABPINNED`; [`NppIO.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/NppIO.cpp#L1547) — `fileCloseAllUnchanged()` | Pin state, "Pin tab"/"Unpin tab", and closing tabs that have no unsaved changes |
| Recent files | [`lastRecentFileList.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/lastRecentFileList.cpp#L160) — `LastRecentFileList::add()`; [`Parameters.h`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/Parameters.h#L1834) — default limit 10; [`NppConstants.h`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/MISC/Common/NppConstants.h#L339) — maximum 30 | Configurable, deduplicated recent-file menu with filename/full-path display |
| Command line | [`winmain.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/winmain.cpp#L342) — flags; [`winmain.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/winmain.cpp#L756) — `-n`/`-c`; [`Notepad_plus.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/Notepad_plus.cpp#L7102) — startup handling | Qt equivalents of `-nosession`, `-ro`, `-n` and `-c` |

Other useful Notepad++ references are
[`menuCmdID.h`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/menuCmdID.h),
[`Notepad_plus.rc`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/Notepad_plus.rc),
[`NppBigSwitch.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/NppBigSwitch.cpp),
[`Notepad_plus.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/Notepad_plus.cpp#L6588),
and
[`tabContextMenu_example.xml`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/tabContextMenu_example.xml).

Features that are **not** part of this adaptation include Notepad++ multi-view
documents, workspaces, projects, macros, plugins, user-defined languages,
custom session files, bookmark/fold persistence, per-tab read-only persistence
(`userReadOnly`), `-p`/`-x`/`-y` flags, and the "Restore Recent Closed
File"/"Open All Recent Files" menu entries.

---

## 2. Data model and shared helpers

### 2.1 Document state

Keep the editor widget and its metadata together. Never infer the file path or
dirty state from the tab label.

```python
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PyQt6.QtWidgets import QPlainTextEdit


@dataclass(slots=True)
class Document:
    editor: QPlainTextEdit
    path: Path | None = None
    encoding: str = "utf-8"
    newline: str = "\n"
    dirty: bool = False
    pinned: bool = False
    disk_mtime_ns: int | None = None
    disk_size: int | None = None
```

`QTextEdit` exposes the same document, cursor and modification APIs; substitute
it when your editor uses rich text or page widgets.

Store documents in a dictionary keyed by the editor widget:

```python
self._documents: dict[QPlainTextEdit, Document] = {}
```

This avoids index drift when tabs are moved, closed or restored. The tab index
is only the UI position; the document object is the stable identity.

### 2.2 Helpers shared by every feature

```python
import contextlib
import os
import tempfile
from pathlib import Path

from PyQt6.QtCore import QStandardPaths


def normalize_path(path: str | Path) -> Path:
    return Path(path).expanduser().resolve(strict=False)


def disk_signature(path: Path | None) -> tuple[int | None, int | None]:
    """Return a cheap identity for the file currently on disk."""
    if path is None:
        return None, None
    try:
        stat = path.stat()
    except OSError:
        return None, None
    return stat.st_mtime_ns, stat.st_size


def atomic_write_text(path: Path, text: str) -> None:
    """Write UTF-8 text through a temporary file in the same directory."""
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temp_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=path.parent,
    )
    temp_path = Path(temp_name)
    try:
        with os.fdopen(
            descriptor, "w", encoding="utf-8", newline="\n"
        ) as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, path)
    except Exception:
        with contextlib.suppress(FileNotFoundError):
            temp_path.unlink()
        raise


def session_directory() -> Path:
    data_dir = Path(
        QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppDataLocation
        )
    )
    return data_dir / "session"
```

Use the platform user-data directory, never the application installation
directory. The user must be able to write there without administrator rights.
Call `session_directory()` only after `organizationName` and `applicationName`
are set, otherwise Qt may return a generic directory. If the application
already has a path helper (this repository uses
`guitarchordstudio_paths.app_data_dir`), pass that directory explicitly.

### 2.3 Invariants

The following invariants prevent most subtle backup bugs:

1. A saved document with no unsaved edits is **clean** and needs no backup
   content. A clean document is reopened from disk.
2. A modified document and every untitled document get a backup file.
3. A file is identified by its normalized absolute path. The same file opened
   twice must not create two independent backup chains.
4. The session manifest is written **after** the backups it points to.
5. Synthetic text changes (opening, reloading, restoring) must not trigger a
   session save or mark the document dirty.
6. A successful save, a successful reload and an "unchanged" restore clear the
   dirty flag only when the editor content really matches the saved state.
7. Use `st_mtime_ns` plus `st_size`. Checking only a second-resolution
   timestamp can miss two edits in the same second.
8. Do not trust a backup path read from JSON. Resolve it with
   `Path(name).name` and read only inside the session directory.

---

## 3. Automatic session restore and periodic backups

### 3.1 What Notepad++ does

The long comment at the top of
[`FileManager::backupCurrentBuffer()`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/ScintillaComponent/Buffer.cpp#L1249)
describes the original model:

1. A dirty saved file writes a backup named from its file name and a creation
   timestamp.
2. An untitled document writes a backup of its temporary content.
3. A clean buffer deletes its backup.
4. Before switching tabs or closing, Notepad++ synchronizes the affected
   backup.
5. On the next launch, a backup is loaded and the document is marked modified.
6. If the original file's last-modified timestamp differs from the recorded
   timestamp, Notepad++ asks whether to reload the external file.

The default timer is `_snapshotBackupTiming = 7000` ms in
[`Parameters.h`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/Parameters.h#L872).
The background loop in
[`Notepad_plus::backupDocument()`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/Notepad_plus.cpp#L8986)
clamps it to at least one second. Snapshot mode is active only when all three
conditions hold:

```cpp
_isSnapshotMode && _rememberLastSession && !_isCmdlineNosessionActivated
```

See [`Parameters.h`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/Parameters.h#L870).
This is why `-nosession` is not just "skip loading the previous tabs"; it also
disables automatic snapshots.

The session XML stores, among other things, the file name, backup path,
original file timestamp, encoding, read-only state and `tabPinned` flag. See
[`NppParameters::loadSession()`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/Parameters.cpp#L3199)
and
[`writeSession()`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/Parameters.cpp#L4832).
Notepad++ also keeps the previous session file as a corruption fallback.

### 3.2 Adaptation contract

The PyQt6 adaptation keeps the same user-visible contract:

- clean saved tabs reopen from disk;
- dirty saved tabs restore their backup content and remain dirty;
- untitled tabs restore their backup content and remain untitled;
- tab order, active tab, pin state, encoding and line endings are preserved;
- no "recover previous session?" question is shown; restoration is automatic
  when session mode is enabled;
- a **dirty saved tab restored from a backup** whose file changed externally
  while the session was closed still produces the normal "File changed on disk"
  question described in §4; clean tabs reopen the current disk contents without
  a question;
- `--nosession` disables both restoring and writing the session.

An empty untitled tab may be skipped, as Notepad++ does when saving a session.
This avoids restoring a meaningless blank tab.

### 3.3 Session data model and manager

> **Reference model, not a drop-in patch for this repository.** The schema
> below is a normalized starting point for a new editor (`tabs`, literal
> newline characters, one `SessionTab` class). ChordFlow and ChordPages already
> have their own manifests and APIs: both use `entries`, they have separate
> `SESSION_FORMAT` values, and ChordFlow stores line-ending labels such as
> `"Unix (LF)"` while ChordPages stores literal `\n`. ChordFlow also names its
> field `line_ending`, uses `selected_line_ending()` in the dialog and calls
> `write_file()` with display labels; this guide normalizes those to `newline`,
> `selected_newline()` and `write_text_file()`. Keep an existing editor's
> manifest version, field names and method names when extending it, and map
> them to this model rather than overwriting them.

```python
import contextlib
import json
import os
import tempfile
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence


SESSION_FORMAT = "example-editor-session"
SESSION_VERSION = 1
DEFAULT_SESSION_INTERVAL_MS = 7_000
SESSION_MANIFEST = "session.json"


@dataclass(frozen=True, slots=True)
class SessionTab:
    path: Path | None
    text: str | None
    encoding: str = "utf-8"
    newline: str = "\n"
    modified: bool = False
    pinned: bool = False
    disk_mtime_ns: int | None = None
    disk_size: int | None = None


@dataclass(frozen=True, slots=True)
class SessionSnapshot:
    tabs: tuple[SessionTab, ...]
    current_index: int


class SessionManager:
    """Store a manifest plus one UTF-8 backup per dirty/untitled tab."""

    def __init__(self, directory: Path | None = None):
        self.directory = (
            Path(directory) if directory is not None else session_directory()
        )

    @property
    def manifest_path(self) -> Path:
        return self.directory / SESSION_MANIFEST

    def save(
        self,
        tabs: Sequence[SessionTab],
        current_index: int = 0,
    ) -> Path:
        self.directory.mkdir(parents=True, exist_ok=True)
        entries: list[dict[str, Any]] = []
        backup_names: list[str] = []

        for tab in tabs:
            backup_name: str | None = None
            needs_backup = tab.modified or tab.path is None
            if needs_backup and tab.text is not None:
                backup_name = f"backup-{uuid.uuid4().hex}.txt"
                atomic_write_text(self.directory / backup_name, tab.text)
                backup_names.append(backup_name)

            entries.append(
                {
                    "path": (
                        str(normalize_path(tab.path))
                        if tab.path is not None
                        else None
                    ),
                    "encoding": tab.encoding,
                    "newline": tab.newline,
                    "modified": bool(tab.modified),
                    "pinned": bool(tab.pinned),
                    "disk_mtime_ns": tab.disk_mtime_ns,
                    "disk_size": tab.disk_size,
                    "backup": backup_name,
                }
            )

        payload = {
            "format": SESSION_FORMAT,
            "version": SESSION_VERSION,
            "current_index": max(0, int(current_index)),
            "tabs": entries,
        }
        # Manifest last: every backup it references already exists.
        atomic_write_text(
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
            payload = json.loads(
                self.manifest_path.read_text(encoding="utf-8")
            )
        except (OSError, UnicodeError, json.JSONDecodeError):
            return SessionSnapshot((), 0)

        if (
            not isinstance(payload, dict)
            or payload.get("format") != SESSION_FORMAT
            or payload.get("version") != SESSION_VERSION
            or not isinstance(payload.get("tabs"), list)
        ):
            return SessionSnapshot((), 0)

        tabs: list[SessionTab] = []
        for raw in payload["tabs"]:
            if not isinstance(raw, dict):
                continue
            path_value = raw.get("path")
            if path_value is not None and not isinstance(path_value, str):
                continue
            path = Path(path_value) if path_value else None
            text: str | None = None
            backup_name = raw.get("backup")
            if isinstance(backup_name, str) and backup_name:
                backup_path = self.directory / Path(backup_name).name
                with contextlib.suppress(OSError, UnicodeError):
                    text = backup_path.read_text(encoding="utf-8")
            tabs.append(
                SessionTab(
                    path=path,
                    text=text,
                    encoding=str(raw.get("encoding") or "utf-8"),
                    newline=str(raw.get("newline") or "\n"),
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
        return SessionSnapshot(tuple(tabs), current_index)


def _optional_int(value: Any) -> int | None:
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None
```

### 3.4 Window integration

Create a single window-level timer and suspend saving during restoration:

```python
from PyQt6.QtCore import QTimer


self.session = SessionManager()
self._session_enabled = restore_session
self._restoring = False
self._session_change_pending = False

self._session_timer = QTimer(self)
self._session_timer.setInterval(DEFAULT_SESSION_INTERVAL_MS)
self._session_timer.timeout.connect(self._periodic_session_save)
self._session_timer.start()
```

Mark the session as needing a write on every structural or metadata change:
edits, tab open/close, active-tab changes, pin changes, encoding changes and
EOL changes.

```python
def _mark_session_changed(self) -> None:
    if not self._restoring and self._session_enabled:
        self._session_change_pending = True


def _periodic_session_save(self) -> None:
    if (
        self._session_enabled
        and not self._restoring
        and self._session_change_pending
    ):
        self._save_session()
```

Skip empty untitled tabs, but keep an empty **saved** file in the session:

```python
def _save_session(self) -> None:
    if not self._session_enabled or self._restoring:
        return

    records: list[SessionTab] = []
    current_index = 0
    for index in range(self.tabs.count()):
        editor = self.tabs.widget(index)
        document = self._documents.get(editor)
        if document is None:
            continue
        if document.path is None and not editor.toPlainText():
            continue
        if index == self.tabs.currentIndex():
            current_index = len(records)
        records.append(
            SessionTab(
                path=document.path,
                text=editor.toPlainText(),
                encoding=document.encoding,
                newline=document.newline,
                modified=document.dirty,
                pinned=document.pinned,
                # Use the signature captured when the editor last opened,
                # saved, reloaded or declined a reload. Restatting here could
                # hide an external change from the next startup.
                disk_mtime_ns=document.disk_mtime_ns,
                disk_size=document.disk_size,
            )
        )

    try:
        self.session.save(records, current_index)
    except OSError as error:
        self.statusBar().showMessage(
            self.tr("Could not save session: {error}").format(error=error)
        )
        return
    self._session_change_pending = False
```

Also flush the session in `closeEvent()` and accept the close without a
"save your changes?" question when snapshot mode is active. Notepad++ exits
with unsaved documents specifically because the backup will restore them.

```python
def closeEvent(self, event) -> None:
    if self._session_enabled:
        self._save_session()
    event.accept()
```

> **Implementation note.** ChordFlow and ChordPages currently use a
> single-shot 7 000 ms timer restarted by edits. That behaves as a debounce:
> a user who types continuously can postpone the backup indefinitely. The
> repeating timer above matches Notepad++'s periodic behavior more closely.
> If you keep a debounce, at least flush on close and tab switches, and do not
> describe it as a fixed seven-second backup clock.

### 3.5 Restoring without a recovery dialog

The restore loop must distinguish three cases:

1. **Clean saved tab:** no backup; reopen from disk.
2. **Dirty saved tab:** backup exists; restore its text and keep it dirty.
3. **Untitled tab:** backup exists and there is no file path; restore it as an
   untitled dirty tab.

The following `_restoring` guard is essential: without it, restoring each tab
would schedule another backup while the old session is still being read.

```python
from PyQt6.QtWidgets import QMessageBox


def _restore_session(self) -> None:
    snapshot = self.session.load()
    if not snapshot.tabs:
        return

    self._restoring = True
    try:
        initial = self.current_document()
        restored: dict[int, Document] = {}

        for entry_index, entry in enumerate(snapshot.tabs):
            path = entry.path
            text = entry.text
            encoding = entry.encoding
            newline = entry.newline
            modified = entry.modified if text is not None else False

            if text is not None and path is not None and path.is_file():
                current = disk_signature(path)
                stored = (entry.disk_mtime_ns, entry.disk_size)
                if (
                    entry.disk_mtime_ns is not None
                    and entry.disk_size is not None
                    and current != stored
                ):
                    # Only the file-changed case asks a question.
                    answer = QMessageBox.question(
                        self,
                        self.tr("File changed on disk"),
                        self.tr(
                            '"{name}" was modified by another program. '
                            "Reload the external version?"
                        ).format(name=path.name),
                        QMessageBox.StandardButton.Yes
                        | QMessageBox.StandardButton.No,
                        QMessageBox.StandardButton.No,
                    )
                    if answer == QMessageBox.StandardButton.Yes:
                        text = None
                elif text is not None:
                    try:
                        info = read_text_file(path)
                    except OSError:
                        pass
                    else:
                        if info.text == text:
                            # A stale dirty flag must not survive when the
                            # backup and the disk are byte-for-byte equivalent.
                            modified = False
                            encoding = info.encoding
                            newline = info.newline

            if text is None:
                if entry.modified:
                    name = (
                        path.name
                        if path is not None
                        else self.tr("Untitled")
                    )
                    self.statusBar().showMessage(
                        self.tr(
                            'Backup unavailable for "{name}"; reopening the '
                            "disk copy where possible."
                        ).format(name=name)
                    )
                if path is None or not path.is_file():
                    continue
                info = read_text_file(path)
                text = info.text
                encoding = info.encoding
                newline = info.newline
                modified = False

            document = self._add_document(
                text=text,
                path=path,
                encoding=encoding,
                newline=newline,
                modified=modified or (path is None),
                pinned=entry.pinned,
            )
            restored[entry_index] = document

        if restored:
            if (
                initial is not None
                and len(self._documents) > 1
                and not initial.dirty
                and not initial.editor.toPlainText()
            ):
                self._discard_document_without_prompt(initial)

            target = restored.get(snapshot.current_index)
            if target is None:
                target = restored[max(restored)]
            self.tabs.setCurrentWidget(target.editor)
    finally:
        self._restoring = False
        self._session_change_pending = False
```

The helper `_add_document()` must connect signals only after setting the
initial text:

```python
def _add_document(
    self,
    *,
    text: str,
    path: Path | None = None,
    encoding: str = "utf-8",
    newline: str = "\n",
    modified: bool = False,
    pinned: bool = False,
) -> Document:
    editor = QPlainTextEdit(self)
    document = Document(
        editor=editor,
        path=normalize_path(path) if path is not None else None,
        encoding=encoding,
        newline=newline,
        dirty=modified,
        pinned=pinned,
    )
    self._documents[editor] = document
    editor.setPlainText(text)
    editor.document().setModified(modified)
    if document.path is not None:
        document.disk_mtime_ns, document.disk_size = disk_signature(
            document.path
        )
    self.tabs.addTab(editor, self._tab_title(document))
    self._connect_document(document)
    return document
```

`_connect_document()` connects `textChanged` and
`document().modificationChanged` to state updates and to
`_mark_session_changed()`.

### 3.6 Pitfalls

- Do not ask a generic "recover previous session?" question. Restore
  automatically; only ask about an externally changed file.
- Do not store backup contents inline in the manifest if the editor can be
  large; one file per dirty tab keeps the manifest small and easy to inspect.
- Do not delete the old backup before the new manifest is safely written.
- Do not treat an untitled tab as clean just because the editor's
  `document().isModified()` is false after a synthetic reload. Keep `dirty` as
  explicit document state.
- If a backup referenced by the manifest is unreadable, do not silently claim
  the document is restored. Fall back to disk only when a file exists, and
  report the problem in the status bar.
- Only back up and restore the text and metadata your editor actually supports.
  A source editor often wants cursor position, fold state and bookmarks too;
  Notepad++ persists those. This adaptation intentionally keeps only the
  fields needed by a generic text editor unless you add more.

### 3.7 Session acceptance tests

- Round-trip clean, dirty saved and untitled tabs; verify order, active tab,
  encoding, newline and pin state.
- Confirm that only dirty/untitled tabs receive backup files.
- Save twice and verify old backups are removed and the manifest still loads.
- Corrupt the manifest and verify the application starts with an empty session
  instead of crashing.
- Restore a backup whose contents equal the disk and verify it becomes clean.
- Start with a dirty backup whose file was edited externally; test both "Yes"
  (reload external, clean) and "No" (restore backup, dirty).
- Verify `restore_session=False` neither restores nor writes a session.
- Verify closing the window flushes a pending backup.

---

## 4. Detecting external changes and Reload from Disk

### 4.1 What Notepad++ does

[`Buffer::checkFileState()`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/ScintillaComponent/Buffer.cpp#L436)
compares the buffer's recorded file timestamp with the file on disk. It also
tracks deletion and reappearance. When the state changes, it emits a buffer
notification.

[`Notepad_plus::doReloadOrNot()`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/Notepad_plus.cpp#L2650)
uses two different messages:

- a clean buffer asks simply whether to reload;
- a dirty buffer warns that reloading will lose the changes made in the editor.

[`Notepad_plus::fileReload()`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/NppIO.cpp#L2427)
passes the current dirty state into that decision.

The Qt adaptation uses a portable `stat()` poll instead of Windows file
notifications. A one-second poll is enough for ordinary editing; do not use
`QFileSystemWatcher` alone for replace-by-rename editors because atomic saves
can drop the watched path.

### 4.2 Adaptation contract

Track the signature after every open, save, reload and declined reload:

```python
document.disk_mtime_ns, document.disk_size = disk_signature(
    document.path
)
```

Poll only files that have a path. Compare both values. When they differ:

1. Ask whether to reload, with a stronger warning when the document is dirty.
2. If the answer is **Yes**, read the file, update the editor and metadata, and
   record the new signature.
3. If the answer is **No**, record the new signature so the same revision is
   not reported forever, and mark the document dirty because memory now
   differs from disk.
4. If the file is missing, skip the prompt for now; do not destroy the
   editor's contents. Handle deletion separately if your application supports
   it.

```python
from PyQt6.QtCore import QTimer


self._monitor_timer = QTimer(self)
self._monitor_timer.setInterval(1_000)
self._monitor_timer.timeout.connect(self._check_external_changes)
self._monitor_timer.start()


def _check_external_changes(self) -> None:
    if not self.isVisible():
        return

    for editor, document in list(self._documents.items()):
        path = document.path
        if path is None or not path.is_file():
            continue
        current = disk_signature(path)
        if current == (document.disk_mtime_ns, document.disk_size):
            continue

        if document.dirty:
            message = self.tr(
                '"{name}" was modified by another program. Reload it and '
                "lose the changes made in the editor?"
            ).format(name=path.name)
        else:
            message = self.tr(
                '"{name}" was modified by another program. Reload it?'
            ).format(name=path.name)

        answer = QMessageBox.question(
            self,
            self.tr("File changed on disk"),
            message,
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self._reload_document(editor, confirm=False)
        else:
            document.disk_mtime_ns, document.disk_size = current
            document.dirty = True
            self._refresh_tab_title(editor)
            self._mark_session_changed()
```

The explicit reload method is shared by the polling path, the startup restore
and the **File → Reload from Disk** action:

```python
def _reload_document(
    self,
    editor: QPlainTextEdit,
    *,
    confirm: bool,
) -> None:
    document = self._documents.get(editor)
    if document is None or document.path is None:
        return
    if not document.path.is_file():
        return
    if confirm and document.dirty:
        answer = QMessageBox.question(
            self,
            self.tr("Reload from Disk"),
            self.tr(
                "This file has been modified. Reload it and lose the "
                "changes made in the editor?"
            ),
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

    try:
        info = read_text_file(document.path)
    except OSError as error:
        QMessageBox.critical(
            self,
            self.tr("Reload Failed"),
            self.tr("Could not reload: {error}").format(error=error),
        )
        return

    self._restoring = True
    try:
        editor.setPlainText(info.text)
        editor.document().setModified(False)
    finally:
        self._restoring = False

    document.encoding = info.encoding
    document.newline = info.newline
    document.dirty = False
    self._set_disk_signature(document)
    self._refresh_tab_title(editor)
    self._mark_session_changed()
```

The **Reload from Disk** menu action calls `_reload_document(editor,
confirm=True)`. The external-change path has already asked its question, so it
calls with `confirm=False` to avoid a second dialog.

If your editor uses a wrapper around the actual text widget (pagination,
laid-out pages, rich text), reload through the wrapper's safe
"replace all content" method, not by assigning text to an internal widget
behind its back.

### 4.3 Startup interaction

The session restore in §3.5 is the startup version of this logic. A dirty
backup with a stale disk signature prompts once; a clean tab simply opens the
current disk contents. This is why the session records both the original
timestamp and the backup content.

### 4.4 Tests

- Clean document changed externally: the prompt appears; "Yes" reloads and
  clears dirty; "No" leaves the old text and marks it dirty.
- Dirty document changed externally: verify the stronger warning.
- After a declined reload, call the check twice: it must not prompt again until
  the file changes again.
- A reload updates encoding, line endings and the stored disk signature.
- The manual Reload action prompts only when the document is dirty.
- An externally changed dirty tab at startup follows the session path and
  prompts only when a backup was actually loaded.
- A disappearing file does not crash and does not erase unsaved contents.

---

## 5. Encoding, line endings, Save Encoding As and Save a Copy As

### 5.1 What Notepad++ does

Notepad++ separates three operations:

1. **Convert line endings** — `IDM_FORMAT_TODOS`, `IDM_FORMAT_TOUNIX`,
   `IDM_FORMAT_TOMAC`; see
   [`NppCommands.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/NppCommands.cpp#L2974).
2. **Convert encoding** — the `IDM_FORMAT_CONV2_*` family; see
   [`NppCommands.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/NppCommands.cpp#L3203).
3. **Save As** — writes the buffer to a path, optionally as a copy.

Conversion changes the buffer's encoding/line-ending mode; it does not itself
save the file. `Save a Copy As` is the `isSaveCopy` path of
[`fileSaveAs()`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/NppIO.cpp#L1994).
In
[`Buffer.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/ScintillaComponent/Buffer.cpp#L1794)
the save function returns early for a copy, before changing the buffer's file
name.

The **Save Encoding As...** command used by ChordFlow and ChordPages combines
the encoding/EOL choice with a Save As. This is a convenience of the
adaptation; Notepad++ exposes conversion and Save As separately.

### 5.2 Encoding and EOL metadata

Store Python codec names and literal newline characters on each document:

```python
ENCODING_OPTIONS = (
    ("UTF-8", "utf-8"),
    ("UTF-8 with BOM", "utf-8-sig"),
    ("UTF-16 LE", "utf-16-le"),
    ("UTF-16 BE", "utf-16-be"),
    ("UTF-16 LE with BOM", "utf-16-le-bom"),
    ("UTF-16 BE with BOM", "utf-16-be-bom"),
    ("ANSI (Windows-1252)", "cp1252"),
    ("ISO-8859-1", "iso-8859-1"),
)

NEWLINE_OPTIONS = (
    ("Windows (CRLF)", "\r\n"),
    ("Unix (LF)", "\n"),
    ("Macintosh (CR)", "\r"),
)
```

Read bytes, detect the BOM and encoding, and normalize the in-memory text to
`\n`. Save with `bytes`, not with a platform-translating text `open()`.

```python
import codecs

try:
    import chardet  # optional dependency
except ImportError:
    chardet = None


@dataclass(frozen=True, slots=True)
class TextInfo:
    text: str
    encoding: str
    newline: str


def decode_text(raw: bytes) -> tuple[str, str]:
    if raw.startswith(codecs.BOM_UTF8):
        return raw.decode("utf-8-sig"), "utf-8-sig"
    if raw.startswith(codecs.BOM_UTF16_LE):
        return (
            raw[len(codecs.BOM_UTF16_LE):].decode("utf-16-le"),
            "utf-16-le-bom",
        )
    if raw.startswith(codecs.BOM_UTF16_BE):
        return (
            raw[len(codecs.BOM_UTF16_BE):].decode("utf-16-be"),
            "utf-16-be-bom",
        )
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        pass
    if chardet is not None:
        result = chardet.detect(raw)
        detected = result.get("encoding")
        if detected and float(result.get("confidence") or 0.0) >= 0.5:
            try:
                return raw.decode(detected), detected
            except (LookupError, UnicodeDecodeError):
                pass
    for fallback in ("cp1252", "iso-8859-1"):
        try:
            return raw.decode(fallback), fallback
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace"), "utf-8"


def detect_newline(text: str) -> str:
    crlf = text.count("\r\n")
    without_crlf = text.replace("\r\n", "")
    cr = without_crlf.count("\r")
    lf = without_crlf.count("\n")
    if crlf > 0 and crlf >= cr and crlf >= lf:
        return "\r\n"
    if cr > lf and cr > 0:
        return "\r"
    return "\n"


def normalize_newlines(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def restore_newlines(text: str, newline: str) -> str:
    normalized = normalize_newlines(text)
    return normalized.replace("\n", newline)


def read_text_file(path: Path) -> TextInfo:
    raw = path.read_bytes()
    text, encoding = decode_text(raw)
    return TextInfo(
        text=normalize_newlines(text),
        encoding=encoding,
        newline=detect_newline(text),
    )


def write_text_file(
    path: Path,
    text: str,
    encoding: str,
    newline: str,
) -> None:
    normalized = restore_newlines(text, newline)
    if encoding == "utf-16-le-bom":
        data = codecs.BOM_UTF16_LE + normalized.encode(
            "utf-16-le", errors="replace"
        )
    elif encoding == "utf-16-be-bom":
        data = codecs.BOM_UTF16_BE + normalized.encode(
            "utf-16-be", errors="replace"
        )
    else:
        data = normalized.encode(encoding, errors="replace")
    path.write_bytes(data)
```

Notes for strict fidelity:

- `utf-16-le`, `utf-16-be`, `utf-16-le-bom` and `utf-16-be-bom` are this
  guide's explicit option identifiers. The last two are not Python codec
  names: `write_text_file()` prepends the correct BOM and encodes with the
  corresponding endianness. Notepad++ likewise distinguishes UTF-16 LE BOM and
  UTF-16 BE BOM. The current ChordFlow/ChordPages dialog offers six choices;
  add these two options when lossless UTF-16 BOM round-trips are required.
- `errors="replace"` avoids a crash when converting text to a legacy codec,
  but it silently converts unrepresentable characters to `?`. A stricter
  editor should catch `UnicodeEncodeError`, show an error, and leave the
  current file unchanged.
- "ANSI" in Notepad++ means the local Windows code page. This guide names
  `cp1252` explicitly so behavior does not vary silently by platform.
- UTF-8 with BOM is a different codec (`utf-8-sig`) from UTF-8 without BOM.
- `detect_newline()` uses the most frequent EOL in the decoded text. Notepad++
  examines the first line-ending state. For files with mixed endings, choose a
  rule explicitly; this example normalizes to the majority style.

### 5.3 Converting without rewriting the file

The encoding menu should update metadata and mark the document dirty. The file
on disk is rewritten only on the next Save / Save As / Save Encoding As:

```python
def set_document_encoding(self, encoding: str) -> None:
    document = self.current_document()
    document.encoding = encoding
    document.dirty = True
    self._refresh_tab_title(document.editor)
    self._mark_session_changed()
    self.statusBar().showMessage(
        self.tr("Encoding changed: {encoding}").format(encoding=encoding)
    )


def set_document_newline(self, newline: str) -> None:
    document = self.current_document()
    document.newline = newline
    document.dirty = True
    self._refresh_tab_title(document.editor)
    self._mark_session_changed()
    self.statusBar().showMessage(
        self.tr("Line endings changed: {newline}").format(
            newline=self._newline_label(newline)
        )
    )
```

### 5.4 Save Encoding As

Use a small dialog with two `QComboBox` widgets and an OK/Cancel button. Offer
the encodings and line endings from §5.2. Then ask for a destination path.

```python
from PyQt6.QtWidgets import QDialog, QFileDialog, QMessageBox


def save_document_with_encoding(self) -> None:
    document = self.current_document()
    dialog = SaveEncodingDialog(self)
    if dialog.exec() != QDialog.DialogCode.Accepted:
        return
    encoding = dialog.selected_codec()
    newline = dialog.selected_newline()

    path_text, _ = QFileDialog.getSaveFileName(
        self,
        self.tr("Save Encoding As"),
        self._file_dialog_directory(),
        self.tr("Text Files (*.txt);;All Files (*)"),
    )
    if not path_text:
        return
    path = Path(path_text)

    try:
        write_text_file(path, document.editor.toPlainText(), encoding, newline)
    except (OSError, UnicodeError) as error:
        QMessageBox.critical(
            self,
            self.tr("Save Failed"),
            self.tr("Could not save: {error}").format(error=error),
        )
        return

    document.path = normalize_path(path)
    document.encoding = encoding
    document.newline = newline
    document.dirty = False
    self._set_disk_signature(document)
    self._refresh_tab_title(document.editor)
    self._remember_recent(document.path)
    self._mark_session_changed()
```

The new path becomes the current document path. If the editor has a wrapper
format (for example a custom document serialization), serialize it instead of
writing `toPlainText()`.

### 5.5 Save a Copy As versus Save As

The distinction matters to users and is easy to regress:

| Command | Writes file | Changes current path | Updates tab label | Updates recent files | Clears dirty |
|---|---:|---:|---:|---:|---:|
| Save | yes | no | no | yes (current path) | yes |
| Save As | yes | yes | yes | yes | yes |
| Save Encoding As | yes | yes | yes | yes | yes |
| Save a Copy As | yes | **no** | **no** | **no** | **no** |
| Convert encoding / EOL | **no** | no | yes (dirty marker) | no | marks dirty |

```python
def save_copy_as(self) -> None:
    document = self.current_document()
    path_text, _ = QFileDialog.getSaveFileName(
        self,
        self.tr("Save a Copy As"),
        self._file_dialog_directory(),
        self.tr("All Files (*)"),
    )
    if not path_text:
        return
    try:
        write_text_file(
            Path(path_text),
            document.editor.toPlainText(),
            document.encoding,
            document.newline,
        )
    except (OSError, UnicodeError) as error:
        QMessageBox.critical(
            self,
            self.tr("Save Failed"),
            self.tr("Could not save the copy: {error}").format(error=error),
        )
        return
    self.statusBar().showMessage(
        self.tr("Copy saved: {path}").format(path=path_text)
    )
```

Do not call `_remember_recent()`, `_set_disk_signature()`, or change
`document.path` in this method. A later Save must still write to the original
file.

### 5.6 Tests

- Open files containing UTF-8 BOM, UTF-16 BOM, UTF-8 and CP1252; check detected
  codec, text and EOL.
- Save with each encoding and with CRLF, LF and CR; inspect raw bytes.
- Change encoding/EOL but do not save: the disk file must be unchanged and the
  document must be dirty.
- Save Encoding As updates path, encoding, EOL, tab title and recents.
- Save a Copy As writes the same bytes but leaves path, dirty flag, tab title
  and recents untouched.
- A failed write (for example a read-only destination) leaves the current path
  unchanged.
- Verify no platform newline translation doubles `\r` on Windows.

---

## 6. Pin/Unpin and Close All Unchanged

### 6.1 What Notepad++ does

The default Notepad++ tab menu includes both
[`Close All Unchanged`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/NppNotification.cpp#L1128)
and [`Pin Tab`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/NppNotification.cpp#L1129).
Pin state is stored as `tabPinned` in the session and restored in
[`loadSession()`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/NppIO.cpp#L2494).

Pin behavior in Notepad++ is more than a label: when a tab is pinned it moves
to the start of the tab bar, and when unpinned it moves to the end. See the
`TCN_TABPINNED` handler in
[`NppNotification.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/NppNotification.cpp#L890).
Notepad++ also has a separate "Close All BUT Pinned" menu action.

"Close All Unchanged" (`fileCloseAllUnchanged`) walks tabs from the end of the
bar to the beginning and selects a tab when it is an empty untitled tab or
when it is not dirty. It closes them through the normal multi-close path.
The reference function itself does **not** exempt pinned tabs; skipping pinned
tabs in Close All Unchanged is an adaptation choice used by ChordFlow and
ChordPages.

### 6.2 Adaptation choices

ChordFlow and ChordPages implement these actions as additions to the shared
13-action menu:

| Action | Enabled when | Behavior |
|---|---|---|
| `Pin tab` / `Unpin tab` | a document is open | toggle the document's pin state |
| `Close all unchanged` | at least one tab is open | close every tab that is not dirty and not pinned |

The current adaptation:

- shows a fixed pushpin marker in the tab label;
- preserves pin state in the session;
- protects pinned tabs from the bulk-close actions (close others, close all,
  close all to the left/right, close all unchanged);
- **does not** reorder tabs when pinning.

Notepad++'s reordering is optional fidelity. If you want it, call
`QTabBar.moveTab()` after toggling:

```python
def _toggle_pin(self, index: int | None = None) -> None:
    # Use the tab that was right-clicked, not whichever tab happens to be
    # active. The tab context-menu handler stores it as _context_tab_index.
    if index is None:
        index = self._context_tab_index
    editor = self.tabs.widget(index)
    document = self._documents.get(editor)
    if document is None:
        return
    document.pinned = not document.pinned
    if document.pinned:
        self.tabs.tabBar().moveTab(index, 0)
    else:
        self.tabs.tabBar().moveTab(index, self.tabs.count() - 1)
    self._refresh_tab_title(editor)
    self._mark_session_changed()
```

The tab label should distinguish clean, dirty, untitled and pinned states:

```python
def _tab_title(self, document: Document) -> str:
    name = document.path.name if document.path is not None else self.tr("Untitled")
    marker = "*" if document.dirty else ""
    pin = "📌 " if document.pinned else ""
    return f"{marker}{pin}{name}"
```

Use a custom `QIcon` instead of an emoji if you need consistent rendering across
platforms. The menu text must change between `Pin tab` and `Unpin tab`.

### 6.3 Closing only unchanged tabs

Iterate from the highest index to zero. Closing a lower index can invalidate
the higher indices; closing from the end is index-shift safe. Stop if the
user cancels a close prompt.

```python
def close_all_unchanged(self) -> None:
    for index in range(self.tabs.count() - 1, -1, -1):
        editor = self.tabs.widget(index)
        document = self._documents.get(editor)
        if document is None:
            continue
        if document.pinned or document.dirty:
            continue
        if not self.close_tab(index):
            return
```

For an editor that auto-creates a blank tab, ensure closing leaves either zero
tabs or your normal empty state, and keep the current tab valid after the last
removal.

The "close all to the left/right" algorithms must also iterate from the end
when deleting multiple indexes. Do not call `setCurrentIndex()` inside the loop
to discover the next index.

### 6.4 Tests

- Toggle Pin and Unpin; verify menu text and session persistence.
- Pinned clean tabs survive Close All Unchanged and other bulk closes.
- Dirty tabs survive Close All Unchanged.
- An empty untitled clean tab is closed.
- Closing from the right side removes only the expected tabs.
- Cancelling a close prompt stops the bulk operation.
- Restoring a session honors pin state and tab order.

---

## 7. Recent-file history

### 7.1 What Notepad++ does

[`LastRecentFileList::add()`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/lastRecentFileList.cpp#L160)
ignores the entry when the list is empty/locked, removes an existing identical
entry and inserts the new one at the front. The list is capped by a user
setting. Notepad++ defaults to **10** entries
([`Parameters.h`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/Parameters.h#L1834))
and allows up to **30**
([`NppConstants.h`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/MISC/Common/NppConstants.h#L339)).
Its preference dialog also supports showing only the filename, the full path,
or a custom truncated length, as well as "Restore Recent Closed File" and
"Open All Recent Files".

The two current GuitarChordStudio editors keep the core list behavior with
small differences:

- both offer a configurable limit from **1 to 50** (10 by default), a toggle
  between filename and full path, and a disabled path line when filenames are
  shown;
- ChordFlow records paths on Open, Save As and Save Encoding As, but **not** on
  an ordinary Save; selecting a missing entry warns and leaves it in the list;
- ChordPages records successful Open, Save, Save As and Save Encoding As, and
  removes a missing entry after warning.

The extra Notepad++ entries for "restore last closed" and "open all recent"
are intentionally not part of this adaptation.

For a new editor, the stricter policy shown below is a reasonable default:
record every successful Open and Save, and remove a missing entry when it is
selected. Either policy is defensible; document it and test it.

### 7.2 Storage

Store normalized absolute path strings, newest first, without duplicates:

```python
from PyQt6.QtCore import QSettings


DEFAULT_RECENT_LIMIT = 10
MAX_RECENT_LIMIT = 50
RECENT_KEY = "files/recent"
RECENT_LIMIT_KEY = "files/recentLimit"
RECENT_FULL_PATH_KEY = "files/recentShowFullPath"

self.settings = QSettings("ExampleOrg", "PyQt6Editor")


def _recent_limit(self) -> int:
    try:
        value = int(self.settings.value(RECENT_LIMIT_KEY, DEFAULT_RECENT_LIMIT))
    except (TypeError, ValueError):
        value = DEFAULT_RECENT_LIMIT
    return max(1, min(MAX_RECENT_LIMIT, value))


def _recent_files(self) -> list[Path]:
    value = self.settings.value(RECENT_KEY, [])
    if value in (None, ""):
        return []
    values = [value] if isinstance(value, str) else list(value)
    paths: list[Path] = []
    seen: set[str] = set()
    for raw in values:
        text = str(raw)
        if not text or text in seen:
            continue
        seen.add(text)
        paths.append(Path(text))
    return paths


def _remember_recent(self, path: Path) -> None:
    normalized = str(normalize_path(path))
    paths = [
        str(item) for item in self._recent_files()
        if str(item) != normalized
    ]
    paths.insert(0, normalized)
    self.settings.setValue(RECENT_KEY, paths[: self._recent_limit()])
    self._rebuild_recent_menu()
```

Under the stricter policy used in this example, call `_remember_recent()` after
a successful Open, Save, Save As and Save Encoding As. Call it **not** after
Save a Copy As. On Rename, remove the old path and add the new one. On Delete,
remove the path. This is enough to keep the menu consistent without a separate
cached index.

### 7.3 Menu and open behavior

```python
def _rebuild_recent_menu(self) -> None:
    self.recent_menu.clear()
    recent = self._recent_files()
    if not recent:
        action = self.recent_menu.addAction(self.tr("No recent files"))
        action.setEnabled(False)
        return

    show_full = bool(
        self.settings.value(RECENT_FULL_PATH_KEY, False, type=bool)
    )
    for path in recent:
        label = str(path) if show_full else path.name
        action = QAction(label, self)
        action.setToolTip(str(path))
        action.triggered.connect(
            lambda checked=False, target=path: self._open_recent(target)
        )
        self.recent_menu.addAction(action)
        if not show_full:
            path_line = QAction(
                self.tr("Path: {path}").format(path=path), self
            )
            path_line.setEnabled(False)
            self.recent_menu.addAction(path_line)

    self.recent_menu.addSeparator()
    clear = QAction(self.tr("Clear recent files"), self)
    clear.triggered.connect(self._clear_recent)
    self.recent_menu.addAction(clear)


def _open_recent(self, path: Path) -> None:
    if not path.is_file():
        QMessageBox.warning(
            self,
            self.tr("Open Recent"),
            self.tr("File not found: {path}").format(path=path),
        )
        self.settings.setValue(
            RECENT_KEY,
            [str(item) for item in self._recent_files() if item != path],
        )
        self._rebuild_recent_menu()
        return
    self._open_path(path)


def _clear_recent(self) -> None:
    self.settings.setValue(RECENT_KEY, [])
    self._rebuild_recent_menu()
```

Add a Preferences page with a `QSpinBox` (range 1–50) and a "Show full paths"
`QCheckBox`. After changing them, persist, rebuild the menu and remember to
trim the existing list to the new limit. The menu label for duplicate
filenames is ambiguous, so keeping the full path in the tooltip and on the
disabled path line is important.

### 7.4 Tests

- Adding a path moves it to the front and removes duplicates.
- The list is capped at the configured limit and persists across settings
  reloads.
- Changing from short to full-path labels rebuilds the menu.
- Clearing empties the list and shows the disabled placeholder.
- Under the stricter policy, selecting a missing file removes it and shows a
  warning. (ChordFlow only warns; ChordPages removes it.)
- Rename/Delete update the history; Save a Copy As does not.

---

## 8. Command-line options

### 8.1 What Notepad++ does

The flags in
[`winmain.cpp`](https://github.com/notepad-plus-plus/notepad-plus-plus/blob/v8.9.9.1/PowerEditor/src/winmain.cpp#L342)
include:

- `-nosession` — do not load the previous session;
- `-ro` — make the command-line files read-only (not a global application
  mode);
- `-nLineNumber` and `-cColumnNumber` — place the cursor on a line/column;
- `-p` for an absolute position, which this adaptation does not implement.

The Qt adaptation exposes the common subset with portable, self-documenting
long options:

| Notepad++ | PyQt6 application | Meaning |
|---|---|---|
| `-nosession` | `--nosession` | Do not restore **or save** the automatic session |
| `-ro` | `--readonly` | Open documents read-only |
| `-n N` | `--line N` | 1-based line |
| `-c N` | `--column N` | 1-based column |
| positional files | positional files | Open these documents |

`-n` and `-c` are line/column selectors, not line-numbering settings.

### 8.2 Qt parser

Install translations before creating the parser if the help text should follow
the selected UI language. Use `QCommandLineOption` with explicit value names.

```python
import sys

from pathlib import Path

from PyQt6.QtCore import (
    QCommandLineOption,
    QCommandLineParser,
    QCoreApplication,
)
from PyQt6.QtWidgets import QApplication


def build_application(argv=None) -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication(list(argv) if argv is not None else sys.argv)
    app.setApplicationName("PyQt6Editor")
    app.setApplicationVersion("1.0")
    install_translations(app)
    return app


def main(argv=None) -> int:
    app = build_application(argv)
    parser = QCommandLineParser()
    parser.setApplicationDescription(
        QCoreApplication.translate(
            "CommandLine", "PyQt6 text editor"
        )
    )
    parser.addHelpOption()
    parser.addVersionOption()
    parser.addPositionalArgument(
        "files",
        QCoreApplication.translate(
            "CommandLine", "Documents to open"
        ),
        "[files...]",
    )
    parser.addOption(
        QCommandLineOption(
            "nosession",
            QCoreApplication.translate(
                "CommandLine",
                "Do not restore or save the automatic session",
            ),
        )
    )
    parser.addOption(
        QCommandLineOption(
            "readonly",
            QCoreApplication.translate(
                "CommandLine", "Open documents read-only"
            ),
        )
    )
    parser.addOption(
        QCommandLineOption(
            "line",
            QCoreApplication.translate(
                "CommandLine", "Go to this line"
            ),
            "line",
        )
    )
    parser.addOption(
        QCommandLineOption(
            "column",
            QCoreApplication.translate(
                "CommandLine", "Go to this column"
            ),
            "column",
        )
    )
    parser.process(app)

    def number(name: str) -> int | None:
        value = parser.value(name).strip()
        if not value:
            return None
        try:
            return max(1, int(value))
        except ValueError:
            return None

    window = EditorWindow(
        restore_session=not parser.isSet("nosession"),
        startup_files=tuple(
            Path(value) for value in parser.positionalArguments()
        ),
        readonly=parser.isSet("readonly"),
        start_line=number("line"),
        start_column=number("column"),
    )
    window.show()
    return app.exec()
```

### 8.3 Startup order and semantics

Open a session-enabled window in this order:

1. Create a minimal blank tab.
2. Restore the session when enabled.
3. Open command-line files. If a restored tab already has the same normalized
   path, activate it instead of opening a second copy.
4. Apply read-only mode.
5. Move the cursor to `--line`/`--column`.
6. Start the periodic monitor/session timers (or start them before, but guard
   all restoration with `_restoring`).

`--nosession` must disable saving as well as restoring. A common mistake is to
skip `_restore_session()` but still let `closeEvent()` write the session.
Set `_session_enabled = restore_session` and check it in both paths.

For line/column positioning, clamp both values. The column is relative to the
target line and must not run past the line's end:

```python
from PyQt6.QtGui import QTextCursor


def _go_to_position(
    self,
    editor: QPlainTextEdit,
    line: int,
    column: int,
) -> None:
    block_number = max(0, line - 1)
    block = editor.document().findBlockByNumber(block_number)
    if not block.isValid():
        block = editor.document().lastBlock()
    column_offset = max(0, column - 1)
    column_offset = min(column_offset, max(0, block.length() - 1))
    cursor = QTextCursor(block)
    cursor.movePosition(
        QTextCursor.MoveOperation.Right,
        QTextCursor.MoveMode.MoveAnchor,
        column_offset,
    )
    editor.setTextCursor(cursor)
    editor.ensureCursorVisible()
```

Apply the position to the first explicitly named startup document in this
guide's contract. Notepad++ applies line/column while opening each positional
file, so the last file remains active. Whichever rule you choose, document it
and test it. The current repository implementations differ: ChordFlow targets
the first startup file, while ChordPages targets the current tab after the
startup files are loaded. If no file was supplied and you allow positioning in
the restored active tab, say so explicitly. `--column` without `--line` is
ignored in the current command-line implementations.

For `--readonly`, choose and document the scope. Notepad++'s `-ro` affects only
the files named on the command line. The current ChordFlow/ChordPages
implementation sets every open editor read-only after restore. A stricter
Notepad++-like implementation would apply it to `startup_files` only. Pair
read-only editors with disabled editing actions if "read-only" is meant to be
enforced rather than simply a starting state.

Invalid numeric values should be rejected, ignored with a warning, or treated
as 1. Do not pass them directly to a cursor lookup.

### 8.4 Tests

- With `--nosession`, no previous tabs appear and closing does not write a
  session.
- With a valid session, startup files open after restored tabs.
- `--readonly` leaves editors read-only.
- `--line 3 --column 2` places the cursor on line 3, column 2 (1-based), and
  clamps out-of-range values.
- Invalid values do not crash.
- Missing files produce a useful error and do not create a phantom tab.
- `--help` and `--version` work. If the application installs translations
  before creating the parser, verify the help text is localized.

The current GuitarChordStudio suite has no dedicated command-line tests yet;
add them when implementing this section.

---

## 9. Integration skeleton

This is a wiring outline, not a standalone module. Menu/action creation and
file serialization remain application-specific. The core helpers called by the
outline are shown in §§2–8, and the small missing glue methods are included
below. Replace the placeholder `_create_*()` calls with your own actions; see
the Ksnip guide for the shared tab context menu.

```python
class EditorWindow(QMainWindow):
    def __init__(
        self,
        *,
        restore_session: bool = True,
        startup_files: tuple[Path, ...] = (),
        readonly: bool = False,
        start_line: int | None = None,
        start_column: int | None = None,
    ):
        super().__init__()
        self._documents: dict[QPlainTextEdit, Document] = {}
        self._restoring = False
        self._session_change_pending = False
        self._session_enabled = restore_session
        self.session = SessionManager()
        self.settings = QSettings("ExampleOrg", "PyQt6Editor")

        self.tabs = QTabWidget(self)
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self._mark_session_changed)
        self.setCentralWidget(self.tabs)

        self._create_actions()             # Save, Save As, Reload, Copy, Recent...
        self._create_tab_context_actions() # Ksnip actions + Pin/Close Unchanged
        self._create_menus()
        self._rebuild_recent_menu()

        self._session_timer = QTimer(self)
        self._session_timer.setInterval(DEFAULT_SESSION_INTERVAL_MS)
        self._session_timer.timeout.connect(self._periodic_session_save)
        self._session_timer.start()

        self._monitor_timer = QTimer(self)
        self._monitor_timer.setInterval(1_000)
        self._monitor_timer.timeout.connect(self._check_external_changes)
        self._monitor_timer.start()

        self._add_document(text="")       # one initial blank tab
        if restore_session:
            self._restore_session()

        opened: list[Document] = []
        for startup_path in startup_files:
            document = self._open_path(startup_path)
            if document is not None:
                opened.append(document)

        if readonly:
            for document in self._documents.values():
                document.editor.setReadOnly(True)

        target = opened[0] if opened else self.current_document()
        if target is not None and start_line is not None:
            self._go_to_position(
                target.editor,
                start_line,
                start_column or 1,
            )

    def closeEvent(self, event) -> None:
        if self._session_enabled:
            self._save_session()
        event.accept()
```

Supporting glue methods:

```python
def current_document(self) -> Document | None:
    editor = self.tabs.currentWidget()
    return self._documents.get(editor)


def _connect_document(self, document: Document) -> None:
    document.editor.textChanged.connect(self._mark_session_changed)
    document.editor.document().modificationChanged.connect(
        lambda modified, target=document: self._handle_modification(
            target, modified
        )
    )


def _handle_modification(
    self,
    document: Document,
    modified: bool,
) -> None:
    if self._restoring:
        return
    document.dirty = bool(modified)
    self._refresh_tab_title(document.editor)
    self._mark_session_changed()


def _refresh_tab_title(self, editor: QPlainTextEdit) -> None:
    document = self._documents.get(editor)
    if document is None:
        return
    index = self.tabs.indexOf(editor)
    if index >= 0:
        self.tabs.setTabText(index, self._tab_title(document))


def _discard_document_without_prompt(self, document: Document) -> None:
    index = self.tabs.indexOf(document.editor)
    if index >= 0:
        self.tabs.removeTab(index)
    self._documents.pop(document.editor, None)


def _set_disk_signature(self, document: Document) -> None:
    document.disk_mtime_ns, document.disk_size = disk_signature(
        document.path
    )


def _newline_label(self, newline: str) -> str:
    return {
        "\r\n": "CRLF",
        "\n": "LF",
        "\r": "CR",
    }.get(newline, repr(newline))


def _file_dialog_directory(self) -> str:
    return str(
        self.settings.value(
            "files/lastDirectory",
            str(Path.home()),
        )
    )


def _find_document_by_path(self, path: Path) -> Document | None:
    normalized = normalize_path(path)
    for document in self._documents.values():
        if document.path == normalized:
            return document
    return None


def _reusable_blank_document(self) -> Document | None:
    if self.tabs.count() != 1:
        return None
    document = self.current_document()
    if document is None or document.path is not None or document.dirty:
        return None
    if document.editor.toPlainText():
        return None
    return document


def _open_path(self, path: Path) -> Document | None:
    normalized = normalize_path(path)
    existing = self._find_document_by_path(normalized)
    if existing is not None:
        self.tabs.setCurrentWidget(existing.editor)
        self._remember_recent(normalized)
        return existing
    if not normalized.is_file():
        QMessageBox.warning(
            self,
            self.tr("Open Failed"),
            self.tr("File not found: {path}").format(path=normalized),
        )
        return None
    try:
        info = read_text_file(normalized)
    except OSError as error:
        QMessageBox.critical(
            self,
            self.tr("Open Failed"),
            self.tr("Could not open: {error}").format(error=error),
        )
        return None

    document = self._reusable_blank_document()
    if document is None:
        document = self._add_document(
            text=info.text,
            path=normalized,
            encoding=info.encoding,
            newline=info.newline,
        )
    else:
        self._restoring = True
        try:
            document.path = normalized
            document.encoding = info.encoding
            document.newline = info.newline
            document.dirty = False
            document.editor.setPlainText(info.text)
            document.editor.document().setModified(False)
        finally:
            self._restoring = False
        self._set_disk_signature(document)
        self._refresh_tab_title(document.editor)

    self._remember_recent(normalized)
    return document
```

`_create_actions()`, `_create_tab_context_actions()`, `_create_menus()` and
document serialization remain application-specific. The rest of the methods
referenced by the outline are shown in §§2–8:

- `_add_document()`, `_restore_session()`, `_save_session()`,
  `_mark_session_changed()`;
- `disk_signature()`, `_check_external_changes()`, `_reload_document()`;
- `set_document_encoding()`, `set_document_newline()`,
  `save_document_with_encoding()`, `save_copy_as()`;
- `_toggle_pin()`, `_tab_title()`, `close_all_unchanged()`;
- `_recent_files()`, `_remember_recent()`, `_rebuild_recent_menu()`,
  `_open_recent()`;
- `_go_to_position()`.

Keep app-specific operations (opening a file, serializing a document, syntax
highlighting, spell check, paginated views) in their existing methods. The
Notepad++-inspired layer should only orchestrate metadata, timers, prompts and
the document state.

---

## 10. Internationalization

Every new source string must be wrapped for Qt translation. In a `MainWindow`
method, use `self.tr(...)`; for module-level dialogs use the dialog class's
`tr`; for free functions that create options use
`QCoreApplication.translate("Context", "...")`.

Important strings in this feature set include:

- "File changed on disk"
- "Reload from Disk"
- the two reload messages (clean and dirty)
- "Save Encoding As", "Save a Copy As", "Encoding", "Line endings"
- "Pin tab" / "Unpin tab"
- "Close all unchanged"
- "Open Recent", "No recent files", "Clear recent files"
- "Could not save session: {error}"
- the command-line option descriptions

Use named placeholders such as `{name}`, `{path}` or `{error}` rather than
concatenating translated fragments. A translator can reorder named placeholders
safely.

After adding strings, update every `.ts` catalog (for example with
`pylupdate6` or your application's existing extraction command), translate the
new entries and run `lrelease` to regenerate the `.qm` files. The same rule
applies to tests: do not assert raw English labels. Compare against
`self.tr(source)` or `QCoreApplication.translate(context, source)`.

For a command-line parser, install the application translator before creating
`QCommandLineOption` objects so `--help` follows the selected language.

---

## 11. Testing checklist

Run tests without a display:

```bash
QT_QPA_PLATFORM=offscreen QT_STYLE_OVERRIDE=Fusion \
  python3 -m pytest -q
```

Adjust the test paths to your project. In this repository the command is
`python3 -m pytest -q chordflow/tests chordpages/tests`.

Do not use `time.sleep()` to test timers. Call `_save_session()`,
`_check_external_changes()` or `_reload_document()` directly, or use
`qtbot.waitSignal` with a short mock timer.

Session:

- [ ] clean, dirty saved and untitled tabs round-trip;
- [ ] order, current tab, encoding, newline and pin state survive;
- [ ] only dirty/untitled tabs get backup files;
- [ ] old backups are removed; a corrupt manifest (including wrong field
      types) falls back cleanly;
- [ ] an unreadable backup is reported instead of silently claimed restored;
- [ ] a backup equal to disk restores clean;
- [ ] external-change Yes/No paths at startup;
- [ ] session disabled with `--nosession`, including no save on close.

Reload:

- [ ] external change prompts; clean and dirty messages differ;
- [ ] declining updates the signature and marks the document dirty;
- [ ] repeated checks do not re-prompt the same revision;
- [ ] a successful reload updates text, encoding, EOL and signature;
- [ ] manual reload prompts only when dirty.

Encoding and copies:

- [ ] BOM/UTF-8/UTF-16 LE/BE with and without BOM/CP1252 detection;
- [ ] raw-byte check for CRLF/LF/CR output and UTF-16 BOM endianness;
- [ ] conversion marks dirty without rewriting disk;
- [ ] Save Encoding As updates path and recents;
- [ ] Save a Copy As does not mutate the current document.

Tabs:

- [ ] Pin/Unpin labels and state;
- [ ] Close All Unchanged skips dirty and pinned tabs;
- [ ] descending-index close loops;
- [ ] close-cancel stops the loop.

Recent files:

- [ ] deduplication, limit, persistence and filename/full-path display;
- [ ] missing entry removal;
- [ ] rename/delete updates.

Command line:

- [ ] `--nosession`, `--readonly`, `--line`, `--column`;
- [ ] clamping, invalid values and missing files;
- [ ] help/version.

### Existing reference tests in this repository

These are real, working tests for the same behaviors and are useful examples
to mirror:

- `chordflow/tests/test_session.py` — session restore, external reload,
  encoding/EOL state.
- `chordpages/tests/test_session.py` — session manifest round-trip, backup
  cleanup, corrupt-manifest fallback.
- `chordpages/tests/test_main_window.py` — session restoration, stale dirty
  flag, manual reload, recent menu, encoding conversion.
- `chordpages/tests/test_backup.py` — pre-overwrite backups. This is a separate
  feature from the Notepad++ snapshot model, but it uses the same atomic-write
  discipline.
- `chordflow/tests/test_tab_context_menu.py` and
  `chordpages/tests/test_tab_context_menu.py` — complete tab menus, including
  the two Notepad++-inspired actions.
- `chordflow/tests/test_save_encoding_dialog.py` and
  `chordpages/tests/test_save_encoding_dialog.py` — encoding-newline dialog
  choices.
- `chordflow/tests/test_packaging_metadata.py` — reference documentation must
  remain outside application packages.

---

## 12. Adaptation checklist

| Notepad++ concept | PyQt6 equivalent |
|---|---|
| `Buffer` | `Document` dataclass + `QPlainTextEdit` |
| session XML | JSON manifest (`session.json`) |
| `backupFilePath` + backup files | `backup-*.txt` plus a manifest field |
| file modified timestamp | `st_mtime_ns` + `st_size` |
| `dirty` | explicit `Document.dirty` and `QTextDocument.isModified()` |
| `_snapshotBackupTiming = 7000` | repeating/short `QTimer` |
| `tabPinned` | `Document.pinned`, session field and tab marker |
| `IDM_FILE_CLOSEALL_UNCHANGED` | descending close loop over clean tabs |
| `IDM_FILE_SAVECOPYAS` | save writer that does not change current path |
| EOL conversion | metadata update, then write on save |
| encoding conversion | metadata update, then write on save |
| recent file list | settings-backed path list + rebuilt menu |
| `-nosession`, `-ro`, `-n`, `-c` | `--nosession`, `--readonly`, `--line`, `--column` |

Before calling the work complete:

- [ ] The program still works with no session: restore disabled, no backups
      written.
- [ ] Closing with dirty tabs does not lose content; it restores them next run.
- [ ] There is no generic recovery prompt, but external changes still prompt.
- [ ] Every new user-visible string is translated and tested through `tr`.
- [ ] All source and translation files are updated together.
- [ ] The documentation/examples stay out of installers. Reference guides live
      under `docs/reference/`, which is not included in the Linux, Windows or
      macOS packages.
- [ ] You did not copy Notepad++ source, icons, menu IDs or GPL-covered
      resources into your project. The implementation is independent and
      behavioral.

Keep this guide in sync when the behavior changes. It is a map for the next
developer, not a substitute for the actual implementation and its tests.
