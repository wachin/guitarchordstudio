# Changelog

All notable changes to GuitarChordStudio are documented in this file.

## [Unreleased]

### Added

- ChordPages now has the same compact, custom-icon find and replace bar as
  ChordFlow. It searches across pages, supports match case and regular
  expressions, wraps navigation, highlights matches, and includes Replace and
  Replace All with translated labels.
- ChordFlow tabs now show an asterisk when the document has unsaved changes,
  matching the ChordPages marker.
- ChordPages now includes Find/Replace in Files (`Ctrl+Shift+F`) with recursive
  search, case, whole-word and regular-expression options, replace across
  files, and double-click navigation to each match.
- Debian packaging now installs both applications, their shared linguistic
  toolkit, translations, hicolor icons, AppStream metadata and desktop entries
  that register `.txt` files for opening from the file manager. Linux packages
  use system `hunspell` and `mythes` dictionaries instead of bundling them and
  include the Spanish and English dictionary packages by default.

### Changed

- ChordPages now opens Find with `Ctrl+F` and Find and Replace with `Ctrl+R`;
  Reload from Disk moved to `Ctrl+Shift+R`.
- Expanded third-party credits in the README and About dialogs for the
  Ksnip v0.5.0 PyQt6 tab context menu, the Notepad++ v8.9.9.1
  session/file/tab/CLI features, and the Kate v26.12.0 / KTextEditor
  search-bar and Linux metadata inspiration.
- Added the Ksnip tab-context-menu guide under `docs/reference/ksnip/` as
  repository-only reference documentation, excluded from application packages.
- Added the Notepad++ v8.9.9.1 feature adaptation guide under
  `docs/reference/notepad-plus-plus/` as repository-only reference
  documentation, also excluded from application packages.
- Removed the unused native Hunspell Windows DLL, the duplicate top-level
  `dicts/` corpus and the broken top-level dictionary packaging script;
  `resources/dicts/` remains the active bundled dictionary corpus.

## [0.2.0] - 2026-12-31

### Added

- Automatic Notepad++-style session restore now works in both ChordPages and
  ChordFlow. Clean saved files reopen from disk, while modified and untitled
  tabs are restored from automatic snapshots taken every 7 seconds and on
  close; no recovery dialog is shown.
- Reload from Disk, periodic detection of files changed by other programs, and
  prompts before discarding local edits.
- Encoding and line-ending conversion, Save Encoding As in ChordPages, and
  Save a Copy As in both editors.
- Pinned tabs, Close all unchanged, configurable recent-file limits, and an
  option to show full paths in recent-file menus.
- Command-line options for opening files, read-only mode, cursor position, and
  disabling session restore, plus `--help` and `--version`.
- Contextual File-menu help in both editors: a “?” button at the right of the
  Save, Save As, Save Encoding As, Reload from Disk, and Save a Copy As rows,
  with examples and translated popups.
- A compact Kate-style find and replace bar in ChordFlow with custom SVG icons
  for previous, next, match case, regular expressions, and close.
- ChordFlow window geometry persistence with a 690×583 default client size
  matching the reference capture.

### Changed

- ChordFlow now opens Find with `Ctrl+F` and Find and Replace with `Ctrl+R`;
  Reload from Disk moved to `Ctrl+Shift+R`.
- ChordFlow uses “Sustituir” throughout the search and replace interface and
  the Edit menu, matching Kate's terminology.
- ChordFlow tabs now share ChordPages' compact, theme-aware appearance,
  including the active-tab highlight and accent underline.
- The ChordFlow find and replace bars are compact and placed directly below
  the editor, keeping the window at five rows with both bars open, including
  the tab bar, scroll controls, and encoding line.

### Fixed

- Clean ChordPages tabs no longer become dirty when the spell checker
  rehighlights text.
- ChordFlow search now wraps in both directions, handles case-insensitive
  regular expressions, replaces only a matching selection, and makes Replace
  All undoable as a single operation.
- Removed the transient theme-change message that added an unwanted extra row
  at the bottom of ChordFlow.

## [0.1.0] - 2026-12-31

- Initial public release of ChordFlow and ChordPages, the shared
  `pyqt6-linguistic-tools` spelling and thesaurus integration, English and
  Spanish Qt Linguist catalogs, native tab context menus, plain-text clipboard
  support for chord alignment, and cross-platform user-data locations.

[Unreleased]: https://github.com/wachin/guitarchordstudio/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/wachin/guitarchordstudio/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/wachin/guitarchordstudio/releases/tag/v0.1.0
