"""Application resources for ChordFlow."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PyQt6.QtCore import QByteArray, Qt
from PyQt6.QtGui import QIcon, QPainter, QPixmap

try:
    from PyQt6.QtSvg import QSvgRenderer
except ImportError:  # pragma: no cover - minimal Qt installations
    QSvgRenderer = None  # type: ignore[assignment,misc]


ASSETS_PATH = Path(__file__).with_name("assets")
APP_ICON_PATH = ASSETS_PATH / "chordflow.svg"
TOOLBAR_ICON_PATH = ASSETS_PATH / "toolbar"
TOOLBAR_ICON_COLORS = {False: "#3c4043", True: "#e8eaed"}
TOOLBAR_ICON_SIZES = (14, 16, 18, 20, 22, 24, 28, 30, 34, 36, 48, 64)


def app_icon() -> QIcon:
    """Return the ChordFlow application icon."""
    return QIcon(str(APP_ICON_PATH))


@lru_cache(maxsize=None)
def toolbar_icon(name: str, dark: bool = False) -> QIcon:
    """Return a tinted toolbar/context-menu icon owned by ChordFlow."""
    if QSvgRenderer is None:
        return QIcon()
    path = TOOLBAR_ICON_PATH / f"{name}.svg"
    if not path.is_file():
        return QIcon()
    color = TOOLBAR_ICON_COLORS[bool(dark)]
    svg = path.read_text(encoding="utf-8").replace("currentColor", color)
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    if not renderer.isValid():
        return QIcon()
    icon = QIcon()
    for size in TOOLBAR_ICON_SIZES:
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        try:
            renderer.render(painter)
        finally:
            painter.end()
        icon.addPixmap(pixmap)
    return icon


__all__ = [
    "APP_ICON_PATH",
    "TOOLBAR_ICON_PATH",
    "app_icon",
    "toolbar_icon",
]
