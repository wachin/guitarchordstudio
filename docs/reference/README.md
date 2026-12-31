# Repository reference guides

This folder contains reference material kept in the source repository for
consultation. It is not application runtime data and must not be included in
Linux, Windows, or macOS packages or installers.

## Ksnip tab context menu

[AI_AGENT_GUIDE_tab_context_menu.md](ksnip/AI_AGENT_GUIDE_tab_context_menu.md)
describes the 13-action tab context menu from the PyQt6 port of
[Ksnip v0.5.0](https://github.com/wachin/ksnip/releases/tag/v0.5.0) and how to
adapt the pattern to other PyQt6 `QTabWidget` applications.

Both applications use this guide as design reference only. They do not load or
bundle it at runtime.
