"""Application bootstrap for ChordPages."""

from __future__ import annotations

import sys
from pathlib import Path
from collections.abc import Sequence

from PyQt6.QtCore import QCommandLineOption, QCommandLineParser
from PyQt6.QtWidgets import QApplication

from chordpages import __version__
from chordpages.i18n import install_translations
from chordpages.main_window import MainWindow
from chordpages.resources import app_icon
from chordpages.settings import APPLICATION_NAME, ORGANIZATION_NAME, SettingsManager
from chordpages.theme import apply_theme


def build_application(
    argv: Sequence[str] | None = None,
    settings: SettingsManager | None = None,
) -> QApplication:
    """Create or reuse the QApplication instance."""
    app = QApplication.instance()
    if app is None:
        app = QApplication(list(argv) if argv is not None else sys.argv)

    app.setApplicationName(APPLICATION_NAME)
    app.setOrganizationName(ORGANIZATION_NAME)
    app.setApplicationVersion(__version__)
    app.setWindowIcon(app_icon())
    settings_manager = settings or SettingsManager()
    install_translations(app, settings_manager.language())
    try:
        from pyqt6_linguistic_tools.qt import install_toolkit_translations

        install_toolkit_translations(app, settings_manager.language())
    except ImportError:
        pass
    apply_theme(app, settings_manager.theme())
    return app


def main(argv: Sequence[str] | None = None) -> int:
    """Start the ChordPages GUI application."""
    app = build_application(argv)
    parser = QCommandLineParser()
    parser.setApplicationDescription("ChordPages WYSIWYG chord sheet editor")
    parser.addHelpOption()
    parser.addVersionOption()
    parser.addPositionalArgument("files", "Documents to open", "[files...]")
    parser.addOption(QCommandLineOption("nosession", "Do not restore or save the session"))
    parser.addOption(QCommandLineOption("readonly", "Open documents read-only"))
    parser.addOption(QCommandLineOption("line", "Go to this line", "line"))
    parser.addOption(QCommandLineOption("column", "Go to this column", "column"))
    parser.process(app)

    def _number(option: str) -> int | None:
        value = parser.value(option).strip()
        if not value:
            return None
        try:
            return max(1, int(value))
        except ValueError:
            return None

    window = MainWindow(
        settings=SettingsManager(),
        restore_session=not parser.isSet("nosession"),
        startup_files=tuple(Path(value) for value in parser.positionalArguments()),
        readonly=parser.isSet("readonly"),
        start_line=_number("line"),
        start_column=_number("column"),
    )
    window.show()
    return app.exec()
