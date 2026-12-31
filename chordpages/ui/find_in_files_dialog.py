"""Find and replace across files for ChordPages."""

from __future__ import annotations

import fnmatch
import os
import re
from pathlib import Path

import chardet
from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)


class FindInFilesDialog(QDialog):
    """Search and replace a pattern across files in a folder."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_widget = parent
        self.setWindowTitle(self.tr("Find in Files"))
        self.resize(700, 520)

        layout = QVBoxLayout(self)

        form = QGridLayout()
        layout.addLayout(form)

        form.addWidget(QLabel(self.tr("Folder:")), 0, 0)
        self.dir_edit = QLineEdit(os.getcwd())
        form.addWidget(self.dir_edit, 0, 1)
        browse_button = QPushButton(self.tr("Browse..."))
        form.addWidget(browse_button, 0, 2)

        form.addWidget(
            QLabel(self.tr("Patterns (separated by ;):")), 1, 0
        )
        self.patterns = QLineEdit("*.txt;*.md;*.chord;*.pro")
        form.addWidget(self.patterns, 1, 1, 1, 2)

        form.addWidget(QLabel(self.tr("Find:")), 2, 0)
        self.find_edit = QLineEdit()
        form.addWidget(self.find_edit, 2, 1, 1, 2)

        form.addWidget(QLabel(self.tr("Replace with:")), 3, 0)
        self.replace_edit = QLineEdit()
        form.addWidget(self.replace_edit, 3, 1, 1, 2)

        options = QHBoxLayout()
        layout.addLayout(options)
        self.case_cb = QCheckBox(self.tr("Case sensitive"))
        self.word_cb = QCheckBox(self.tr("Whole words"))
        self.regex_cb = QCheckBox(self.tr("Use regular expressions"))
        self.recursive_cb = QCheckBox(self.tr("Search recursively"))
        self.recursive_cb.setChecked(True)
        options.addWidget(self.case_cb)
        options.addWidget(self.word_cb)
        options.addWidget(self.regex_cb)
        options.addWidget(self.recursive_cb)
        options.addStretch(1)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(
            [
                self.tr("File"),
                self.tr("Line"),
                self.tr("Col"),
                self.tr("Preview"),
            ]
        )
        self.table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )
        self.table.horizontalHeader().setSectionResizeMode(
            3, QHeaderView.ResizeMode.Stretch
        )
        layout.addWidget(self.table, 1)

        buttons = QHBoxLayout()
        layout.addLayout(buttons)
        self.btn_search = QPushButton(self.tr("Search"))
        self.btn_replace_sel = QPushButton(self.tr("Replace in Files"))
        self.btn_close = QPushButton(self.tr("Close"))
        buttons.addWidget(self.btn_search)
        buttons.addWidget(self.btn_replace_sel)
        buttons.addStretch(1)
        buttons.addWidget(self.btn_close)

        browse_button.clicked.connect(self._browse)
        self.btn_search.clicked.connect(self._do_search)
        self.btn_replace_sel.clicked.connect(self._do_replace_all)
        self.btn_close.clicked.connect(self.close)
        self.table.cellDoubleClicked.connect(self._open_match)

    def _browse(self) -> None:
        directory = QFileDialog.getExistingDirectory(
            self,
            self.tr("Choose folder"),
            self.dir_edit.text() or os.getcwd(),
        )
        if directory:
            self.dir_edit.setText(directory)

    def _iter_files(
        self, root: str, patterns: str, recursive: bool = True
    ):
        matches = [
            pattern.strip()
            for pattern in patterns.split(";")
            if pattern.strip()
        ] or ["*"]

        if recursive:
            for base, _directories, files in os.walk(root):
                for name in files:
                    if any(
                        fnmatch.fnmatch(name, pattern)
                        for pattern in matches
                    ):
                        yield os.path.join(base, name)
            return

        for name in os.listdir(root):
            file_path = os.path.join(root, name)
            if os.path.isfile(file_path) and any(
                fnmatch.fnmatch(name, pattern) for pattern in matches
            ):
                yield file_path

    def _compile(self, text: str):
        flags = 0 if self.case_cb.isChecked() else re.IGNORECASE
        pattern = text if self.regex_cb.isChecked() else re.escape(text)
        if self.word_cb.isChecked():
            pattern = r"\b" + pattern + r"\b"
        return re.compile(pattern, flags)

    def _do_search(self) -> None:
        self.table.setRowCount(0)
        root = self.dir_edit.text().strip() or os.getcwd()
        query = self.find_edit.text()
        if not query:
            return

        try:
            expression = self._compile(query)
        except re.error as error:
            QMessageBox.warning(
                self, self.tr("Invalid expression"), str(error)
            )
            return

        for file_path in self._iter_files(
            root,
            self.patterns.text(),
            self.recursive_cb.isChecked(),
        ):
            try:
                raw = Path(file_path).read_bytes()
                encoding = (
                    chardet.detect(raw).get("encoding") or "utf-8"
                )
                text = raw.decode(encoding, errors="ignore")
            except (OSError, UnicodeError):
                continue

            for line_number, line in enumerate(
                text.splitlines(), start=1
            ):
                for match in expression.finditer(line):
                    row = self.table.rowCount()
                    self.table.insertRow(row)
                    self.table.setItem(
                        row, 0, QTableWidgetItem(file_path)
                    )
                    self.table.setItem(
                        row, 1, QTableWidgetItem(str(line_number))
                    )
                    self.table.setItem(
                        row,
                        2,
                        QTableWidgetItem(str(match.start() + 1)),
                    )
                    self.table.setItem(
                        row, 3, QTableWidgetItem(line.strip())
                    )

    def _do_replace_all(self) -> None:
        root = self.dir_edit.text().strip() or os.getcwd()
        query = self.find_edit.text()
        replacement = self.replace_edit.text()
        if not query:
            return

        try:
            expression = self._compile(query)
        except re.error as error:
            QMessageBox.warning(
                self, self.tr("Invalid expression"), str(error)
            )
            return

        count_total = 0
        files_changed = 0
        for file_path in self._iter_files(
            root,
            self.patterns.text(),
            self.recursive_cb.isChecked(),
        ):
            try:
                raw = Path(file_path).read_bytes()
                encoding = (
                    chardet.detect(raw).get("encoding") or "utf-8"
                )
                text = raw.decode(encoding, errors="ignore")
                new_text, count = expression.subn(replacement, text)
                if count > 0:
                    with open(
                        file_path,
                        "w",
                        encoding=encoding,
                        newline="",
                    ) as output:
                        output.write(new_text)
                    count_total += count
                    files_changed += 1
            except (OSError, UnicodeError):
                continue

        QMessageBox.information(
            self,
            self.tr("Replace in Files"),
            self.tr(
                "Replacements: {count}\nFiles modified: {files}"
            ).format(count=count_total, files=files_changed),
        )

    def _open_match(self, row: int, _column: int) -> None:
        file_path = self.table.item(row, 0).text()
        line = int(self.table.item(row, 1).text())
        column = int(self.table.item(row, 2).text())
        parent = self.parent_widget
        if parent is None or not hasattr(parent, "load_path"):
            return
        parent.load_path(Path(file_path))
        editor = getattr(parent, "editor", None)
        if editor is None:
            return
        lines = editor.text().splitlines(keepends=True)
        line_index = max(0, min(line - 1, max(0, len(lines) - 1)))
        offset = sum(len(item) for item in lines[:line_index])
        offset += max(0, column - 1)
        editor.set_cursor_position(offset)


__all__ = ["FindInFilesDialog"]
