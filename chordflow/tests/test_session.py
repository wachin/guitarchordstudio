"""ChordFlow automatic session restore and file-change behavior."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtWidgets import QApplication, QMessageBox

from chordflow import main_window as main_window_module
from chordflow.config_manager import DEFAULT_CONFIG
from chordflow.session import SessionManager


def _window(monkeypatch, session: SessionManager):
    class MemoryConfig:
        def __init__(self, *_args, **_kwargs):
            self.values = dict(DEFAULT_CONFIG)

        def load(self):
            return dict(self.values)

        def save(self, config):
            self.values = dict(config)

    monkeypatch.setattr(main_window_module, "ConfigManager", MemoryConfig)
    application = QApplication.instance() or QApplication([])
    window = main_window_module.TextScrollerApp(session_manager=session)
    window._test_application = application
    return window


def test_chordflow_session_restores_clean_and_dirty_tabs(qtbot, monkeypatch, tmp_path):
    clean = tmp_path / "clean.txt"
    dirty = tmp_path / "dirty.txt"
    clean.write_text("clean", encoding="utf-8")
    dirty.write_text("disk", encoding="utf-8")
    session = SessionManager(tmp_path / "session")

    first = _window(monkeypatch, session)
    qtbot.addWidget(first)
    first.open_dropped_file(str(clean))
    first.open_dropped_file(str(dirty))
    first.get_current_text_widget().setPlainText("unsaved")
    first.get_current_text_widget().document().setModified(True)
    first.save_session()
    first.close()

    restored = _window(monkeypatch, session)
    qtbot.addWidget(restored)

    assert restored.tab_widget.count() == 2
    by_path = {}
    for index in range(restored.tab_widget.count()):
        widget = restored.tab_widget.widget(index)
        by_path[restored.opened_files[index]] = (
            widget.toPlainText(),
            widget.document().isModified(),
            restored.tab_widget.tabText(index),
        )
    assert by_path[str(clean)] == ("clean", False, "clean.txt")
    assert by_path[str(dirty)] == ("unsaved", True, "*dirty.txt")


def test_chordflow_reloads_externally_changed_file(qtbot, monkeypatch, tmp_path):
    path = tmp_path / "song.txt"
    path.write_text("old", encoding="utf-8")
    window = _window(monkeypatch, SessionManager(tmp_path / "session"))
    qtbot.addWidget(window)
    window.show()
    window.open_dropped_file(str(path))
    QApplication.processEvents()
    path.write_text("new from another program", encoding="utf-8")
    monkeypatch.setattr(
        QMessageBox,
        "question",
        lambda *args, **kwargs: QMessageBox.StandardButton.Yes,
    )

    window._check_external_changes()

    assert window.get_current_text_widget().toPlainText() == "new from another program"
    assert not window.get_current_text_widget().document().isModified()


def test_chordflow_encoding_and_line_ending_conversion(qtbot, monkeypatch):
    window = _window(monkeypatch, SessionManager())
    qtbot.addWidget(window)
    window.get_current_text_widget().setPlainText("letra\n")

    window.set_document_encoding("utf-16-le")
    window.set_document_line_ending("Windows (CRLF)")

    assert window._tab_encoding_info(window.tab_widget.currentIndex()) == (
        "utf-16-le",
        "Windows (CRLF)",
    )
    assert window.get_current_text_widget().document().isModified()
