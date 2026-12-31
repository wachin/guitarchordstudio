from pathlib import Path

import pytest
from PyQt6.QtCore import QByteArray, QSize
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import QApplication, QDoubleSpinBox, QFontComboBox, QLabel, QMessageBox

from chordpages import __version__
from chordpages.app import build_application
from chordpages.backup import BackupManager
from chordpages.document import (
    CHORDPAGES_PAGE_SIZE,
    CUSTOM_PAGE_SIZE,
    DEFAULT_PAGE_MARGINS,
    ChordPagesDocument,
    PageLayout,
    PageMargins,
)
from chordpages.fonts import DEFAULT_EDITOR_FONT_SIZE_PT
from chordpages.i18n import install_translations
import chordpages.main_window as main_window_module
from chordpages.main_window import MainWindow
from chordpages.resources import APP_ICON_PATH
from chordpages.settings import (
    APPLICATION_NAME,
    DocumentViewSettings,
    ORGANIZATION_NAME,
    THEME_DARK,
    THEME_LIGHT,
    THEME_SYSTEM,
    SettingsManager,
)
from chordpages.theme import CURRENT_THEME_PROPERTY, EFFECTIVE_THEME_PROPERTY


def temporary_settings(tmp_path) -> SettingsManager:
    return SettingsManager.from_file(tmp_path / "chordpages-settings.json")


def test_application_icon_asset_exists():
    assert APP_ICON_PATH.is_file()
    assert APP_ICON_PATH.suffix == ".svg"
    assert "<svg" in APP_ICON_PATH.read_text(encoding="utf-8")


def test_build_application_sets_application_icon(qtbot, tmp_path):
    settings = temporary_settings(tmp_path)
    settings.set_language("en")

    app = build_application([], settings=settings)

    assert app.applicationName() == "ChordPages"
    assert app.organizationName() == ORGANIZATION_NAME
    assert app.applicationName() == APPLICATION_NAME
    assert app.applicationVersion() == __version__
    assert not app.windowIcon().isNull()


def test_settings_manager_persists_raw_values(tmp_path):
    settings = temporary_settings(tmp_path)
    settings.set_value("ui/theme", "dark")
    settings.sync()

    reloaded = temporary_settings(tmp_path)

    assert reloaded.value("ui/theme") == "dark"


def test_settings_manager_persists_theme(tmp_path):
    settings = temporary_settings(tmp_path)
    settings.set_theme(THEME_DARK)
    settings.sync()

    reloaded = temporary_settings(tmp_path)

    assert reloaded.theme() == THEME_DARK


def test_settings_manager_persists_editor_font(tmp_path):
    settings = temporary_settings(tmp_path)
    settings.set_editor_font_family("DejaVu Sans Mono")
    settings.set_editor_font_size(7.5)
    settings.sync()

    reloaded = temporary_settings(tmp_path)

    assert reloaded.editor_font_family("fallback") == "DejaVu Sans Mono"
    assert reloaded.editor_font_size(6.5) == 7.5


def test_settings_manager_persists_editor_view_defaults(tmp_path):
    settings = temporary_settings(tmp_path)
    settings.set_editor_zoom(1.35)
    settings.set_editor_pages_per_row(1)
    settings.sync()

    reloaded = temporary_settings(tmp_path)

    assert reloaded.editor_zoom(1.0) == pytest.approx(1.35)
    assert reloaded.editor_pages_per_row(3) == 1


def test_settings_manager_persists_file_view_settings(tmp_path):
    settings = temporary_settings(tmp_path)
    path = tmp_path / "song.txt"

    settings.set_file_view_settings(
        path,
        DocumentViewSettings(
            zoom=1.5,
            font_family="DejaVu Sans Mono",
            font_size=8.5,
            pages_per_row=1,
        ),
    )
    settings.sync()

    reloaded = temporary_settings(tmp_path)
    view_settings = reloaded.file_view_settings(path)

    assert view_settings.zoom == pytest.approx(1.5)
    assert view_settings.font_family == "DejaVu Sans Mono"
    assert view_settings.font_size == pytest.approx(8.5)
    assert view_settings.pages_per_row == 1


def test_settings_manager_rejects_unknown_theme(tmp_path):
    settings = temporary_settings(tmp_path)
    settings.set_theme("unknown")
    settings.sync()

    reloaded = temporary_settings(tmp_path)

    assert reloaded.theme() == THEME_SYSTEM


def test_build_application_applies_saved_theme(qtbot, tmp_path):
    settings = temporary_settings(tmp_path)
    settings.set_theme(THEME_DARK)
    settings.sync()

    app = build_application([], settings=settings)

    assert app.property(CURRENT_THEME_PROPERTY) == THEME_DARK
    assert app.property(EFFECTIVE_THEME_PROPERTY) == THEME_DARK
    assert "QScrollArea#pageScrollArea" in app.styleSheet()


def test_settings_manager_tracks_recent_files(tmp_path):
    settings = temporary_settings(tmp_path)
    first_path = tmp_path / "first.mchord"
    second_path = tmp_path / "second.mchord"

    settings.remember_file(first_path)
    settings.remember_file(second_path)
    settings.remember_file(first_path)

    assert settings.recent_files() == [
        first_path.resolve(strict=False),
        second_path.resolve(strict=False),
    ]
    assert settings.last_directory() == tmp_path.resolve(strict=False)


def test_settings_manager_saves_main_window_state(qtbot, tmp_path):
    settings = temporary_settings(tmp_path)
    window = MainWindow(settings=settings)
    qtbot.addWidget(window)
    window.resize(900, 700)

    settings.save_main_window(window)

    assert isinstance(settings.value(SettingsManager.MAIN_WINDOW_GEOMETRY_KEY), QByteArray)
    assert isinstance(settings.value(SettingsManager.MAIN_WINDOW_STATE_KEY), QByteArray)
    assert settings.value(SettingsManager.MAIN_WINDOW_SIZE_KEY) == QSize(900, 700)


def test_main_window_starts_with_page_editor(qtbot, tmp_path):
    window = MainWindow(settings=temporary_settings(tmp_path))
    qtbot.addWidget(window)

    assert window.windowTitle() == "ChordPages - Untitled"
    assert not window.windowIcon().isNull()
    assert window.editor.text() == ""
    assert window.editor.page_layout().page_size == CHORDPAGES_PAGE_SIZE
    assert window.editor.page_layout().size_mm == (63.0, 110.0)
    assert window.editor.page_layout().margins == DEFAULT_PAGE_MARGINS
    assert window.editor.editor_font().pointSizeF() == pytest.approx(
        DEFAULT_EDITOR_FONT_SIZE_PT
    )
    assert window.editor.editor_font().fixedPitch()


def test_main_window_has_about_dialog_action(qtbot, tmp_path):
    window = MainWindow(settings=temporary_settings(tmp_path))
    qtbot.addWidget(window)

    menu_titles = [action.text() for action in window.menuBar().actions()]
    assert "Help" in menu_titles
    assert window.about_action.text() == "About ChordPages"

    help_action = next(action for action in window.menuBar().actions() if action.text() == "Help")
    help_menu = help_action.menu()

    assert help_menu is not None
    assert window.about_action in help_menu.actions()


def test_main_window_exposes_theme_menu(qtbot, tmp_path):
    settings = temporary_settings(tmp_path)
    settings.set_theme(THEME_LIGHT)
    window = MainWindow(settings=settings)
    qtbot.addWidget(window)

    menu_titles = [action.text() for action in window.menuBar().actions()]
    assert "View" in menu_titles
    assert window.light_theme_action.isChecked()

    window.dark_theme_action.trigger()

    app = QApplication.instance()
    assert settings.theme() == THEME_DARK
    assert window.dark_theme_action.isChecked()
    assert app is not None
    assert app.property(CURRENT_THEME_PROPERTY) == THEME_DARK


def test_main_window_exposes_zoom_actions(qtbot, tmp_path):
    settings = temporary_settings(tmp_path)
    window = MainWindow(settings=settings)
    qtbot.addWidget(window)

    assert window.page_view_menu.title() == "Page View"
    assert window.single_page_view_action.text() == "Single Page"
    assert window.multiple_page_view_action.text() == "Multiple Pages"
    assert not window.single_page_view_action.isChecked()
    assert window.multiple_page_view_action.isChecked()
    assert window.zoom_menu.title() == "Zoom"
    assert window.zoom_in_action.text() == "Zoom In"
    assert window.zoom_out_action.text() == "Zoom Out"
    assert window.reset_zoom_action.text() == "Actual Size"
    assert window.fit_width_action.text() == "Fit Width"
    assert window.fit_page_action.text() == "Fit Page"
    assert isinstance(window.zoom_label, QLabel)
    assert window.zoom_label.objectName() == "zoomLabel"
    assert window.zoom_label.text() == "140%"
    assert window.reset_zoom_action.isEnabled()

    window.zoom_in_action.trigger()

    assert window.editor.zoom() == pytest.approx(1.5)
    assert settings.editor_zoom(1.0) == pytest.approx(1.5)
    assert window.zoom_label.text() == "150%"
    assert window.reset_zoom_action.isEnabled()
    assert window.statusBar().currentMessage() == "Zoom: 150%"

    window.zoom_out_action.trigger()

    assert window.editor.zoom() == pytest.approx(1.4)
    assert settings.editor_zoom(1.5) == pytest.approx(1.4)
    assert window.zoom_label.text() == "140%"
    assert window.reset_zoom_action.isEnabled()

    window.reset_zoom_action.trigger()
    assert window.editor.zoom() == pytest.approx(1.0)
    assert window.zoom_label.text() == "100%"
    assert not window.reset_zoom_action.isEnabled()


def test_main_window_exposes_editor_font_controls(qtbot, tmp_path):
    settings = temporary_settings(tmp_path)
    window = MainWindow(settings=settings)
    qtbot.addWidget(window)

    assert isinstance(window.font_family_combo, QFontComboBox)
    assert isinstance(window.font_size_spin, QDoubleSpinBox)
    assert window.font_family_combo.objectName() == "fontFamilyComboBox"
    assert window.font_size_spin.objectName() == "fontSizeSpinBox"
    assert (
        window.font_family_combo.fontFilters()
        & QFontComboBox.FontFilter.MonospacedFonts
    )
    assert window.font_size_spin.value() == pytest.approx(
        DEFAULT_EDITOR_FONT_SIZE_PT
    )

    window.font_size_spin.setValue(8.5)

    assert window.editor.editor_font().pointSizeF() == pytest.approx(8.5)
    assert settings.editor_font_size(DEFAULT_EDITOR_FONT_SIZE_PT) == 8.5
    assert window.statusBar().currentMessage().startswith("Font:")


def test_main_window_applies_saved_editor_font_to_new_tabs(qtbot, tmp_path):
    settings = temporary_settings(tmp_path)
    settings.set_editor_font_family("DejaVu Sans Mono")
    settings.set_editor_font_size(7.5)
    settings.set_editor_zoom(1.25)
    settings.set_editor_pages_per_row(1)
    settings.sync()

    window = MainWindow(settings=settings)
    qtbot.addWidget(window)

    assert window.editor.editor_font().pointSizeF() == pytest.approx(7.5)
    assert window.editor.zoom() == pytest.approx(1.25)
    assert window.editor.pages_per_row() == 1
    assert window.zoom_label.text() == "125%"

    window.new_document()

    assert window.editor.editor_font().pointSizeF() == pytest.approx(7.5)
    assert window.editor.zoom() == pytest.approx(1.25)
    assert window.editor.pages_per_row() == 1
    assert window.font_size_spin.value() == pytest.approx(7.5)
    assert window.zoom_label.text() == "125%"


def test_main_window_restores_view_settings_per_file(qtbot, tmp_path):
    settings = temporary_settings(tmp_path)
    first_path = tmp_path / "first.txt"
    second_path = tmp_path / "second.txt"
    first_path.write_text("first song\n", encoding="utf-8")
    second_path.write_text("second song\n", encoding="utf-8")

    window = MainWindow(settings=settings)
    qtbot.addWidget(window)

    window.load_path(first_path)
    window.set_zoom(1.5)
    window.font_size_spin.setValue(8.5)
    window.set_single_page_view()

    window.load_path(second_path)
    window.set_zoom(0.75)
    window.font_size_spin.setValue(7.0)
    window.set_multiple_page_view()

    reopened = MainWindow(settings=settings)
    qtbot.addWidget(reopened)

    reopened.load_path(first_path)

    assert reopened.editor.zoom() == pytest.approx(1.5)
    assert reopened.zoom_label.text() == "150%"
    assert reopened.editor.editor_font().pointSizeF() == pytest.approx(8.5)
    assert reopened.font_size_spin.value() == pytest.approx(8.5)
    assert reopened.editor.pages_per_row() == 1
    assert reopened.single_page_view_action.isChecked()

    reopened.load_path(second_path)

    assert reopened.editor.zoom() == pytest.approx(0.75)
    assert reopened.zoom_label.text() == "75%"
    assert reopened.editor.editor_font().pointSizeF() == pytest.approx(7.0)
    assert reopened.font_size_spin.value() == pytest.approx(7.0)
    assert reopened.editor.pages_per_row() == 3
    assert reopened.multiple_page_view_action.isChecked()


def test_main_window_switches_page_view_modes(qtbot, tmp_path):
    window = MainWindow(settings=temporary_settings(tmp_path))
    qtbot.addWidget(window)

    window.multiple_page_view_action.trigger()

    assert window.editor.pages_per_row() == 3
    assert window.multiple_page_view_action.isChecked()
    assert not window.single_page_view_action.isChecked()
    assert window.statusBar().currentMessage() == "Page view: Multiple Pages"

    window.single_page_view_action.trigger()

    assert window.editor.pages_per_row() == 1
    assert window.single_page_view_action.isChecked()
    assert window.statusBar().currentMessage() == "Page view: Single Page"


def test_main_window_zoom_actions_sync_at_supported_limits(qtbot, tmp_path):
    window = MainWindow(settings=temporary_settings(tmp_path))
    qtbot.addWidget(window)

    window.set_zoom(0.01)

    assert window.editor.zoom() == 0.25
    assert not window.zoom_out_action.isEnabled()
    assert window.zoom_in_action.isEnabled()

    window.set_zoom(10.0)

    assert window.editor.zoom() == 4.0
    assert window.zoom_out_action.isEnabled()
    assert not window.zoom_in_action.isEnabled()


def test_main_window_fit_actions_report_zoom(qtbot, monkeypatch, tmp_path):
    window = MainWindow(settings=temporary_settings(tmp_path))
    qtbot.addWidget(window)

    def fake_fit_width():
        window.editor.set_zoom(1.5)
        return window.editor.zoom()

    def fake_fit_page():
        window.editor.set_zoom(0.75)
        return window.editor.zoom()

    monkeypatch.setattr(window.editor, "fit_width", fake_fit_width)
    monkeypatch.setattr(window.editor, "fit_page", fake_fit_page)

    window.fit_width_action.trigger()
    assert window.statusBar().currentMessage() == "Zoom: 150%"

    window.fit_page_action.trigger()
    assert window.statusBar().currentMessage() == "Zoom: 75%"


def test_main_window_exposes_preferences_action(qtbot, tmp_path):
    window = MainWindow(settings=temporary_settings(tmp_path))
    qtbot.addWidget(window)

    menu_titles = [action.text() for action in window.menuBar().actions()]

    assert "Edit" in menu_titles
    assert window.preferences_action.text() == "Preferences..."


def test_about_dialog_opens_with_the_current_theme(qtbot, monkeypatch, tmp_path):
    captured = {}

    class FakeAboutDialog:
        def __init__(self, parent, *, dark_mode):
            captured["parent"] = parent
            captured["dark_mode"] = dark_mode

        def exec(self):
            return 0

    monkeypatch.setattr(main_window_module, "AboutDialog", FakeAboutDialog)

    window = MainWindow(settings=temporary_settings(tmp_path))
    qtbot.addWidget(window)
    window.show_about_dialog()

    assert captured["parent"] is window
    assert captured["dark_mode"] is False


def test_preferences_dialog_persists_selected_language(qtbot, monkeypatch, tmp_path):
    settings = temporary_settings(tmp_path)

    class FakePreferencesDialog:
        class DialogCode:
            Accepted = 1

        def __init__(self, language, icon_size, recent_limit, show_full_path, parent):
            self.language = language
            self.icon_size = icon_size
            self.recent_limit = recent_limit
            self.show_full_path = show_full_path
            self.parent = parent

        def exec(self):
            return self.DialogCode.Accepted

        def selected_language(self):
            return "es"

        def selected_icon_size(self):
            return "large"

        def selected_recent_limit(self):
            return 8

        def selected_show_full_path(self):
            return True

    monkeypatch.setattr(main_window_module, "PreferencesDialog", FakePreferencesDialog)
    window = MainWindow(settings=settings)
    qtbot.addWidget(window)

    app = QApplication.instance()
    try:
        window.show_preferences_dialog()
        reloaded = temporary_settings(tmp_path)

        assert reloaded.language() == "es"
        assert window.preferences_action.text() == "Preferencias..."
        assert window.zoom_in_action.text() == "Acercar"
        assert window.fit_width_action.text() == "Ajustar al ancho"
        assert window.page_view_menu.title() == "Vista de página"
        assert window.multiple_page_view_action.text() == "Varias páginas"
        assert window.statusBar().currentMessage() == "Idioma cambiado: Español"
    finally:
        if app is not None:
            install_translations(app, "en")


def test_main_window_saves_mchord_file(qtbot, tmp_path):
    settings = temporary_settings(tmp_path)
    window = MainWindow(settings=settings)
    qtbot.addWidget(window)
    path = Path(tmp_path) / "song.mchord"

    window.editor.set_text("[C]Amazing grace")
    window.save_path(path)

    content = path.read_text(encoding="utf-8")
    assert "format: chordpages-song" in content
    assert "[C]Amazing grace" in content
    assert settings.recent_files() == [path.resolve(strict=False)]
    assert settings.last_directory() == tmp_path.resolve(strict=False)


def test_main_window_saves_full_paginated_document(qtbot, tmp_path):
    settings = temporary_settings(tmp_path)
    window = MainWindow(settings=settings)
    qtbot.addWidget(window)
    path = Path(tmp_path) / "long-song.mchord"
    source = "".join(f"[C]Verse line {line_number}\n" for line_number in range(1, 40))
    window.editor.set_page_layout(
        PageLayout(
            page_size=CUSTOM_PAGE_SIZE,
            custom_size_mm=(80.0, 40.0),
            margins=PageMargins(left=5.0, top=5.0, right=5.0, bottom=5.0),
        )
    )

    window.editor.set_text(source)
    window.save_path(path)

    content = path.read_text(encoding="utf-8")
    assert window.editor.page_count() > 1
    assert "[C]Verse line 1" in content
    assert "[C]Verse line 39" in content


def test_main_window_opens_text_files_in_tabs_with_metadata(qtbot, tmp_path):
    path = tmp_path / "song.pro"
    path.write_bytes("C    G\r\nletra\r\n".encode("utf-8"))
    window = MainWindow(settings=temporary_settings(tmp_path))
    qtbot.addWidget(window)

    window.load_path(path)

    assert window.tabs.count() == 1
    assert window.editor.text() == "C    G\nletra\n"
    assert window.current_document().file_type == "chordpro"
    assert window.current_document().encoding == "utf-8"
    assert window.current_document().newline == "\r\n"
    assert window.current_path == path.resolve(strict=False)


def test_main_window_preserves_text_file_line_endings_on_save(qtbot, tmp_path):
    source = tmp_path / "song.txt"
    source.write_bytes("C    G\r\nletra\r\n".encode("utf-8"))
    target = tmp_path / "saved.txt"
    window = MainWindow(settings=temporary_settings(tmp_path))
    qtbot.addWidget(window)
    window.load_path(source)
    window.editor.set_text("D    A\nletra\n")

    window.save_path(target)

    assert target.read_bytes() == b"D    A\r\nletra\r\n"
    assert window.current_document().file_type == "text"
    assert not window.current_document().modified


def test_main_window_transposes_current_tab_chords(qtbot, tmp_path):
    window = MainWindow(settings=temporary_settings(tmp_path))
    qtbot.addWidget(window)
    window.editor.set_text("[C]Vine [G]a adorar\nAm    F\nletra\n")

    window.transpose_current_document(2)

    assert window.editor.text() == "[D]Vine [A]a adorar\nBm    G\nletra\n"
    assert window.current_document().modified


def test_dictionary_download_manager_action_and_toolkit_decorator(qtbot, tmp_path):
    settings = temporary_settings(tmp_path)
    settings.set_language("en")
    build_application([], settings=settings)
    window = MainWindow(settings=settings)
    qtbot.addWidget(window)

    action_texts = [action.text() for action in window.tools_menu.actions()]
    assert "Dictionary Download Manager..." in action_texts
    assert "Synonyms..." in action_texts
    assert hasattr(window.editor.page.editor, "_linguistic_decorator")
    assert window.spell_language_menu is not None



def test_synonyms_uses_the_selected_page_word(qtbot, tmp_path):
    settings = temporary_settings(tmp_path)
    settings.set_language("en")
    build_application([], settings=settings)
    window = MainWindow(settings=settings)
    qtbot.addWidget(window)

    editor = window.editor.page.editor
    editor.setPlainText("feliz canción")
    cursor = editor.textCursor()
    cursor.setPosition(0)
    cursor.movePosition(
        QTextCursor.MoveOperation.Right,
        QTextCursor.MoveMode.KeepAnchor,
        len("feliz"),
    )
    editor.setTextCursor(cursor)

    assert window.selected_word_for_synonyms() == "feliz"
    assert "Synonyms..." in [action.text() for action in window.tools_menu.actions()]


def test_main_window_has_options_edit_menus_and_icon_sizes(qtbot, tmp_path):
    window = MainWindow(settings=temporary_settings(tmp_path))
    qtbot.addWidget(window)

    menu_titles = [action.text() for action in window.menuBar().actions()]
    assert "Options" in menu_titles
    assert "Edit" in menu_titles

    edit_labels = [action.text() for action in window.edit_menu.actions() if action.text()]
    assert edit_labels == ["Undo", "Redo", "Cut", "Copy", "Paste", "Select All"]
    assert "Preferences..." not in edit_labels

    options_labels = [
        action.text() for action in window.options_menu.actions() if action.text()
    ]
    assert "Preferences..." in options_labels
    assert "Spell checker language" in options_labels

    assert window.toolbar.iconSize().width() == 20
    window._apply_icon_size("large")
    assert window.toolbar.iconSize().width() == 28
    window._apply_icon_size("very_small")
    assert window.toolbar.iconSize().width() >= 12
    window._apply_icon_size("extra_large")
    assert window.toolbar.iconSize().width() == 34


def test_dark_theme_applies_dark_page_and_white_text(qtbot, tmp_path):
    window = MainWindow(settings=temporary_settings(tmp_path))
    qtbot.addWidget(window)
    try:
        window.set_theme(THEME_DARK)
        stylesheet = window.editor.page.styleSheet()
        assert "#1e1f22" in stylesheet
        assert "#f1f3f4" in stylesheet
    finally:
        window.set_theme(THEME_LIGHT)
    assert "white" in window.editor.page.styleSheet()


def test_dark_theme_updates_every_open_tab(qtbot, tmp_path):
    window = MainWindow(settings=temporary_settings(tmp_path))
    qtbot.addWidget(window)
    second = window.add_document_tab("Segunda página")
    try:
        window.set_theme(THEME_DARK)
        for editor in (window.editor, second):
            assert "#1e1f22" in editor.page.styleSheet()
            assert "#f1f3f4" in editor.page.styleSheet()
    finally:
        window.set_theme(THEME_LIGHT)


def test_main_window_shows_encoding_and_line_endings(qtbot, tmp_path):
    path = tmp_path / "song.pro"
    path.write_bytes("C    G\r\nletra\r\n".encode("utf-8"))
    window = MainWindow(settings=temporary_settings(tmp_path))
    qtbot.addWidget(window)

    window.load_path(path)

    label = window.findChild(QLabel, "encodingLabel")
    assert label is not None
    assert "Encoding: utf-8" in label.text()
    assert "Line endings: CRLF" in label.text()


def test_main_window_recent_files_menu_opens_saved_document(qtbot, tmp_path):
    path = tmp_path / "recent-song.pro"
    path.write_text("C    G\nletra\n", encoding="utf-8")
    window = MainWindow(settings=temporary_settings(tmp_path))
    qtbot.addWidget(window)

    window.load_path(path)
    window.new_document()

    recent_actions = [
        action for action in window.recent_menu.actions() if action.isEnabled()
    ]
    assert recent_actions
    assert recent_actions[0].text() == path.name

    recent_actions[0].trigger()

    assert window.current_path == path.resolve(strict=False)
    assert window.editor.text() == "C    G\nletra\n"


def test_session_restores_clean_dirty_and_untitled_tabs(qtbot, tmp_path):
    from chordpages.session import SessionManager

    clean = tmp_path / "clean.pro"
    dirty = tmp_path / "dirty.pro"
    clean.write_text("clean text\n", encoding="utf-8")
    dirty.write_text("disk text\n", encoding="utf-8")
    session = SessionManager(tmp_path / "session")
    settings = temporary_settings(tmp_path)

    first = MainWindow(settings=settings, session_manager=session)
    qtbot.addWidget(first)
    first.load_path(clean)
    first.load_path(dirty)
    first.editor.set_text("unsaved dirty text\n")
    first._documents[first.editor].modified = True
    first._refresh_tab_label(first.editor)
    untitled = first.add_document_tab("unsaved untitled")
    first._documents[untitled].modified = True
    first._refresh_tab_label(untitled)
    first.tabs.setCurrentWidget(untitled)
    first.save_session()
    first.close()

    restored = MainWindow(settings=settings, session_manager=session)
    qtbot.addWidget(restored)

    assert restored.tabs.count() == 3
    texts = [restored.tabs.widget(i).text() for i in range(restored.tabs.count())]
    assert "clean text\n" in texts
    assert "unsaved dirty text\n" in texts
    assert "unsaved untitled" in texts
    assert not any(
        text == "" for text in texts
    ), "the initial empty tab should have been replaced by restored tabs"
    metadata_by_path = {
        restored._documents[restored.tabs.widget(i)].path: restored._documents[
            restored.tabs.widget(i)
        ]
        for i in range(3)
    }
    assert clean.resolve(strict=False) in metadata_by_path
    assert dirty.resolve(strict=False) in metadata_by_path
    assert None in metadata_by_path
    assert metadata_by_path[clean.resolve(strict=False)].modified is False
    assert metadata_by_path[dirty.resolve(strict=False)].modified is True
    assert metadata_by_path[None].modified is True
    assert restored.tabs.currentWidget() is not None


def test_restore_clears_stale_modified_flag_when_backup_matches_disk(qtbot, tmp_path):
    from chordpages.session import SessionManager, SessionRecord

    path = tmp_path / "clean.pro"
    path.write_text("same content\n", encoding="utf-8")
    session = SessionManager(tmp_path / "session")
    session.save(
        [
            SessionRecord(
                path,
                "same content\n",
                "utf-8",
                "\n",
                "chordpro",
                True,
            )
        ]
    )

    window = MainWindow(
        settings=temporary_settings(tmp_path),
        session_manager=session,
    )
    qtbot.addWidget(window)

    metadata = window.current_document()
    assert metadata.path == path.resolve(strict=False)
    assert metadata.modified is False
    assert window.tabs.tabText(window.tabs.currentIndex()) == "clean.pro"


def test_reload_current_from_disk(qtbot, monkeypatch, tmp_path):
    path = tmp_path / "reload.pro"
    path.write_text("old\n", encoding="utf-8")
    window = MainWindow(settings=temporary_settings(tmp_path))
    qtbot.addWidget(window)
    window.load_path(path)
    path.write_text("new from disk\n", encoding="utf-8")
    monkeypatch.setattr(
        QMessageBox,
        "question",
        lambda *args, **kwargs: QMessageBox.StandardButton.Yes,
    )

    window.reload_current_from_disk()

    assert window.editor.text() == "new from disk\n"
    assert window.current_document().modified is False


def test_encoding_and_line_ending_conversion_marks_document(qtbot, tmp_path):
    window = MainWindow(settings=temporary_settings(tmp_path))
    qtbot.addWidget(window)
    window.editor.set_text("letra\n")
    window.set_document_encoding("utf-16-le")
    window.set_document_newline("\r\n")

    assert window.current_document().encoding == "utf-16-le"
    assert window.current_document().newline == "\r\n"
    assert window.current_document().modified is True
    assert "utf-16-le" in window.encoding_label.text()
    assert "CRLF" in window.encoding_label.text()


def test_pinned_tab_is_kept_when_closing_all(qtbot, tmp_path):
    window = MainWindow(settings=temporary_settings(tmp_path))
    qtbot.addWidget(window)
    window.add_document_tab("pinned")
    pinned_editor = window.editor
    pinned_metadata = window.current_document()
    pinned_metadata.pinned = True
    window.add_document_tab("other")

    window._tab_ctx_close_all()

    assert window.tabs.count() == 1
    assert window.tabs.widget(0) is pinned_editor
    assert window.current_document() is pinned_metadata


def test_compact_tabs_do_not_force_a_blue_active_tab(qtbot, tmp_path):
    window = MainWindow(settings=temporary_settings(tmp_path))
    qtbot.addWidget(window)

    stylesheet = window.tabs.styleSheet()
    assert "QTabBar::tab:selected" not in stylesheet
    assert "#1769d1" not in stylesheet
    assert "#3d8bfd" not in stylesheet
    assert "padding: 0px 8px" in stylesheet
    assert window.tabs.tabBar().maximumHeight() == 20
