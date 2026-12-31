"""Right-click tab context menu and its actions."""

from __future__ import annotations

from pathlib import Path

import pytest
from PyQt6.QtCore import QPoint
from PyQt6.QtGui import QKeySequence
from PyQt6.QtWidgets import QApplication, QMessageBox

import chordpages.main_window as main_window_module
from chordpages.main_window import MainWindow
from chordpages.settings import SettingsManager


def _window(tmp_path, text: str = "") -> MainWindow:
    settings = SettingsManager.from_file(tmp_path / "chordpages-settings.json")
    window = MainWindow(settings=settings)
    if text:
        window.editor.set_text(text)
    return window


def test_tab_context_menu_exposes_all_actions(qtbot, tmp_path):
    window = _window(tmp_path)
    qtbot.addWidget(window)

    actions = [
        action for action in window.tab_context_menu.actions() if action.text()
    ]
    assert [action.text() for action in actions] == [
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
    ]
    assert window._ctx_close.shortcut().toString() == QKeySequence(
        QKeySequence.StandardKey.Close
    ).toString()
    assert all(not action.icon().isNull() for action in actions)


def test_context_close_others_keeps_clicked_tab(qtbot, tmp_path):
    window = _window(tmp_path)
    qtbot.addWidget(window)
    window.add_document_tab("second")
    window.add_document_tab("third")
    window._context_tab_index = 1

    window._tab_ctx_close_others()

    assert window.tabs.count() == 1
    assert window.editor.text() == "second"


def test_context_copy_and_copy_path(qtbot, tmp_path):
    path = tmp_path / "song.pro"
    path.write_text("C    G\nletra\n", encoding="utf-8")
    window = _window(tmp_path)
    qtbot.addWidget(window)
    window.add_document_tab(text="contenido", path=path)
    window._context_tab_index = window.tabs.indexOf(window.editor)

    window._tab_ctx_copy()
    assert QApplication.clipboard().text() == "contenido"
    window._tab_ctx_copy_path()
    assert QApplication.clipboard().text() == str(path.resolve(strict=False))


def test_context_rename_updates_file_and_path(qtbot, tmp_path, monkeypatch):
    path = tmp_path / "old.pro"
    path.write_text("letra\n", encoding="utf-8")
    window = _window(tmp_path)
    qtbot.addWidget(window)
    window.add_document_tab(text="letra", path=path)
    window._context_tab_index = window.tabs.indexOf(window.editor)
    monkeypatch.setattr(
        main_window_module.QInputDialog,
        "getText",
        lambda *args, **kwargs: ("new.pro", True),
    )

    window._tab_ctx_rename()

    new_path = tmp_path / "new.pro"
    assert new_path.is_file()
    assert not path.exists()
    assert window.current_path == new_path.resolve(strict=False)
    assert window.tabs.tabText(window.tabs.currentIndex()) == "new.pro"


def test_context_delete_removes_file_and_tab(qtbot, tmp_path, monkeypatch):
    path = tmp_path / "delete-me.pro"
    path.write_text("letra\n", encoding="utf-8")
    window = _window(tmp_path)
    qtbot.addWidget(window)
    window.add_document_tab(text="letra", path=path)
    window._context_tab_index = window.tabs.indexOf(window.editor)
    monkeypatch.setattr(
        QMessageBox,
        "question",
        lambda *args, **kwargs: QMessageBox.StandardButton.Yes,
    )

    window._tab_ctx_delete()

    assert not path.exists()
    assert window.tabs.count() == 1


def test_context_close_left_and_right(qtbot, tmp_path):
    window = _window(tmp_path)
    qtbot.addWidget(window)
    for text in ("two", "three", "four"):
        window.add_document_tab(text)
    target = window.add_document_tab("target")
    third = window.tabs.widget(2)
    window._context_tab_index = 2

    window._tab_ctx_close_left()

    assert window.tabs.count() == 3
    assert window.tabs.widget(0) is third
    window._context_tab_index = window.tabs.indexOf(third)
    window._tab_ctx_close_right()

    assert window.tabs.count() == 1
    assert window.tabs.widget(0) is third


def test_context_close_all_leaves_one_blank_tab(qtbot, tmp_path):
    window = _window(tmp_path)
    qtbot.addWidget(window)
    window.add_document_tab("two")
    window.add_document_tab("three")

    window._tab_ctx_close_all()

    assert window.tabs.count() == 1
    assert window.editor.text() == ""
