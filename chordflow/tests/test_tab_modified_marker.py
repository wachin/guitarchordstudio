"""ChordFlow unsaved-change marker in tab labels."""

from __future__ import annotations

from PyQt6.QtGui import QTextCursor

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
    return main_window_module.TextScrollerApp(
        session_manager=SessionManager(tmp_path / "session")
    )


def test_untitled_tab_shows_star_while_modified(qtbot, monkeypatch, tmp_path):
    window = _window(monkeypatch, tmp_path)
    qtbot.addWidget(window)
    window.add_new_tab(content="")
    index = window.tab_widget.currentIndex()
    widget = window.tab_widget.widget(index)

    assert window.tab_widget.tabText(index) == "Nuevo archivo"
    widget.insertPlainText("letra")
    assert window.tab_widget.tabText(index) == "*Nuevo archivo"
    widget.document().setModified(False)
    assert window.tab_widget.tabText(index) == "Nuevo archivo"


def test_file_tab_star_clears_after_saving(qtbot, monkeypatch, tmp_path):
    path = tmp_path / "song.txt"
    path.write_text("letra", encoding="utf-8")
    window = _window(monkeypatch, tmp_path)
    qtbot.addWidget(window)
    window.add_new_tab(
        file_name=path.name,
        content="letra",
        file_path=str(path),
    )
    index = window.tab_widget.currentIndex()
    widget = window.tab_widget.widget(index)

    assert window.tab_widget.tabText(index) == "song.txt"
    widget.moveCursor(QTextCursor.MoveOperation.End)
    widget.insertPlainText(" nueva")
    assert window.tab_widget.tabText(index) == "*song.txt"

    assert window.save_file()
    assert path.read_text(encoding="utf-8") == "letra nueva"
    assert window.tab_widget.tabText(index) == "song.txt"

    window._pinned_widgets.add(widget)
    window._set_tab_label(index, path.name)
    widget.insertPlainText("!")
    assert window.tab_widget.tabText(index) == "*📌 song.txt"
