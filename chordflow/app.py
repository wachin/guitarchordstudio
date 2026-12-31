"""Application entry point for ChordFlow."""

from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtCore import QCommandLineOption, QCommandLineParser
from PyQt6.QtWidgets import QApplication

from . import __version__
from .i18n import install_translations
from .main_window import TextScrollerApp
from .resources import app_icon


def build_application(argv=None) -> QApplication:
    """Create or reuse the ``QApplication`` and install the ChordFlow icon."""
    app = QApplication.instance()
    if app is None:
        app = QApplication(list(argv) if argv is not None else sys.argv)
    app.setApplicationName("ChordFlow")
    app.setApplicationVersion(__version__)
    app.setWindowIcon(app_icon())
    install_translations(app, "es")
    try:
        from pyqt6_linguistic_tools.qt import install_toolkit_translations

        install_toolkit_translations(app, "es")
    except ImportError:
        pass
    return app


def main(argv=None):
    app = build_application(argv)
    parser = QCommandLineParser()
    parser.setApplicationDescription("ChordFlow lyrics and chords reader/editor")
    parser.addHelpOption()
    parser.addVersionOption()
    parser.addPositionalArgument("files", "Text files to open", "[files...]")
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

    window = TextScrollerApp(
        restore_session=not parser.isSet("nosession"),
        startup_files=tuple(Path(value) for value in parser.positionalArguments()),
        readonly=parser.isSet("readonly"),
        start_line=_number("line"),
        start_column=_number("column"),
    )
    window.show()
    return app.exec()


__all__ = ["build_application", "main"]
