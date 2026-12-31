"""ChordFlow window size and position persistence."""

from __future__ import annotations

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


def test_default_window_size_and_geometry_round_trip(qtbot, monkeypatch, tmp_path):
    monkeypatch.setattr(main_window_module, "ConfigManager", _MemoryConfig)
    session = SessionManager(tmp_path / "session")

    first = main_window_module.TextScrollerApp(session_manager=session)
    qtbot.addWidget(first)
    assert first.width() == 690
    assert first.height() == 583

    first.resize(640, 420)
    first.move(40, 50)
    first._save_window_geometry()
    saved = dict(first.config)

    class RestoredConfig(_MemoryConfig):
        def __init__(self, *_args, **_kwargs):
            self.values = dict(saved)

    monkeypatch.setattr(main_window_module, "ConfigManager", RestoredConfig)
    second = main_window_module.TextScrollerApp(session_manager=session)
    qtbot.addWidget(second)

    assert second.width() == 640
    assert second.height() == 420
