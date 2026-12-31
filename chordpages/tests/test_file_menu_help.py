"""Contextual help for the ChordPages File menu."""

from __future__ import annotations

from PyQt6.QtGui import QKeySequence
from PyQt6.QtWidgets import QWidgetAction

from chordpages.i18n import install_translations
from chordpages.main_window import MainWindow
from chordpages.settings import SettingsManager
from chordpages.ui import menu_help as menu_help_module


LABELS = [
    "Save",
    "Save As...",
    "Save Encoding As...",
    "Reload from Disk",
    "Save a Copy As...",
]
SHORTCUTS = ["Ctrl+S", "Ctrl+Shift+S", "", "Ctrl+Shift+R", ""]


def _window(qtbot, tmp_path, monkeypatch):
    messages = []
    monkeypatch.setattr(
        menu_help_module.QMessageBox,
        "information",
        lambda _parent, title, text: messages.append((title, text)),
    )
    window = MainWindow(
        settings=SettingsManager.from_file(tmp_path / "settings.json")
    )
    qtbot.addWidget(window)
    return window, messages


def test_file_menu_rows_place_help_after_shortcut_column(
    qtbot, tmp_path, monkeypatch
):
    window, _messages = _window(qtbot, tmp_path, monkeypatch)
    rows = window._help_menu_rows

    assert [row.action_button.text() for row in rows] == LABELS
    assert [
        row._action.shortcut() for row in rows
    ] == [QKeySequence(shortcut) for shortcut in SHORTCUTS]
    assert [
        row.shortcut_label.text() for row in rows
    ] == [
        row._action.shortcut().toString(
            QKeySequence.SequenceFormat.NativeText
        )
        for row in rows
    ]
    assert all(not row.help_button.icon().isNull() for row in rows)
    assert all(row.help_button.toolTip() == "Help" for row in rows)
    assert all(row.help_button.accessibleName() == "Help" for row in rows)
    for row in rows:
        layout = row.layout()
        assert layout.indexOf(row.action_button) < layout.indexOf(
            row.shortcut_label
        ) < layout.indexOf(row.help_button)

    widget_actions = [
        action
        for action in window.file_menu.actions()
        if isinstance(action, QWidgetAction)
    ]
    assert [action.defaultWidget() for action in widget_actions] == rows


def test_help_buttons_explain_actions_with_examples(
    qtbot, tmp_path, monkeypatch
):
    window, messages = _window(qtbot, tmp_path, monkeypatch)

    for row in window._help_menu_rows:
        row.help_button.click()

    assert [title for title, _text in messages] == LABELS
    assert all("Example:" in text for _title, text in messages)
    assert "Save a Copy As" in messages[1][1]
    assert "Unlike" in messages[1][1]
    assert "Save As" in messages[4][1]
    assert "Unlike" in messages[4][1]
    assert "encoding" in messages[2][1]
    assert "Ctrl+Shift+R" in messages[3][1]


def test_action_button_triggers_original_action(
    qtbot, tmp_path, monkeypatch
):
    window, _messages = _window(qtbot, tmp_path, monkeypatch)
    row = window._help_menu_rows[0]
    calls = []
    row._action.triggered.disconnect()
    row._action.triggered.connect(lambda: calls.append(True))

    row.action_button.click()

    assert calls == [True]


def test_spanish_catalog_translates_help(qapp, qtbot, tmp_path, monkeypatch):
    install_translations(qapp, "es")
    try:
        window, messages = _window(qtbot, tmp_path, monkeypatch)
        for row in window._help_menu_rows:
            row.help_button.click()
        assert all(row.help_button.toolTip() == "Ayuda" for row in window._help_menu_rows)
        assert all("Ejemplo:" in text for _title, text in messages)
    finally:
        install_translations(qapp, "en")
