"""Main window for the initial ChordPages prototype."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from PyQt6.QtCore import QMarginsF, QPoint, QSize, QSizeF, Qt, QTimer, QUrl
from PyQt6.QtGui import (
    QAction,
    QActionGroup,
    QColor,
    QDesktopServices,
    QDragEnterEvent,
    QDropEvent,
    QFont,
    QKeySequence,
    QPageLayout,
    QPageSize,
    QPalette,
    QTextCursor,
)
from PyQt6.QtPrintSupport import QPrinter
from PyQt6.QtWidgets import (
    QApplication,
    QDoubleSpinBox,
    QFileDialog,
    QFontComboBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QTextEdit,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from chordpages.backup import BackupManager
from chordpages.document import ChordPagesDocument
from chordpages.document.text_file import (
    TextFileInfo,
    detect_file_type,
    read_text_file,
    write_text_file,
)
from chordpages.document.transpose import transpose_text
from chordpages.session import (
    DEFAULT_SESSION_INTERVAL_MS,
    SessionManager,
    SessionRecord,
)
from chordpages.fonts import default_editor_font, make_editor_font
from chordpages.i18n import install_translations
from chordpages.resources import app_icon, toolbar_icon
from chordpages.settings import (
    DEFAULT_ICON_SIZE,
    DEFAULT_LANGUAGE,
    ICON_SIZE_EXTRA_LARGE,
    ICON_SIZE_LARGE,
    ICON_SIZE_SMALL,
    ICON_SIZE_VERY_SMALL,
    APPLICATION_NAME,
    DocumentViewSettings,
    THEME_DARK,
    THEME_LIGHT,
    THEME_SYSTEM,
    SettingsManager,
    WINDOW_TITLE_NAME,
    normalized_icon_size,
)
from chordpages.spellcheck import build_language_menu
from chordpages.theme import EFFECTIVE_THEME_PROPERTY, apply_theme
from chordpages.ui.page_editor import (
    MAX_ZOOM,
    MIN_ZOOM,
    MULTIPLE_PAGE_VIEW_COLUMNS,
    PageEditor,
    SINGLE_PAGE_VIEW_COLUMNS,
)
from chordpages.ui.about_dialog import AboutDialog
from chordpages.ui.find_in_files_dialog import FindInFilesDialog
from chordpages.ui.menu_help import add_help_menu_action
from chordpages.ui.preferences_dialog import PreferencesDialog
from chordpages.ui.save_encoding_dialog import SaveEncodingDialog


DEFAULT_ZOOM = 1.4
ACTUAL_SIZE_ZOOM = 1.0
ZOOM_STEP = 0.1
DEFAULT_ENCODING = "utf-8"
DEFAULT_NEWLINE = "\n"
DEFAULT_FILE_TYPE = "text"

# Toolbar actions that receive an icon, in display order.
TOOLBAR_ICON_ACTIONS: tuple[tuple[str, str], ...] = (
    ("undo_action", "undo"),
    ("redo_action", "redo"),
    ("cut_action", "cut"),
    ("copy_action", "copy"),
    ("paste_action", "paste"),
    ("select_all_action", "select-all"),
    ("new_action", "new"),
    ("open_action", "open"),
    ("save_action", "save"),
    ("save_as_action", "save-as"),
    ("export_pdf_action", "export-pdf"),
    ("transpose_down_action", "transpose-down"),
    ("transpose_up_action", "transpose-up"),
    ("zoom_out_action", "zoom-out"),
    ("zoom_in_action", "zoom-in"),
)


class ZoomLabel(QLabel):
    """Clickable zoom percentage that opens a preset menu."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._menu: QMenu | None = None
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def setMenu(self, menu: QMenu) -> None:
        self._menu = menu

    def menu(self) -> QMenu | None:
        return self._menu

    def mousePressEvent(self, event) -> None:  # noqa: ANN001 - Qt override
        if event.button() == Qt.MouseButton.LeftButton and self._menu is not None:
            self._menu.popup(self.mapToGlobal(QPoint(0, self.height())))
            event.accept()
            return
        super().mousePressEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: ANN001 - Qt override
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            if self._menu is not None:
                self._menu.popup(self.mapToGlobal(QPoint(0, self.height())))
                event.accept()
                return
        super().keyPressEvent(event)


@dataclass(slots=True)
class DocumentTab:
    editor: PageEditor
    path: Path | None = None
    encoding: str = DEFAULT_ENCODING
    newline: str = DEFAULT_NEWLINE
    file_type: str = DEFAULT_FILE_TYPE
    modified: bool = False
    pinned: bool = False
    disk_mtime_ns: int | None = None
    disk_size: int | None = None


class MainWindow(QMainWindow):
    """Top-level ChordPages window with basic file actions."""

    def __init__(
        self,
        settings: SettingsManager | None = None,
        backup_manager: BackupManager | None = None,
        session_manager: SessionManager | None = None,
        session_interval_ms: int = DEFAULT_SESSION_INTERVAL_MS,
        restore_session: bool = True,
        startup_files: tuple[Path, ...] = (),
        readonly: bool = False,
        start_line: int | None = None,
        start_column: int | None = None,
    ):
        super().__init__()
        self.settings = settings or SettingsManager()
        self.backup_manager = backup_manager or BackupManager()
        self.session_manager = session_manager or SessionManager()
        self._session_suspended = False
        self._restoring_session = False
        self._session_enabled = restore_session
        self._readonly = readonly
        self._editor_font = self._load_editor_font()
        self._default_zoom = self.settings.editor_zoom(DEFAULT_ZOOM)
        self._icon_size = self.settings.icon_size(DEFAULT_ICON_SIZE)
        self._default_pages_per_row = self.settings.editor_pages_per_row(
            MULTIPLE_PAGE_VIEW_COLUMNS
        )
        self.current_path: Path | None = None
        self.use_sharps = True
        self._apply_current_theme()
        self._documents: dict[PageEditor, DocumentTab] = {}
        self._help_menu_rows = []
        self.tabs = QTabWidget()
        self.tabs.setObjectName("documentTabs")
        self._apply_tab_style()
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.currentChanged.connect(self._handle_current_tab_changed)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self._context_tab_index = -1
        self.setAcceptDrops(True)
        self.add_document_tab()
        self._session_timer = QTimer(self)
        self._session_timer.setSingleShot(True)
        self._session_timer.setInterval(max(1, session_interval_ms))
        self._session_timer.timeout.connect(self.save_session)
        self._file_monitor_timer = QTimer(self)
        self._file_monitor_timer.setSingleShot(False)
        self._file_monitor_timer.setInterval(1000)
        self._file_monitor_timer.timeout.connect(self._check_external_changes)
        self._file_monitor_timer.start()
        self.setWindowIcon(app_icon())
        self._central_widget = QWidget(self)
        self._central_layout = QVBoxLayout(self._central_widget)
        self._central_layout.setContentsMargins(0, 0, 0, 0)
        self._central_layout.setSpacing(0)
        self._central_layout.addWidget(self.tabs, 1)
        self.setCentralWidget(self._central_widget)
        self.setWindowTitle(self._window_title())

        self._create_actions()
        self._create_tab_context_actions()
        self._create_menus()
        self._create_toolbar()
        self._create_tab_context_menu()
        self._create_search_panel()
        self._central_layout.addWidget(self.search_panel)
        self.encoding_label = QLabel(self)
        self.encoding_label.setObjectName("encodingLabel")
        self.statusBar().addPermanentWidget(self.encoding_label)
        self._update_encoding_label()
        self._rebuild_recent_files_menu()
        self._sync_theme_actions()
        self._sync_zoom_actions()
        self._sync_zoom_display()
        self._sync_page_view_actions()
        self._sync_font_controls()
        self.settings.restore_main_window(self)
        if restore_session:
            self._restore_session()
        for startup_path in startup_files:
            self.load_path(startup_path)
        if readonly:
            for page_editor in self._documents:
                for page in page_editor.pages():
                    page.editor.setReadOnly(True)
        if start_line is not None and self.current_path is not None:
            lines = self.editor.text().splitlines(keepends=True)
            line_index = max(0, min(start_line - 1, max(0, len(lines) - 1)))
            offset = sum(len(line) for line in lines[:line_index])
            if start_column is not None:
                offset += max(0, start_column - 1)
            self.editor.set_cursor_position(offset)
        self.statusBar().showMessage(self.tr("Ready"))

    @property
    def editor(self) -> PageEditor:
        widget = self.tabs.currentWidget()
        if isinstance(widget, PageEditor):
            return widget
        return self.add_document_tab()

    def current_document(self) -> DocumentTab:
        editor = self.editor
        return self._documents[editor]

    def add_document_tab(
        self,
        text: str = "",
        path: Path | None = None,
        file_info: TextFileInfo | None = None,
    ) -> PageEditor:
        editor = PageEditor(editor_font=self._editor_font)
        editor.set_dark_mode(self._is_dark_theme())
        editor.set_zoom(self._default_zoom)
        editor.set_pages_per_row(self._default_pages_per_row)
        editor.textChanged.connect(lambda editor=editor: self._handle_editor_text_changed(editor))
        editor.zoom_wheel_requested.connect(
            lambda steps, editor=editor: self._handle_zoom_wheel(editor, steps)
        )
        metadata = DocumentTab(
            editor=editor,
            path=path,
            encoding=file_info.encoding if file_info else DEFAULT_ENCODING,
            newline=file_info.newline if file_info else DEFAULT_NEWLINE,
            file_type=file_info.file_type if file_info else (
                detect_file_type(path) if path else DEFAULT_FILE_TYPE
            ),
        )
        self._documents[editor] = metadata
        if metadata.path is not None:
            self._apply_file_view_settings(editor, metadata.path)
        self._set_tab_text_without_session(editor, text)
        tab_index = self.tabs.addTab(editor, self._tab_label(metadata))
        self.tabs.setCurrentIndex(tab_index)
        QTimer.singleShot(0, editor.center_page)
        if hasattr(self, "_session_timer") and not self._restoring_session:
            self._schedule_session_save()
        return editor

    def close_tab(self, index: int) -> bool:
        if index < 0 or index >= self.tabs.count():
            return False
        if not self._confirm_close_tab(index):
            return False
        closed = self._close_tab_now(index)
        if closed:
            self._schedule_session_save()
        return closed

    def _confirm_close_tab(self, index: int) -> bool:
        editor = self.tabs.widget(index)
        metadata = self._documents.get(editor)
        if metadata is None or not metadata.modified:
            return True
        self.tabs.setCurrentIndex(index)
        name = metadata.path.name if metadata.path else self.tr("Untitled")
        reply = QMessageBox.question(
            self,
            self.tr("Unsaved changes"),
            self.tr("Save changes to {name}?").format(name=name),
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save,
        )
        if reply == QMessageBox.StandardButton.Cancel:
            return False
        if reply == QMessageBox.StandardButton.Save:
            self.save_document()
            return not metadata.modified
        return True

    def _close_tab_now(self, index: int) -> bool:
        if index < 0 or index >= self.tabs.count():
            return False
        if self.tabs.count() <= 1:
            editor = self.editor
            metadata = self.current_document()
            metadata.path = None
            metadata.encoding = DEFAULT_ENCODING
            metadata.newline = DEFAULT_NEWLINE
            metadata.file_type = DEFAULT_FILE_TYPE
            metadata.modified = False
            editor.set_editor_font(self._editor_font)
            editor.set_zoom(self._default_zoom)
            editor.set_pages_per_row(self._default_pages_per_row)
            self._set_tab_text_without_session(editor, "")
            self.current_path = None
            self._refresh_tab_label(editor)
            self._update_encoding_label()
            self._sync_zoom_actions()
            self._sync_zoom_display()
            self._sync_page_view_actions()
            self._sync_font_controls()
            self._update_window_title()
            if not self._restoring_session:
                self._schedule_session_save()
            return True
        editor = self.tabs.widget(index)
        if not isinstance(editor, PageEditor):
            return False
        metadata = self._documents.pop(editor, None)
        self.tabs.removeTab(index)
        editor.deleteLater()
        self._handle_current_tab_changed(self.tabs.currentIndex())
        if not self._restoring_session:
            self._schedule_session_save()
        return True

    def _handle_current_tab_changed(self, _index: int) -> None:
        metadata = self.current_document()
        self.current_path = metadata.path
        self._update_encoding_label()
        self._session_dirty = metadata.modified
        if hasattr(self, "zoom_in_action"):
            self._sync_zoom_actions()
        if hasattr(self, "zoom_label"):
            self._sync_zoom_display()
        if hasattr(self, "single_page_view_action"):
            self._sync_page_view_actions()
        if hasattr(self, "font_family_combo"):
            self._sync_font_controls()
        if hasattr(self, "search_panel"):
            self._refresh_search_highlights()
        self._update_window_title()
        self._show_file_metadata_message()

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
        button.setIcon(toolbar_icon(icon_name, dark=self._is_dark_theme()))
        button.setToolTip(tooltip)
        button.setAccessibleName(tooltip)
        if callback is not None:
            button.clicked.connect(callback)
        return button

    def _refresh_search_icons(self) -> None:
        dark = self._is_dark_theme()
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
        search_layout.setContentsMargins(6, 2, 6, 2)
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

    def _search_regex(self):
        text = self.find_input.text()
        if not text:
            return None
        flags = 0 if self.match_case_cb.isChecked() else re.IGNORECASE
        expression = text if self.regex_cb.isChecked() else re.escape(text)
        try:
            return re.compile(expression, flags)
        except re.error:
            return None

    def _search_matches(self) -> list[tuple[int, int]]:
        expression = self._search_regex()
        if expression is None:
            return []
        matches: list[tuple[int, int]] = []
        offset = 0
        for page in self.editor.pages():
            text = page.text()
            for match in expression.finditer(text):
                if match.end() > match.start():
                    matches.append((offset + match.start(), offset + match.end()))
            offset += len(text)
        return matches

    def _pattern_is_valid(self) -> bool:
        return self._search_regex() is not None

    def _on_search_criteria_changed(self, *_args) -> None:
        self._update_search_controls()
        self.highlight_all_matches()

    def _update_search_controls(self) -> None:
        valid = self._pattern_is_valid()
        self.find_next_btn.setEnabled(valid)
        self.find_prev_btn.setEnabled(valid)
        editor = self.tabs.currentWidget()
        editable = isinstance(editor, PageEditor) and any(
            page.is_editable() for page in editor.pages()
        )
        self.replace_btn.setEnabled(valid and editable)
        self.replace_all_btn.setEnabled(valid and editable)

    def _refresh_search_highlights(self, *_args) -> None:
        if self.search_panel.isVisible():
            self.highlight_all_matches()
            self._update_search_controls()

    def _select_search_match(self, start: int, end: int) -> None:
        self.editor.select_offsets(start, end)

    def find_next(self) -> None:
        matches = self._search_matches()
        self.highlight_all_matches(matches)
        if not matches:
            return
        editor = self.editor
        selection = editor.selection_offsets()
        if selection is not None:
            position = selection[1]
        else:
            position = editor.cursor_offset()
        target = next(
            (match for match in matches if match[0] >= position),
            matches[0],
        )
        self._select_search_match(*target)

    def find_previous(self) -> None:
        matches = self._search_matches()
        self.highlight_all_matches(matches)
        if not matches:
            return
        editor = self.editor
        selection = editor.selection_offsets()
        if selection is not None:
            position = selection[0]
        else:
            position = editor.cursor_offset()
        target = next(
            (match for match in reversed(matches) if match[1] <= position),
            matches[-1],
        )
        self._select_search_match(*target)

    def replace_one(self) -> None:
        editor = self.editor
        selection = editor.selection_offsets()
        matches = self._search_matches()
        if selection is None or selection not in matches:
            self.find_next()
            return
        page = editor.active_page()
        cursor = page.editor.textCursor()
        if not cursor.hasSelection():
            self.find_next()
            return
        selected = cursor.selectedText().replace("\u2029", "\n").replace(
            "\u2028", "\n"
        )
        replacement = self.replace_input.text()
        if self.regex_cb.isChecked():
            flags = 0 if self.match_case_cb.isChecked() else re.IGNORECASE
            try:
                replacement = re.sub(
                    self.find_input.text(),
                    replacement,
                    selected,
                    count=1,
                    flags=flags,
                )
            except re.error:
                return
        start = selection[0]
        cursor.beginEditBlock()
        cursor.insertText(replacement)
        cursor.endEditBlock()
        editor.select_offsets(start + len(replacement), start + len(replacement))
        self.find_next()

    def replace_all(self) -> None:
        expression = self._search_regex()
        if expression is None:
            return
        editor = self.editor
        replacement = self.replace_input.text()
        count = 0
        parts: list[str] = []
        for page in editor.pages():
            try:
                if self.regex_cb.isChecked():
                    new_text, replaced = expression.subn(
                        replacement, page.text()
                    )
                else:
                    new_text, replaced = expression.subn(
                        lambda _match: replacement, page.text()
                    )
            except re.error:
                return
            parts.append(new_text)
            count += replaced
        if count == 0:
            return
        self._set_tab_text_without_session(editor, "".join(parts))
        self._handle_editor_text_changed(editor)
        self.highlight_all_matches()

    def highlight_all_matches(self, matches=None) -> None:
        editor = self.editor
        if matches is None:
            matches = self._search_matches()
        if not matches:
            for page in editor.pages():
                page.editor.setExtraSelections([])
            return
        dark = self._is_dark_theme()
        page_start = 0
        for page in editor.pages():
            page_text = page.text()
            page_end = page_start + len(page_text)
            selections = []
            for start, end in matches:
                if end <= page_start or start >= page_end:
                    continue
                local_start = max(start, page_start) - page_start
                local_end = min(end, page_end) - page_start
                if local_end <= local_start:
                    continue
                cursor = QTextCursor(page.editor.document())
                cursor.setPosition(local_start)
                cursor.setPosition(
                    local_end,
                    QTextCursor.MoveMode.KeepAnchor,
                )
                selection = QTextEdit.ExtraSelection()
                selection.cursor = cursor
                selection.format.setBackground(
                    QColor("#665c00" if dark else "#fff59d")
                )
                selection.format.setForeground(
                    QColor("#ffffff" if dark else "#202124")
                )
                selections.append(selection)
            page.editor.setExtraSelections(selections)
            page_start = page_end

    def show_find_panel(self) -> None:
        self.replace_row.setVisible(False)
        self.search_panel.setVisible(True)
        self._update_search_controls()
        self.highlight_all_matches()
        self.find_input.setFocus()
        self.find_input.selectAll()

    def show_replace_panel(self) -> None:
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

    def hide_search_panel(self) -> None:
        self.search_panel.setVisible(False)
        for editor in self._documents:
            for page in editor.pages():
                page.editor.setExtraSelections([])

    def show_find_in_files_dialog(self) -> None:
        try:
            self._fif_dialog.show()
            self._fif_dialog.raise_()
            self._fif_dialog.activateWindow()
            return
        except AttributeError:
            pass

        self._fif_dialog = FindInFilesDialog(self)
        self._fif_dialog.show()

    def _handle_editor_text_changed(self, editor: PageEditor) -> None:
        if self._session_suspended:
            return
        metadata = self._documents.get(editor)
        if metadata is None:
            return
        metadata.modified = True
        self._refresh_tab_label(editor)
        if editor is self.editor:
            self._schedule_session_save()

    def _tab_label(self, metadata: DocumentTab) -> str:
        label = metadata.path.name if metadata.path else self.tr("Untitled")
        if metadata.pinned:
            label = f"📌 {label}"
        return f"*{label}" if metadata.modified else label

    def _refresh_tab_label(self, editor: PageEditor) -> None:
        index = self.tabs.indexOf(editor)
        if index >= 0:
            self.tabs.setTabText(index, self._tab_label(self._documents[editor]))

    def _current_tab_can_be_reused_for_open(self) -> bool:
        metadata = self.current_document()
        return (
            self.tabs.count() == 1
            and metadata.path is None
            and not metadata.modified
            and self.editor.text() == ""
        )

    def _set_tab_text_without_session(self, editor: PageEditor, text: str) -> None:
        self._session_suspended = True
        try:
            editor.set_text(text)
        finally:
            self._session_suspended = False

    def _update_window_title(self) -> None:
        metadata = self.current_document()
        self.setWindowTitle(self._window_title(metadata.path.name if metadata.path else None))

    def _show_file_metadata_message(self) -> None:
        metadata = self.current_document()
        self.statusBar().showMessage(
            self.tr("Type: {type} | Encoding: {encoding} | Line endings: {newline}").format(
                type=metadata.file_type,
                encoding=metadata.encoding,
                newline=self._newline_label(metadata.newline),
            )
        )

    @staticmethod
    def _newline_label(newline: str) -> str:
        return {
            "\n": "LF",
            "\r\n": "CRLF",
            "\r": "CR",
        }.get(newline, repr(newline))

    def new_document(self) -> None:
        self.add_document_tab()
        self.setWindowTitle(self._window_title())
        self.statusBar().showMessage(self.tr("New document"))

    def open_document(self) -> None:
        path_texts, _ = QFileDialog.getOpenFileNames(
            self,
            self.tr("Open ChordPages Document"),
            self._file_dialog_directory(),
            self.tr(
                "Supported Files (*.mchord *.txt *.pro *.cho *.chord *.chordpro *.md);;"
                "ChordPages Documents (*.mchord);;"
                "Text and Chord Files (*.txt *.pro *.cho *.chord *.chordpro *.md);;"
                "All Files (*)"
            ),
        )
        for path_text in path_texts:
            self.load_path(Path(path_text))

    def rename_current(self) -> None:
        """Rename the current document, including its file on disk if saved."""
        metadata = self.current_document()
        old_path = metadata.path
        suggested = old_path.name if old_path else self.tr("Untitled.txt")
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

        if old_path is None:
            target = Path(self._file_dialog_directory()) / new_name
        else:
            target = old_path.parent / new_name
            if target == old_path:
                return

        if target.exists():
            QMessageBox.warning(
                self,
                self.tr("Rename"),
                self.tr("A file with that name already exists."),
            )
            return

        if old_path is not None:
            try:
                old_path.rename(target)
            except OSError as exc:
                QMessageBox.critical(
                    self,
                    self.tr("Rename"),
                    self.tr("Could not rename file: {error}").format(error=exc),
                )
                return
            old_recent = old_path
        else:
            old_recent = None

        metadata.path = target.resolve(strict=False)
        if old_recent is not None:
            remaining = [
                recent
                for recent in self.settings.recent_files()
                if recent != old_recent
            ]
            self.settings.set_recent_files([metadata.path, *remaining])
        self.settings.remember_file(metadata.path)
        self.settings.sync()
        self.current_path = metadata.path
        if old_path is None:
            metadata.modified = True
        self._refresh_tab_label(metadata.editor)
        self._update_encoding_label()
        self._update_window_title()
        self._rebuild_recent_files_menu()
        self._schedule_session_save()

    def save_document(self) -> None:
        if self.current_path is None:
            self.save_document_as()
            return
        self.save_path(self.current_path)

    def save_document_as(self) -> None:
        path_text, _ = QFileDialog.getSaveFileName(
            self,
            self.tr("Save ChordPages Document"),
            self._file_dialog_directory(),
            self.tr(
                "Text Files (*.txt);;"
                "ChordPro Files (*.pro *.cho *.chord *.chordpro);;"
                "ChordPages Documents (*.mchord);;"
                "All Files (*)"
            ),
        )
        if not path_text:
            return
        path = Path(path_text)
        if path.suffix == "":
            path = path.with_suffix(".txt")
        self.save_path(path)

    def export_pdf(self) -> None:
        path_text, _ = QFileDialog.getSaveFileName(
            self,
            self.tr("Export PDF"),
            self._file_dialog_directory(),
            self.tr("PDF Files (*.pdf);;All Files (*)"),
        )
        if not path_text:
            return
        path = Path(path_text)
        if path.suffix == "":
            path = path.with_suffix(".pdf")

        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        printer.setOutputFileName(str(path))
        page_layout = self.editor.page_layout()
        page_width_mm, page_height_mm = page_layout.size_mm
        margins = page_layout.effective_margins()
        printer.setPageSize(
            QPageSize(
                QSizeF(page_width_mm, page_height_mm),
                QPageSize.Unit.Millimeter,
                page_layout.page_size,
            )
        )
        printer.setPageMargins(
            QMarginsF(margins.left, margins.top, margins.right, margins.bottom),
            QPageLayout.Unit.Millimeter,
        )
        self.editor.text_document().print(printer)
        self.settings.set_last_directory(path.parent)
        self.statusBar().showMessage(self.tr("Exported PDF: {path}").format(path=path))

    def load_path(self, path: Path) -> None:
        try:
            file_info = read_text_file(path)
        except OSError as exc:
            QMessageBox.critical(self, self.tr("Open Failed"), str(exc))
            return

        if file_info.file_type == "chordpages":
            document = ChordPagesDocument.from_mchord(file_info.text)
            text = document.text
        else:
            text = file_info.text

        resolved_path = path.resolve(strict=False)
        if self._current_tab_can_be_reused_for_open():
            editor = self.editor
            metadata = self._documents[editor]
            metadata.path = resolved_path
            metadata.encoding = file_info.encoding
            metadata.newline = file_info.newline
            metadata.file_type = file_info.file_type
            self._apply_file_view_settings(editor, resolved_path)
            self._set_tab_text_without_session(editor, text)
        else:
            editor = self.add_document_tab(text=text, path=resolved_path, file_info=file_info)
            metadata = self._documents[editor]
        metadata.modified = False
        self._set_disk_signature(metadata)
        self._refresh_tab_label(editor)
        self.current_path = metadata.path
        self.settings.remember_file(path)
        self._rebuild_recent_files_menu()
        self._update_encoding_label()
        self._schedule_session_save()
        self._sync_zoom_actions()
        self._sync_zoom_display()
        self._sync_page_view_actions()
        self._sync_font_controls()
        self._update_window_title()
        self.statusBar().showMessage(
            self.tr("Opened: {path} ({type}, {encoding}, {newline})").format(
                path=path,
                type=metadata.file_type,
                encoding=metadata.encoding,
                newline=self._newline_label(metadata.newline),
            )
        )

    def save_path(self, path: Path) -> None:
        metadata = self.current_document()
        previous_path = metadata.path
        if path.is_file():
            try:
                self.backup_manager.create_snapshot(path)
            except OSError as exc:
                QMessageBox.critical(self, self.tr("Backup Failed"), str(exc))
                return

        try:
            if detect_file_type(path) == "chordpages":
                document = ChordPagesDocument(text=self.editor.text())
                write_text_file(
                    path,
                    document.to_mchord(),
                    metadata.encoding or DEFAULT_ENCODING,
                    metadata.newline or DEFAULT_NEWLINE,
                )
                metadata.file_type = "chordpages"
            else:
                metadata.file_type = detect_file_type(path)
                write_text_file(
                    path,
                    self.editor.text(),
                    metadata.encoding or DEFAULT_ENCODING,
                    metadata.newline or DEFAULT_NEWLINE,
                )
        except OSError as exc:
            QMessageBox.critical(self, self.tr("Save Failed"), str(exc))
            return

        metadata.path = path.resolve(strict=False)
        self.current_path = metadata.path
        self._persist_file_view_settings(metadata)
        metadata.modified = False
        self._set_disk_signature(metadata)
        self._refresh_tab_label(self.editor)
        self._session_dirty = False
        self._session_timer.stop()
        self._schedule_session_save()
        self.settings.remember_file(path)
        self.settings.sync()
        self._rebuild_recent_files_menu()
        self._update_encoding_label()
        self._update_window_title()
        self.statusBar().showMessage(
            self.tr("Saved: {path} ({type}, {encoding}, {newline})").format(
                path=path,
                type=metadata.file_type,
                encoding=metadata.encoding,
                newline=self._newline_label(metadata.newline),
            )
        )

    def show_about_dialog(self) -> None:
        dialog = AboutDialog(self, dark_mode=self._is_dark_theme())
        dialog.exec()

    def _active_editor(self):
        if not hasattr(self, "editor"):
            return None
        return self.editor.page.editor

    def _undo_active_editor(self) -> None:
        editor = self._active_editor()
        if editor is not None:
            editor.undo()

    def _redo_active_editor(self) -> None:
        editor = self._active_editor()
        if editor is not None:
            editor.redo()

    def _cut_active_editor(self) -> None:
        self.editor.cut_selection()

    def _copy_active_editor(self) -> None:
        self.editor.copy_selection()

    def _paste_active_editor(self) -> None:
        editor = self._active_editor()
        if editor is not None:
            editor.paste()

    def _select_all_active_editor(self) -> None:
        self.editor.select_all()

    def show_preferences_dialog(self) -> None:
        dialog = PreferencesDialog(
            self.settings.language(),
            self._icon_size,
            self.settings.recent_file_limit(),
            self.settings.recent_show_full_path(),
            self,
        )
        if dialog.exec() != PreferencesDialog.DialogCode.Accepted:
            return

        language = dialog.selected_language()
        icon_size = getattr(dialog, "selected_icon_size", lambda: self._icon_size)()
        recent_limit = getattr(
            dialog,
            "selected_recent_limit",
            self.settings.recent_file_limit,
        )()
        show_full_path = getattr(
            dialog,
            "selected_show_full_path",
            self.settings.recent_show_full_path,
        )()
        self.settings.set_language(language)
        self.settings.set_icon_size(icon_size)
        self.settings.set_recent_file_limit(recent_limit)
        self.settings.set_recent_show_full_path(show_full_path)
        self._apply_icon_size(icon_size)
        self.settings.recent_files()
        self.settings.sync()
        app = QApplication.instance()
        if isinstance(app, QApplication):
            install_translations(app, language)
        self._retranslate_ui()
        self.statusBar().showMessage(
            self.tr("Language changed: {language}").format(
                language=self._language_label(language)
            )
        )

    def set_theme(self, theme: str) -> None:
        self.settings.set_theme(theme)
        self.settings.sync()
        self._apply_current_theme()
        self._refresh_toolbar_icons()
        self._refresh_tab_context_icons()
        self._refresh_search_icons()
        self._sync_theme_actions()
        self.statusBar().showMessage(
            self.tr("Theme: {theme}").format(theme=self._theme_label(self.settings.theme()))
        )

    def set_zoom(self, zoom: float) -> None:
        self.editor.set_zoom(zoom)
        self._default_zoom = self.editor.zoom()
        self.settings.set_editor_zoom(self._default_zoom)
        self._persist_current_file_view_settings()
        self.settings.sync()
        self._sync_zoom_actions()
        self._sync_zoom_display()
        self._show_zoom_message()

    def _handle_zoom_wheel(self, editor, steps: int) -> None:
        """Zoom the page under a Ctrl+wheel gesture and persist it."""
        if editor is not self.editor:
            self.tabs.setCurrentWidget(editor)
        self.set_zoom(round(self.editor.zoom() + steps * ZOOM_STEP, 2))

    def zoom_in(self) -> None:
        self.set_zoom(round(self.editor.zoom() + ZOOM_STEP, 2))

    def zoom_out(self) -> None:
        self.set_zoom(round(self.editor.zoom() - ZOOM_STEP, 2))

    def reset_zoom(self) -> None:
        self.set_zoom(ACTUAL_SIZE_ZOOM)

    def set_editor_font_family(self, font: QFont) -> None:
        current_font = self.editor.editor_font()
        self.set_editor_font(
            make_editor_font(
                font.family(),
                current_font.pointSizeF(),
            )
        )

    def set_editor_font_size(self, point_size: float) -> None:
        current_font = self.editor.editor_font()
        self.set_editor_font(
            make_editor_font(
                current_font.family(),
                point_size,
            )
        )

    def set_editor_font(self, font: QFont) -> None:
        self._editor_font = QFont(font)
        self.editor.set_editor_font(self._editor_font)

        self.settings.set_editor_font_family(self._editor_font.family())
        self.settings.set_editor_font_size(self._editor_font.pointSizeF())
        self._persist_current_file_view_settings()
        self.settings.sync()
        self._sync_font_controls()
        self.statusBar().showMessage(
            self.tr("Font: {family} {size} pt").format(
                family=self._editor_font.family(),
                size=self._font_size_label(),
            )
        )

    def fit_width(self) -> None:
        self.editor.fit_width()
        self._default_zoom = self.editor.zoom()
        self.settings.set_editor_zoom(self._default_zoom)
        self._persist_current_file_view_settings()
        self.settings.sync()
        self._sync_zoom_actions()
        self._sync_zoom_display()
        self._show_zoom_message()

    def fit_page(self) -> None:
        self.editor.fit_page()
        self._default_zoom = self.editor.zoom()
        self.settings.set_editor_zoom(self._default_zoom)
        self._persist_current_file_view_settings()
        self.settings.sync()
        self._sync_zoom_actions()
        self._sync_zoom_display()
        self._show_zoom_message()

    def transpose_up(self) -> None:
        self.transpose_current_document(1)

    def transpose_down(self) -> None:
        self.transpose_current_document(-1)

    def transpose_current_document(self, semitones: int) -> None:
        if semitones == 0:
            return
        current_text = self.editor.text()
        transposed = transpose_text(current_text, semitones, use_sharps=self.use_sharps)
        if transposed == current_text:
            self.statusBar().showMessage(self.tr("No chords found to transpose"))
            return
        self._set_tab_text_without_session(self.editor, transposed)
        self._handle_editor_text_changed(self.editor)
        self.statusBar().showMessage(
            self.tr("Transposed chords: {semitones:+d}").format(semitones=semitones)
        )

    def set_transpose_accidentals(self, use_sharps: bool) -> None:
        self.use_sharps = use_sharps
        self.use_sharps_action.setChecked(use_sharps)
        self.use_flats_action.setChecked(not use_sharps)

    def set_pages_per_row(self, pages_per_row: int) -> None:
        self.editor.set_pages_per_row(pages_per_row)
        self._default_pages_per_row = self.editor.pages_per_row()
        self.settings.set_editor_pages_per_row(self._default_pages_per_row)
        self._persist_current_file_view_settings()
        self.settings.sync()
        self._sync_page_view_actions()
        self.statusBar().showMessage(
            self.tr("Page view: {view}").format(
                view=self._page_view_label(pages_per_row)
            )
        )

    def set_single_page_view(self) -> None:
        self.set_pages_per_row(SINGLE_PAGE_VIEW_COLUMNS)

    def set_multiple_page_view(self) -> None:
        self.set_pages_per_row(MULTIPLE_PAGE_VIEW_COLUMNS)

    def save_session(self) -> Path | None:
        """Write all open tabs to the automatic session snapshot."""
        self._session_timer.stop()
        if self._restoring_session or not self._session_enabled:
            return None
        records = [
            SessionRecord(
                path=metadata.path,
                text=editor.text(),
                encoding=metadata.encoding,
                newline=metadata.newline,
                file_type=metadata.file_type,
                modified=metadata.modified,
                pinned=metadata.pinned,
                disk_mtime_ns=metadata.disk_mtime_ns,
                disk_size=metadata.disk_size,
            )
            for editor, metadata in self._documents.items()
        ]
        try:
            return self.session_manager.save(
                records,
                current_index=self.tabs.currentIndex(),
            )
        except OSError as exc:
            self.statusBar().showMessage(
                self.tr("Could not save session: {error}").format(error=exc)
            )
            return None

    def _restore_session(self) -> None:
        """Restore the previous tabs automatically, without a recovery dialog."""
        snapshot = self.session_manager.load()
        if not snapshot.entries:
            return
        self._restoring_session = True
        initial_editor = self.editor
        restored: dict[int, PageEditor] = {}
        try:
            for entry_index, entry in enumerate(snapshot.entries):
                path = entry.path
                text: str | None = entry.text
                encoding = entry.encoding
                newline = entry.newline
                file_type = entry.file_type
                modified = entry.modified if text is not None else False

                if text is not None and path is not None and path.is_file():
                    current_mtime, current_size = self._disk_signature(path)
                    if (
                        entry.disk_mtime_ns is not None
                        and entry.disk_size is not None
                        and (
                            current_mtime != entry.disk_mtime_ns
                            or current_size != entry.disk_size
                        )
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

                if text is None:
                    if path is None or not path.is_file():
                        continue
                    try:
                        file_info = read_text_file(path)
                    except OSError:
                        continue
                    if file_info.file_type == "chordpages":
                        text = ChordPagesDocument.from_mchord(file_info.text).text
                    else:
                        text = file_info.text
                    encoding = file_info.encoding
                    newline = file_info.newline
                    file_type = file_info.file_type
                elif path is not None and path.is_file():
                    # Older builds could flag a clean tab as modified when the
                    # spell checker rehighlighted it. If its backup is exactly
                    # the on-disk content, restore it as clean.
                    try:
                        disk_info = read_text_file(path)
                    except OSError:
                        pass
                    else:
                        disk_text = (
                            ChordPagesDocument.from_mchord(disk_info.text).text
                            if disk_info.file_type == "chordpages"
                            else disk_info.text
                        )
                        if disk_text == text:
                            modified = False
                            encoding = disk_info.encoding
                            newline = disk_info.newline
                            file_type = disk_info.file_type

                editor = self.add_document_tab(
                    text=text,
                    path=path,
                    file_info=TextFileInfo(
                        text=text,
                        encoding=encoding,
                        newline=newline,
                        file_type=file_type,
                    ),
                )
                metadata = self._documents[editor]
                metadata.modified = modified
                metadata.pinned = entry.pinned
                metadata.disk_mtime_ns = entry.disk_mtime_ns
                metadata.disk_size = entry.disk_size
                if metadata.path is not None and metadata.path.is_file():
                    self._set_disk_signature(metadata)
                self._refresh_tab_label(editor)
                restored[entry_index] = editor

            if restored:
                initial_index = self.tabs.indexOf(initial_editor)
                if initial_index >= 0 and self.tabs.count() > 1:
                    self._close_tab_now(initial_index)
                target = restored.get(snapshot.current_index)
                if target is None:
                    target = restored[max(restored)]
                self.tabs.setCurrentWidget(target)
                self._handle_current_tab_changed(self.tabs.currentIndex())
        finally:
            self._restoring_session = False
            self._session_suspended = False

    def _create_actions(self) -> None:
        self.new_action = QAction(self.tr("New"), self)
        self.new_action.setShortcut("Ctrl+N")
        self.new_action.triggered.connect(self.new_document)

        self.open_action = QAction(self.tr("Open..."), self)
        self.open_action.setShortcut("Ctrl+O")
        self.open_action.triggered.connect(self.open_document)

        self.save_action = QAction(self.tr("Save"), self)
        self.save_action.setShortcut("Ctrl+S")
        self.save_action.triggered.connect(self.save_document)

        self.save_as_action = QAction(self.tr("Save As..."), self)
        self.save_as_action.setShortcut("Ctrl+Shift+S")
        self.save_as_action.triggered.connect(self.save_document_as)

        self.reload_action = QAction(self.tr("Reload from Disk"), self)
        self.reload_action.setShortcut("Ctrl+Shift+R")
        self.reload_action.triggered.connect(self.reload_current_from_disk)

        self.save_copy_action = QAction(self.tr("Save a Copy As..."), self)
        self.save_copy_action.triggered.connect(self.save_copy_as)

        self.save_encoding_action = QAction(self.tr("Save Encoding As..."), self)
        self.save_encoding_action.triggered.connect(self.save_document_with_encoding)

        self.encoding_actions: list[QAction] = []
        for label, codec in (
            (self.tr("Convert to UTF-8"), "utf-8"),
            (self.tr("Convert to UTF-8 with BOM"), "utf-8-sig"),
            (self.tr("Convert to UTF-16 LE"), "utf-16-le"),
            (self.tr("Convert to UTF-16 BE"), "utf-16-be"),
            (self.tr("Convert to ANSI (Windows-1252)"), "cp1252"),
            (self.tr("Convert to ISO-8859-1"), "iso-8859-1"),
        ):
            action = QAction(label, self)
            action.triggered.connect(
                lambda checked=False, selected=codec: self.set_document_encoding(
                    selected
                )
            )
            self.encoding_actions.append(action)

        self.newline_actions: list[QAction] = []
        for label, newline in (
            (self.tr("Convert to Unix LF"), "\n"),
            (self.tr("Convert to Windows CRLF"), "\r\n"),
            (self.tr("Convert to Mac CR"), "\r"),
        ):
            action = QAction(label, self)
            action.triggered.connect(
                lambda checked=False, selected=newline: self.set_document_newline(
                    selected
                )
            )
            self.newline_actions.append(action)

        self.export_pdf_action = QAction(self.tr("Export PDF..."), self)
        self.export_pdf_action.triggered.connect(self.export_pdf)

        self.quit_action = QAction(self.tr("Quit"), self)
        self.quit_action.setShortcut("Ctrl+Q")
        self.quit_action.triggered.connect(self.close)

        self.preferences_action = QAction(self.tr("Preferences..."), self)
        self.preferences_action.triggered.connect(self.show_preferences_dialog)

        self.undo_action = QAction(self.tr("Undo"), self)
        self.undo_action.setShortcut(QKeySequence.StandardKey.Undo)
        self.undo_action.triggered.connect(self._undo_active_editor)

        self.redo_action = QAction(self.tr("Redo"), self)
        self.redo_action.setShortcut(QKeySequence.StandardKey.Redo)
        self.redo_action.triggered.connect(self._redo_active_editor)

        self.cut_action = QAction(self.tr("Cut"), self)
        self.cut_action.setShortcut(QKeySequence.StandardKey.Cut)
        self.cut_action.triggered.connect(self._cut_active_editor)

        self.copy_action = QAction(self.tr("Copy"), self)
        self.copy_action.setShortcut(QKeySequence.StandardKey.Copy)
        self.copy_action.triggered.connect(self._copy_active_editor)

        self.paste_action = QAction(self.tr("Paste"), self)
        self.paste_action.setShortcut(QKeySequence.StandardKey.Paste)
        self.paste_action.triggered.connect(self._paste_active_editor)

        self.select_all_action = QAction(self.tr("Select All"), self)
        self.select_all_action.setShortcut(QKeySequence.StandardKey.SelectAll)
        self.select_all_action.triggered.connect(self._select_all_active_editor)

        self.find_action = QAction(self.tr("Find"), self)
        self.find_action.setShortcut("Ctrl+F")
        self.find_action.triggered.connect(self.show_find_panel)

        self.replace_action = QAction(self.tr("Replace"), self)
        self.replace_action.setShortcut("Ctrl+R")
        self.replace_action.triggered.connect(self.show_replace_panel)

        self.find_in_files_action = QAction(
            self.tr("Find/Replace in Files..."), self
        )
        self.find_in_files_action.setShortcut("Ctrl+Shift+F")
        self.find_in_files_action.triggered.connect(
            self.show_find_in_files_dialog
        )

        self.zoom_in_action = QAction(self.tr("Zoom In"), self)
        self.zoom_in_action.setShortcuts([QKeySequence("Ctrl++"), QKeySequence("Ctrl+=")])
        self.zoom_in_action.triggered.connect(self.zoom_in)

        self.zoom_out_action = QAction(self.tr("Zoom Out"), self)
        self.zoom_out_action.setShortcut("Ctrl+-")
        self.zoom_out_action.triggered.connect(self.zoom_out)

        self.reset_zoom_action = QAction(self.tr("Actual Size"), self)
        self.reset_zoom_action.setShortcut("Ctrl+0")
        self.reset_zoom_action.triggered.connect(self.reset_zoom)

        self.fit_width_action = QAction(self.tr("Fit Width"), self)
        self.fit_width_action.triggered.connect(self.fit_width)

        self.fit_page_action = QAction(self.tr("Fit Page"), self)
        self.fit_page_action.triggered.connect(self.fit_page)

        self.page_view_action_group = QActionGroup(self)
        self.page_view_action_group.setExclusive(True)

        self.single_page_view_action = QAction(self.tr("Single Page"), self)
        self.single_page_view_action.setCheckable(True)
        self.single_page_view_action.triggered.connect(self.set_single_page_view)
        self.page_view_action_group.addAction(self.single_page_view_action)

        self.multiple_page_view_action = QAction(self.tr("Multiple Pages"), self)
        self.multiple_page_view_action.setCheckable(True)
        self.multiple_page_view_action.triggered.connect(self.set_multiple_page_view)
        self.page_view_action_group.addAction(self.multiple_page_view_action)

        self.transpose_up_action = QAction(self.tr("Transpose Up"), self)
        self.transpose_up_action.setShortcut("Ctrl+Up")
        self.transpose_up_action.triggered.connect(self.transpose_up)

        self.transpose_down_action = QAction(self.tr("Transpose Down"), self)
        self.transpose_down_action.setShortcut("Ctrl+Down")
        self.transpose_down_action.triggered.connect(self.transpose_down)

        self.transpose_step_actions: list[QAction] = []
        for semitones in range(-7, 8):
            label = self.tr("{semitones:+d} semitones").format(semitones=semitones)
            if semitones == 0:
                label = self.tr("Original")
            action = QAction(label, self)
            action.triggered.connect(
                lambda checked=False, value=semitones: self.transpose_current_document(value)
            )
            self.transpose_step_actions.append(action)

        self.accidental_action_group = QActionGroup(self)
        self.accidental_action_group.setExclusive(True)
        self.use_sharps_action = QAction(self.tr("Use Sharps"), self)
        self.use_sharps_action.setCheckable(True)
        self.use_sharps_action.setChecked(True)
        self.use_sharps_action.triggered.connect(lambda: self.set_transpose_accidentals(True))
        self.accidental_action_group.addAction(self.use_sharps_action)

        self.use_flats_action = QAction(self.tr("Use Flats"), self)
        self.use_flats_action.setCheckable(True)
        self.use_flats_action.triggered.connect(lambda: self.set_transpose_accidentals(False))
        self.accidental_action_group.addAction(self.use_flats_action)

        self.about_action = QAction(self.tr("About {application_name}").format(application_name=APPLICATION_NAME), self)
        self.about_action.triggered.connect(self.show_about_dialog)

        self.theme_action_group = QActionGroup(self)
        self.theme_action_group.setExclusive(True)

        self.system_theme_action = self._create_theme_action(
            self.tr("System"),
            THEME_SYSTEM,
        )
        self.light_theme_action = self._create_theme_action(
            self.tr("Light"),
            THEME_LIGHT,
        )
        self.dark_theme_action = self._create_theme_action(
            self.tr("Dark"),
            THEME_DARK,
        )

        self._refresh_toolbar_icons()

    def _create_tab_context_actions(self) -> None:
        """Create the actions shown when right-clicking a document tab."""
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

        tab_bar = self.tabs.tabBar()
        tab_bar.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        tab_bar.customContextMenuRequested.connect(self._show_tab_context_menu)

    def _refresh_tab_context_icons(self) -> None:
        dark = self._is_dark_theme()
        for attribute, icon_name in getattr(self, "_tab_context_icon_actions", ()):
            action = getattr(self, attribute, None)
            if isinstance(action, QAction):
                action.setIcon(toolbar_icon(icon_name, dark=dark))

    def _show_tab_context_menu(self, position: QPoint) -> None:
        tab_bar = self.tabs.tabBar()
        index = tab_bar.tabAt(position)
        if index < 0:
            return
        self._context_tab_index = index
        self._update_tab_context_actions(index)
        self.tab_context_menu.popup(tab_bar.mapToGlobal(position))

    def _update_tab_context_actions(self, index: int) -> None:
        editor = self.tabs.widget(index)
        metadata = self._documents.get(editor)
        has_doc = metadata is not None
        has_path = has_doc and metadata.path is not None
        count = self.tabs.count()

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
        pinned = bool(metadata.pinned) if metadata is not None else False
        self._ctx_pin.setChecked(pinned)
        self._ctx_pin.setText(self.tr("Unpin tab") if pinned else self.tr("Pin tab"))
        self._ctx_pin.setEnabled(has_doc)
        self._ctx_close_unchanged.setEnabled(count > 0)

    def _current_context_metadata(self) -> DocumentTab | None:
        if self._context_tab_index < 0:
            return None
        editor = self.tabs.widget(self._context_tab_index)
        return self._documents.get(editor)

    def _tab_ctx_close(self) -> None:
        if self._context_tab_index >= 0:
            self.close_tab(self._context_tab_index)

    def _tab_ctx_close_others(self) -> None:
        index = self._context_tab_index
        target = self.tabs.widget(index)
        if target is None:
            return
        for candidate in range(self.tabs.count() - 1, -1, -1):
            if self.tabs.widget(candidate) is target:
                continue
            if self._documents[self.tabs.widget(candidate)].pinned:
                continue
            if not self.close_tab(candidate):
                break
        if self.tabs.indexOf(target) >= 0:
            self.tabs.setCurrentWidget(target)

    def _tab_ctx_close_all(self) -> None:
        for candidate in range(self.tabs.count() - 1, -1, -1):
            editor = self.tabs.widget(candidate)
            if self._documents[editor].pinned:
                continue
            if not self.close_tab(candidate):
                return

    def _tab_ctx_close_unchanged(self) -> None:
        for candidate in range(self.tabs.count() - 1, -1, -1):
            editor = self.tabs.widget(candidate)
            metadata = self._documents[editor]
            if metadata.pinned or metadata.modified:
                continue
            if not self.close_tab(candidate):
                return

    def _tab_ctx_toggle_pin(self) -> None:
        if self._context_tab_index < 0:
            return
        editor = self.tabs.widget(self._context_tab_index)
        metadata = self._documents.get(editor)
        if metadata is None:
            return
        metadata.pinned = not metadata.pinned
        self._refresh_tab_label(editor)
        self._schedule_session_save()

    def _tab_ctx_close_left(self) -> None:
        index = self._context_tab_index
        if index < 0:
            return
        for candidate in range(index - 1, -1, -1):
            if self._documents[self.tabs.widget(candidate)].pinned:
                continue
            if not self.close_tab(candidate):
                break

    def _tab_ctx_close_right(self) -> None:
        index = self._context_tab_index
        if index < 0:
            return
        while self.tabs.count() > index + 1:
            candidate = index + 1
            if self._documents[self.tabs.widget(candidate)].pinned:
                break
            if not self.close_tab(candidate):
                break

    def _tab_ctx_save(self) -> None:
        if self._context_tab_index >= 0:
            self.tabs.setCurrentIndex(self._context_tab_index)
            self.save_document()

    def _tab_ctx_save_as(self) -> None:
        if self._context_tab_index >= 0:
            self.tabs.setCurrentIndex(self._context_tab_index)
            self.save_document_as()

    def _tab_ctx_rename(self) -> None:
        if self._context_tab_index >= 0:
            self.tabs.setCurrentIndex(self._context_tab_index)
            self.rename_current()

    def _tab_ctx_open_dir(self) -> None:
        if self._context_tab_index < 0:
            return
        self.tabs.setCurrentIndex(self._context_tab_index)
        metadata = self._current_context_metadata()
        if metadata is None or metadata.path is None:
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(metadata.path.parent)))

    def _tab_ctx_copy(self) -> None:
        if self._context_tab_index < 0:
            return
        editor = self.tabs.widget(self._context_tab_index)
        if isinstance(editor, PageEditor):
            QApplication.clipboard().setText(editor.text())

    def _tab_ctx_copy_path(self) -> None:
        metadata = self._current_context_metadata()
        if metadata is not None and metadata.path is not None:
            QApplication.clipboard().setText(str(metadata.path))

    def _tab_ctx_delete(self) -> None:
        metadata = self._current_context_metadata()
        if metadata is None or metadata.path is None:
            return
        path = metadata.path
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
            path.unlink(missing_ok=True)
        except OSError as exc:
            QMessageBox.critical(
                self,
                self.tr("Delete"),
                self.tr("Could not delete file: {error}").format(error=exc),
            )
            return
        self.settings.set_recent_files(
            recent for recent in self.settings.recent_files() if recent != path
        )
        self.settings.sync()
        self._rebuild_recent_files_menu()
        if self.tabs.indexOf(metadata.editor) >= 0:
            self._close_tab_now(self.tabs.indexOf(metadata.editor))

    def save_all_documents(self) -> None:
        """Save every modified document, keeping the active tab stable."""
        current = self.tabs.currentIndex()
        for index in range(self.tabs.count()):
            self.tabs.setCurrentIndex(index)
            metadata = self.current_document()
            if not metadata.modified:
                continue
            self.save_document()
            if metadata.modified:
                break
        self.tabs.setCurrentIndex(current)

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

    def _create_menus(self) -> None:
        self.file_menu = self.menuBar().addMenu(self.tr("File"))
        self.file_menu.addAction(self.new_action)
        self.file_menu.addAction(self.open_action)
        self.recent_menu = QMenu(self.tr("Open Recent"), self)
        self.file_menu.addMenu(self.recent_menu)
        self._add_file_help_action(
            self.file_menu,
            self.save_action,
            lambda: self.tr(
                "Save the current document to its existing file. If it has no path yet, "
                "Save asks where to store it. Shortcut: Ctrl+S.\n\n"
                "Example: after editing a chord line, press Ctrl+S to overwrite the same file."
            ),
        )
        self._add_file_help_action(
            self.file_menu,
            self.save_as_action,
            lambda: self.tr(
                "Save the document under a new path and continue working with that new file. "
                "The tab name, recent files and later Save use the new path. "
                "Shortcut: Ctrl+Shift+S.\n\n"
                "Example: choose 'Canción v2.pro' and later Save writes to that new file. "
                "Unlike 'Save a Copy As', this changes the current file."
            ),
        )
        self._add_file_help_action(
            self.file_menu,
            self.save_encoding_action,
            lambda: self.tr(
                "Choose an encoding and line ending, then save the document to a new path. "
                "The new path becomes the current document path. Use this when the file "
                "needs a different encoding or line ending.\n\n"
                "Example: convert an old ANSI file to UTF-8 while preserving chord alignment."
            ),
        )
        self._add_file_help_action(
            self.file_menu,
            self.reload_action,
            lambda: self.tr(
                "Reload the current file from disk. If you have local changes, ChordPages "
                "asks before discarding them. Shortcut: Ctrl+Shift+R.\n\n"
                "Example: after editing the same song in another program, reload it here."
            ),
        )
        self._add_file_help_action(
            self.file_menu,
            self.save_copy_action,
            lambda: self.tr(
                "Save a copy at another path without changing the current file path or "
                "the tab name. Later Save still writes to the original file.\n\n"
                "Example: save a backup copy to another folder before making large changes. "
                "Unlike 'Save As', this does not switch the current file to the copy."
            ),
        )
        self.file_menu.addSeparator()
        self.file_menu.addAction(self.export_pdf_action)
        self.file_menu.addSeparator()
        self.file_menu.addAction(self.quit_action)

        self.edit_menu = self.menuBar().addMenu(self.tr("Edit"))
        self.edit_menu.addAction(self.undo_action)
        self.edit_menu.addAction(self.redo_action)
        self.edit_menu.addSeparator()
        self.edit_menu.addAction(self.cut_action)
        self.edit_menu.addAction(self.copy_action)
        self.edit_menu.addAction(self.paste_action)
        self.edit_menu.addSeparator()
        self.edit_menu.addAction(self.select_all_action)
        self.edit_menu.addSeparator()
        self.edit_menu.addAction(self.find_action)
        self.edit_menu.addAction(self.replace_action)
        self.edit_menu.addAction(self.find_in_files_action)

        self.options_menu = self.menuBar().addMenu(self.tr("Options"))
        self.options_menu.addAction(self.preferences_action)
        self.options_menu.addSeparator()
        self.spell_language_menu = build_language_menu(
            self,
            lambda: self.editor.page.editor if hasattr(self, "editor") else None,
        )
        self.spell_language_menu.setTitle(self.tr("Spell checker language"))
        self.options_menu.addMenu(self.spell_language_menu)

        self.transpose_menu = self.menuBar().addMenu(self.tr("Transpose"))
        self.transpose_menu.addAction(self.transpose_down_action)
        self.transpose_menu.addAction(self.transpose_up_action)
        self.transpose_menu.addSeparator()
        for action in self.transpose_step_actions:
            self.transpose_menu.addAction(action)
        self.transpose_menu.addSeparator()
        self.transpose_menu.addAction(self.use_sharps_action)
        self.transpose_menu.addAction(self.use_flats_action)

        self.view_menu = self.menuBar().addMenu(self.tr("View"))
        self.page_view_menu = self.view_menu.addMenu(self.tr("Page View"))
        self.page_view_menu.addAction(self.single_page_view_action)
        self.page_view_menu.addAction(self.multiple_page_view_action)
        self.view_menu.addSeparator()
        self.zoom_menu = self.view_menu.addMenu(self.tr("Zoom"))
        self.zoom_menu.addAction(self.zoom_in_action)
        self.zoom_menu.addAction(self.zoom_out_action)
        self.zoom_menu.addAction(self.reset_zoom_action)
        self.zoom_menu.addSeparator()
        self.zoom_menu.addAction(self.fit_width_action)
        self.zoom_menu.addAction(self.fit_page_action)
        self.view_menu.addSeparator()
        self.theme_menu = self.view_menu.addMenu(self.tr("Theme"))
        self.theme_menu.addAction(self.system_theme_action)
        self.theme_menu.addAction(self.light_theme_action)
        self.theme_menu.addAction(self.dark_theme_action)

        self.encoding_menu = self.menuBar().addMenu(self.tr("Encoding"))
        self.encoding_convert_menu = self.encoding_menu.addMenu(
            self.tr("Convert")
        )
        for action in self.encoding_actions:
            self.encoding_convert_menu.addAction(action)
        self.newline_convert_menu = self.encoding_menu.addMenu(
            self.tr("Convert line endings")
        )
        for action in self.newline_actions:
            self.newline_convert_menu.addAction(action)

        self.tools_menu = self.menuBar().addMenu(self.tr("Tools"))
        self.synonyms_action = QAction(self.tr("Synonyms..."), self)
        self.synonyms_action.setShortcut("Ctrl+F7")
        self.synonyms_action.triggered.connect(self.show_synonyms_dialog)
        self.tools_menu.addAction(self.synonyms_action)
        self.dictionary_download_action = QAction(
            self.tr("Dictionary Download Manager..."), self
        )
        self.dictionary_download_action.triggered.connect(
            self.show_dictionary_download_manager
        )
        self.tools_menu.addAction(self.dictionary_download_action)

        self.help_menu = self.menuBar().addMenu(self.tr("Help"))
        self.help_menu.addAction(self.about_action)

    def selected_word_for_synonyms(self) -> str:
        """Return the selected word, or the word under the cursor."""
        editor = self.editor.page.editor
        cursor = editor.textCursor()
        selected = cursor.selectedText().strip()
        if selected:
            return selected
        cursor.select(QTextCursor.SelectionType.WordUnderCursor)
        selected = cursor.selectedText().strip()
        if selected:
            editor.setTextCursor(cursor)
        return selected

    def replace_selected_word(self, replacement: str) -> None:
        """Replace the selected word in the active page editor."""
        editor = self.editor.page.editor
        cursor = editor.textCursor()
        if not cursor.hasSelection():
            cursor.select(QTextCursor.SelectionType.WordUnderCursor)
        cursor.insertText(replacement)
        editor.setTextCursor(cursor)

    def show_synonyms_dialog(self) -> None:
        """Open the shared thesaurus dialog for the selected word."""
        try:
            from chordpages.spellcheck import (
                ThesaurusDialog,
                get_linguistic_service,
            )
        except ImportError:
            QMessageBox.information(
                self,
                self.tr("Synonyms"),
                self.tr("The pyqt6-linguistic-tools toolkit is not available."),
            )
            return
        if ThesaurusDialog is None:
            QMessageBox.information(
                self,
                self.tr("Synonyms"),
                self.tr("The pyqt6-linguistic-tools toolkit is not available."),
            )
            return
        try:
            service = get_linguistic_service()
        except Exception as error:
            QMessageBox.warning(self, self.tr("Synonyms"), str(error))
            return
        word = self.selected_word_for_synonyms()
        if not word:
            QMessageBox.information(
                self,
                self.tr("Synonyms"),
                self.tr("Select a word to look up synonyms."),
            )
            return
        dialog = ThesaurusDialog(service, word, parent=self)
        dialog.replacement_requested.connect(
            lambda _source, replacement: self.replace_selected_word(
                replacement
            )
        )
        dialog.exec()

    def show_dictionary_download_manager(self) -> None:
        """Open the shared dictionary downloader on Windows, macOS and Linux."""
        try:
            from pyqt6_linguistic_tools import load_bundled_dictionary_catalog
            from pyqt6_linguistic_tools.qt import DictionaryDownloadManagerDialog
            from chordpages.spellcheck import get_linguistic_service
        except ImportError:
            QMessageBox.information(
                self,
                self.tr("Dictionary Download Manager"),
                self.tr("The pyqt6-linguistic-tools toolkit is not available."),
            )
            return

        try:
            service = get_linguistic_service()
        except Exception as error:
            QMessageBox.warning(
                self,
                self.tr("Dictionary Download Manager"),
                str(error),
            )
            return

        existing = getattr(self, "_dictionary_download_dialog", None)
        if existing is not None:
            existing.show()
            existing.raise_()
            existing.activateWindow()
            return
        dialog = DictionaryDownloadManagerDialog(
            service,
            catalog=load_bundled_dictionary_catalog(),
            parent=self,
        )
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.dictionaries_changed.connect(
            lambda _entries: self._rebuild_spell_language_menu()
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

    def _rebuild_spell_language_menu(self) -> None:
        """Refresh the language menu after a dictionary download or removal."""
        if not hasattr(self, "spell_language_menu"):
            return
        self.options_menu.removeAction(self.spell_language_menu.menuAction())
        self.spell_language_menu = build_language_menu(
            self,
            lambda: self.editor.page.editor if hasattr(self, "editor") else None,
        )
        self.spell_language_menu.setTitle(self.tr("Spell checker language"))
        self.options_menu.addMenu(self.spell_language_menu)

    def _create_toolbar(self) -> None:
        self.toolbar = QToolBar(self.tr("Main Toolbar"), self)
        self.toolbar.setObjectName("mainToolbar")
        self.toolbar.setMovable(False)
        self.toolbar.setStyleSheet(
            "QToolBar { spacing: 0px; padding: 0px; } "
            "QToolButton { padding: 0px; margin: 0px; }"
        )
        # Fall back to text labels when the icons cannot be rendered.
        has_icons = not self.new_action.icon().isNull()
        self.toolbar.setToolButtonStyle(
            Qt.ToolButtonStyle.ToolButtonIconOnly
            if has_icons
            else Qt.ToolButtonStyle.ToolButtonTextOnly
        )
        self.toolbar.addAction(self.undo_action)
        self.toolbar.addAction(self.redo_action)
        self.toolbar.addAction(self.cut_action)
        self.toolbar.addAction(self.copy_action)
        self.toolbar.addAction(self.paste_action)
        self.toolbar.addAction(self.select_all_action)
        self.toolbar.addSeparator()
        self.toolbar.addAction(self.new_action)
        self.toolbar.addAction(self.open_action)
        self.toolbar.addAction(self.save_action)
        self.toolbar.addAction(self.save_as_action)
        self.toolbar.addAction(self.export_pdf_action)
        self.toolbar.addSeparator()
        self.toolbar.addAction(self.transpose_down_action)
        self.toolbar.addAction(self.transpose_up_action)
        self.toolbar.addSeparator()
        self.toolbar.addAction(self.zoom_out_action)
        self.toolbar.addAction(self.zoom_in_action)
        self.zoom_label = ZoomLabel(self.toolbar)
        self.zoom_label.setObjectName("zoomLabel")
        self.zoom_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.zoom_label.setMinimumWidth(52)
        self.zoom_label.setToolTip(self.tr("Choose zoom"))
        self.zoom_percent_menu = QMenu(self.zoom_label)
        self._zoom_choices: list[QAction] = []
        for percent in range(200, 90, -10):
            zoom_action = QAction(f"{percent}%", self.zoom_percent_menu)
            zoom_action.setCheckable(True)
            zoom_action.setData(percent)
            zoom_action.triggered.connect(
                lambda checked=False, value=percent: self.set_zoom(value / 100)
            )
            self.zoom_percent_menu.addAction(zoom_action)
            self._zoom_choices.append(zoom_action)
        self.zoom_label.setMenu(self.zoom_percent_menu)
        self.toolbar.addWidget(self.zoom_label)
        self.toolbar.addSeparator()
        self.font_family_combo = QFontComboBox(self.toolbar)
        self.font_family_combo.setObjectName("fontFamilyComboBox")
        self.font_family_combo.setFontFilters(
            QFontComboBox.FontFilter.MonospacedFonts
        )
        self.font_family_combo.setMaximumWidth(220)
        self.font_family_combo.setToolTip(self.tr("Font family"))
        self.font_family_combo.currentFontChanged.connect(self.set_editor_font_family)
        self.toolbar.addWidget(self.font_family_combo)

        self.font_size_spin = QDoubleSpinBox(self.toolbar)
        self.font_size_spin.setObjectName("fontSizeSpinBox")
        self.font_size_spin.setDecimals(1)
        self.font_size_spin.setRange(4.0, 72.0)
        self.font_size_spin.setSingleStep(0.5)
        self.font_size_spin.setSuffix(" pt")
        self.font_size_spin.setToolTip(self.tr("Font size"))
        self.font_size_spin.valueChanged.connect(self.set_editor_font_size)
        self.toolbar.addWidget(self.font_size_spin)
        self.toolbar.setContentsMargins(1, 0, 1, 0)
        self.addToolBar(self.toolbar)
        self._apply_icon_size(self._icon_size)

    def _icon_size_pixels(self) -> int:
        menu_height = max(12, self.menuBar().fontMetrics().height())
        return {
            ICON_SIZE_VERY_SMALL: menu_height,
            ICON_SIZE_SMALL: 20,
            ICON_SIZE_LARGE: 28,
            ICON_SIZE_EXTRA_LARGE: 34,
        }[self._icon_size]

    def _apply_icon_size(self, size: str) -> None:
        """Apply the persisted toolbar icon size and keep pages centered."""
        self._icon_size = normalized_icon_size(size)
        if not hasattr(self, "toolbar"):
            return
        pixels = self._icon_size_pixels()
        self.toolbar.setIconSize(QSize(pixels, pixels))
        self.toolbar.setMinimumHeight(pixels + 4)
        compact_height = pixels + 4
        for control in (
            getattr(self, "font_family_combo", None),
            getattr(self, "font_size_spin", None),
        ):
            if control is not None:
                control.setMinimumHeight(compact_height)
                control.setMaximumHeight(compact_height)
        self._refresh_toolbar_icons()
        for editor in self._documents:
            QTimer.singleShot(0, editor.center_page)

    def _refresh_toolbar_icons(self) -> None:
        """Apply the theme-appropriate icons and hover tooltips."""
        dark = self._is_dark_theme()
        for attribute, icon_name in TOOLBAR_ICON_ACTIONS:
            action = getattr(self, attribute, None)
            if isinstance(action, QAction):
                action.setIcon(toolbar_icon(icon_name, dark=dark))
                action.setToolTip(action.text())

    def _is_dark_theme(self) -> bool:
        """Return whether the effective palette is the dark theme."""
        app = QApplication.instance()
        if not isinstance(app, QApplication):
            return False
        effective = app.property(EFFECTIVE_THEME_PROPERTY)
        if isinstance(effective, str):
            return effective == THEME_DARK
        window = app.palette().color(QPalette.ColorRole.Window)
        return window.lightness() < 128

    def _file_dialog_directory(self) -> str:
        directory = self.settings.last_directory()
        if directory is None:
            return ""
        return str(directory)

    def _create_theme_action(self, label: str, theme: str) -> QAction:
        action = QAction(label, self)
        action.setCheckable(True)
        action.setData(theme)
        action.triggered.connect(lambda checked=False, selected=theme: self.set_theme(selected))
        self.theme_action_group.addAction(action)
        return action

    def _sync_theme_actions(self) -> None:
        current_theme = self.settings.theme()
        for action in self.theme_action_group.actions():
            action.setChecked(action.data() == current_theme)

    def _sync_zoom_actions(self) -> None:
        current_zoom = self.editor.zoom()
        self.zoom_out_action.setEnabled(current_zoom > MIN_ZOOM)
        self.zoom_in_action.setEnabled(current_zoom < MAX_ZOOM)
        self.reset_zoom_action.setEnabled(
            abs(current_zoom - ACTUAL_SIZE_ZOOM) > 0.001
        )

    def _sync_zoom_display(self) -> None:
        if hasattr(self, "zoom_label"):
            percent = self._zoom_percent()
            self.zoom_label.setText(f"{percent}%")
            for action in getattr(self, "_zoom_choices", []):
                action.setChecked(action.data() == percent)

    def _sync_page_view_actions(self) -> None:
        pages_per_row = self.editor.pages_per_row()
        self.single_page_view_action.setChecked(
            pages_per_row == SINGLE_PAGE_VIEW_COLUMNS
        )
        self.multiple_page_view_action.setChecked(
            pages_per_row == MULTIPLE_PAGE_VIEW_COLUMNS
        )

    def _sync_font_controls(self) -> None:
        if not hasattr(self, "font_family_combo"):
            return

        font_signals_blocked = self.font_family_combo.blockSignals(True)
        size_signals_blocked = self.font_size_spin.blockSignals(True)
        try:
            current_font = self.editor.editor_font()
            self.font_family_combo.setCurrentFont(current_font)
            self.font_size_spin.setValue(current_font.pointSizeF())
        finally:
            self.font_family_combo.blockSignals(font_signals_blocked)
            self.font_size_spin.blockSignals(size_signals_blocked)

    def _apply_tab_style(self) -> None:
        """Give the active tab a distinct color and an accent underline."""
        if not hasattr(self, "tabs"):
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
        self.tabs.setStyleSheet(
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
        self.tabs.tabBar().setMaximumHeight(26)

    @staticmethod
    def _disk_signature(path: Path | None) -> tuple[int | None, int | None]:
        if path is None:
            return None, None
        try:
            stat = path.stat()
        except OSError:
            return None, None
        return stat.st_mtime_ns, stat.st_size

    def _set_disk_signature(self, metadata: DocumentTab) -> None:
        metadata.disk_mtime_ns, metadata.disk_size = self._disk_signature(
            metadata.path
        )

    def set_document_encoding(self, encoding: str) -> None:
        """Change the encoding used for the next save without rewriting now."""
        metadata = self.current_document()
        metadata.encoding = encoding
        metadata.modified = True
        self._refresh_tab_label(self.editor)
        self._update_encoding_label()
        self._schedule_session_save()
        self.statusBar().showMessage(self.tr("Encoding changed: {encoding}").format(encoding=encoding))

    def set_document_newline(self, newline: str) -> None:
        """Change the line-ending style used for the next save."""
        metadata = self.current_document()
        metadata.newline = newline
        metadata.modified = True
        self._refresh_tab_label(self.editor)
        self._update_encoding_label()
        self._schedule_session_save()
        self.statusBar().showMessage(
            self.tr("Line endings changed: {newline}").format(
                newline=self._newline_label(newline)
            )
        )

    def _write_current_file(self, path: Path, codec: str, newline: str) -> str:
        if detect_file_type(path) == "chordpages":
            document = ChordPagesDocument(text=self.editor.text())
            write_text_file(path, document.to_mchord(), codec, newline)
            return "chordpages"
        write_text_file(path, self.editor.text(), codec, newline)
        return detect_file_type(path)

    def save_document_with_encoding(self) -> None:
        dialog = SaveEncodingDialog(self)
        if dialog.exec() != SaveEncodingDialog.DialogCode.Accepted:
            return
        codec = dialog.selected_codec()
        newline = dialog.selected_newline()
        path_text, _ = QFileDialog.getSaveFileName(
            self,
            self.tr("Save Encoding As"),
            self._file_dialog_directory(),
            self.tr(
                "Text Files (*.txt);;"
                "ChordPro Files (*.pro *.cho *.chord *.chordpro);;"
                "ChordPages Documents (*.mchord);;"
                "All Files (*)"
            ),
        )
        if not path_text:
            return
        path = Path(path_text)
        if path.suffix == "":
            path = path.with_suffix(".txt")
        try:
            file_type = self._write_current_file(path, codec, newline)
        except OSError as exc:
            QMessageBox.critical(self, self.tr("Save Failed"), str(exc))
            return
        metadata = self.current_document()
        metadata.path = path.resolve(strict=False)
        metadata.encoding = codec
        metadata.newline = newline
        metadata.file_type = file_type
        metadata.modified = False
        self.current_path = metadata.path
        self._set_disk_signature(metadata)
        self._persist_file_view_settings(metadata)
        self._refresh_tab_label(self.editor)
        self._update_encoding_label()
        self.settings.remember_file(path)
        self.settings.sync()
        self._rebuild_recent_files_menu()
        self._schedule_session_save()
        self._update_window_title()

    def save_copy_as(self) -> None:
        path_text, _ = QFileDialog.getSaveFileName(
            self,
            self.tr("Save a Copy As"),
            self._file_dialog_directory(),
            self.tr("All Files (*)"),
        )
        if not path_text:
            return
        path = Path(path_text)
        metadata = self.current_document()
        try:
            self._write_current_file(
                path,
                metadata.encoding or DEFAULT_ENCODING,
                metadata.newline or DEFAULT_NEWLINE,
            )
        except OSError as exc:
            QMessageBox.critical(self, self.tr("Save Failed"), str(exc))
            return
        self.statusBar().showMessage(self.tr("Copy saved: {path}").format(path=path))

    def reload_current_from_disk(self) -> None:
        metadata = self.current_document()
        if metadata.path is None or not metadata.path.is_file():
            return
        if metadata.modified:
            reply = QMessageBox.question(
                self,
                self.tr("Reload from Disk"),
                self.tr(
                    "This file has been modified. Reload it and lose the "
                    "changes made in ChordPages?"
                ),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
        self._reload_editor_from_disk(self.editor, confirm=False)

    def _reload_editor_from_disk(self, editor: PageEditor, *, confirm: bool) -> None:
        metadata = self._documents.get(editor)
        if metadata is None or metadata.path is None or not metadata.path.is_file():
            return
        if confirm and metadata.modified:
            reply = QMessageBox.question(
                self,
                self.tr("Reload from Disk"),
                self.tr(
                    "The file was changed by another program. Reload it "
                    "from disk?"
                ),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                self._set_disk_signature(metadata)
                return
        try:
            file_info = read_text_file(metadata.path)
        except OSError as exc:
            QMessageBox.critical(self, self.tr("Reload Failed"), str(exc))
            return
        text = (
            ChordPagesDocument.from_mchord(file_info.text).text
            if file_info.file_type == "chordpages"
            else file_info.text
        )
        self._set_tab_text_without_session(editor, text)
        metadata.encoding = file_info.encoding
        metadata.newline = file_info.newline
        metadata.file_type = file_info.file_type
        metadata.modified = False
        self._set_disk_signature(metadata)
        self._refresh_tab_label(editor)
        if editor is self.editor:
            self._update_encoding_label()
            self._update_window_title()
        self._schedule_session_save()
        self.statusBar().showMessage(
            self.tr("Reloaded from disk: {path}").format(path=metadata.path)
        )

    def _check_external_changes(self) -> None:
        if not self.isVisible():
            return
        for editor, metadata in list(self._documents.items()):
            path = metadata.path
            if path is None or not path.is_file():
                continue
            try:
                stat = path.stat()
            except OSError:
                continue
            if (
                metadata.disk_mtime_ns == stat.st_mtime_ns
                and metadata.disk_size == stat.st_size
            ):
                continue
            reply = QMessageBox.question(
                self,
                self.tr("File changed on disk"),
                self.tr(
                    '"{name}" was modified by another program. Reload it?'
                ).format(name=path.name),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                self._reload_editor_from_disk(editor, confirm=False)
            else:
                metadata.disk_mtime_ns = stat.st_mtime_ns
                metadata.disk_size = stat.st_size
                metadata.modified = True
                self._refresh_tab_label(editor)
                self._schedule_session_save()

    def _update_encoding_label(self) -> None:
        """Show the current document's encoding and line-ending style."""
        if not hasattr(self, "encoding_label"):
            return
        metadata = self._documents.get(getattr(self, "editor", None))
        if metadata is None:
            text = self.tr("Encoding: N/A | Line endings: N/A")
        else:
            text = self.tr(
                "Encoding: {encoding} | Line endings: {newline}"
            ).format(
                encoding=metadata.encoding,
                newline=self._newline_label(metadata.newline),
            )
        self.encoding_label.setText(text)
        self.encoding_label.setToolTip(text)

    def _rebuild_recent_files_menu(self) -> None:
        """Rebuild the File > Open Recent menu from saved paths."""
        if not hasattr(self, "recent_menu"):
            return
        self.recent_menu.clear()
        recent_files = self.settings.recent_files()
        if not recent_files:
            action = self.recent_menu.addAction(self.tr("No recent files"))
            action.setEnabled(False)
            return
        show_full_path = self.settings.recent_show_full_path()
        for path in recent_files:
            action = QAction(
                str(path) if show_full_path else path.name,
                self,
            )
            action.setToolTip(str(path))
            action.triggered.connect(
                lambda checked=False, recent_path=path: self._open_recent_path(
                    recent_path
                )
            )
            self.recent_menu.addAction(action)
            if not show_full_path:
                path_action = QAction(
                    self.tr("Path: {path}").format(path=path),
                    self,
                )
                path_action.setEnabled(False)
                self.recent_menu.addAction(path_action)
        self.recent_menu.addSeparator()
        clear_action = QAction(self.tr("Clear recent files"), self)
        clear_action.triggered.connect(self._clear_recent_files)
        self.recent_menu.addAction(clear_action)

    def _clear_recent_files(self) -> None:
        self.settings.set_recent_files([])
        self.settings.sync()
        self._rebuild_recent_files_menu()

    def _open_recent_path(self, path: Path) -> None:
        if not path.is_file():
            QMessageBox.warning(
                self,
                self.tr("Open Recent"),
                self.tr("File not found: {path}").format(path=path),
            )
            self.settings.set_recent_files(
                recent for recent in self.settings.recent_files() if recent != path
            )
            self.settings.sync()
            self._rebuild_recent_files_menu()
            return
        self.load_path(path)

    def _show_zoom_message(self) -> None:
        self.statusBar().showMessage(
            self.tr("Zoom: {percent}%").format(percent=self._zoom_percent())
        )

    def _zoom_percent(self) -> int:
        return round(self.editor.zoom() * 100)

    def _font_size_label(self) -> str:
        return f"{self._editor_font.pointSizeF():g}"

    def _load_editor_font(self) -> QFont:
        fallback_font = default_editor_font()
        return make_editor_font(
            self.settings.editor_font_family(fallback_font.family()),
            self.settings.editor_font_size(fallback_font.pointSizeF()),
        )

    def _view_settings_for_editor(self, editor: PageEditor) -> DocumentViewSettings:
        editor_font = editor.editor_font()
        return DocumentViewSettings(
            zoom=editor.zoom(),
            font_family=editor_font.family(),
            font_size=editor_font.pointSizeF(),
            pages_per_row=editor.pages_per_row(),
        )

    def _persist_current_file_view_settings(self) -> None:
        self._persist_file_view_settings(self.current_document())

    def _persist_file_view_settings(self, metadata: DocumentTab) -> None:
        if metadata.path is None:
            return
        self.settings.set_file_view_settings(
            metadata.path,
            self._view_settings_for_editor(metadata.editor),
        )

    def _apply_file_view_settings(self, editor: PageEditor, path: Path) -> None:
        view_settings = self.settings.file_view_settings(path)
        self._apply_view_settings(editor, view_settings)

    def _apply_view_settings(
        self,
        editor: PageEditor,
        view_settings: DocumentViewSettings,
    ) -> None:
        if view_settings.font_family is not None or view_settings.font_size is not None:
            current_font = editor.editor_font()
            editor.set_editor_font(
                make_editor_font(
                    view_settings.font_family or current_font.family(),
                    (
                        view_settings.font_size
                        if view_settings.font_size is not None
                        else current_font.pointSizeF()
                    ),
                )
            )
        if view_settings.zoom is not None:
            editor.set_zoom(view_settings.zoom)
        if view_settings.pages_per_row is not None:
            editor.set_pages_per_row(view_settings.pages_per_row)

    def _apply_current_theme(self) -> None:
        app = QApplication.instance()
        if isinstance(app, QApplication):
            apply_theme(app, self.settings.theme())
        dark_mode = self._is_dark_theme()
        self._apply_tab_style()
        for editor in getattr(self, "_documents", {}):
            editor.set_dark_mode(dark_mode)

    def _theme_label(self, theme: str) -> str:
        labels = {
            THEME_SYSTEM: self.tr("System"),
            THEME_LIGHT: self.tr("Light"),
            THEME_DARK: self.tr("Dark"),
        }
        return labels.get(theme, labels[THEME_SYSTEM])

    def _language_label(self, language: str) -> str:
        labels = {
            DEFAULT_LANGUAGE: self.tr("System default"),
            "en": self.tr("English"),
            "es": self.tr("Spanish"),
        }
        return labels.get(language, language)

    def _page_view_label(self, pages_per_row: int) -> str:
        labels = {
            SINGLE_PAGE_VIEW_COLUMNS: self.tr("Single Page"),
            MULTIPLE_PAGE_VIEW_COLUMNS: self.tr("Multiple Pages"),
        }
        return labels.get(
            pages_per_row,
            self.tr("{count} pages per row").format(count=pages_per_row),
        )

    def _retranslate_ui(self) -> None:
        self.new_action.setText(self.tr("New"))
        self.open_action.setText(self.tr("Open..."))
        self.save_action.setText(self.tr("Save"))
        self.save_as_action.setText(self.tr("Save As..."))
        self.export_pdf_action.setText(self.tr("Export PDF..."))
        self.quit_action.setText(self.tr("Quit"))
        self.preferences_action.setText(self.tr("Preferences..."))
        self.reload_action.setText(self.tr("Reload from Disk"))
        self.save_copy_action.setText(self.tr("Save a Copy As..."))
        self.save_encoding_action.setText(self.tr("Save Encoding As..."))
        self.encoding_menu.setTitle(self.tr("Encoding"))
        self.encoding_convert_menu.setTitle(self.tr("Convert"))
        self.newline_convert_menu.setTitle(self.tr("Convert line endings"))
        self.undo_action.setText(self.tr("Undo"))
        self.redo_action.setText(self.tr("Redo"))
        self.cut_action.setText(self.tr("Cut"))
        self.copy_action.setText(self.tr("Copy"))
        self.paste_action.setText(self.tr("Paste"))
        self.select_all_action.setText(self.tr("Select All"))
        self.find_action.setText(self.tr("Find"))
        self.replace_action.setText(self.tr("Replace"))
        self.find_in_files_action.setText(
            self.tr("Find/Replace in Files...")
        )
        self.zoom_in_action.setText(self.tr("Zoom In"))
        self.zoom_out_action.setText(self.tr("Zoom Out"))
        self.reset_zoom_action.setText(self.tr("Actual Size"))
        self.fit_width_action.setText(self.tr("Fit Width"))
        self.fit_page_action.setText(self.tr("Fit Page"))
        self.single_page_view_action.setText(self.tr("Single Page"))
        self.multiple_page_view_action.setText(self.tr("Multiple Pages"))
        self.about_action.setText(
            self.tr("About {application_name}").format(application_name=APPLICATION_NAME)
        )
        self.system_theme_action.setText(self.tr("System"))
        self.light_theme_action.setText(self.tr("Light"))
        self.dark_theme_action.setText(self.tr("Dark"))

        for action, label in zip(
            self.encoding_actions,
            (
                "Convert to UTF-8",
                "Convert to UTF-8 with BOM",
                "Convert to UTF-16 LE",
                "Convert to UTF-16 BE",
                "Convert to ANSI (Windows-1252)",
                "Convert to ISO-8859-1",
            ),
        ):
            action.setText(self.tr(label))
        for action, label in zip(
            self.newline_actions,
            (
                "Convert to Unix LF",
                "Convert to Windows CRLF",
                "Convert to Mac CR",
            ),
        ):
            action.setText(self.tr(label))
        self.file_menu.setTitle(self.tr("File"))
        self.edit_menu.setTitle(self.tr("Edit"))
        self.options_menu.setTitle(self.tr("Options"))
        self.spell_language_menu.setTitle(self.tr("Spell checker language"))
        self.transpose_menu.setTitle(self.tr("Transpose"))
        self.view_menu.setTitle(self.tr("View"))
        self.page_view_menu.setTitle(self.tr("Page View"))
        self.zoom_menu.setTitle(self.tr("Zoom"))
        self.theme_menu.setTitle(self.tr("Theme"))
        self.help_menu.setTitle(self.tr("Help"))
        self.toolbar.setWindowTitle(self.tr("Main Toolbar"))
        self.zoom_label.setToolTip(self.tr("Current zoom"))
        self.font_family_combo.setToolTip(self.tr("Font family"))
        self.font_size_spin.setToolTip(self.tr("Font size"))
        self._refresh_toolbar_icons()
        self._retranslate_search_ui()
        self._sync_zoom_display()

        self.setWindowTitle(
            self._window_title(self.current_path.name if self.current_path is not None else None)
        )

    def _retranslate_search_ui(self) -> None:
        if not hasattr(self, "search_panel"):
            return
        self.find_label.setText(self.tr("Find:"))
        self.replace_label.setText(self.tr("Replace:"))
        self.replace_btn.setText(self.tr("Replace"))
        self.replace_all_btn.setText(self.tr("Replace All"))
        for button, tooltip in (
            (self.find_next_btn, self.tr("Next match")),
            (self.find_prev_btn, self.tr("Previous match")),
            (self.match_case_cb, self.tr("Match case")),
            (self.regex_cb, self.tr("Regular expressions")),
            (self.close_search_btn, self.tr("Close search")),
        ):
            button.setToolTip(tooltip)
            button.setAccessibleName(tooltip)

    def _window_title(self, document_name: str | None = None) -> str:
        if document_name:
            return self.tr("{application_name} - {name}").format(
                application_name=WINDOW_TITLE_NAME,
                name=document_name,
            )
        return self.tr("{application_name} - Untitled").format(
            application_name=WINDOW_TITLE_NAME
        )

    def _schedule_session_save(self) -> None:
        if self._session_suspended or self._restoring_session:
            return
        self._session_dirty = True
        self._session_timer.start()

    def _set_editor_text_without_session(self, text: str) -> None:
        self._set_tab_text_without_session(self.editor, text)
        self._session_dirty = False
        self._session_timer.stop()

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            return
        super().dragEnterEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        paths = [
            Path(url.toLocalFile())
            for url in event.mimeData().urls()
            if url.isLocalFile()
        ]
        if not paths:
            super().dropEvent(event)
            return
        for path in paths:
            if path.is_file():
                self.load_path(path)
        event.acceptProposedAction()

    def closeEvent(self, event) -> None:  # noqa: ANN001 - Qt override
        self.save_session()
        self.settings.save_main_window(self)
        super().closeEvent(event)
