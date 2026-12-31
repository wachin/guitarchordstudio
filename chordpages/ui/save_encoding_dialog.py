"""Encoding and line-ending chooser for Save Encoding As."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QVBoxLayout,
    QWidget,
)


ENCODING_OPTIONS = (
    ("UTF-8", "utf-8"),
    ("UTF-16 LE", "utf-16-le"),
    ("UTF-16 BE", "utf-16-be"),
    ("UTF-8 with BOM", "utf-8-sig"),
    ("ANSI (Windows-1252)", "cp1252"),
    ("ISO-8859-1", "iso-8859-1"),
)
LINE_ENDING_OPTIONS = (
    ("Unix (LF)", "\n"),
    ("Windows (CRLF)", "\r\n"),
    ("Mac (CR)", "\r"),
)


class SaveEncodingDialog(QDialog):
    """Choose an encoding and line-ending style before saving."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(self.tr("Save Encoding As"))
        self.setMinimumWidth(380)

        self.encoding_combo = QComboBox(self)
        self.encoding_combo.setObjectName("saveEncodingComboBox")
        for label, codec in ENCODING_OPTIONS:
            self.encoding_combo.addItem(label, codec)

        self.line_ending_combo = QComboBox(self)
        self.line_ending_combo.setObjectName("saveLineEndingComboBox")
        for label, newline in LINE_ENDING_OPTIONS:
            self.line_ending_combo.addItem(label, newline)

        form = QFormLayout()
        form.addRow(self.tr("Encoding:"), self.encoding_combo)
        form.addRow(self.tr("Line endings:"), self.line_ending_combo)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel,
            parent=self,
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def selected_codec(self) -> str:
        return str(self.encoding_combo.currentData() or "utf-8")

    def selected_newline(self) -> str:
        return str(self.line_ending_combo.currentData() or "\n")


__all__ = [
    "ENCODING_OPTIONS",
    "LINE_ENDING_OPTIONS",
    "SaveEncodingDialog",
]
