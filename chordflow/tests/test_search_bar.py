"""ChordFlow compact find and replace bar."""

from __future__ import annotations

from PyQt6.QtCore import QPoint
from PyQt6.QtGui import QKeySequence

from chordflow import main_window as main_window_module
from chordflow.config_manager import DEFAULT_CONFIG
from chordflow.session import SessionManager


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


def test_edit_menu_uses_kate_shortcuts_and_terms(
    qtbot, monkeypatch, tmp_path
):
    window = _window(monkeypatch, tmp_path)
    qtbot.addWidget(window)

    assert window.find_action.text() == "Buscar"
    assert window.replace_action.text() == "Sustituir"
    assert window.find_action.shortcut() == QKeySequence("Ctrl+F")
    assert window.replace_action.shortcut() == QKeySequence("Ctrl+R")
    assert window.find_in_files_action.text() == "Buscar/Sustituir en archivos..."
    reload_row = next(
        row
        for row in window._help_menu_rows
        if row.action_button.text() == "Recargar desde disco"
    )
    assert reload_row._action.shortcut() == QKeySequence("Ctrl+Shift+R")


def test_find_bar_is_compact_and_has_own_icon_buttons(
    qtbot, monkeypatch, tmp_path
):
    window = _window(monkeypatch, tmp_path)
    qtbot.addWidget(window)
    window.resize(690, 583)
    window.show()
    window.show_find_panel()
    qtbot.wait(0)

    assert window.search_panel.isVisible()
    assert window.find_row.isVisible()
    assert not window.replace_row.isVisible()
    assert window.search_panel.height() <= 24
    assert window.find_row.height() <= 24
    assert window.find_label.text() == "Buscar:"
    assert window.find_next_btn.toolTip() == "Ir a la siguiente coincidencia"
    assert window.find_prev_btn.toolTip() == "Ir a la anterior coincidencia"
    assert (
        window.match_case_cb.toolTip()
        == "Distinguir mayúsculas y minúsculas"
    )
    assert window.regex_cb.toolTip() == "Expresiones regulares"
    assert window.close_search_btn.toolTip() == "Cerrar búsqueda"
    for button in (
        window.find_next_btn,
        window.find_prev_btn,
        window.match_case_cb,
        window.regex_cb,
        window.close_search_btn,
    ):
        assert not button.icon().isNull()
        assert button.width() == 22
        assert button.height() == 22

    layout = window.find_row.layout()
    assert (
        layout.indexOf(window.find_label)
        < layout.indexOf(window.find_input)
        < layout.indexOf(window.find_next_btn)
        < layout.indexOf(window.find_prev_btn)
        < layout.indexOf(window.match_case_cb)
        < layout.indexOf(window.regex_cb)
        < layout.indexOf(window.close_search_btn)
    )
    assert layout.indexOf(window.close_search_btn) == layout.count() - 1


def test_replace_bar_adds_second_compact_row(
    qtbot, monkeypatch, tmp_path
):
    window = _window(monkeypatch, tmp_path)
    qtbot.addWidget(window)
    window.resize(690, 583)
    window.show()
    window.show_replace_panel()
    qtbot.wait(0)

    assert window.search_panel.isVisible()
    assert window.replace_row.isVisible()
    assert window.search_panel.height() <= 47
    assert window.replace_row.height() <= 24
    assert window.replace_label.text() == "Sustituir:"
    assert window.replace_btn.text() == "Sustituir"
    assert window.replace_all_btn.text() == "Sustituir todo"
    assert window.start_button.height() <= 24
    assert window.speed_slider.height() <= 18
    assert window.encoding_label.height() <= 18

    central = window.centralWidget()
    find_y = window.search_panel.mapTo(central, QPoint(0, 0)).y()
    speed_y = window.start_button.mapTo(central, QPoint(0, 0)).y()
    encoding_y = window.encoding_label.mapTo(central, QPoint(0, 0)).y()
    assert find_y < speed_y < encoding_y

    window.show_find_panel()
    assert window.search_panel.isVisible()
    assert not window.replace_row.isVisible()
    window.close_search_btn.click()
    assert not window.search_panel.isVisible()
    assert window.get_current_text_widget().extraSelections() == []


def test_find_next_previous_and_case_option(
    qtbot, monkeypatch, tmp_path
):
    window = _window(monkeypatch, tmp_path)
    qtbot.addWidget(window)
    editor = window.get_current_text_widget()
    editor.setPlainText("foo bar foo Foo")
    window.show_find_panel()
    window.find_input.setText("foo")

    assert len(editor.extraSelections()) == 3
    window.find_next()
    assert editor.textCursor().selectedText() == "foo"
    window.find_next()
    assert editor.textCursor().selectionStart() == 8
    window.find_previous()
    assert editor.textCursor().selectionStart() == 0

    window.match_case_cb.setChecked(True)
    assert len(editor.extraSelections()) == 2


def test_replace_one_replace_all_and_undo(
    qtbot, monkeypatch, tmp_path
):
    window = _window(monkeypatch, tmp_path)
    qtbot.addWidget(window)
    editor = window.get_current_text_widget()
    editor.setPlainText("foo foo Foo")
    window.show_replace_panel()
    window.find_input.setText("foo")
    window.replace_input.setText("bar")

    window.find_next()
    window.replace_one()
    assert editor.toPlainText() == "bar foo Foo"
    window.replace_one()
    assert editor.toPlainText() == "bar bar Foo"

    window.replace_all()
    assert editor.toPlainText() == "bar bar bar"
    editor.undo()
    assert editor.toPlainText() == "bar bar Foo"


def test_regex_replace_and_invalid_regex(
    qtbot, monkeypatch, tmp_path
):
    window = _window(monkeypatch, tmp_path)
    qtbot.addWidget(window)
    editor = window.get_current_text_widget()
    editor.setPlainText("foo foo")
    window.show_replace_panel()
    window.regex_cb.setChecked(True)
    window.find_input.setText("f(o+)")
    window.replace_input.setText(r"b\1")

    window.replace_all()
    assert editor.toPlainText() == "boo boo"

    window.find_input.setText("(")
    qtbot.wait(0)
    assert not window.find_next_btn.isEnabled()
    assert not window.find_prev_btn.isEnabled()
    assert not window.replace_btn.isEnabled()
    assert not window.replace_all_btn.isEnabled()
    assert editor.extraSelections() == []
    window.find_next()
    window.replace_all()
