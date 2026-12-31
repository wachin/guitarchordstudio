# AI Agent Guide — Right-Click Tab Context Menu for PyQt6

This document explains how to add, to **any PyQt6 application that uses a
`QTabWidget` for documents** (e.g. a text-file editor), the same right-click
tab-bar context menu that exists in ksnip/ksnip_py. It is written so an AI agent
can implement it by adapting the patterns below.

The menu offers these 13 actions:

```
Close (Ctrl+W)
Close others
Close all
Close all to the left
Close all to the right
Save
Save as
Save all
Rename
Open directory
Copy
Copy path
Delete
```

---

## 1. Prerequisites / data model

Before wiring the menu, your application must already have:

- A `QTabWidget` (call it `self.tabs`).
- A way to get the **document model** for a given tab index. The document needs
  at least:
  - `path` (`str | None`) — the on-disk location, or `None` if unsaved.
  - `dirty` (`bool`) — whether there are unsaved changes.
  - The actual content/editor widget for that tab.
- Existing current-document operations you can reuse: `save_current()`,
  `save_current_as()`, `save_all()`, `rename_current()`, `open_current_directory()`,
  `copy_current()`, `copy_current_path()`, `delete_current_file()`,
  `close_tab(index)`.

In ksnip these live on `MainWindow` and operate on `self.tabs.currentIndex()`.
The key idea of the context menu is: remember **which tab was right-clicked**
(`self._context_tab_index`), make it the current tab, then call the existing
current-document method. You almost never write new document logic — you just
re-target the existing logic at the clicked tab.

---

## 2. The 13 actions — reference table

| Label (source string)      | Reuse icon from      | Shortcut            | Enabled when…                          |
|----------------------------|----------------------|--------------------|----------------------------------------|
| `Close`                    | `close_tab_action`   | `QKeySequence.Close` | always (>=1 tab)                    |
| `Close Other`              | —                    | —                  | `count > 1`                            |
| `Close All`                | —                    | —                  | `count > 0`                            |
| `Close All to the Left`    | —                    | —                  | `index > 0`                            |
| `Close All to the Right`   | —                    | —                  | `index < count - 1`                    |
| `Save`                     | `save_action`        | —                  | a document is open at `index`          |
| `Save As...`               | `save_as_action`     | —                  | a document is open at `index`          |
| `Save All`                 | `save_all_action`    | —                  | any open document anywhere              |
| `Rename`                   | `rename_action`      | —                  | a document is open at `index`          |
| `Open Directory`           | `open_directory_action` | —               | `path` is not `None`                   |
| `Copy`                     | `copy_action`        | —                  | a document is open at `index`          |
| `Copy Path`                | `copy_path_action`   | —                  | `path` is not `None`                   |
| `Delete`                   | `delete_image_action`| —                  | `path` is not `None`                   |

> **Naming note:** the labels above use distinct strings (`Close`, `Delete`)
> rather than reusing `Close Tab` / `Delete Image...`. Keep them distinct so each
> has its own translatable entry; see §6.

---

## 3. Step-by-step implementation

### 3.1 Build the actions (once, in your window setup)

```python
from PyQt6.QtGui import QKeySequence
from PyQt6.QtWidgets import QAction

self._context_tab_index = -1

self._ctx_close = QAction(self.close_tab_action.icon(), self.tr("Close"), self)
self._ctx_close.setShortcut(QKeySequence.StandardKey.Close)
self._ctx_close.triggered.connect(self._tab_ctx_close)

self._ctx_close_others = QAction(self.tr("Close Other"), self)
self._ctx_close_others.triggered.connect(self._tab_ctx_close_others)

self._ctx_close_all = QAction(self.tr("Close All"), self)
self._ctx_close_all.triggered.connect(self._tab_ctx_close_all)

self._ctx_close_left = QAction(self.tr("Close All to the Left"), self)
self._ctx_close_left.triggered.connect(self._tab_ctx_close_left)

self._ctx_close_right = QAction(self.tr("Close All to the Right"), self)
self._ctx_close_right.triggered.connect(self._tab_ctx_close_right)

self._ctx_save = QAction(self.save_action.icon(), self.tr("Save"), self)
self._ctx_save.triggered.connect(self._tab_ctx_save)

self._ctx_save_as = QAction(self.save_as_action.icon(), self.tr("Save As..."), self)
self._ctx_save_as.triggered.connect(self._tab_ctx_save_as)

self._ctx_save_all = QAction(self.save_all_action.icon(), self.tr("Save All"), self)
self._ctx_save_all.triggered.connect(self.save_all_documents)

self._ctx_rename = QAction(self.rename_action.icon(), self.tr("Rename"), self)
self._ctx_rename.triggered.connect(self._tab_ctx_rename)

self._ctx_open_dir = QAction(self.open_directory_action.icon(), self.tr("Open Directory"), self)
self._ctx_open_dir.triggered.connect(self._tab_ctx_open_dir)

self._ctx_copy = QAction(self.copy_action.icon(), self.tr("Copy"), self)
self._ctx_copy.triggered.connect(self._tab_ctx_copy)

self._ctx_copy_path = QAction(self.copy_path_action.icon(), self.tr("Copy Path"), self)
self._ctx_copy_path.triggered.connect(self._tab_ctx_copy_path)

self._ctx_delete = QAction(self.delete_image_action.icon(), self.tr("Delete"), self)
self._ctx_delete.triggered.connect(self._tab_ctx_delete)
```

### 3.2 Build the menu

```python
self.tab_context_menu = QMenu(self)
self.tab_context_menu.addAction(self._ctx_close)
self.tab_context_menu.addAction(self._ctx_close_others)
self.tab_context_menu.addAction(self._ctx_close_all)
self.tab_context_menu.addAction(self._ctx_close_left)
self.tab_context_menu.addAction(self._ctx_close_right)
self.tab_context_menu.addSeparator()
self.tab_context_menu.addAction(self._ctx_save)
self.tab_context_menu.addAction(self._ctx_save_as)
self.tab_context_menu.addAction(self._ctx_save_all)
self.tab_context_menu.addSeparator()
self.tab_context_menu.addAction(self._ctx_rename)
self.tab_context_menu.addAction(self._ctx_open_dir)
self.tab_context_menu.addAction(self._ctx_copy)
self.tab_context_menu.addAction(self._ctx_copy_path)
self.tab_context_menu.addAction(self._ctx_delete)

# The context menu lives on the TAB BAR, not the tab widget body.
self.tabs.tabBar().setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
self.tabs.tabBar().customContextMenuRequested.connect(self._show_tab_context_menu)
```

### 3.3 Show the menu and decide enable/disable state

```python
from PyQt6.QtCore import QPoint

def _show_tab_context_menu(self, position: QPoint) -> None:
    tab_bar = self.tabs.tabBar()
    index = tab_bar.tabAt(position)
    if index < 0:
        return                      # right-click on empty tab area
    self._context_tab_index = index
    self._update_tab_context_actions(index)
    self.tab_context_menu.popup(tab_bar.mapToGlobal(position))

def _update_tab_context_actions(self, index: int) -> None:
    doc = self._document_of(index)
    has_doc = doc is not None
    has_path = has_doc and bool(doc.path)

    self._ctx_save.setEnabled(has_doc)
    self._ctx_save_as.setEnabled(has_doc)
    self._ctx_save_all.setEnabled(
        any(self._document_of(i) is not None for i in range(self.tabs.count()))
    )
    self._ctx_rename.setEnabled(has_doc)
    self._ctx_open_dir.setEnabled(has_path)
    self._ctx_copy.setEnabled(has_doc)
    self._ctx_copy_path.setEnabled(has_path)
    self._ctx_delete.setEnabled(has_path)

    self._ctx_close_others.setEnabled(self.tabs.count() > 1)
    self._ctx_close_left.setEnabled(index > 0)
    self._ctx_close_right.setEnabled(index < self.tabs.count() - 1)
    self._ctx_close_all.setEnabled(self.tabs.count() > 0)
```

### 3.4 Handlers (all follow the same re-target pattern)

```python
def _tab_ctx_close(self) -> None:
    if self._context_tab_index >= 0:
        self.close_tab(self._context_tab_index)

def _tab_ctx_close_others(self) -> None:
    index = self._context_tab_index
    if index < 0:
        return
    for i in range(self.tabs.count() - 1, -1, -1):   # reverse: indices shift
        if i != index:
            self.close_tab(i)

def _tab_ctx_close_all(self) -> None:
    while self.tabs.count() > 0:
        self.close_tab(0)

def _tab_ctx_close_left(self) -> None:
    index = self._context_tab_index
    if index < 0:
        return
    for i in range(index - 1, -1, -1):
        self.close_tab(i)

def _tab_ctx_close_right(self) -> None:
    index = self._context_tab_index
    if index < 0:
        return
    while self.tabs.count() > index + 1:
        self.close_tab(index + 1)

# Save / Save As / Rename / Open Directory / Copy / Copy Path / Delete:
# make the clicked tab current, then delegate to the existing handler.

def _tab_ctx_save(self) -> None:
    if self._context_tab_index < 0:
        return
    self.tabs.setCurrentIndex(self._context_tab_index)
    self.save_current()

def _tab_ctx_save_as(self) -> None:
    if self._context_tab_index < 0:
        return
    self.tabs.setCurrentIndex(self._context_tab_index)
    self.save_current_as()

def _tab_ctx_rename(self) -> None:
    if self._context_tab_index < 0:
        return
    self.tabs.setCurrentIndex(self._context_tab_index)
    self.rename_current()

def _tab_ctx_open_dir(self) -> None:
    if self._context_tab_index < 0:
        return
    self.tabs.setCurrentIndex(self._context_tab_index)
    self.open_current_directory()

def _tab_ctx_copy(self) -> None:
    if self._context_tab_index < 0:
        return
    self.tabs.setCurrentIndex(self._context_tab_index)
    self.copy_current()

def _tab_ctx_copy_path(self) -> None:
    if self._context_tab_index < 0:
        return
    self.tabs.setCurrentIndex(self._context_tab_index)
    self.copy_current_path()

def _tab_ctx_delete(self) -> None:
    if self._context_tab_index < 0:
        return
    self.tabs.setCurrentIndex(self._context_tab_index)
    self.delete_current_file()
```

> **Always close from the highest index downward** (see `close_others`,
> `close_left`). `QTabWidget` re-indexes tabs after each removal, so iterating
> forward while removing skips tabs.

---

## 4. The `Rename` action in detail (text-editor edition)

For a text editor, `Rename` should let the user change the file name/path on
**disk**, then update the document model and the tab label. Minimum behavior:

```python
from PyQt6.QtWidgets import QInputDialog, QMessageBox
from pathlib import Path

def rename_current(self) -> None:
    index = self.tabs.currentIndex()
    doc = self._document_of(index)
    if doc is None:
        return
    old_path = Path(doc.path) if doc.path else None
    suggested = old_path.name if old_path else "Untitled.txt"
    new_name, ok = QInputDialog.getText(
        self, self.tr("Rename"), self.tr("New name:"), text=suggested
    )
    if not ok or not new_name.strip():
        return
    new_name = new_name.strip()
    if old_path is None:
        # Unsaved doc: just adopt the new name as the future path.
        doc.path = new_name
    else:
        target = old_path.parent / new_name
        if target.exists():
            QMessageBox.warning(self, self.tr("Rename"),
                                self.tr("A file with that name already exists."))
            return
        old_path.rename(target)          # move/rename on disk
        doc.path = str(target)
    self._refresh_tab_label(index)       # update tab text + dirty marker
```

Notes:
- If the document is dirty, decide whether to save before/after renaming; be
  consistent with how your app handles `Save As`.
- Update the tab label from `Path(doc.path).name` plus a ` *` suffix when dirty.
- `Rename` is enabled only when a document is open (`has_doc`); it does **not**
  require an existing `path` (you can name a never-saved document).

---

## 5. Complete, self-contained skeleton

A minimal runnable PyQt6 example you can copy and adapt. Each tab holds a
`QPlainTextEdit` whose `doc_path`/`dirty` we track via widget attributes.

```python
import sys
from pathlib import Path
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtGui import QKeySequence
from PyQt6.QtWidgets import (
    QAction, QApplication, QInputDialog, QMainWindow, QMenu, QMessageBox,
    QPlainTextEdit, QTabWidget,
)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.setCentralWidget(self.tabs)

        self._context_tab_index = -1
        self._build_tab_context_actions()
        self._build_tab_context_menu()

        self.add_tab()

    # ---- document helpers ----
    def _document_of(self, index):
        w = self.tabs.widget(index)
        return w

    def add_tab(self, path=None):
        editor = QPlainTextEdit()
        editor.doc_path = path
        editor.dirty = False
        editor.textChanged.connect(lambda: self._mark_dirty(editor))
        self.tabs.addTab(editor, Path(path).name if path else "Untitled")
        return editor

    def _mark_dirty(self, editor):
        editor.dirty = True
        self._refresh_tab_label(self.tabs.indexOf(editor))

    def _refresh_tab_label(self, index):
        w = self.tabs.widget(index)
        if w is None:
            return
        name = Path(w.doc_path).name if w.doc_path else "Untitled"
        self.tabs.setTabText(index, f"{name}{' *' if w.dirty else ''}")

    def close_tab(self, index):
        w = self.tabs.widget(index)
        if w is not None and w.dirty:
            # In a real app, prompt to save; here we just close.
            pass
        self.tabs.removeTab(index)

    # ---- existing current-doc ops (reused by the menu) ----
    def save_current(self):
        w = self.tabs.currentWidget()
        if w is None or not w.doc_path:
            return self.save_current_as()
        Path(w.doc_path).write_text(w.toPlainText(), encoding="utf-8")
        w.dirty = False
        self._refresh_tab_label(self.tabs.currentIndex())

    def save_current_as(self):
        w = self.tabs.currentWidget()
        if w is None:
            return
        name, ok = QInputDialog.getText(self, "Save As", "File name:")
        if ok and name:
            w.doc_path = name
            self.save_current()

    def save_all_documents(self):
        for i in range(self.tabs.count()):
            self.tabs.setCurrentIndex(i)
            self.save_current()

    def rename_current(self):
        w = self.tabs.currentWidget()
        if w is None:
            return
        suggested = Path(w.doc_path).name if w.doc_path else "Untitled.txt"
        new_name, ok = QInputDialog.getText(self, "Rename", "New name:", text=suggested)
        if not ok or not new_name.strip():
            return
        new_name = new_name.strip()
        if w.doc_path:
            target = Path(w.doc_path).parent / new_name
            if target.exists():
                QMessageBox.warning(self, "Rename", "Name already exists.")
                return
            Path(w.doc_path).rename(target)
            w.doc_path = str(target)
        else:
            w.doc_path = new_name
        self._refresh_tab_label(self.tabs.currentIndex())

    def open_current_directory(self):
        w = self.tabs.currentWidget()
        if w is None or not w.doc_path:
            return
        QMessageBox.information(self, "Open Directory",
                                f"Would open: {Path(w.doc_path).parent}")

    def copy_current(self):
        w = self.tabs.currentWidget()
        if w is not None:
            QApplication.clipboard().setText(w.toPlainText())

    def copy_current_path(self):
        w = self.tabs.currentWidget()
        if w is not None and w.doc_path:
            QApplication.clipboard().setText(w.doc_path)

    def delete_current_file(self):
        w = self.tabs.currentWidget()
        if w is None or not w.doc_path:
            return
        if QMessageBox.question(self, "Delete",
                                f"Delete {w.doc_path}?") == QMessageBox.StandardButton.Yes:
            Path(w.doc_path).unlink(missing_ok=True)
            self.close_tab(self.tabs.currentIndex())

    # ---- context menu ----
    def _build_tab_context_actions(self):
        self._ctx_close = QAction(self.tr("Close"), self)
        self._ctx_close.setShortcut(QKeySequence.StandardKey.Close)
        self._ctx_close.triggered.connect(self._tab_ctx_close)
        self._ctx_close_others = QAction(self.tr("Close Other"), self)
        self._ctx_close_others.triggered.connect(self._tab_ctx_close_others)
        self._ctx_close_all = QAction(self.tr("Close All"), self)
        self._ctx_close_all.triggered.connect(self._tab_ctx_close_all)
        self._ctx_close_left = QAction(self.tr("Close All to the Left"), self)
        self._ctx_close_left.triggered.connect(self._tab_ctx_close_left)
        self._ctx_close_right = QAction(self.tr("Close All to the Right"), self)
        self._ctx_close_right.triggered.connect(self._tab_ctx_close_right)
        self._ctx_save = QAction(self.tr("Save"), self)
        self._ctx_save.triggered.connect(self._tab_ctx_save)
        self._ctx_save_as = QAction(self.tr("Save As..."), self)
        self._ctx_save_as.triggered.connect(self._tab_ctx_save_as)
        self._ctx_save_all = QAction(self.tr("Save All"), self)
        self._ctx_save_all.triggered.connect(self.save_all_documents)
        self._ctx_rename = QAction(self.tr("Rename"), self)
        self._ctx_rename.triggered.connect(self._tab_ctx_rename)
        self._ctx_open_dir = QAction(self.tr("Open Directory"), self)
        self._ctx_open_dir.triggered.connect(self._tab_ctx_open_dir)
        self._ctx_copy = QAction(self.tr("Copy"), self)
        self._ctx_copy.triggered.connect(self._tab_ctx_copy)
        self._ctx_copy_path = QAction(self.tr("Copy Path"), self)
        self._ctx_copy_path.triggered.connect(self._tab_ctx_copy_path)
        self._ctx_delete = QAction(self.tr("Delete"), self)
        self._ctx_delete.triggered.connect(self._tab_ctx_delete)

    def _build_tab_context_menu(self):
        self.tab_context_menu = QMenu(self)
        for a in (self._ctx_close, self._ctx_close_others, self._ctx_close_all,
                  self._ctx_close_left, self._ctx_close_right):
            self.tab_context_menu.addAction(a)
        self.tab_context_menu.addSeparator()
        for a in (self._ctx_save, self._ctx_save_as, self._ctx_save_all):
            self.tab_context_menu.addAction(a)
        self.tab_context_menu.addSeparator()
        for a in (self._ctx_rename, self._ctx_open_dir, self._ctx_copy,
                  self._ctx_copy_path, self._ctx_delete):
            self.tab_context_menu.addAction(a)
        self.tabs.tabBar().setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tabs.tabBar().customContextMenuRequested.connect(self._show_tab_context_menu)

    def _show_tab_context_menu(self, position: QPoint):
        tab_bar = self.tabs.tabBar()
        index = tab_bar.tabAt(position)
        if index < 0:
            return
        self._context_tab_index = index
        self._update_tab_context_actions(index)
        self.tab_context_menu.popup(tab_bar.mapToGlobal(position))

    def _update_tab_context_actions(self, index):
        w = self.tabs.widget(index)
        has_doc = w is not None
        has_path = has_doc and bool(w.doc_path)
        self._ctx_save.setEnabled(has_doc)
        self._ctx_save_as.setEnabled(has_doc)
        self._ctx_save_all.setEnabled(self.tabs.count() > 0)
        self._ctx_rename.setEnabled(has_doc)
        self._ctx_open_dir.setEnabled(has_path)
        self._ctx_copy.setEnabled(has_doc)
        self._ctx_copy_path.setEnabled(has_path)
        self._ctx_delete.setEnabled(has_path)
        self._ctx_close_others.setEnabled(self.tabs.count() > 1)
        self._ctx_close_left.setEnabled(index > 0)
        self._ctx_close_right.setEnabled(index < self.tabs.count() - 1)
        self._ctx_close_all.setEnabled(self.tabs.count() > 0)

    def _tab_ctx_close(self):
        if self._context_tab_index >= 0:
            self.close_tab(self._context_tab_index)

    def _tab_ctx_close_others(self):
        idx = self._context_tab_index
        if idx < 0:
            return
        for i in range(self.tabs.count() - 1, -1, -1):
            if i != idx:
                self.close_tab(i)

    def _tab_ctx_close_all(self):
        while self.tabs.count() > 0:
            self.close_tab(0)

    def _tab_ctx_close_left(self):
        idx = self._context_tab_index
        if idx < 0:
            return
        for i in range(idx - 1, -1, -1):
            self.close_tab(i)

    def _tab_ctx_close_right(self):
        idx = self._context_tab_index
        if idx < 0:
            return
        while self.tabs.count() > idx + 1:
            self.close_tab(idx + 1)

    def _tab_ctx_save(self):
        if self._context_tab_index < 0:
            return
        self.tabs.setCurrentIndex(self._context_tab_index)
        self.save_current()

    def _tab_ctx_save_as(self):
        if self._context_tab_index < 0:
            return
        self.tabs.setCurrentIndex(self._context_tab_index)
        self.save_current_as()

    def _tab_ctx_rename(self):
        if self._context_tab_index < 0:
            return
        self.tabs.setCurrentIndex(self._context_tab_index)
        self.rename_current()

    def _tab_ctx_open_dir(self):
        if self._context_tab_index < 0:
            return
        self.tabs.setCurrentIndex(self._context_tab_index)
        self.open_current_directory()

    def _tab_ctx_copy(self):
        if self._context_tab_index < 0:
            return
        self.tabs.setCurrentIndex(self._context_tab_index)
        self.copy_current()

    def _tab_ctx_copy_path(self):
        if self._context_tab_index < 0:
            return
        self.tabs.setCurrentIndex(self._context_tab_index)
        self.copy_current_path()

    def _tab_ctx_delete(self):
        if self._context_tab_index < 0:
            return
        self.tabs.setCurrentIndex(self._context_tab_index)
        self.delete_current_file()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())
```

---

## 6. Internationalization (IMPORTANT)

This is the most common way the feature silently breaks. Every label must be
wrapped in `self.tr(...)` so it is looked up in the translation catalog under
**the class context of `self`** (e.g. `MainWindow`).

In ksnip, adding the menu initially produced a **mixed-language** menu (some
items English, some Spanish) because 6 of the 13 labels had **no `<source>`
entry** in the `.ts` catalogs. Qt then falls back to the raw English source
string for those entries only. The fix was to add the missing `<message>`
entries to every `ksnip_py_*.ts` (in the `MainWindow` context) and recompile to
`.qm` with `lrelease`.

Hard requirements:

1. Use `self.tr("Label")` for every action label and every menu string.
2. After adding new source strings, run your `lupdate`/`pylupdate6` step so they
   appear in the `.ts` files; then `lrelease` to rebuild `.qm`.
3. To localize, fill the `<translation>` for each new `<source>` in every
   language catalog. Until a string is translated it falls back to English
   (acceptable as a temporary state, but it is the cause of mixed-language UIs).
4. When you add a *combined* filter or *identical* string used as an
   `initialFilter` (as ksnip does for `Ksnip Projects (*.ksnip)`), the
   translated text must match exactly, or the preselection will not work in
   non-English sessions.

### Writing locale-independent tests

Do **not** assert the English label text in tests. Compare against the
*translated* value via `self.tr(...)` so the test passes under any UI language:

```python
labels = [a.text() for a in self.window.tab_context_menu.actions() if a.text()]
for source in ("Close", "Close Other", "Save", "Save As...", "Save All",
               "Rename", "Open Directory", "Copy", "Copy Path", "Delete"):
    self.assertIn(self.window.tr(source), labels)
```

---

## 7. Testing checklist

Run with `QT_QPA_PLATFORM=offscreen` so no window is needed.

- [ ] `tabBar().contextMenuPolicy()` is `CustomContextMenu`.
- [ ] The menu contains all 13 actions (check `tab_context_menu.actions()`).
- [ ] Right-clicking an empty area (`tabAt` < 0) does **not** open the menu.
- [ ] `Close Other` disabled when only 1 tab; enabled with >1.
- [ ] `Close All to the Left` disabled on the first tab; `Close All to the
      Right` disabled on the last tab.
- [ ] `Save`, `Rename`, `Copy` enabled only when a document is open.
- [ ] `Open Directory`, `Copy Path`, `Delete` enabled only when `path` is set.
- [ ] `_tab_ctx_close_others` keeps the clicked tab and removes all others.
- [ ] `_tab_ctx_close_left`/`_tab_ctx_close_right` remove only the correct side.
- [ ] `_tab_ctx_save` actually saves the clicked (now current) document.
- [ ] Rename updates `doc.path` and the tab label.

A reference test suite exists at `tests_py/test_tab_context_menu.py` in
ksnip_py; mirror its structure for your app.

---

## 8. Adaptation checklist (text editors)

| ksnip concept              | Your text editor equivalent                 |
|---------------------------|---------------------------------------------|
| image `canvas`            | the `QPlainTextEdit` / editor widget        |
| `canvas.has_image()`      | a document is loaded in that tab            |
| `canvas.state.path`       | `editor.doc_path`                           |
| `canvas.state.dirty`      | `editor.dirty`                              |
| `save_image()`            | write editor text to `doc_path`             |
| `save_image_as()`         | prompt for name, set `doc_path`, write      |
| `rename_current_image()`  | rename file on disk, update `doc_path`      |
| `copy_image()`            | copy editor text to clipboard               |
| `copy_image_path()`       | copy `doc_path` to clipboard                |
| `delete_current_image_file()` | delete file on disk, then close tab      |
| `open_image_directory()`  | open parent folder of `doc_path`            |

Keep the **close-* algorithms identical** (reverse iteration when closing
multiple tabs) — they are index-shift-safe and need no per-app changes.
