"""ChordPages find and replace bar."""

from __future__ import annotations

from PyQt6.QtCore import QPoint
from PyQt6.QtGui import QKeySequence

from chordpages.i18n import install_translations
from chordpages.main_window import MainWindow
from chordpages.settings import SettingsManager


def _window(qtbot, tmp_path):
    window = MainWindow(
        settings=SettingsManager.from_file(tmp_path / "settings.json")
    )
    qtbot.addWidget(window)
    return window


def test_edit_menu_uses_kate_shortcuts(
    qtbot, tmp_path
):
    window = _window(qtbot, tmp_path)

    assert window.find_action.text() == "Find"
    assert window.replace_action.text() == "Replace"
    assert window.find_action.shortcut() == QKeySequence("Ctrl+F")
    assert window.replace_action.shortcut() == QKeySequence("Ctrl+R")
    assert (
        window.find_in_files_action.text()
        == "Find/Replace in Files..."
    )
    assert window.find_in_files_action.shortcut() == QKeySequence(
        "Ctrl+Shift+F"
    )
    assert window.reload_action.shortcut() == QKeySequence("Ctrl+Shift+R")


def test_find_bar_is_compact_and_has_custom_icons(
    qtbot, tmp_path
):
    window = _window(qtbot, tmp_path)
    window.resize(690, 583)
    window.show()
    window.show_find_panel()
    qtbot.wait(0)

    assert window.search_panel.isVisible()
    assert window.find_row.isVisible()
    assert not window.replace_row.isVisible()
    assert window.search_panel.height() <= 30
    assert window.find_row.height() <= 24
    assert window.find_label.text() == "Find:"
    assert window.find_next_btn.toolTip() == "Next match"
    assert window.find_prev_btn.toolTip() == "Previous match"
    assert window.match_case_cb.toolTip() == "Match case"
    assert window.regex_cb.toolTip() == "Regular expressions"
    assert window.close_search_btn.toolTip() == "Close search"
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


def test_replace_bar_appears_below_and_close_hides_both(
    qtbot, tmp_path
):
    window = _window(qtbot, tmp_path)
    window.resize(690, 583)
    window.show()
    window.show_replace_panel()
    qtbot.wait(0)

    assert window.search_panel.isVisible()
    assert window.replace_row.isVisible()
    assert window.search_panel.height() <= 55
    assert window.replace_label.text() == "Replace:"
    assert window.replace_btn.text() == "Replace"
    assert window.replace_all_btn.text() == "Replace All"
    assert window.find_row.y() < window.replace_row.y()

    central = window.centralWidget()
    tabs_bottom = window.tabs.mapTo(
        central, QPoint(0, window.tabs.height())
    ).y()
    panel_top = window.search_panel.mapTo(central, QPoint(0, 0)).y()
    assert tabs_bottom <= panel_top

    window.editor.set_text("one two one")
    window.find_input.setText("one")
    assert window.search_panel.isVisible()
    window.show_replace_panel()
    window.find_next()
    assert sum(
        len(page.editor.extraSelections())
        for page in window.editor.pages()
    ) > 0

    window.close_search_btn.click()
    assert not window.search_panel.isVisible()
    assert all(
        not page.editor.extraSelections()
        for page in window.editor.pages()
    )


def test_find_navigation_highlighting_and_case_option(
    qtbot, tmp_path
):
    window = _window(qtbot, tmp_path)
    text = "foo bar foo Foo\n" * 80
    window.editor.set_text(text)
    assert window.editor.page_count() > 1
    window.show_find_panel()
    window.find_input.setText("foo")

    highlight_count = sum(
        len(page.editor.extraSelections())
        for page in window.editor.pages()
    )
    assert highlight_count == 240
    window.find_next()
    assert window.editor.selection_offsets() == (0, 3)
    window.find_next()
    assert window.editor.selection_offsets() == (8, 11)
    window.find_previous()
    assert window.editor.selection_offsets() == (0, 3)
    window.find_previous()
    assert window.editor.selection_offsets()[0] > 0
    assert window.editor.active_page() is window.editor.pages()[-1]

    window.match_case_cb.setChecked(True)
    highlight_count = sum(
        len(page.editor.extraSelections())
        for page in window.editor.pages()
    )
    assert highlight_count == 160


def test_find_reaches_a_match_on_a_later_page(
    qtbot, tmp_path
):
    window = _window(qtbot, tmp_path)
    text = "foo bar\n" + ("line\n" * 80) + "target\n"
    window.editor.set_text(text)
    assert window.editor.page_count() > 1
    window.show_find_panel()
    window.find_input.setText("target")

    window.find_next()

    offset = text.index("target")
    assert window.editor.selection_offsets() == (offset, offset + 6)
    assert window.editor.active_page() is window.editor.pages()[-1]


def test_replace_one_and_replace_all_across_pages(
    qtbot, tmp_path
):
    window = _window(qtbot, tmp_path)
    window.editor.set_text("foo foo Foo\n" * 80)
    window.show_replace_panel()
    window.find_input.setText("foo")
    window.replace_input.setText("bar")

    window.find_next()
    window.replace_one()

    assert window.editor.text().startswith("bar foo Foo\n")
    window.replace_all()
    assert window.editor.text() == "bar bar bar\n" * 80


def test_regex_replace_and_invalid_regex(
    qtbot, tmp_path
):
    window = _window(qtbot, tmp_path)
    window.editor.set_text("foo foo")
    window.show_replace_panel()
    window.regex_cb.setChecked(True)
    window.find_input.setText("f(o+)")
    window.replace_input.setText(r"b\1")

    window.replace_all()

    assert window.editor.text() == "boo boo"
    window.find_input.setText("(")
    assert not window.find_next_btn.isEnabled()
    assert not window.find_prev_btn.isEnabled()
    assert not window.replace_btn.isEnabled()
    assert not window.replace_all_btn.isEnabled()
    assert all(
        not page.editor.extraSelections()
        for page in window.editor.pages()
    )
    window.find_next()
    window.replace_all()


def test_spanish_search_labels_and_live_retranslation(
    qapp, qtbot, tmp_path
):
    window = _window(qtbot, tmp_path)
    install_translations(qapp, "es")
    try:
        window._retranslate_ui()
        assert window.find_action.text() == "Buscar"
        assert window.replace_action.text() == "Sustituir"
        assert (
            window.find_in_files_action.text()
            == "Buscar/Sustituir en archivos..."
        )
        assert window.find_label.text() == "Buscar:"
        assert window.replace_label.text() == "Sustituir:"
        assert window.replace_btn.text() == "Sustituir"
        assert window.replace_all_btn.text() == "Sustituir todo"
        assert window.find_next_btn.toolTip() == "Ir a la siguiente coincidencia"
        assert window.find_prev_btn.toolTip() == "Ir a la anterior coincidencia"
    finally:
        install_translations(qapp, "en")
