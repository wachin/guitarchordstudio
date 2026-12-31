"""ChordPages save-encoding chooser."""

from __future__ import annotations

from PyQt6.QtWidgets import QComboBox

from chordpages.ui.save_encoding_dialog import SaveEncodingDialog


def test_save_encoding_dialog_exposes_codecs_and_newlines(qtbot):
    dialog = SaveEncodingDialog()
    qtbot.addWidget(dialog)

    encoding = dialog.findChild(QComboBox, "saveEncodingComboBox")
    newline = dialog.findChild(QComboBox, "saveLineEndingComboBox")
    assert encoding is not None
    assert newline is not None
    assert encoding.count() == 6
    assert newline.count() == 3
    assert dialog.selected_codec() == "utf-8"
    assert dialog.selected_newline() == "\n"
