"""Contextual help for the ChordFlow File menu."""

from __future__ import annotations

from PyQt6.QtGui import QKeySequence
from PyQt6.QtWidgets import QWidgetAction

from chordflow import main_window as main_window_module
from chordflow.config_manager import DEFAULT_CONFIG
from chordflow.session import SessionManager
from chordflow.ui import menu_help as menu_help_module


LABELS = [
    "Guardar",
    "Guardar como",
    "Guardar codificación como...",
    "Recargar desde disco",
    "Guardar una copia como...",
]
SHORTCUTS = ["Ctrl+S", "Ctrl+Shift+S", "", "Ctrl+Shift+R", ""]


class _MemoryConfig:
    def __init__(self, *_args, **_kwargs):
        self.values = dict(DEFAULT_CONFIG)

    def load(self):
        return dict(self.values)

    def save(self, config):
        self.values = dict(config)


def _window(monkeypatch, tmp_path):
    monkeypatch.setattr(main_window_module, "ConfigManager", _MemoryConfig)
    window = main_window_module.TextScrollerApp(
        session_manager=SessionManager(tmp_path / "session")
    )
    return window


def test_file_menu_rows_place_help_after_shortcut_column(
    qtbot, monkeypatch, tmp_path
):
    window = _window(monkeypatch, tmp_path)
    qtbot.addWidget(window)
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
    assert all(row.help_button.toolTip() == "Ayuda" for row in rows)
    assert all(row.help_button.accessibleName() == "Ayuda" for row in rows)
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
    qtbot, monkeypatch, tmp_path
):
    messages = []
    monkeypatch.setattr(
        menu_help_module.QMessageBox,
        "information",
        lambda _parent, title, text: messages.append((title, text)),
    )
    window = _window(monkeypatch, tmp_path)
    qtbot.addWidget(window)

    for row in window._help_menu_rows:
        row.help_button.click()

    assert [title for title, _text in messages] == LABELS
    assert all("Ejemplo:" in text for _title, text in messages)
    assert "Guardar una copia como" in messages[1][1]
    assert "A diferencia de" in messages[1][1]
    assert "Guardar como" in messages[4][1]
    assert "A diferencia de" in messages[4][1]
    assert "codificación" in messages[2][1]
    assert "Ctrl+Mayús+R" in messages[3][1]


def test_action_button_triggers_original_action(
    qtbot, monkeypatch, tmp_path
):
    window = _window(monkeypatch, tmp_path)
    qtbot.addWidget(window)
    row = window._help_menu_rows[0]
    calls = []
    row._action.triggered.disconnect()
    row._action.triggered.connect(lambda: calls.append(True))

    row.action_button.click()

    assert calls == [True]
