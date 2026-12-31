"""Main window implementation for ChordFlow."""

from __future__ import annotations

import math
import os
import re
from pathlib import Path
from PyQt6.QtCore import QByteArray, QLibraryInfo, QPoint, QRegularExpression, QSize, Qt, QTimer, QTranslator, QUrl
from PyQt6.QtGui import (
    QAction,
    QActionGroup,
    QColor,
    QDesktopServices,
    QGuiApplication,
    QDragEnterEvent,
    QDropEvent,
    QFont,
    QKeySequence,
    QShortcut,
    QTextCursor,
    QTextDocument,
)
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QFileDialog,
    QFontDialog,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSlider,
    QTabWidget,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .chord_token_filter import is_chord_token as _is_chord_token
from .chord_transposer import transpose_text
from .config_manager import ConfigManager
from .dict_manager import list_available, download_and_install, uninstall
from .i18n import install_translations
from .file_operations import (
    add_to_recent_files,
    detect_encoding,
    read_file,
    write_file,
)
from .linguistic_service import create_linguistic_service
from .resources import app_icon, toolbar_icon
from .session import (
    DEFAULT_SESSION_INTERVAL_MS,
    SessionManager,
    SessionRecord,
)
from .search_dialog import FindInFilesDialog, SynonymsDialog
from .ui.about_dialog import AboutDialog
from .ui.menu_help import add_help_menu_action
from .ui.save_encoding_dialog import SaveEncodingDialog
from .spellcheck import build_language_menu, install_spell_checker
from .theme import (
    THEME_DARK,
    THEME_LIGHT,
    THEME_SYSTEM,
    apply_theme,
    effective_theme,
    normalize_theme,
)
from .thesaurus import MythesThesaurus

# Try to import the toolkit's enhanced integration; fall back to the
# legacy spellcheck/thesaurus modules when the toolkit is unavailable.
try:
    from pyqt6_linguistic_tools.qt import (
        LinguisticAction,
        LinguisticTextEditDecorator,
        ThesaurusDialog,
    )
    _HAS_TOOLKIT = True
except ImportError:
    _HAS_TOOLKIT = False


class CustomTextEdit(QTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(False)

    def keyPressEvent(self, event) -> None:  # noqa: ANN001 - Qt override
        if event.matches(QKeySequence.StandardKey.Copy):
            self.copy()
            event.accept()
            return
        if event.matches(QKeySequence.StandardKey.Cut):
            self.cut()
            event.accept()
            return
        super().keyPressEvent(event)

    def createStandardContextMenu(self):
        menu = super().createStandardContextMenu()
        for object_name, callback in (
            ("edit-copy", self.copy),
            ("edit-cut", self.cut),
        ):
            action = next(
                (item for item in menu.actions() if item.objectName() == object_name),
                None,
            )
            if action is None:
                continue
            replacement = QAction(action.text(), menu)
            replacement.setEnabled(action.isEnabled())
            replacement.triggered.connect(callback)
            menu.insertAction(action, replacement)
            menu.removeAction(action)
        return menu

    def copy(self) -> None:
        """Copy plain text so LibreOffice/WPS keep chord alignment."""
        if not self.textCursor().hasSelection():
            return
        text = self.textCursor().selectedText().replace("\u2029", "\n").replace(
            "\u2028", "\n"
        )
        clipboard = QApplication.clipboard()
        clipboard.clear()
        clipboard.setText(text)

    def cut(self) -> None:
        cursor = self.textCursor()
        if not cursor.hasSelection():
            return
        self.copy()
        cursor.removeSelectedText()
        self.setTextCursor(cursor)


class TextScrollerApp(QMainWindow):
    def show_about_dialog(self):
        app = QApplication.instance()
        dark = isinstance(app, QApplication) and effective_theme(app) == THEME_DARK
        dialog = AboutDialog(self, dark_mode=dark)
        dialog.exec()

    def __init__(
        self,
        session_manager: SessionManager | None = None,
        session_interval_ms: int = DEFAULT_SESSION_INTERVAL_MS,
        restore_session: bool = True,
        startup_files: tuple[Path, ...] = (),
        readonly: bool = False,
        start_line: int | None = None,
        start_column: int | None = None,
    ):
        super().__init__()
        app = QApplication.instance()
        if isinstance(app, QApplication):
            install_translations(app, "es")
        self.translator = QTranslator()

        translations_path = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
        if self.translator.load("qtbase_es", translations_path):
            QApplication.installTranslator(self.translator)

        self.setWindowTitle("Lector y Editor de Letras con Acordes")
        self.setWindowIcon(app_icon())

        self.current_file = None
        self.is_scrolling = False
        self.max_speed = 400
        self.scroll_speed = self.calculate_speed(15)
        self.config_manager = ConfigManager()
        self.opened_files = {}
        self.file_encodings = {}
        self.config = self.config_manager.load()
        self.session_manager = session_manager or SessionManager()
        self._session_suspended = False
        self._restoring_session = False
        self._session_enabled = restore_session
        self._readonly = readonly
        self._pinned_widgets: set[QWidget] = set()
        self._help_menu_rows = []
        self._disk_stats: dict[str, tuple[int | None, int | None]] = {}
        self._session_timer = QTimer(self)
        self._session_timer.setSingleShot(True)
        self._session_timer.setInterval(max(1, session_interval_ms))
        self._session_timer.timeout.connect(self.save_session)
        self._file_monitor_timer = QTimer(self)
        self._file_monitor_timer.setInterval(1000)
        self._file_monitor_timer.timeout.connect(self._check_external_changes)
        self._file_monitor_timer.start()
        self.theme = normalize_theme(self.config.get("theme"))
        self.config["theme"] = self.theme
        app = QApplication.instance()
        if isinstance(app, QApplication):
            apply_theme(app, self.theme)
        self._linguistic_service = create_linguistic_service() if _HAS_TOOLKIT else None
        self._decorators: dict[int, object] = {}
        self.thesaurus = MythesThesaurus()
        self.opened_files = {}

        self.init_ui()

        self._restore_window_geometry()
        if restore_session:
            self._restore_session()
        self.update_recent_files_menu()
        for startup_path in startup_files:
            self.open_dropped_file(str(startup_path))
        if start_line is not None and self.opened_files:
            self.open_file_at(
                str(startup_files[0]) if startup_files else (self.opened_files.get(self.tab_widget.currentIndex()) or ""),
                start_line,
                start_column or 1,
            )
        if readonly:
            for index in range(self.tab_widget.count()):
                widget = self.tab_widget.widget(index)
                if isinstance(widget, CustomTextEdit):
                    widget.setReadOnly(True)

    def select_font(self):
        font, ok = QFontDialog.getFont(
            QFont(self.config.get("font_family", "Noto Mono"), self.config.get("font_size", 10)),
            self,
            "Selecciona una fuente",
        )

        if ok:
            current_widget = self.get_current_text_widget()
            if current_widget:
                current_widget.setFont(font)

            self.config["font_family"] = font.family()
            self.config["font_size"] = font.pointSize()
            self.save_config()

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(6, 6, 6, 4)
        layout.setSpacing(4)

        self.tab_widget = QTabWidget()
        self._apply_tab_style()
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.tabCloseRequested.connect(self.close_tab)
        layout.addWidget(self.tab_widget)
        self.add_new_tab()

        control_layout = QHBoxLayout()
        control_layout.setContentsMargins(0, 0, 0, 0)
        control_layout.setSpacing(3)
        layout.addLayout(control_layout)

        self.start_button = QPushButton("Iniciar")
        self.start_button.clicked.connect(self.start_scrolling)
        control_layout.addWidget(self.start_button)

        self.pause_button = QPushButton("Pausar")
        self.pause_button.clicked.connect(self.pause_scrolling)
        control_layout.addWidget(self.pause_button)

        control_layout.addWidget(QLabel("Velocidad:"))

        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setFixedHeight(16)
        self.speed_slider.setRange(1, 30)
        last_position = self.config.get("last_slider_position", 15)
        self.speed_slider.setValue(last_position)
        self.update_speed()
        self.speed_slider.valueChanged.connect(self.update_speed)
        control_layout.addWidget(self.speed_slider)

        self.transpose_button = QPushButton("Transponer")
        self.transpose_button.clicked.connect(self.show_transpose_menu)
        control_layout.addWidget(self.transpose_button)

        for button in (
            self.start_button,
            self.pause_button,
            self.transpose_button,
        ):
            button.setFixedHeight(22)
            button.setStyleSheet("QPushButton { padding: 1px 6px; }")

        self.encoding_label = QLabel("Codificacion: UTF-8")
        self.encoding_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.encoding_label.setFixedHeight(16)
        self.encoding_label.setStyleSheet("font-size: 11px;")
        layout.addWidget(self.encoding_label)

        self._create_search_panel()
        layout.insertWidget(1, self.search_panel)

        self.create_menu_bar()
        self._create_tab_context_actions()
        self._create_tab_context_menu()

        shortcut = QShortcut(QKeySequence("Ctrl+Space"), self)
        shortcut.activated.connect(self.toggle_scroll)

        self.tab_widget.currentChanged.connect(self.update_encoding_label)
        self.tab_widget.currentChanged.connect(self._refresh_search_highlights)
        self.setAcceptDrops(True)

    def _is_dark_theme(self) -> bool:
        return effective_theme(QApplication.instance()) == THEME_DARK

    def _search_is_dark(self) -> bool:
        return self._is_dark_theme()

    def _search_icon_button(
        self,
        parent,
        icon_name: str,
        tooltip: str,
        callback=None,
        *,
        checkable: bool = False,
    ):
        button = QToolButton(parent)
        button.setAutoRaise(True)
        button.setFixedSize(22, 22)
        button.setIconSize(QSize(16, 16))
        button.setCheckable(checkable)
        button.setIcon(toolbar_icon(icon_name, dark=self._search_is_dark()))
        button.setToolTip(tooltip)
        button.setAccessibleName(tooltip)
        if callback is not None:
            button.clicked.connect(callback)
        return button

    def _refresh_search_icons(self) -> None:
        dark = self._search_is_dark()
        for button, icon_name in (
            (getattr(self, "find_next_btn", None), "search-next"),
            (getattr(self, "find_prev_btn", None), "search-previous"),
            (getattr(self, "match_case_cb", None), "search-case"),
            (getattr(self, "regex_cb", None), "search-regex"),
            (getattr(self, "close_search_btn", None), "search-close"),
        ):
            if isinstance(button, QToolButton):
                button.setIcon(toolbar_icon(icon_name, dark=dark))

    def _create_search_panel(self) -> None:
        self.search_panel = QWidget(self)
        self.search_panel.setVisible(False)
        search_layout = QVBoxLayout(self.search_panel)
        search_layout.setContentsMargins(0, 0, 0, 0)
        search_layout.setSpacing(1)

        self.find_row = QWidget(self.search_panel)
        find_layout = QHBoxLayout(self.find_row)
        find_layout.setContentsMargins(0, 0, 0, 0)
        find_layout.setSpacing(2)

        self.find_label = QLabel(self.tr("Find:"), self.find_row)
        self.find_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        self.find_label.setFixedWidth(58)
        self.find_input = QLineEdit(self.find_row)
        self.find_input.setFixedHeight(22)
        self.find_label.setBuddy(self.find_input)

        self.find_next_btn = self._search_icon_button(
            self.find_row,
            "search-next",
            self.tr("Next match"),
            self.find_next,
        )
        self.find_prev_btn = self._search_icon_button(
            self.find_row,
            "search-previous",
            self.tr("Previous match"),
            self.find_previous,
        )
        self.match_case_cb = self._search_icon_button(
            self.find_row,
            "search-case",
            self.tr("Match case"),
            checkable=True,
        )
        self.regex_cb = self._search_icon_button(
            self.find_row,
            "search-regex",
            self.tr("Regular expressions"),
            checkable=True,
        )
        self.close_search_btn = self._search_icon_button(
            self.find_row,
            "search-close",
            self.tr("Close search"),
            self.hide_search_panel,
        )

        find_layout.addWidget(self.find_label)
        find_layout.addWidget(self.find_input, 1)
        find_layout.addWidget(self.find_next_btn)
        find_layout.addWidget(self.find_prev_btn)
        find_layout.addWidget(self.match_case_cb)
        find_layout.addWidget(self.regex_cb)
        find_layout.addWidget(self.close_search_btn)

        self.replace_row = QWidget(self.search_panel)
        self.replace_row.setVisible(False)
        replace_layout = QHBoxLayout(self.replace_row)
        replace_layout.setContentsMargins(0, 0, 0, 0)
        replace_layout.setSpacing(2)

        self.replace_label = QLabel(self.tr("Replace:"), self.replace_row)
        self.replace_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        self.replace_label.setFixedWidth(58)
        self.replace_input = QLineEdit(self.replace_row)
        self.replace_input.setFixedHeight(22)
        self.replace_label.setBuddy(self.replace_input)
        self.replace_btn = QPushButton(self.tr("Replace"), self.replace_row)
        self.replace_all_btn = QPushButton(
            self.tr("Replace All"), self.replace_row
        )
        for button in (self.replace_btn, self.replace_all_btn):
            button.setFixedHeight(22)
            button.setStyleSheet("QPushButton { padding: 1px 6px; }")

        replace_layout.addWidget(self.replace_label)
        replace_layout.addWidget(self.replace_input, 1)
        replace_layout.addWidget(self.replace_btn)
        replace_layout.addWidget(self.replace_all_btn)

        search_layout.addWidget(self.find_row)
        search_layout.addWidget(self.replace_row)

        self.find_input.returnPressed.connect(self.find_next)
        self.replace_input.returnPressed.connect(self.replace_one)
        self.replace_btn.clicked.connect(self.replace_one)
        self.replace_all_btn.clicked.connect(self.replace_all)
        self.find_input.textChanged.connect(self._on_search_criteria_changed)
        self.match_case_cb.toggled.connect(self._on_search_criteria_changed)
        self.regex_cb.toggled.connect(self._on_search_criteria_changed)
        self._update_search_controls()

    def _on_search_criteria_changed(self, *_args) -> None:
        self._update_search_controls()
        self.highlight_all_matches()

    def _pattern_is_valid(self) -> bool:
        text = self.find_input.text()
        if not text:
            return False
        if self.regex_cb.isChecked():
            return QRegularExpression(text).isValid()
        return True

    def _update_search_controls(self) -> None:
        valid = self._pattern_is_valid()
        self.find_next_btn.setEnabled(valid)
        self.find_prev_btn.setEnabled(valid)
        editor = self.get_current_text_widget()
        editable = editor is not None and not editor.isReadOnly()
        self.replace_btn.setEnabled(valid and editable)
        self.replace_all_btn.setEnabled(valid and editable)

    def _refresh_search_highlights(self, _index: int | None = None) -> None:
        if self.search_panel.isVisible():
            self.highlight_all_matches()
            self._update_search_controls()

    def find_previous(self):
        editor = self.get_current_text_widget()
        if not editor or not self._pattern_is_valid():
            return

        self.highlight_all_matches()
        if not self._find_in_editor(editor, backward=True):
            cursor = editor.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.End)
            editor.setTextCursor(cursor)
            self._find_in_editor(editor, backward=True)

    def _search_regex(self) -> QRegularExpression | None:
        text = self.find_input.text()
        if not text or not self.regex_cb.isChecked():
            return None
        pattern = QRegularExpression(text)
        if not pattern.isValid():
            return None
        if not self.match_case_cb.isChecked():
            pattern.setPatternOptions(
                QRegularExpression.PatternOption.CaseInsensitiveOption
            )
        return pattern

    def _find_in_editor(self, editor, *, backward: bool = False) -> bool:
        text = self.find_input.text()
        if not text:
            return False
        flags = (
            QTextDocument.FindFlag.FindBackward
            if backward
            else QTextDocument.FindFlag(0)
        )
        if self.regex_cb.isChecked():
            pattern = self._search_regex()
            if pattern is None:
                return False
            return editor.find(pattern, flags)
        if self.match_case_cb.isChecked():
            flags |= QTextDocument.FindFlag.FindCaseSensitively
        return editor.find(text, flags)

    def _selection_matches_search(self, selected: str) -> bool:
        selected = selected.replace("\u2029", "\n").replace("\u2028", "\n")
        text = self.find_input.text()
        if not text:
            return False
        if self.regex_cb.isChecked():
            pattern = self._search_regex()
            if pattern is None:
                return False
            match = pattern.match(selected)
            selected_length = len(selected.encode("utf-16-le")) // 2
            return (
                match.hasMatch()
                and match.capturedStart() == 0
                and match.capturedEnd() == selected_length
            )
        if self.match_case_cb.isChecked():
            return selected == text
        return selected.casefold() == text.casefold()

    def _replacement_for_selection(self, selected: str) -> str | None:
        replacement = self.replace_input.text()
        if not self.regex_cb.isChecked():
            return replacement
        flags = 0 if self.match_case_cb.isChecked() else re.IGNORECASE
        try:
            return re.sub(
                self.find_input.text(),
                replacement,
                selected,
                count=1,
                flags=flags,
            )
        except re.error:
            return None

    def replace_one(self):
        editor = self.get_current_text_widget()
        if not editor or not self._pattern_is_valid():
            return

        cursor = editor.textCursor()
        selected = cursor.selectedText()
        if cursor.hasSelection() and self._selection_matches_search(selected):
            replacement = self._replacement_for_selection(selected)
            if replacement is None:
                return
            cursor.beginEditBlock()
            cursor.insertText(replacement)
            cursor.endEditBlock()
            self.find_next()
            return
        self.find_next()

    def replace_all(self):
        editor = self.get_current_text_widget()
        if not editor or not self._pattern_is_valid():
            return

        content = editor.toPlainText()
        pattern = self.find_input.text()
        replacement = self.replace_input.text()
        if self.regex_cb.isChecked():
            flags = 0 if self.match_case_cb.isChecked() else re.IGNORECASE
            try:
                new_content, count = re.subn(
                    pattern,
                    replacement,
                    content,
                    flags=flags,
                )
            except re.error:
                return
        else:
            if self.match_case_cb.isChecked():
                count = content.count(pattern)
                new_content = content.replace(pattern, replacement)
            else:
                new_content, count = re.subn(
                    re.escape(pattern),
                    lambda _match: replacement,
                    content,
                    flags=re.IGNORECASE,
                )

        if count == 0:
            return

        scroll_position = editor.verticalScrollBar().value()
        old_position = editor.textCursor().position()
        cursor = editor.textCursor()
        cursor.beginEditBlock()
        cursor.select(QTextCursor.SelectionType.Document)
        cursor.insertText(new_content)
        cursor.endEditBlock()
        new_cursor = QTextCursor(editor.document())
        new_cursor.setPosition(min(old_position, len(new_content)))
        editor.setTextCursor(new_cursor)
        editor.verticalScrollBar().setValue(scroll_position)
        self.highlight_all_matches()

    def highlight_all_matches(self):
        editor = self.get_current_text_widget()
        if not editor:
            return

        text = self.find_input.text()
        if not text or not self._pattern_is_valid():
            editor.setExtraSelections([])
            return

        selections = []
        doc = editor.document()
        pattern = self._search_regex()
        if self.regex_cb.isChecked() and pattern is None:
            editor.setExtraSelections([])
            return
        flags = QTextDocument.FindFlag(0)
        if self.match_case_cb.isChecked():
            flags |= QTextDocument.FindFlag.FindCaseSensitively

        search_cursor = QTextCursor(doc)
        end_position = max(0, doc.characterCount() - 1)
        while True:
            if pattern is not None:
                match_cursor = doc.find(pattern, search_cursor)
            else:
                match_cursor = doc.find(text, search_cursor, flags)

            if match_cursor.isNull():
                break

            if match_cursor.hasSelection():
                selection = QTextEdit.ExtraSelection()
                selection.cursor = match_cursor
                dark = self._search_is_dark()
                selection.format.setBackground(
                    QColor("#665c00" if dark else "#fff59d")
                )
                selection.format.setForeground(
                    QColor("#ffffff" if dark else "#202124")
                )
                selections.append(selection)
                next_position = match_cursor.selectionEnd()
            else:
                next_position = match_cursor.position() + 1

            if next_position > end_position:
                break
            search_cursor = QTextCursor(doc)
            search_cursor.setPosition(next_position)

        editor.setExtraSelections(selections)

    def update_encoding_label(self, index):
        file_path = self.opened_files.get(index, None)
        if file_path and file_path in self.file_encodings:
            encoding = self.file_encodings[file_path]["encoding"]
            line_ending = self.file_encodings[file_path]["line_ending"]
            self.encoding_label.setText(
                f"Codificacion: {encoding} | Terminador de linea: {line_ending}"
            )
            self.setWindowTitle(f"{os.path.basename(file_path)} - Lector y Editor de Texto con acordes")
        else:
            self.encoding_label.setText("Codificacion: N/A | Terminador de linea: N/A")
            self.setWindowTitle("Lector y Editor de Texto con acordes")

    def show_find_panel(self):
        self.replace_row.setVisible(False)
        self.search_panel.setVisible(True)
        self._update_search_controls()
        self.highlight_all_matches()
        self.find_input.setFocus()
        self.find_input.selectAll()

    def show_replace_panel(self):
        was_open = self.search_panel.isVisible()
        self.replace_row.setVisible(True)
        self.search_panel.setVisible(True)
        self._update_search_controls()
        self.highlight_all_matches()
        if was_open and self.find_input.text():
            self.replace_input.setFocus()
            self.replace_input.selectAll()
        else:
            self.find_input.setFocus()
            self.find_input.selectAll()

    def hide_search_panel(self):
        self.search_panel.setVisible(False)
        for index in range(self.tab_widget.count()):
            editor = self.tab_widget.widget(index)
            if isinstance(editor, CustomTextEdit):
                editor.setExtraSelections([])

    def toggle_scroll(self):
        if self.is_scrolling:
            self.pause_scrolling()
        else:
            self.start_scrolling()

    def find_next(self):
        editor = self.get_current_text_widget()
        if not editor or not self._pattern_is_valid():
            return

        self.highlight_all_matches()
        if not self._find_in_editor(editor, backward=False):
            cursor = editor.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.Start)
            editor.setTextCursor(cursor)
            self._find_in_editor(editor, backward=False)

    def add_new_tab(self, file_name=None, content="", file_path=None):
        text_widget = CustomTextEdit()
        text_widget.setUndoRedoEnabled(True)
        text_widget.document().setModified(False)
        text_widget.textChanged.connect(self.on_text_changed)

        # Attach the toolkit's linguistic decorator when available
        decorator = None
        if self._linguistic_service is not None:
            decorator = LinguisticTextEditDecorator(
                text_widget, self._linguistic_service
            )
            decorator.add_token_filter(_is_chord_token)
            decorator.context_menu.set_action_enabled(
                LinguisticAction.LANGUAGE, False
            )
            text_widget._linguistic_decorator = decorator
        else:
            # Fall back to the legacy spell checker
            install_spell_checker(text_widget)

        default_font = self.config.get("font_family", "Noto Mono")
        default_font_size = self.config.get("font_size", 10)
        text_widget.setFont(QFont(default_font, default_font_size))

        if content:
            text_widget.setPlainText(content)
            text_widget.document().setModified(False)

        tab_name = file_name if file_name else "Nuevo archivo"
        index = self.tab_widget.addTab(text_widget, tab_name)
        text_widget.document().modificationChanged.connect(
            lambda _modified, widget=text_widget: self._refresh_tab_modified_marker(
                widget
            )
        )

        if self._linguistic_service is not None:
            self._decorators[index] = decorator
        self._apply_spellcheck_theme(text_widget, decorator)

        if file_path:
            self.opened_files[index] = file_path
        else:
            self.opened_files[index] = None

        self.tab_widget.setCurrentWidget(text_widget)
        self.update_window_title()
        if hasattr(self, "_session_timer") and not self._restoring_session:
            self._schedule_session_save()

    def _apply_tab_style(self) -> None:
        """Give the active tab a distinct color and an accent underline."""
        if not hasattr(self, "tab_widget"):
            return
        if self._is_dark_theme():
            inactive_background = "#181a1b"
            inactive_text = "#f1f3f4"
            active_background = "#2b2d31"
            active_text = "#ffffff"
            border = "#3c4043"
            accent = "#3d8bfd"
        else:
            inactive_background = "#e9edf2"
            inactive_text = "#1f2328"
            active_background = "#ffffff"
            active_text = "#1769d1"
            border = "#c9d1d9"
            accent = "#1769d1"
        self.tab_widget.setStyleSheet(
            f"""
            QTabBar::tab {{
                background-color: {inactive_background};
                color: {inactive_text};
                padding: 1px 9px;
                min-height: 14px;
                max-height: 18px;
                border: 1px solid {border};
                border-bottom: 2px solid transparent;
            }}
            QTabBar::tab:selected {{
                background-color: {active_background};
                color: {active_text};
                border-bottom: 2px solid {accent};
            }}
            QTabBar::close-button {{
                width: 14px;
                height: 14px;
            }}
            """
        )
        self.tab_widget.tabBar().setMaximumHeight(26)

    def on_text_changed(self):
        self._schedule_session_save()
        current_widget = self.get_current_text_widget()
        if current_widget:
            current_index = self.tab_widget.currentIndex()
            file_path = self.opened_files.get(current_index, None)

            if file_path:
                encoding = self.file_encodings.get(file_path, {}).get("encoding", "utf-8")

                try:
                    with open(file_path, "r", encoding=encoding) as file:
                        saved_content = file.read()
                except Exception:
                    saved_content = ""

                current_content = current_widget.toPlainText()
                is_modified = current_content != saved_content
                current_widget.document().setModified(is_modified)
                self.update_window_title()

    def update_window_title(self):
        current_index = self.tab_widget.currentIndex()
        file_path = self.opened_files.get(current_index, "Nuevo archivo")
        file_name = os.path.basename(file_path) if file_path else "Nuevo archivo"
        modified = "*" if self.get_current_text_widget().document().isModified() else ""
        self.setWindowTitle(f"{file_name} {modified} - Lector y Editor de Letras con Acordes")

    def close_tab(self, index) -> bool:
        if index < 0 or index >= self.tab_widget.count():
            return False
        current_widget = self.tab_widget.widget(index)
        if isinstance(current_widget, CustomTextEdit) and current_widget.document().isModified():
            reply = QMessageBox.question(
                self,
                self.tr("Close document"),
                self.tr(
                    'The document "{name}" has been modified. '
                    "Save the changes or discard them?"
                ).format(name=self.tab_widget.tabText(index)),
                QMessageBox.StandardButton.Save
                | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel,
            )
            if reply == QMessageBox.StandardButton.Save:
                self.tab_widget.setCurrentIndex(index)
                if not self.save_file():
                    return False
            elif reply == QMessageBox.StandardButton.Cancel:
                return False
        return self._close_tab_now(index)

    def _close_tab_now(self, index: int) -> bool:
        if index < 0 or index >= self.tab_widget.count():
            return False
        self.tab_widget.removeTab(index)
        self._reindex_tabs(index)
        if self.tab_widget.count() == 0:
            self.add_new_tab()
        self.update_window_title()
        self.update_encoding_label(self.tab_widget.currentIndex())
        if hasattr(self, "_session_timer") and not self._restoring_session:
            self._schedule_session_save()
        return True

    def _reindex_tabs(self, removed_index: int) -> None:
        old_opened = dict(self.opened_files)
        old_decorators = dict(self._decorators)
        self.opened_files = {}
        self._decorators = {}
        for index in range(self.tab_widget.count()):
            old_index = index if index < removed_index else index + 1
            self.opened_files[index] = old_opened.get(old_index)
            if old_index in old_decorators:
                self._decorators[index] = old_decorators[old_index]

    def closeEvent(self, event):
        self.save_session()
        self._save_window_geometry()
        event.accept()

    def get_current_text_widget(self):
        widget = self.tab_widget.currentWidget()
        if isinstance(widget, CustomTextEdit):
            return widget
        return None

    def copy_text(self):
        current_widget = self.get_current_text_widget()
        if current_widget:
            current_widget.copy()

    def paste_text(self):
        current_widget = self.get_current_text_widget()
        if current_widget:
            current_widget.paste()

    def cut_text(self):
        current_widget = self.get_current_text_widget()
        if current_widget:
            current_widget.cut()

    def _add_file_help_action(self, menu, action, help_provider) -> None:
        if action not in self.actions():
            self.addAction(action)
        row = add_help_menu_action(
            menu,
            action,
            help_provider,
            lambda dark: toolbar_icon("help-circle", dark=dark),
        )
        row.help_button.setToolTip(self.tr("Help"))
        row.help_button.setAccessibleName(self.tr("Help"))
        self._help_menu_rows.append(row)

    def create_menu_bar(self):
        menu_bar = self.menuBar()

        file_menu = menu_bar.addMenu("Archivo")
        self.file_menu = file_menu

        new_action = QAction("Nuevo archivo", self)
        new_action.triggered.connect(self.add_new_tab)
        new_action.setShortcut("Ctrl+N")
        file_menu.addAction(new_action)

        open_action = QAction("Abrir", self)
        open_action.triggered.connect(self.open_file)
        open_action.setShortcut("Ctrl+O")
        file_menu.addAction(open_action)

        recent_menu = file_menu.addMenu("Abrir reciente")
        self.recent_menu = recent_menu

        save_action = QAction("Guardar", self)
        save_action.triggered.connect(self.save_file)
        save_action.setShortcut("Ctrl+S")
        self._add_file_help_action(
            file_menu,
            save_action,
            lambda: self.tr(
                "Save the current document to its existing file. If it has no path yet, "
                "Save asks where to store it. Shortcut: Ctrl+S.\n\n"
                "Example: after editing a chord line, press Ctrl+S to overwrite the same file."
            ),
        )

        save_as_action = QAction("Guardar como", self)
        save_as_action.triggered.connect(self.save_file_as_original)
        save_as_action.setShortcut("Ctrl+Shift+S")
        self._add_file_help_action(
            file_menu,
            save_as_action,
            lambda: self.tr(
                "Save the document under a new path and continue working with that new file. "
                "The tab name, recent files and later Save use the new path. "
                "Shortcut: Ctrl+Shift+S.\n\n"
                "Example: choose 'Cancion v2.txt' and later Save writes to that new file. "
                "Unlike 'Save a Copy As', this changes the current file."
            ),
        )

        save_as_encoding_action = QAction("Guardar codificación como...", self)
        save_as_encoding_action.triggered.connect(self.save_file_with_encoding)
        self._add_file_help_action(
            file_menu,
            save_as_encoding_action,
            lambda: self.tr(
                "Choose an encoding and line ending, then save the document to a new path. "
                "The new path becomes the current document path. Use this when the file "
                "needs a different encoding or line ending.\n\n"
                "Example: convert an old ANSI file to UTF-8 while preserving chord alignment."
            ),
        )

        reload_action = QAction("Recargar desde disco", self)
        reload_action.setShortcut("Ctrl+Shift+R")
        reload_action.triggered.connect(self.reload_current_from_disk)
        self._add_file_help_action(
            file_menu,
            reload_action,
            lambda: self.tr(
                "Reload the current file from disk. If you have local changes, ChordFlow "
                "asks before discarding them. Shortcut: Ctrl+Shift+R.\n\n"
                "Example: after editing the same song in another program, reload it here."
            ),
        )

        save_copy_action = QAction("Guardar una copia como...", self)
        save_copy_action.triggered.connect(self.save_file_copy_as)
        self._add_file_help_action(
            file_menu,
            save_copy_action,
            lambda: self.tr(
                "Save a copy at another path without changing the current file path or "
                "the tab name. Later Save still writes to the original file.\n\n"
                "Example: save a backup copy to another folder before making large changes. "
                "Unlike 'Save As', this does not switch the current file to the copy."
            ),
        )

        file_menu.addSeparator()

        exit_action = QAction("Salir", self)
        exit_action.triggered.connect(self.close)
        exit_action.setShortcut("Ctrl+Q")
        file_menu.addAction(exit_action)

        edit_menu = menu_bar.addMenu("Editar")
        self.edit_menu = edit_menu

        undo_action = QAction("Deshacer", self)
        undo_action.triggered.connect(lambda: self.get_current_text_widget().undo())
        undo_action.setShortcut("Ctrl+Z")
        edit_menu.addAction(undo_action)

        redo_action = QAction("Rehacer", self)
        redo_action.triggered.connect(lambda: self.get_current_text_widget().redo())
        redo_action.setShortcut("Ctrl+Shift+Z")
        edit_menu.addAction(redo_action)

        edit_menu.addSeparator()

        self.find_action = QAction(self.tr("Find"), self)
        find_action = self.find_action
        find_action.setShortcut("Ctrl+F")
        find_action.triggered.connect(self.show_find_panel)
        edit_menu.addAction(find_action)

        self.replace_action = QAction(self.tr("Replace"), self)
        replace_action = self.replace_action
        replace_action.setShortcut("Ctrl+R")
        replace_action.triggered.connect(self.show_replace_panel)
        edit_menu.addAction(replace_action)

        self.find_in_files_action = QAction(
            self.tr("Find/Replace in Files..."), self
        )
        find_in_files_action = self.find_in_files_action
        find_in_files_action.setShortcut("Ctrl+Shift+F")
        find_in_files_action.triggered.connect(self.show_find_in_files_dialog)
        edit_menu.addAction(find_in_files_action)

        edit_menu.addSeparator()

        copy_action = QAction("Copiar", self)
        copy_action.triggered.connect(self.copy_text)
        copy_action.setShortcut("Ctrl+C")
        edit_menu.addAction(copy_action)

        paste_action = QAction("Pegar", self)
        paste_action.triggered.connect(self.paste_text)
        paste_action.setShortcut("Ctrl+V")
        edit_menu.addAction(paste_action)

        cut_action = QAction("Cortar", self)
        cut_action.triggered.connect(self.cut_text)
        cut_action.setShortcut("Ctrl+X")
        edit_menu.addAction(cut_action)

        select_all_action = QAction("Seleccionar todo", self)
        select_all_action.triggered.connect(lambda: self.get_current_text_widget().selectAll())
        select_all_action.setShortcut("Ctrl+A")
        edit_menu.addAction(select_all_action)

        self.view_menu = menu_bar.addMenu("Ver")
        self.theme_menu = self.view_menu.addMenu("Tema")
        self._theme_actions = {}
        theme_group = QActionGroup(self)
        theme_group.setExclusive(True)
        for theme_code, theme_label in (
            (THEME_SYSTEM, "Sistema"),
            (THEME_LIGHT, "Claro"),
            (THEME_DARK, "Oscuro"),
        ):
            action = QAction(theme_label, self)
            action.setCheckable(True)
            action.setChecked(self.theme == theme_code)
            action.triggered.connect(
                lambda _checked, code=theme_code: self.set_theme(code)
            )
            theme_group.addAction(action)
            self.theme_menu.addAction(action)
            self._theme_actions[theme_code] = action

        encoding_menu = menu_bar.addMenu("Codificación")
        convert_menu = encoding_menu.addMenu("Convertir")
        for label, codec in (
            ("Convertir a UTF-8", "utf-8"),
            ("Convertir a UTF-8 con BOM", "utf-8-sig"),
            ("Convertir a UTF-16 LE", "utf-16-le"),
            ("Convertir a UTF-16 BE", "utf-16-be"),
            ("Convertir a ANSI (Windows-1252)", "cp1252"),
            ("Convertir a ISO-8859-1", "iso-8859-1"),
        ):
            action = convert_menu.addAction(label)
            action.triggered.connect(
                lambda checked=False, selected=codec: self.set_document_encoding(
                    selected
                )
            )
        newline_menu = encoding_menu.addMenu("Convertir terminador de línea")
        for label, newline in (
            ("Convertir a Unix LF", "Unix (LF)"),
            ("Convertir a Windows CRLF", "Windows (CRLF)"),
            ("Convertir a Mac CR", "Mac (CR)"),
        ):
            action = newline_menu.addAction(label)
            action.triggered.connect(
                lambda checked=False, selected=newline: self.set_document_line_ending(
                    selected
                )
            )

        tools_menu = menu_bar.addMenu("Herramientas")

        synonyms_action = QAction("Sinonimos...", self)
        synonyms_action.setShortcut("Ctrl+F7")
        synonyms_action.triggered.connect(self.show_synonyms_dialog)
        tools_menu.addAction(synonyms_action)

        dicts_action = QAction("Gestor de descargas de diccionarios...", self)
        dicts_action.triggered.connect(self.show_dict_manager_dialog)
        tools_menu.addAction(dicts_action)

        self.options_menu = menu_bar.addMenu("Opciones")
        options_menu = self.options_menu

        sharps_action = QAction("Usar Sostenidos al bajar semitonos", self)
        sharps_action.setCheckable(True)
        sharps_action.setChecked(self.config["use_sharps"])
        sharps_action.triggered.connect(lambda: self.toggle_accidentals(True))
        options_menu.addAction(sharps_action)

        flats_action = QAction("Usar Bemoles al bajar semitonos", self)
        flats_action.setCheckable(True)
        flats_action.setChecked(not self.config["use_sharps"])
        flats_action.triggered.connect(lambda: self.toggle_accidentals(False))
        options_menu.addAction(flats_action)

        options_menu.addSeparator()

        group = QActionGroup(self)
        group.addAction(sharps_action)
        group.addAction(flats_action)

        change_font_action = QAction("Cambiar fuente", self)
        change_font_action.triggered.connect(self.select_font)
        change_font_action.setShortcut("Ctrl+Alt+F")
        options_menu.addAction(change_font_action)

        change_speed_action = QAction("Cambiar velocidad maxima", self)
        change_speed_action.triggered.connect(self.change_max_speed)
        change_speed_action.setShortcut("Ctrl+Shift+V")
        options_menu.addAction(change_speed_action)

        options_menu.addSeparator()
        recent_options = options_menu.addMenu("Archivos recientes")
        recent_options.addAction("Limpiar recientes").triggered.connect(
            self.clear_recent_files
        )
        recent_options.addAction("Cambiar límite...").triggered.connect(
            self.change_recent_limit
        )
        full_path_action = recent_options.addAction("Mostrar rutas completas")
        full_path_action.setCheckable(True)
        full_path_action.setChecked(bool(self.config.get("recent_show_full_path", False)))
        full_path_action.toggled.connect(self.set_recent_show_full_path)
        if self._linguistic_service is not None:
            self._build_language_menu(options_menu)
        else:
            spell_lang_menu = build_language_menu(
                self, lambda: self.get_current_text_widget()
            )
            options_menu.addMenu(spell_lang_menu)
            self._spell_language_menu = spell_lang_menu

        help_menu = menu_bar.addMenu("Ayuda")

        self.about_action = QAction("Acerca de ChordFlow", self)
        self.about_action.triggered.connect(self.show_about_dialog)
        help_menu.addAction(self.about_action)

    def _create_tab_context_actions(self) -> None:
        """Create the right-click tab actions for ChordFlow."""
        self._context_tab_index = -1
        self._ctx_close = QAction(self.tr("Close"), self)
        self._ctx_close.setShortcut(QKeySequence.StandardKey.Close)
        self._ctx_close.setShortcutContext(Qt.ShortcutContext.WindowShortcut)
        self._ctx_close.triggered.connect(self._tab_ctx_close)
        self.addAction(self._ctx_close)
        self._ctx_close_others = QAction(self.tr("Close others"), self)
        self._ctx_close_others.triggered.connect(self._tab_ctx_close_others)
        self._ctx_close_all = QAction(self.tr("Close all"), self)
        self._ctx_close_all.triggered.connect(self._tab_ctx_close_all)
        self._ctx_close_left = QAction(self.tr("Close all to the left"), self)
        self._ctx_close_left.triggered.connect(self._tab_ctx_close_left)
        self._ctx_close_right = QAction(self.tr("Close all to the right"), self)
        self._ctx_close_right.triggered.connect(self._tab_ctx_close_right)
        self._ctx_save = QAction(self.tr("Save"), self)
        self._ctx_save.triggered.connect(self._tab_ctx_save)
        self._ctx_save_as = QAction(self.tr("Save as"), self)
        self._ctx_save_as.triggered.connect(self._tab_ctx_save_as)
        self._ctx_save_all = QAction(self.tr("Save all"), self)
        self._ctx_save_all.triggered.connect(self.save_all_documents)
        self._ctx_rename = QAction(self.tr("Rename"), self)
        self._ctx_rename.triggered.connect(self._tab_ctx_rename)
        self._ctx_open_dir = QAction(self.tr("Open directory"), self)
        self._ctx_open_dir.triggered.connect(self._tab_ctx_open_dir)
        self._ctx_copy = QAction(self.tr("Copy"), self)
        self._ctx_copy.triggered.connect(self._tab_ctx_copy)
        self._ctx_copy_path = QAction(self.tr("Copy path"), self)
        self._ctx_copy_path.triggered.connect(self._tab_ctx_copy_path)
        self._ctx_delete = QAction(self.tr("Delete"), self)
        self._ctx_delete.triggered.connect(self._tab_ctx_delete)
        self._ctx_pin = QAction(self.tr("Pin tab"), self)
        self._ctx_pin.setCheckable(True)
        self._ctx_pin.triggered.connect(self._tab_ctx_toggle_pin)
        self._ctx_close_unchanged = QAction(self.tr("Close all unchanged"), self)
        self._ctx_close_unchanged.triggered.connect(
            self._tab_ctx_close_unchanged
        )
        self._tab_context_icon_actions = (
            ("_ctx_close", "close-tab"),
            ("_ctx_close_others", "close-others"),
            ("_ctx_close_all", "close-all"),
            ("_ctx_close_left", "close-left"),
            ("_ctx_close_right", "close-right"),
            ("_ctx_save", "save"),
            ("_ctx_save_as", "save-as"),
            ("_ctx_save_all", "save-all"),
            ("_ctx_rename", "rename"),
            ("_ctx_open_dir", "open-directory"),
            ("_ctx_copy", "copy"),
            ("_ctx_copy_path", "copy-path"),
            ("_ctx_delete", "delete"),
            ("_ctx_pin", "pin"),
            ("_ctx_close_unchanged", "close-unchanged"),
        )
        self._refresh_tab_context_icons()

    def _create_tab_context_menu(self) -> None:
        self.tab_context_menu = QMenu(self)
        for action in (
            self._ctx_close,
            self._ctx_close_others,
            self._ctx_close_all,
            self._ctx_close_left,
            self._ctx_close_right,
        ):
            self.tab_context_menu.addAction(action)
        self.tab_context_menu.addSeparator()
        for action in (self._ctx_save, self._ctx_save_as, self._ctx_save_all):
            self.tab_context_menu.addAction(action)
        self.tab_context_menu.addSeparator()
        for action in (
            self._ctx_rename,
            self._ctx_open_dir,
            self._ctx_copy,
            self._ctx_copy_path,
            self._ctx_delete,
        ):
            self.tab_context_menu.addAction(action)
        self.tab_context_menu.addSeparator()
        self.tab_context_menu.addAction(self._ctx_pin)
        self.tab_context_menu.addAction(self._ctx_close_unchanged)
        tab_bar = self.tab_widget.tabBar()
        tab_bar.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        tab_bar.customContextMenuRequested.connect(self._show_tab_context_menu)

    def _refresh_tab_context_icons(self) -> None:
        dark = effective_theme(QApplication.instance()) == THEME_DARK
        for attribute, icon_name in getattr(self, "_tab_context_icon_actions", ()):
            action = getattr(self, attribute, None)
            if isinstance(action, QAction):
                action.setIcon(toolbar_icon(icon_name, dark=dark))
                action.setToolTip(action.text())

    def _show_tab_context_menu(self, position: QPoint) -> None:  # noqa: F821
        tab_bar = self.tab_widget.tabBar()
        index = tab_bar.tabAt(position)
        if index < 0:
            return
        self._context_tab_index = index
        self._update_tab_context_actions(index)
        self.tab_context_menu.popup(tab_bar.mapToGlobal(position))

    def _update_tab_context_actions(self, index: int) -> None:
        widget = self.tab_widget.widget(index)
        has_doc = isinstance(widget, CustomTextEdit)
        path = self.opened_files.get(index)
        has_path = bool(path)
        count = self.tab_widget.count()
        self._ctx_close.setEnabled(count > 0)
        self._ctx_close_others.setEnabled(count > 1)
        self._ctx_close_all.setEnabled(count > 0)
        self._ctx_close_left.setEnabled(index > 0)
        self._ctx_close_right.setEnabled(index < count - 1)
        self._ctx_save.setEnabled(has_doc)
        self._ctx_save_as.setEnabled(has_doc)
        self._ctx_save_all.setEnabled(count > 0)
        self._ctx_rename.setEnabled(has_doc)
        self._ctx_open_dir.setEnabled(has_path)
        self._ctx_copy.setEnabled(has_doc)
        self._ctx_copy_path.setEnabled(has_path)
        self._ctx_delete.setEnabled(has_path)
        pinned = widget in self._pinned_widgets if widget is not None else False
        self._ctx_pin.setChecked(pinned)
        self._ctx_pin.setText(self.tr("Unpin tab") if pinned else self.tr("Pin tab"))
        self._ctx_pin.setEnabled(has_doc)
        self._ctx_close_unchanged.setEnabled(count > 0)

    def _set_tab_label(self, index: int, name: str) -> None:
        widget = self.tab_widget.widget(index)
        prefix = "📌 " if widget in getattr(self, "_pinned_widgets", set()) else ""
        modified = (
            "*"
            if isinstance(widget, CustomTextEdit)
            and widget.document().isModified()
            else ""
        )
        self.tab_widget.setTabText(index, modified + prefix + name)

    def _refresh_tab_modified_marker(self, widget) -> None:
        index = self.tab_widget.indexOf(widget)
        if index < 0:
            return
        path = self.opened_files.get(index)
        name = os.path.basename(path) if path else "Nuevo archivo"
        self._set_tab_label(index, name)
        if widget is self.get_current_text_widget():
            self.update_window_title()

    def _tab_ctx_toggle_pin(self) -> None:
        if self._context_tab_index < 0:
            return
        widget = self.tab_widget.widget(self._context_tab_index)
        if widget is None:
            return
        if widget in self._pinned_widgets:
            self._pinned_widgets.remove(widget)
        else:
            self._pinned_widgets.add(widget)
        self._update_tab_context_actions(self._context_tab_index)
        name = self.opened_files.get(self._context_tab_index)
        self._set_tab_label(
            self._context_tab_index,
            os.path.basename(name) if name else "Nuevo archivo",
        )
        self._schedule_session_save()

    def _tab_ctx_close_unchanged(self) -> None:
        for candidate in range(self.tab_widget.count() - 1, -1, -1):
            widget = self.tab_widget.widget(candidate)
            if widget in self._pinned_widgets:
                continue
            if isinstance(widget, CustomTextEdit) and widget.document().isModified():
                continue
            if not self.close_tab(candidate):
                return

    def _tab_ctx_close(self) -> None:
        if self._context_tab_index >= 0:
            self.close_tab(self._context_tab_index)

    def _tab_ctx_close_others(self) -> None:
        index = self._context_tab_index
        target = self.tab_widget.widget(index)
        if target is None:
            return
        for candidate in range(self.tab_widget.count() - 1, -1, -1):
            widget = self.tab_widget.widget(candidate)
            if widget is target or widget in self._pinned_widgets:
                continue
            if not self.close_tab(candidate):
                break
        if self.tab_widget.indexOf(target) >= 0:
            self.tab_widget.setCurrentWidget(target)

    def _tab_ctx_close_all(self) -> None:
        for candidate in range(self.tab_widget.count() - 1, -1, -1):
            widget = self.tab_widget.widget(candidate)
            if widget in self._pinned_widgets:
                continue
            if not self.close_tab(candidate):
                return

    def _tab_ctx_close_left(self) -> None:
        index = self._context_tab_index
        if index < 0:
            return
        for candidate in range(index - 1, -1, -1):
            if self.tab_widget.widget(candidate) in self._pinned_widgets:
                continue
            if not self.close_tab(candidate):
                break

    def _tab_ctx_close_right(self) -> None:
        index = self._context_tab_index
        if index < 0:
            return
        while self.tab_widget.count() > index + 1:
            if self.tab_widget.widget(index + 1) in self._pinned_widgets:
                break
            if not self.close_tab(index + 1):
                break

    def _tab_ctx_save(self) -> None:
        if self._context_tab_index >= 0:
            self.tab_widget.setCurrentIndex(self._context_tab_index)
            self.save_file()

    def _tab_ctx_save_as(self) -> None:
        if self._context_tab_index >= 0:
            self.tab_widget.setCurrentIndex(self._context_tab_index)
            self.save_file_as_original()

    def _tab_ctx_rename(self) -> None:
        if self._context_tab_index >= 0:
            self.tab_widget.setCurrentIndex(self._context_tab_index)
            self.rename_current()

    def _tab_ctx_open_dir(self) -> None:
        if self._context_tab_index < 0:
            return
        self.tab_widget.setCurrentIndex(self._context_tab_index)
        path = self.opened_files.get(self._context_tab_index)
        if path:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(path).parent)))

    def _tab_ctx_copy(self) -> None:
        if self._context_tab_index < 0:
            return
        widget = self.tab_widget.widget(self._context_tab_index)
        if isinstance(widget, CustomTextEdit):
            QApplication.clipboard().setText(widget.toPlainText())

    def _tab_ctx_copy_path(self) -> None:
        path = self.opened_files.get(self._context_tab_index)
        if path:
            QApplication.clipboard().setText(str(path))

    def _tab_ctx_delete(self) -> None:
        path = self.opened_files.get(self._context_tab_index)
        if not path:
            return
        reply = QMessageBox.question(
            self,
            self.tr("Delete"),
            self.tr("Delete {path}?").format(path=path),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            Path(path).unlink(missing_ok=True)
        except OSError as error:
            QMessageBox.critical(
                self,
                self.tr("Delete"),
                self.tr("Could not delete file: {error}").format(error=error),
            )
            return
        self.config["recent_files"] = [
            entry
            for entry in self.config.get("recent_files", [])
            if entry.get("path") != path
        ]
        self.save_config()
        self.update_recent_files_menu()
        if self.tab_widget.indexOf(self.tab_widget.widget(self._context_tab_index)) >= 0:
            self._close_tab_now(self._context_tab_index)

    def save_all_documents(self) -> bool:
        """Save every modified ChordFlow tab, restoring the active tab."""
        current = self.tab_widget.currentIndex()
        for index in range(self.tab_widget.count()):
            widget = self.tab_widget.widget(index)
            if not isinstance(widget, CustomTextEdit):
                continue
            if not widget.document().isModified():
                continue
            self.tab_widget.setCurrentIndex(index)
            if not self.save_file():
                self.tab_widget.setCurrentIndex(current)
                return False
        self.tab_widget.setCurrentIndex(current)
        return True

    def rename_current(self) -> None:
        """Rename the current tab's file, or assign a future path."""
        index = self.tab_widget.currentIndex()
        widget = self.tab_widget.widget(index)
        if not isinstance(widget, CustomTextEdit):
            return
        old_path = self.opened_files.get(index)
        suggested = os.path.basename(old_path) if old_path else self.tr("New file.txt")
        new_name, accepted = QInputDialog.getText(
            self,
            self.tr("Rename"),
            self.tr("New name:"),
            text=suggested,
        )
        if not accepted:
            return
        new_name = new_name.strip()
        if not new_name:
            return
        if Path(new_name).name != new_name or new_name in (".", ".."):
            QMessageBox.warning(
                self,
                self.tr("Rename"),
                self.tr("Enter a file name without folders."),
            )
            return
        if old_path:
            old = Path(old_path)
            target = old.parent / new_name
            if target == old:
                return
        else:
            last_directory = self.config.get("last_opened_path", "")
            target = Path(last_directory) / new_name if last_directory else Path(new_name)

        if target.exists():
            QMessageBox.warning(
                self,
                self.tr("Rename"),
                self.tr("A file with that name already exists."),
            )
            return
        if old_path:
            try:
                old.rename(target)
            except OSError as error:
                QMessageBox.critical(
                    self,
                    self.tr("Rename"),
                    self.tr("Could not rename file: {error}").format(error=error),
                )
                return
            old_info = self.file_encodings.pop(old_path, None)
            if old_info is not None:
                self.file_encodings[str(target)] = old_info
            self.opened_files[index] = str(target)
            self.config["recent_files"] = [
                entry
                for entry in self.config.get("recent_files", [])
                if entry.get("path") != old_path
            ]
        else:
            self.opened_files[index] = str(target)
        self._set_tab_label(index, target.name)
        if old_path:
            self.add_to_recent_files(str(target))
        self.update_encoding_label(index)
        self.update_window_title()

    DEFAULT_WINDOW_SIZE = (690, 583)

    def _restore_window_geometry(self) -> None:
        encoded = str(self.config.get("window_geometry") or "").strip()
        restored = False
        if encoded:
            try:
                raw = QByteArray.fromBase64(encoded.encode("ascii"))
                restored = bool(raw) and self.restoreGeometry(raw)
            except (TypeError, ValueError):
                restored = False
        if not restored:
            width, height = self.DEFAULT_WINDOW_SIZE
            self.resize(width, height)
            self._center_on_available_screen()
        self._ensure_window_on_screen()

    def _save_window_geometry(self) -> None:
        raw = self.saveGeometry()
        self.config["window_geometry"] = bytes(
            raw.toBase64().data()
        ).decode("ascii")
        self.save_config()

    def _center_on_available_screen(self) -> None:
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        available = screen.availableGeometry()
        self.move(
            available.x() + max(0, (available.width() - self.width()) // 2),
            available.y() + max(0, (available.height() - self.height()) // 2),
        )

    def _ensure_window_on_screen(self) -> None:
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        available = screen.availableGeometry()
        frame = self.frameGeometry()
        if frame.width() > available.width() or frame.height() > available.height():
            self.resize(
                min(self.width(), available.width()),
                min(self.height(), available.height()),
            )
            frame = self.frameGeometry()
        if frame.right() > available.right() or frame.left() < available.left():
            self.move(
                available.x()
                + max(0, (available.width() - frame.width()) // 2),
                self.y(),
            )
        if frame.bottom() > available.bottom() or frame.top() < available.top():
            self.move(
                self.x(),
                available.y()
                + max(0, (available.height() - frame.height()) // 2),
            )

    @staticmethod
    def _disk_signature(path_value: str | Path | None):
        if not path_value:
            return None, None
        try:
            stat = Path(path_value).stat()
        except OSError:
            return None, None
        return stat.st_mtime_ns, stat.st_size

    def _tab_encoding_info(self, index: int) -> tuple[str, str]:
        path = self.opened_files.get(index)
        info = self.file_encodings.get(path) if path else None
        widget = self.tab_widget.widget(index)
        encoding = (
            (info or {}).get("encoding")
            or getattr(widget, "_encoding", None)
            or "utf-8"
        )
        line_ending = (
            (info or {}).get("line_ending")
            or getattr(widget, "_line_ending", None)
            or "Unix (LF)"
        )
        return str(encoding), str(line_ending)

    def _set_tab_encoding_info(
        self, index: int, encoding: str, line_ending: str
    ) -> None:
        widget = self.tab_widget.widget(index)
        if isinstance(widget, CustomTextEdit):
            widget._encoding = encoding
            widget._line_ending = line_ending
        path = self.opened_files.get(index)
        if path:
            self.file_encodings[path] = {
                "encoding": encoding,
                "line_ending": line_ending,
            }

    def save_session(self):
        """Write all open tabs to the automatic session snapshot."""
        self._session_timer.stop()
        if self._restoring_session or not self._session_enabled:
            return None
        records = []
        for index in range(self.tab_widget.count()):
            widget = self.tab_widget.widget(index)
            if not isinstance(widget, CustomTextEdit):
                continue
            path = self.opened_files.get(index)
            encoding, line_ending = self._tab_encoding_info(index)
            mtime, size = self._disk_signature(path)
            records.append(
                SessionRecord(
                    path=Path(path) if path else None,
                    text=widget.toPlainText(),
                    encoding=encoding,
                    line_ending=line_ending,
                    modified=widget.document().isModified(),
                    pinned=widget in self._pinned_widgets,
                    disk_mtime_ns=mtime,
                    disk_size=size,
                )
            )
        try:
            return self.session_manager.save(records, self.tab_widget.currentIndex())
        except OSError as error:
            self.statusBar().showMessage(
                self.tr("Could not save session: {error}").format(error=error)
            )
            return None

    def _restore_session(self) -> None:
        snapshot = self.session_manager.load()
        if not snapshot.entries:
            return
        self._restoring_session = True
        initial_widget = self.get_current_text_widget()
        restored: dict[int, CustomTextEdit] = {}
        try:
            for entry_index, entry in enumerate(snapshot.entries):
                path = entry.path
                text = entry.text
                encoding = entry.encoding
                line_ending = entry.line_ending
                modified = entry.modified if text is not None else False
                if text is not None and path is not None and path.is_file():
                    current = self._disk_signature(path)
                    if (
                        entry.disk_mtime_ns is not None
                        and entry.disk_size is not None
                        and current != (entry.disk_mtime_ns, entry.disk_size)
                    ):
                        reply = QMessageBox.question(
                            self,
                            self.tr("File changed on disk"),
                            self.tr(
                                '"{name}" was modified by another program. '
                                "Reload the external version?"
                            ).format(name=path.name),
                            QMessageBox.StandardButton.Yes
                            | QMessageBox.StandardButton.No,
                            QMessageBox.StandardButton.No,
                        )
                        if reply == QMessageBox.StandardButton.Yes:
                            text = None
                    elif text is not None:
                        try:
                            disk_content, disk_info = read_file(str(path))
                        except Exception:
                            disk_content = None
                        if disk_content == text:
                            modified = False
                            encoding = disk_info["encoding"]
                            line_ending = disk_info["line_ending"]
                if text is None:
                    if path is None or not path.is_file():
                        continue
                    try:
                        content, info = read_file(str(path))
                    except Exception:
                        continue
                    text = content
                    encoding = info["encoding"]
                    line_ending = info["line_ending"]
                    modified = False
                self.add_new_tab(
                    file_name=path.name if path is not None else None,
                    content=text,
                    file_path=str(path) if path is not None else None,
                )
                widget = self.tab_widget.currentWidget()
                if not isinstance(widget, CustomTextEdit):
                    continue
                index = self.tab_widget.indexOf(widget)
                self._set_tab_encoding_info(index, encoding, line_ending)
                widget.document().setModified(modified)
                if entry.pinned:
                    self._pinned_widgets.add(widget)
                if path is not None and path.is_file():
                    self._remember_disk_signature(str(path))
                self._set_tab_label(
                    index,
                    path.name if path is not None else "Nuevo archivo",
                )
                restored[entry_index] = widget
            if restored:
                initial_index = self.tab_widget.indexOf(initial_widget)
                if initial_index >= 0 and self.tab_widget.count() > 1:
                    self._close_tab_now(initial_index)
                target = restored.get(snapshot.current_index)
                if target is None:
                    target = restored[max(restored)]
                self.tab_widget.setCurrentWidget(target)
                self.update_encoding_label(self.tab_widget.currentIndex())
                self.update_window_title()
        finally:
            self._restoring_session = False
            self._session_suspended = False

    def _schedule_session_save(self) -> None:
        if self._session_suspended or self._restoring_session:
            return
        self._session_timer.start()

    def _remember_disk_signature(self, path_value: str | None) -> None:
        if path_value:
            self._disk_stats[path_value] = self._disk_signature(path_value)

    def set_document_encoding(self, codec: str) -> None:
        index = self.tab_widget.currentIndex()
        _encoding, line_ending = self._tab_encoding_info(index)
        self._set_tab_encoding_info(index, codec, line_ending)
        widget = self.tab_widget.widget(index)
        if isinstance(widget, CustomTextEdit):
            widget.document().setModified(True)
        self.update_encoding_label(index)
        self.update_window_title()
        self._schedule_session_save()

    def set_document_line_ending(self, line_ending: str) -> None:
        index = self.tab_widget.currentIndex()
        encoding, _line_ending = self._tab_encoding_info(index)
        self._set_tab_encoding_info(index, encoding, line_ending)
        widget = self.tab_widget.widget(index)
        if isinstance(widget, CustomTextEdit):
            widget.document().setModified(True)
        self.update_encoding_label(index)
        self.update_window_title()
        self._schedule_session_save()

    def reload_current_from_disk(self) -> None:
        index = self.tab_widget.currentIndex()
        path_value = self.opened_files.get(index)
        if not path_value or not os.path.isfile(path_value):
            return
        widget = self.tab_widget.widget(index)
        if not isinstance(widget, CustomTextEdit):
            return
        if widget.document().isModified():
            reply = QMessageBox.question(
                self,
                "Recargar desde disco",
                "Este archivo fue modificado. ¿Recargarlo y perder los cambios "
                "hechos en ChordFlow?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
        self._reload_tab_from_disk(index, confirm=False)

    def _reload_tab_from_disk(self, index: int, *, confirm: bool) -> None:
        path_value = self.opened_files.get(index)
        widget = self.tab_widget.widget(index)
        if not path_value or not isinstance(widget, CustomTextEdit):
            return
        if confirm and widget.document().isModified():
            reply = QMessageBox.question(
                self,
                "Archivo modificado",
                f'"{os.path.basename(path_value)}" fue modificado por otro programa. '
                "¿Desea recargarlo?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                self._remember_disk_signature(path_value)
                return
        try:
            content, info = read_file(path_value)
        except Exception as error:
            QMessageBox.critical(self, "Error", f"No se pudo recargar: {error}")
            return
        widget.setPlainText(content)
        self._set_tab_encoding_info(
            index, info["encoding"], info["line_ending"]
        )
        widget.document().setModified(False)
        self._remember_disk_signature(path_value)
        self.update_encoding_label(index)
        self.update_window_title()
        self._schedule_session_save()
        self.statusBar().showMessage(f"Recargado desde disco: {path_value}")

    def _check_external_changes(self) -> None:
        if not self.isVisible():
            return
        for index in range(self.tab_widget.count()):
            path_value = self.opened_files.get(index)
            if not path_value or not os.path.isfile(path_value):
                continue
            current = self._disk_signature(path_value)
            previous = self._disk_stats.get(path_value)
            if previous is None:
                self._disk_stats[path_value] = current
                continue
            if previous == current:
                continue
            reply = QMessageBox.question(
                self,
                "Archivo modificado",
                f'"{os.path.basename(path_value)}" fue modificado por otro programa. '
                "¿Desea recargarlo?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                self._reload_tab_from_disk(index, confirm=False)
            else:
                self._disk_stats[path_value] = current
                widget = self.tab_widget.widget(index)
                if isinstance(widget, CustomTextEdit):
                    widget.document().setModified(True)
                    self.update_window_title()
                    self._schedule_session_save()

    def save_file_copy_as(self) -> None:
        current_widget = self.get_current_text_widget()
        if not current_widget:
            return
        index = self.tab_widget.currentIndex()
        suggested_name = self.opened_files.get(index, "Nuevo archivo.txt")
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Guardar una copia como", suggested_name, "Archivos de texto (*.txt)"
        )
        if not file_path:
            return
        encoding, line_ending = self._tab_encoding_info(index)
        try:
            write_file(file_path, current_widget.toPlainText(), encoding, line_ending)
        except Exception as error:
            QMessageBox.critical(self, "Error", f"No se pudo guardar la copia: {error}")
            return
        self.statusBar().showMessage(f"Copia guardada: {file_path}")

    def selected_word_for_synonyms(self):
        text_widget = self.get_current_text_widget()
        if not text_widget:
            return ""

        cursor = text_widget.textCursor()
        selected = cursor.selectedText().strip()
        if selected:
            return selected

        cursor.select(QTextCursor.SelectionType.WordUnderCursor)
        selected = cursor.selectedText().strip()
        if selected:
            text_widget.setTextCursor(cursor)
        return selected

    def show_synonyms_dialog(self):
        # Use the toolkit's ThesaurusDialog when available
        if self._linguistic_service is not None:
            word = self.selected_word_for_synonyms()
            if not word:
                QMessageBox.information(
                    self, "Sinónimos", "Selecciona una palabra para buscar sinónimos."
                )
                return
            dialog = ThesaurusDialog(self._linguistic_service, word, parent=self)
            dialog.replacement_requested.connect(
                lambda _source, replacement: self.replace_selected_word(
                    replacement
                )
            )
            dialog.exec()
            return

        # Fall back to the legacy thesaurus
        if not self.thesaurus.languages:
            QMessageBox.warning(
                self,
                "Sinonimos",
                "No se encontraron diccionarios Mythes en /usr/share/mythes.",
            )
            return

        word = self.selected_word_for_synonyms()
        if not word:
            QMessageBox.information(self, "Sinonimos", "Selecciona una palabra para buscar sinonimos.")
            return

        dialog = SynonymsDialog(self, word)
        dialog.exec()

    def _build_language_menu(self, parent_menu: QMenu) -> None:
        """Build a language-selection submenu from the toolkit's available languages."""
        assert self._linguistic_service is not None
        existing = getattr(self, "_spell_language_menu", None)
        if existing is not None:
            parent_menu.removeAction(existing.menuAction())
        lang_menu = QMenu("Idioma del corrector", self)
        available = self._linguistic_service.available_languages()
        if not available:
            action = lang_menu.addAction("(no hay diccionarios)")
            action.setEnabled(False)
        else:
            group = QActionGroup(self)
            group.setExclusive(True)
            current = self._linguistic_service.language
            for lang in available:
                caps = self._linguistic_service.capabilities(lang)
                label = f"{lang} — {'Ortografía' if caps.spell_check else ''}"
                if caps.thesaurus:
                    label += " + Sinónimos" if caps.spell_check else "Sinónimos"
                action = lang_menu.addAction(label)
                action.setData(lang)
                action.setCheckable(True)
                action.setChecked(lang == current)
                action.triggered.connect(
                    lambda _checked, l=lang: self._switch_language(l)
                )
                group.addAction(action)
        parent_menu.addMenu(lang_menu)
        self._spell_language_menu = lang_menu

    def _switch_language(self, lang: str) -> None:
        """Switch the linguistic service to a new language."""
        if self._linguistic_service is not None:
            self._linguistic_service.set_language(lang)

    def replace_selected_word(self, replacement):
        text_widget = self.get_current_text_widget()
        if not text_widget:
            return

        cursor = text_widget.textCursor()
        if not cursor.hasSelection():
            cursor.select(QTextCursor.SelectionType.WordUnderCursor)

        cursor.insertText(replacement)
        text_widget.setTextCursor(cursor)
        text_widget.setFocus()

    def show_find_in_files_dialog(self):
        try:
            self._fif_dialog.show()
            self._fif_dialog.raise_()
            self._fif_dialog.activateWindow()
            return
        except AttributeError:
            pass

        self._fif_dialog = FindInFilesDialog(self)
        self._fif_dialog.show()

    def open_file_at(self, file_path: str, line: int, col: int):
        self.open_dropped_file(file_path)
        text_widget = self.get_current_text_widget()
        if not text_widget:
            return

        line = max(1, line)
        block = text_widget.document().findBlockByLineNumber(line - 1)
        if not block.isValid():
            return

        cursor = text_widget.textCursor()
        cursor.setPosition(block.position() + max(0, col - 1))
        text_widget.setTextCursor(cursor)
        text_widget.setFocus()

    def update_recent_files_menu(self):
        self.recent_menu.clear()
        recent_files = self.config.get("recent_files", [])
        show_full_path = bool(self.config.get("recent_show_full_path", False))

        for entry in recent_files:
            file_path = entry["path"]
            timestamp = entry["timestamp"]
            label = (
                f"{file_path} - {timestamp}"
                if show_full_path
                else f"{os.path.basename(file_path)} - {timestamp}"
            )
            action = QAction(label, self)
            action.setToolTip(file_path)
            action.triggered.connect(lambda checked, path=file_path: self.open_recent_file(path))
            self.recent_menu.addAction(action)
            if not show_full_path:
                path_action = QAction(f"Ruta: {file_path}", self)
                path_action.setEnabled(False)
                self.recent_menu.addAction(path_action)

        if not recent_files:
            self.recent_menu.addAction("No hay archivos recientes").setEnabled(False)
        self.recent_menu.addSeparator()
        clear_action = self.recent_menu.addAction("Limpiar recientes")
        clear_action.triggered.connect(self.clear_recent_files)

    def set_recent_show_full_path(self, enabled: bool):
        self.config["recent_show_full_path"] = bool(enabled)
        self.save_config()
        self.update_recent_files_menu()

    def clear_recent_files(self):
        self.config["recent_files"] = []
        self.save_config()
        self.update_recent_files_menu()

    def change_recent_limit(self):
        current = int(self.config.get("recent_file_limit", 10))
        value, accepted = QInputDialog.getInt(
            self,
            "Límite de archivos recientes",
            "Número máximo de archivos recientes:",
            value=current,
            min=1,
            max=50,
        )
        if accepted:
            self.config["recent_file_limit"] = value
            self.save_config()

    def open_recent_file(self, file_path):
        if os.path.exists(file_path):
            self.open_dropped_file(file_path)
        else:
            QMessageBox.warning(self, "Error", f"El archivo '{file_path}' no existe.")

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent):
        if event.mimeData().hasUrls():
            url = event.mimeData().urls()[0]
            file_path = url.toLocalFile()
            self.open_dropped_file(file_path)
            event.acceptProposedAction()
        else:
            event.ignore()

    def open_dropped_file(self, file_path):
        if os.path.exists(file_path) and file_path.lower().endswith(".txt"):
            try:
                content, info = read_file(file_path)
                encoding = info["encoding"]
                line_ending = info["line_ending"]

                self.file_encodings[file_path] = {
                    "encoding": encoding,
                    "line_ending": line_ending,
                }
                self._remember_disk_signature(file_path)
                self.encoding_label.setText(
                    f"Codificacion: {encoding} | Terminador de linea: {line_ending}"
                )

                current_widget = self.get_current_text_widget()
                if current_widget and not current_widget.toPlainText().strip():
                    current_widget.setPlainText(content)
                    index = self.tab_widget.indexOf(current_widget)
                    self._set_tab_label(index, os.path.basename(file_path))
                    self.opened_files[index] = file_path
                    self._set_tab_encoding_info(index, encoding, line_ending)
                else:
                    self.add_new_tab(
                        file_name=os.path.basename(file_path),
                        content=content,
                        file_path=file_path,
                    )

                self.config["last_opened_path"] = os.path.dirname(file_path)
                self.save_config()
                self.update_window_title()
                self.add_to_recent_files(file_path)
                self._schedule_session_save()
            except Exception as error:
                QMessageBox.critical(self, "Error", f"No se pudo abrir el archivo: {error}")
        else:
            QMessageBox.warning(self, "Error", "El archivo no es valido o no existe.")

    def new_file(self):
        current_widget = self.get_current_text_widget()
        if current_widget:
            current_widget.clear()
        self.current_file = None
        self.setWindowTitle("Lector y Editor de Texto - Nuevo archivo")

    def add_to_recent_files(self, file_path):
        self.config = add_to_recent_files(self.config, file_path)
        self.save_config()
        self.update_recent_files_menu()

    def open_file(self):
        last_path = self.config.get("last_opened_path", "")
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Abrir archivo", last_path, "Archivos de texto (*.txt)"
        )
        if file_path:
            try:
                content, info = read_file(file_path)
                encoding = info["encoding"]
                line_ending = info["line_ending"]

                self.file_encodings[file_path] = {
                    "encoding": encoding,
                    "line_ending": line_ending,
                }
                self._remember_disk_signature(file_path)
                self.encoding_label.setText(
                    f"Codificacion: {encoding} | Terminador de linea: {line_ending}"
                )

                current_widget = self.get_current_text_widget()
                if current_widget and not current_widget.toPlainText().strip():
                    current_widget.setPlainText(content)
                    index = self.tab_widget.indexOf(current_widget)
                    self._set_tab_label(index, os.path.basename(file_path))
                    self.opened_files[index] = file_path
                else:
                    self.add_new_tab(
                        file_name=os.path.basename(file_path),
                        content=content,
                        file_path=file_path,
                    )

                self.config["last_opened_path"] = os.path.dirname(file_path)
                self.save_config()
                self.update_window_title()
                self.add_to_recent_files(file_path)
                self._schedule_session_save()
            except Exception as error:
                QMessageBox.critical(self, "Error", f"No se pudo abrir el archivo: {error}")

    def load_file(self, file_path):
        try:
            with open(file_path, "r", encoding="utf-8") as file:
                content = file.read()
                current_widget = self.get_current_text_widget()
                if current_widget:
                    current_widget.setPlainText(content)
            self.current_file = file_path
            self.setWindowTitle(f"Lector y Editor de Texto - {os.path.basename(file_path)}")
        except Exception as error:
            QMessageBox.critical(self, "Error", f"No se pudo abrir el archivo: {error}")

    def save_file(self) -> bool:
        current_widget = self.get_current_text_widget()
        if not current_widget:
            QMessageBox.warning(
                self,
                self.tr("Error"),
                self.tr("There is no active tab to save."),
            )
            return False

        index = self.tab_widget.currentIndex()
        file_path = self.opened_files.get(index)

        if not file_path:
            return self.save_file_as()
        try:
            encoding, line_ending = self._tab_encoding_info(index)
            write_file(file_path, current_widget.toPlainText(), encoding, line_ending)
        except Exception as error:
            QMessageBox.critical(
                self,
                self.tr("Error"),
                self.tr("Could not save the file: {error}").format(error=error),
            )
            return False

        current_widget.document().setModified(False)
        self._remember_disk_signature(file_path)
        self.update_window_title()
        self._schedule_session_save()
        return True

    def save_file_as(self) -> bool:
        return self.save_file_as_original()

    def save_file_as_original(self) -> bool:
        current_widget = self.get_current_text_widget()
        if not current_widget:
            QMessageBox.warning(
                self,
                self.tr("Error"),
                self.tr("There is no active tab to save."),
            )
            return False

        index = self.tab_widget.currentIndex()
        suggested_name = self.opened_files.get(index, "Nuevo archivo.txt")
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Guardar archivo", suggested_name, "Archivos de texto (*.txt)"
        )
        if not file_path:
            return False
        try:
            encoding, line_ending = self._tab_encoding_info(index)
            write_file(file_path, current_widget.toPlainText(), encoding, line_ending)
        except Exception as error:
            QMessageBox.critical(
                self,
                self.tr("Error"),
                self.tr("Could not save the file: {error}").format(error=error),
            )
            return False

        self.opened_files[index] = file_path
        self.file_encodings[file_path] = {
            "encoding": encoding,
            "line_ending": line_ending,
        }
        self._set_tab_label(index, os.path.basename(file_path))
        current_widget.document().setModified(False)
        self._set_tab_encoding_info(index, encoding, line_ending)
        self._remember_disk_signature(file_path)
        self.add_to_recent_files(file_path)
        self.update_encoding_label(index)
        self.update_window_title()
        self._schedule_session_save()
        return True

    def save_file_with_encoding(self) -> bool:
        current_widget = self.get_current_text_widget()
        if not current_widget:
            QMessageBox.warning(
                self,
                self.tr("Error"),
                self.tr("There is no active tab to save."),
            )
            return False

        index = self.tab_widget.currentIndex()
        suggested_name = self.opened_files.get(index, "Nuevo archivo.txt")

        dialog = SaveEncodingDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return False
        codec = dialog.selected_codec()
        line_ending = dialog.selected_line_ending()

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Guardar archivo", suggested_name, "Archivos de texto (*.txt)"
        )
        if not file_path:
            return False
        try:
            write_file(file_path, current_widget.toPlainText(), codec, line_ending)
        except Exception as error:
            QMessageBox.critical(
                self,
                self.tr("Error"),
                self.tr("Could not save the file: {error}").format(error=error),
            )
            return False

        self.opened_files[index] = file_path
        self.file_encodings[file_path] = {
            "encoding": codec,
            "line_ending": line_ending,
        }
        self._set_tab_label(index, os.path.basename(file_path))
        current_widget.document().setModified(False)
        self._remember_disk_signature(file_path)
        self.add_to_recent_files(file_path)
        self.update_encoding_label(index)
        self.update_window_title()
        self._schedule_session_save()
        return True

    def start_scrolling(self):
        if not self.is_scrolling:
            self.is_scrolling = True
            self.scroll_text()

    def pause_scrolling(self):
        self.is_scrolling = False

    def scroll_text(self):
        if self.is_scrolling:
            current_widget = self.get_current_text_widget()
            if current_widget:
                scrollbar = current_widget.verticalScrollBar()
                scrollbar.setValue(scrollbar.value() + 1)
            QTimer.singleShot(self.scroll_speed, self.scroll_text)

    def calculate_speed(self, value):
        min_speed = 1
        factor = math.log(self.max_speed / min_speed) / 29
        return max(1, int(min_speed * math.exp(factor * (30 - value))))

    def update_speed(self):
        self.scroll_speed = self.calculate_speed(self.speed_slider.value())
        self.config["last_slider_position"] = self.speed_slider.value()
        self.save_config()

    def change_max_speed(self):
        new_max_speed, ok = QInputDialog.getInt(
            self,
            "Cambiar velocidad maxima",
            "Ingrese la nueva velocidad maxima (1-1000):",
            value=self.max_speed,
            min=1,
            max=1000,
        )
        if ok:
            self.max_speed = new_max_speed
            self.update_speed()
            self.save_config()
            QMessageBox.information(
                self,
                "Velocidad actualizada",
                f"La velocidad maxima se ha actualizado a {self.max_speed}.\n"
                f"Use el control deslizante para ajustar la velocidad entre 1 y {self.max_speed}.",
            )

    def show_transpose_menu(self):
        transpose_menu = QMenu(self)
        for semitones in range(-7, 8):
            action = QAction(f"{semitones:+d}" if semitones != 0 else "0 (Original)", self)
            action.triggered.connect(lambda checked, value=semitones: self.transpose_chords(value))
            transpose_menu.addAction(action)
        transpose_menu.exec(self.transpose_button.mapToGlobal(self.transpose_button.rect().bottomLeft()))

    def transpose_chords(self, semitones):
        current_widget = self.get_current_text_widget()
        if current_widget:
            current_scroll_position = current_widget.verticalScrollBar().value()
            content = current_widget.toPlainText()
        else:
            return

        transposed_content = self.transpose_text(content, semitones)
        cursor = current_widget.textCursor()
        cursor.beginEditBlock()
        cursor.select(QTextCursor.SelectionType.Document)
        cursor.insertText(transposed_content)
        cursor.endEditBlock()
        current_widget.verticalScrollBar().setValue(current_scroll_position)

    def transpose_text(self, text, semitones):
        return transpose_text(text, semitones, self.config["use_sharps"])

    def set_theme(self, theme: str) -> None:
        """Apply and persist a system, light or dark theme."""
        self.theme = normalize_theme(theme)
        self.config["theme"] = self.theme
        app = QApplication.instance()
        if isinstance(app, QApplication):
            apply_theme(app, self.theme)
        self._apply_tab_style()
        self._sync_theme_actions()
        self._refresh_tab_context_icons()
        self._refresh_search_icons()
        self._apply_spellcheck_theme()
        self.save_config()

    def _sync_theme_actions(self) -> None:
        for theme_code, action in getattr(self, "_theme_actions", {}).items():
            action.setChecked(theme_code == self.theme)

    def _apply_spellcheck_theme(self, editor=None, decorator=None) -> None:
        """Use a readable spelling underline color in both themes."""
        app = QApplication.instance()
        dark = isinstance(app, QApplication) and effective_theme(app) == THEME_DARK
        color = QColor("#ffd54f" if dark else "#d02020")

        if editor is not None:
            self._set_editor_underline_color(editor, decorator, color)

        if hasattr(self, "tab_widget"):
            for index in range(self.tab_widget.count()):
                known_editor = self.tab_widget.widget(index)
                if known_editor is not editor:
                    self._set_editor_underline_color(
                        known_editor,
                        getattr(known_editor, "_linguistic_decorator", None),
                        color,
                    )

    def _set_editor_underline_color(self, editor, decorator, color: QColor) -> None:
        if decorator is not None:
            try:
                highlighter = decorator.highlighter
                text_format = highlighter.misspelling_format
                text_format.setUnderlineColor(color)
                highlighter.set_misspelling_format(text_format)
            except (AttributeError, RuntimeError):
                pass

        highlighter = getattr(editor, "_spell_highlighter", None)
        if highlighter is not None:
            highlighter._fmt.setUnderlineColor(color)
            highlighter.rehighlight()

    def save_config(self):
        self.config_manager.save(self.config)

    def toggle_accidentals(self, use_sharps):
        self.config["use_sharps"] = use_sharps
        self.save_config()

    def show_dict_manager_dialog(self):
        """Open the toolkit downloader, falling back to the legacy dialog."""
        if self._linguistic_service is not None and _HAS_TOOLKIT:
            from pyqt6_linguistic_tools import load_bundled_dictionary_catalog
            from pyqt6_linguistic_tools.qt import DictionaryDownloadManagerDialog

            existing = getattr(self, "_dictionary_download_dialog", None)
            if existing is not None:
                existing.show()
                existing.raise_()
                existing.activateWindow()
                return
            dialog = DictionaryDownloadManagerDialog(
                self._linguistic_service,
                catalog=load_bundled_dictionary_catalog(),
                parent=self,
            )
            dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            dialog.dictionaries_changed.connect(
                lambda _entries: self._build_language_menu(self.options_menu)
            )
            dialog.finished.connect(
                lambda _result: setattr(
                    self, "_dictionary_download_dialog", None
                )
            )
            self._dictionary_download_dialog = dialog
            dialog.show()
            dialog.raise_()
            dialog.activateWindow()
            return
        dialog = _DictManagerDialog(self)
        dialog.exec()


# ---------------------------------------------------------------------------
# Dictionary Manager Dialog
# ---------------------------------------------------------------------------

class _DictManagerDialog(QDialog):
    """Dialog for installing/uninstalling dictionaries."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Gestor de Diccionarios")
        self.resize(500, 400)

        layout = QVBoxLayout(self)

        self.list_widget = QWidget()
        list_layout = QVBoxLayout(self.list_widget)

        self.table = QGridLayout()
        self.progress_bar = QSlider(Qt.Orientation.Horizontal)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_label = QLabel("")
        self.status_label = QLabel("")

        list_layout.addLayout(self.table)
        list_layout.addWidget(self.progress_bar)
        list_layout.addWidget(self.progress_label)
        list_layout.addWidget(self.status_label)

        layout.addWidget(self.list_widget)

        button_layout = QHBoxLayout()
        self.install_btn = QPushButton("Instalar seleccionado")
        self.uninstall_btn = QPushButton("Desinstalar seleccionado")
        self.refresh_btn = QPushButton("Actualizar")
        self.close_btn = QPushButton("Cerrar")

        button_layout.addWidget(self.install_btn)
        button_layout.addWidget(self.uninstall_btn)
        button_layout.addStretch()
        button_layout.addWidget(self.refresh_btn)
        button_layout.addWidget(self.close_btn)

        layout.addLayout(button_layout)

        self.install_btn.clicked.connect(self._install_selected)
        self.uninstall_btn.clicked.connect(self._uninstall_selected)
        self.refresh_btn.clicked.connect(self._refresh)
        self.close_btn.clicked.connect(self.close)

        self._build_table()

    def _build_table(self):
        """Build the dictionary list table."""
        # Clear existing rows
        while self.table.count():
            item = self.table.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        dicts = list_available()
        self._dict_map = {}  # row -> dict entry

        for row, d in enumerate(dicts):
            cb = QCheckBox(d["name"])
            cb.setEnabled(not d["installed"])
            cb.setProperty("dict_code", d["code"])
            status = "INSTALADO" if d["installed"] else "Disponible"
            label = QLabel(status)
            label.setEnabled(False)
            if d["installed"]:
                dark = effective_theme(QApplication.instance()) == THEME_DARK
                label.setStyleSheet(
                    f"color: {'#7bd88f' if dark else 'green'};"
                )
            self.table.addWidget(cb, row, 0)
            self.table.addWidget(label, row, 1)
            self._dict_map[row] = d

    def _install_selected(self):
        """Install the selected dictionary."""
        code = None
        for row, d in self._dict_map.items():
            widget = self.table.itemAtPosition(row, 0).widget()
            if isinstance(widget, QCheckBox) and widget.isChecked():
                code = d["code"]
                break

        if not code:
            QMessageBox.information(self, "Diccionarios", "Selecciona un diccionario para instalar.")
            return

        self.install_btn.setEnabled(False)
        self.status_label.setText(f"Instalando diccionario '{code}'...")
        self.progress_bar.setValue(0)
        self.progress_label.setText("0%")

        def progress(downloaded, total):
            if total:
                pct = int(downloaded / total * 100)
                self.progress_bar.setValue(pct)
                self.progress_label.setText(f"{pct}%")

        try:
            download_and_install(code, progress)
            self.status_label.setText(f"Diccionario '{code}' instalado correctamente.")
            self.progress_bar.setValue(100)
            self.progress_label.setText("100%")
            QTimer.singleShot(2000, self._build_table)
        except Exception as e:
            self.status_label.setText(f"Error: {e}")
            QMessageBox.critical(self, "Error", str(e))
        finally:
            self.install_btn.setEnabled(True)

    def _uninstall_selected(self):
        """Uninstall the selected dictionary."""
        code = None
        for row, d in self._dict_map.items():
            widget = self.table.itemAtPosition(row, 0).widget()
            if isinstance(widget, QCheckBox) and widget.isChecked():
                code = d["code"]
                break

        if not code:
            QMessageBox.information(self, "Diccionarios", "Selecciona un diccionario para desinstalar.")
            return

        reply = QMessageBox.question(
            self, "Desinstalar",
            f"¿Desea desinstalar el diccionario '{code}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            uninstall(code)
            self.status_label.setText(f"Diccionario '{code}' desinstalado.")
            QTimer.singleShot(2000, self._build_table)

    def _refresh(self):
        """Refresh the dictionary list."""
        self._build_table()
        self.status_label.setText("")
        self.progress_bar.setValue(0)
        self.progress_label.setText("")


__all__ = ["CustomTextEdit", "TextScrollerApp"]
