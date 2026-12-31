"""ChordFlow right-click tab menu and actions."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QCoreApplication
from PyQt6.QtWidgets import QApplication, QMessageBox

from chordflow import main_window as main_window_module
from chordflow.config_manager import DEFAULT_CONFIG


def _window(monkeypatch) -> main_window_module.TextScrollerApp:
    class MemoryConfig:
        def __init__(self, *_args, **_kwargs):
            self.values = dict(DEFAULT_CONFIG)

        def load(self):
            return dict(self.values)

        def save(self, config):
            self.values = dict(config)

    monkeypatch.setattr(main_window_module, "ConfigManager", MemoryConfig)
    application = QApplication.instance() or QApplication([])
    window = main_window_module.TextScrollerApp()
    window._test_application = application
    return window


def test_chordflow_tab_context_menu_has_all_actions(qtbot, monkeypatch):
    window = _window(monkeypatch)
    qtbot.addWidget(window)

    sources = (
        "Close",
        "Close others",
        "Close all",
        "Close all to the left",
        "Close all to the right",
        "Save",
        "Save as",
        "Save all",
        "Rename",
        "Open directory",
        "Copy",
        "Copy path",
        "Delete",
        "Pin tab",
        "Close all unchanged",
    )
    labels = [
        action.text()
        for action in window.tab_context_menu.actions()
        if action.text()
    ]
    assert labels == [
        QCoreApplication.translate("TextScrollerApp", source) for source in sources
    ]
    assert all(
        not action.icon().isNull()
        for action in window.tab_context_menu.actions()
        if action.text()
    )


def test_chordflow_context_close_others_keeps_target(qtbot, monkeypatch):
    window = _window(monkeypatch)
    qtbot.addWidget(window)
    window.add_new_tab(content="one")
    window.add_new_tab(content="two")
    window.add_new_tab(content="three")
    target = window.tab_widget.widget(3)
    window._context_tab_index = 3

    window._tab_ctx_close_others()

    assert window.tab_widget.count() == 1
    assert window.tab_widget.widget(0) is target
    assert target.toPlainText() == "three"


def test_chordflow_context_copy_and_copy_path(qtbot, monkeypatch, tmp_path):
    path = tmp_path / "song.txt"
    path.write_text("letra\n", encoding="utf-8")
    window = _window(monkeypatch)
    qtbot.addWidget(window)
    window.add_new_tab(content="contenido", file_path=str(path))
    index = window.tab_widget.indexOf(window.tab_widget.currentWidget())
    window._context_tab_index = index

    window._tab_ctx_copy()
    assert QApplication.clipboard().text() == "contenido"
    window._tab_ctx_copy_path()
    assert QApplication.clipboard().text() == str(path)


def test_chordflow_context_rename_and_delete(qtbot, monkeypatch, tmp_path):
    path = tmp_path / "old.txt"
    path.write_text("letra\n", encoding="utf-8")
    window = _window(monkeypatch)
    qtbot.addWidget(window)
    window.add_new_tab(content="letra", file_path=str(path))
    index = window.tab_widget.indexOf(window.tab_widget.currentWidget())
    window._context_tab_index = index
    monkeypatch.setattr(
        main_window_module.QInputDialog,
        "getText",
        lambda *args, **kwargs: ("new.txt", True),
    )

    window.tab_widget.setCurrentIndex(index)
    window.rename_current()

    new_path = tmp_path / "new.txt"
    assert new_path.is_file()
    assert not path.exists()
    assert window.opened_files[index] == str(new_path)
    assert window.tab_widget.tabText(index) == "new.txt"

    window._context_tab_index = index
    monkeypatch.setattr(
        QMessageBox,
        "question",
        lambda *args, **kwargs: QMessageBox.StandardButton.Yes,
    )
    window._tab_ctx_delete()
    assert not new_path.exists()


def test_chordflow_context_close_left_and_right(qtbot, monkeypatch):
    window = _window(monkeypatch)
    qtbot.addWidget(window)
    window.add_new_tab(content="two")
    window.add_new_tab(content="three")
    window.add_new_tab(content="target")
    target = window.tab_widget.currentWidget()
    window._context_tab_index = 3

    window._tab_ctx_close_left()
    assert window.tab_widget.count() == 1
    assert window.tab_widget.widget(0) is target

    window.add_new_tab(content="right")
    window._context_tab_index = 0
    window._tab_ctx_close_right()
    assert window.tab_widget.count() == 1
    assert window.tab_widget.widget(0) is target


def test_chordflow_copy_publishes_only_plain_text(qtbot, monkeypatch):
    window = _window(monkeypatch)
    qtbot.addWidget(window)
    widget = window.get_current_text_widget()
    widget.setPlainText("C    G\nletra correcta")
    cursor = widget.textCursor()
    cursor.setPosition(0)
    cursor.setPosition(6, cursor.MoveMode.KeepAnchor)
    widget.setTextCursor(cursor)

    widget.copy()

    clipboard = QApplication.clipboard()
    assert clipboard.text() == "C    G"
    assert not clipboard.mimeData().hasHtml()
