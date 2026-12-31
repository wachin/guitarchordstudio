# Repository reference guides

This folder contains reference material kept in the source repository for
consultation. It is not application runtime data and must not be included in
Linux, Windows, or macOS packages or installers.

## Ksnip tab context menu

[AI_AGENT_GUIDE_tab_context_menu.md](ksnip/AI_AGENT_GUIDE_tab_context_menu.md)
describes the 13-action tab context menu from the PyQt6 port of
[Ksnip v0.5.0](https://github.com/wachin/ksnip/releases/tag/v0.5.0) and how to
adapt the pattern to other PyQt6 `QTabWidget` applications.

## Notepad++ session, file, tab and command-line features

[AI_AGENT_GUIDE_notepadpp_features.md](notepad-plus-plus/AI_AGENT_GUIDE_notepadpp_features.md)
describes the session backups, external-change reload, encoding/line-ending
handling, Save a Copy As, pin/close-unchanged actions, recent files and
command-line options adapted from
[Notepad++ v8.9.9.1](https://github.com/notepad-plus-plus/notepad-plus-plus/releases/tag/v8.9.9.1).
It maps each behavior to Notepad++ source and provides independent PyQt6
implementation patterns.

Both applications use these documents as design reference only. They do not
load or bundle them at runtime.
