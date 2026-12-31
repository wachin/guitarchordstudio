"""Find and replace across files in ChordPages."""

from __future__ import annotations

from pathlib import Path

from chordpages.i18n import install_translations
from chordpages.main_window import MainWindow
from chordpages.settings import SettingsManager
from chordpages.ui import find_in_files_dialog as dialog_module
from chordpages.ui.find_in_files_dialog import FindInFilesDialog


def _window(qtbot, tmp_path):
    window = MainWindow(
        settings=SettingsManager.from_file(tmp_path / "settings.json")
    )
    qtbot.addWidget(window)
    return window


def _dialog(qtbot, window, root: Path):
    dialog = FindInFilesDialog(window)
    qtbot.addWidget(dialog)
    dialog.dir_edit.setText(str(root))
    dialog.patterns.setText("*.txt")
    return dialog


def test_find_in_files_lists_matches_and_opens_them(
    qtbot, tmp_path
):
    path = tmp_path / "song.txt"
    path.write_text("letra\nfoo bar foo\n", encoding="utf-8")
    window = _window(qtbot, tmp_path)
    dialog = _dialog(qtbot, window, tmp_path)
    dialog.find_edit.setText("foo")

    dialog._do_search()

    assert dialog.table.rowCount() == 2
    assert dialog.table.item(0, 0).text() == str(path)
    assert dialog.table.item(0, 1).text() == "2"
    assert dialog.table.item(0, 2).text() == "1"
    assert dialog.table.item(1, 2).text() == "9"

    dialog._open_match(0, 0)

    assert window.current_path == path.resolve(strict=False)
    assert window.editor.cursor_offset() == len("letra\n")


def test_find_in_files_case_whole_word_and_regex(
    qtbot, tmp_path
):
    (tmp_path / "song.txt").write_text(
        "Foo foo foobar\n", encoding="utf-8"
    )
    window = _window(qtbot, tmp_path)
    dialog = _dialog(qtbot, window, tmp_path)
    dialog.find_edit.setText("foo")

    dialog._do_search()
    assert dialog.table.rowCount() == 3

    dialog.case_cb.setChecked(True)
    dialog.word_cb.setChecked(True)
    dialog._do_search()
    assert dialog.table.rowCount() == 1

    dialog.case_cb.setChecked(True)
    dialog.word_cb.setChecked(False)
    dialog.regex_cb.setChecked(True)
    dialog.find_edit.setText("f(o+)")
    dialog._do_search()
    assert dialog.table.rowCount() == 2


def test_replace_in_files_updates_disk_and_reports_counts(
    qtbot, monkeypatch, tmp_path
):
    first = tmp_path / "one.txt"
    second = tmp_path / "two.txt"
    first.write_text("foo foo\n", encoding="utf-8")
    second.write_text("foo\n", encoding="utf-8")
    window = _window(qtbot, tmp_path)
    dialog = _dialog(qtbot, window, tmp_path)
    dialog.find_edit.setText("foo")
    dialog.replace_edit.setText("bar")
    messages = []
    monkeypatch.setattr(
        dialog_module.QMessageBox,
        "information",
        lambda _parent, title, text: messages.append((title, text)),
    )

    dialog._do_replace_all()

    assert first.read_text(encoding="utf-8") == "bar bar\n"
    assert second.read_text(encoding="utf-8") == "bar\n"
    assert messages == [
        (
            "Replace in Files",
            "Replacements: 3\nFiles modified: 2",
        )
    ]


def test_edit_menu_and_modeless_find_in_files_dialog(
    qtbot, tmp_path
):
    window = _window(qtbot, tmp_path)

    assert window.find_in_files_action.text() == "Find/Replace in Files..."
    assert window.find_in_files_action.shortcut().toString() == "Ctrl+Shift+F"

    window.show_find_in_files_dialog()
    first_dialog = window._fif_dialog
    window.show_find_in_files_dialog()

    assert window._fif_dialog is first_dialog
    first_dialog.close()


def test_spanish_find_in_files_dialog_texts(qapp, qtbot):
    install_translations(qapp, "es")
    try:
        dialog = FindInFilesDialog()
        qtbot.addWidget(dialog)
        assert dialog.windowTitle() == "Buscar en archivos"
        assert dialog.btn_search.text() == "Buscar"
        assert dialog.btn_replace_sel.text() == "Sustituir en archivos"
        assert dialog.btn_close.text() == "Cerrar"
        assert (
            dialog.case_cb.text()
            == "Distinguir mayúsculas y minúsculas"
        )
        assert dialog.word_cb.text() == "Palabra completa"
        assert dialog.regex_cb.text() == "Usar expresiones regulares"
        assert dialog.recursive_cb.text() == "Buscar recursivamente"
    finally:
        install_translations(qapp, "en")
