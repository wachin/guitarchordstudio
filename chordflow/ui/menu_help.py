"""Reusable menu row with a trailing help button."""

from __future__ import annotations

from collections.abc import Callable

from PyQt6.QtCore import QEvent, QSize, Qt
from PyQt6.QtGui import QAction, QKeySequence, QPalette
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMenu,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QToolButton,
    QWidget,
    QWidgetAction,
)


class MenuHelpRow(QWidget):
    """Display an action with its shortcut and a trailing question button."""

    def __init__(
        self,
        action: QAction,
        help_text: Callable[[], str],
        icon_provider: Callable[[bool], object],
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self._action = action
        self._help_text = help_text
        self._icon_provider = icon_provider

        self.action_button = QPushButton(self)
        self.action_button.setFlat(True)
        self.action_button.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )
        self.action_button.setStyleSheet(
            "QPushButton { border: 0; text-align: left; padding: 2px 4px; "
            "background: transparent; }"
            "QPushButton:hover { background: palette(highlight); "
            "color: palette(highlighted-text); }"
        )
        self.action_button.clicked.connect(self._trigger_action)

        self.shortcut_label = QLabel(self)
        self.shortcut_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        self.shortcut_label.setMinimumWidth(74)

        self.help_button = QToolButton(self)
        self.help_button.setAutoRaise(True)
        self.help_button.setFixedSize(24, 24)
        self.help_button.setIconSize(QSize(18, 18))
        self.help_button.setToolTip("Help")
        self.help_button.clicked.connect(self._show_help)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(18, 1, 6, 1)
        layout.setSpacing(4)
        layout.addWidget(self.action_button, 1)
        layout.addWidget(self.shortcut_label)
        layout.addWidget(self.help_button)
        self.sync()

    def sync(self) -> None:
        self.action_button.setText(self._action.text())
        self.action_button.setEnabled(self._action.isEnabled())
        self.shortcut_label.setText(
            self._action.shortcut().toString(QKeySequence.SequenceFormat.NativeText)
        )
        self._refresh_icon()

    def _refresh_icon(self) -> None:
        dark = self.palette().color(QPalette.ColorRole.Window).lightness() < 128
        self.help_button.setIcon(self._icon_provider(dark))

    def _trigger_action(self) -> None:
        menu = self.window()
        if isinstance(menu, QMenu):
            menu.close()
        self._action.trigger()

    def _show_help(self) -> None:
        menu = self.window()
        owner = self
        if isinstance(menu, QMenu):
            parent = menu.parentWidget()
            if parent is not None:
                owner = parent.window()
            menu.close()
        QMessageBox.information(owner, self._action.text(), self._help_text())

    def showEvent(self, event) -> None:  # noqa: ANN001 - Qt override
        self.sync()
        super().showEvent(event)

    def changeEvent(self, event) -> None:  # noqa: ANN001 - Qt override
        if event.type() == QEvent.Type.PaletteChange:
            self._refresh_icon()
        super().changeEvent(event)


def add_help_menu_action(
    menu: QMenu,
    action: QAction,
    help_text: Callable[[], str],
    icon_provider: Callable[[bool], object],
) -> MenuHelpRow:
    row = MenuHelpRow(action, help_text, icon_provider, menu)
    widget_action = QWidgetAction(menu)
    widget_action.setDefaultWidget(row)
    menu.addAction(widget_action)
    return row
