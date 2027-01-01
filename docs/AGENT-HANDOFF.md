# GuitarChordStudio Development Handoff

This is the current implementation handoff for the GuitarChordStudio suite:
**ChordFlow**, **ChordPages** and the shared **PyQt6 Linguistic Tools**
toolkit. Read it with `ROADMAP.md` and
`ROADMAP—PyQt6_Linguistic_Tools.md`.

Both desktop applications are complete for the project owner's current scope.
The two roadmap files now record completed scope and contain no unchecked
tasks; there is no pending feature objective for either application. This
handoff records what exists, how it is verified, and the boundaries that are
intentionally outside the finished product.

## Current snapshot

| Component | Version | Current state |
|---|---|---|
| ChordFlow | 0.2.0 | Complete; headless test suite: 208 tests |
| ChordPages | 0.2.0 | Complete; headless test suite: 241 tests |
| PyQt6 Linguistic Tools | 1.1.0 | Stable shared submodule; fast suite: 328 passed, 12 skipped, 50 deselected; mypy clean in 39 source files |
| Debian package | 0.2.0-1 | Builds and installs both applications and the shared toolkit |

The application test suites total **449 tests**. The last full run passed all
449. The Debian package is the only installer artifact maintained in this
checkout; no Windows or macOS installer project is present.

## ChordFlow — 0.2.0

ChordFlow is the single-scroll, tabbed editor for lyrics and chords.

- Plain-text `.txt` editing with drag and drop, undo/redo, clipboard actions,
  selection, configurable monospaced font, and persisted window geometry
  (690×583 default, clamped to the available screen).
- Autoscroll for rehearsals with adjustable speed, pause/resume
  (`Ctrl+Space`), and persisted speed settings.
- Chord transposition by semitones with sharps/flats selection.
- Compact Find/Replace bar (`Ctrl+F`/`Ctrl+R`) and Find/Replace in Files
  (`Ctrl+Shift+F`) with case, whole-word and regular-expression options.
- The full 13-action Ksnip-style tab context menu plus **Pin tab/Unpin tab**
  and **Close all unchanged**.
- Automatic session restore, encoding/line-ending detection and conversion,
  Save Encoding As, Save a Copy As, Reload from Disk, external-change
  detection, recent files, and command-line options.
- Spell checking, suggestions, personal/ignored words, thesaurus lookup and
  the shared Dictionary Download Manager through the linguistic toolkit.
- System/light/dark themes, a compact theme-aware tab bar, a two-column About
  dialog with credits and clickable links, Spanish/English UI, and contextual
  “?” help actions in the File menu.
- Test suite: **208 tests**.

One structural detail is intentional and should be known: `chordflow/spellcheck.py`
still contains its older fallback path (ctypes Hunspell on Linux/macOS and a
pure-Python `.dic` reader on Windows) for the case where the toolkit cannot be
imported. Normal ChordFlow operation uses the toolkit; the fallback is
duplicate legacy code, not a second primary spelling engine.

## ChordPages — 0.2.0

ChordPages is the page-oriented WYSIWYG editor for chord sheets.

- Real pages with background, border and shadow; one, two or three pages per
  row; continuous vertical scroll; landscape/portrait; A4, Letter, Legal and
  custom page sizes.
- Configurable margins in millimetres with presets, zoom (in/out, 100%, fit to
  width/page), font scaling with zoom, automatic reflow, and cursor/selection
  positioning through `QTextLayout`.
- Multi-page editing with correct copy/cut/select-all behavior across the whole
  document, undo/redo, and PDF export.
- ChordPro parsing/rendering support, semantic song sections, lyric-syllable
  data, structured page/column layout, manual page and column breaks, and a
  `.mchord` document model. The document and songbook layers have their own
  formatting, layout, snapshot and backup support.
- Automatic backups before overwriting existing files, version snapshots for
  restorable document/songbook history, and automatic session restore with
  dirty/untitled backups and no recovery confirmation dialog.
- Compact Find/Replace bars that search across pages, Find/Replace in Files
  with recursive search, and the full 13-action tab context menu plus Pin and
  Close All Unchanged.
- Encoding/line-ending handling, Save Encoding As, Save a Copy As, Reload from
  Disk, external-change detection, configurable recent files, CLI options,
  system/light/dark themes, preferences with live language switching, and
  contextual File-menu help.
- Spanish/English UI, custom toolbar/context SVG icons, an About dialog with
  credits and clickable links, and a 140% default zoom with centered pages.
- Test suite: **241 tests**.

ChordPages uses the linguistic toolkit as its only spelling path. Its old
ChordFlow spell-checking fallback was removed; if the toolkit is unavailable,
ChordPages reports that instead of silently switching engines.

## Shared behavior in both applications

- **Automatic sessions:** open tabs, active tab, pin state, encoding, line
  endings, dirty/untitled backups, disk signature and current index survive a
  restart. Backups are scheduled with a seven-second single-shot timer after
  edits and flushed when the window closes; the current implementation is
  debounced rather than a fixed periodic loop. Closing the window does not ask
  a generic “save changes?” question because the session is the safety net.
- **External changes:** files are polled with `mtime_ns` + size; an external
  change prompts for reload, with a stronger warning when the document is
  dirty. Manual **Reload from Disk** prompts only when the current tab is
  dirty.
- **Files:** encoding/EOL detection, Unicode BOM handling, Save Encoding As,
  line-ending conversion, Save a Copy As (does not change the current path),
  configurable recent files, pin/close-unchanged actions and the full
  Ksnip/Notepad++-inspired tab menu.
- **Command line:** `--nosession`, `--readonly`, `--line N`, `--column N`,
  positional startup files, `--help` and `--version`, parsed with
  `QCommandLineParser`. The option syntax is identical in both programs.
- **Linguistic integration:** the shared `LinguisticService`, Spylls spelling,
  PyThes thesaurus, personal/ignored words, thesaurus dialog, editor
  decoration, the 57-entry dictionary catalog and the verified Dictionary
  Download Manager. Linux uses system dictionaries; Windows/macOS use managed
  dictionaries and the download manager.
- **Interface and credits:** Spanish/English Qt Linguist catalogs in
  `translations/`, File-menu “?” help actions, text-only clipboard publishing,
  About dialogs, and README credits for Ksnip v0.5.0, Notepad++ v8.9.9.1 and
  Kate/KTextEditor 26.12.0. The About dialogs link each program's release.
- **Documentation:** reference-only Ksnip and Notepad++ implementation guides
  live under `docs/reference/`; they are intentionally excluded from the
  application packages. The README is included in the Debian package as
  documentation.

## Linguistic toolkit

`libs/pyqt6-linguistic-tools` is a separate Git submodule at version **1.1.0**.
Its nested engine forks are Spylls and PyThes, both on `master`. The toolkit is
a stable, portable, pure-Python implementation with an optional PyQt6 layer.

Implemented capabilities include:

- lazy Spylls and PyThes backends behind engine-neutral interfaces;
- Linux system dictionary discovery, managed/user dictionary providers, atomic
  imports, validation and compatibility reports;
- personal dictionaries, transactional backup/restore, ignored-word scopes,
  Unicode/UTF-16 tokenization and a host token-filter hook;
- a fault-isolating `LinguisticService` with bounded backend/result caches;
- `LinguisticTextEditDecorator` support for `QTextEdit`/`QPlainTextEdit`,
  highlighting, asynchronous checking, context menus, language selection, the
  thesaurus widget/dialog and the Dictionary Download Manager;
- a 57-entry dictionary catalog with size and SHA-256 validation, verified
  HTTPS downloads, and package-owned Spanish/English toolkit translations;
- manually dispatched GitHub Actions for Linux/Windows/macOS fast tests,
  typing, Linux system-dictionary smoke tests and corpus tests.

The toolkit's repository-only implementation reference is
`libs/pyqt6-linguistic-tools/README.md` and its docs. Its current roadmap has
no pending entries. The current fast verification is:

```text
328 passed, 12 skipped, 50 deselected
mypy: clean in 39 source files
```

## Packaging and repository hygiene

- The Debian package version is **0.2.0-1**, produced from the repository root
  with `dpkg-buildpackage -us -uc -b`. It installs:
  - `/usr/bin/chordflow` and `/usr/bin/chordpages`;
  - both applications and the shared linguistic toolkit;
  - the root `translations/` catalogs;
  - hicolor icons, `.desktop` entries, AppStream metadata and `text/plain`
    file associations;
  - the README at `/usr/share/doc/chordflow/README.md.gz`.
- The package uses system `hunspell` and `mythes` dictionary packages on Linux.
  Spanish and English dictionary packages are declared as dependencies; other
  languages remain user-selectable. No dictionaries are bundled in the `.deb`.
- The active bundled source corpus for development/local fallback is
  `resources/dicts/`. It is not installed by the Debian package.
- `guitarchordstudio_paths.py` is required by both applications and the tests
  and is installed with the package.
- The repository cleanup removed `resources/hunspell/libhunspell.dll`, the
  duplicate top-level `dicts/` copy and the obsolete top-level `tools/`
  dictionary-packaging workflow. Do not restore those legacy paths.
- The third-party Hunspell/MyThes/Sonnet study sources are not part of this
  checkout. Only the toolkit, Spylls and PyThes submodules remain; the
  architecture/study notes are retained in the toolkit docs.
- The reference guides are not included in either the Debian package or the
  Python distributions.

## Verification commands

From the repository root:

```bash
QT_QPA_PLATFORM=offscreen QT_STYLE_OVERRIDE=Fusion \
  python3 -m pytest -q chordflow/tests chordpages/tests
```

Current result: **449 passed** (208 ChordFlow tests and 241 ChordPages tests).

From the toolkit:

```bash
cd libs/pyqt6-linguistic-tools
QT_QPA_PLATFORM=offscreen QT_STYLE_OVERRIDE=Fusion \
  python3 -m pytest -q -m 'not corpus and not platform'
python3 -m mypy
```

Current result: **328 passed, 12 skipped, 50 deselected**, and
**no mypy issues in 39 source files**. Corpus tests need an external dictionary
corpus; platform tests exercise installed system dictionaries and are kept
separate from the fast suite.

Package rebuild:

```bash
debian/rules clean
dpkg-buildpackage -us -uc -b
```

The resulting package is expected in the repository's parent directory. Do not
commit the produced `.deb` or generated `debian/*.debhelper` files.

## Known boundaries

These are outside the finished scope or are verification limits; they are not
missing functionality for ChordFlow or ChordPages.

- The full 449-test application suite and the `.deb` build are verified on
  Linux. Manual installed-package testing on Windows and macOS is not recorded;
  the toolkit workflow includes manually dispatched fast-test jobs for Windows
  and macOS. The current application tests are headless, and a separate manual
  GUI regression pass is not tracked here.
- Automatic language detection and native Hunspell/MyThes backends are not
  implemented. They were optional future phases and were removed from the
  roadmaps.
- The command-line options are implemented in both applications, but there is
  still no dedicated CLI test file. The test counts above do not include manual
  CLI smoke checks.
- GitHub Actions are intentionally manual-only. No automated release gate,
  branch protection or scheduled workflow is configured here.
- ChordFlow retains its legacy spelling fallback for environments where the
  toolkit import fails. Normal use goes through the toolkit; removing the
  fallback is optional cleanup, not a feature requirement.
- No Windows or macOS installer project exists in this checkout. Running from
  source on those platforms is documented, and the toolkit supports them, but
  this repository currently produces only the Debian package.

## Files to understand first

- `README.md` and `ROADMAP.md`: user-facing description and completed feature
  record for ChordFlow and ChordPages.
- `ROADMAP—PyQt6_Linguistic_Tools.md`: completed toolkit scope.
- `chordflow/main_window.py`, `chordflow/session.py` and
  `chordflow/file_operations.py`: ChordFlow UI, sessions and file behavior.
- `chordflow/spellcheck.py`: the legacy fallback path noted above.
- `chordpages/main_window.py`, `chordpages/session.py` and
  `chordpages/document/`: ChordPages UI, sessions and document/page model.
- `chordpages/backup.py`, `chordpages/snapshot.py`: overwrite backups and
  version snapshots.
- `guitarchordstudio_paths.py`: shared config/data directory policy.
- `libs/pyqt6-linguistic-tools/README.md` and
  `libs/pyqt6-linguistic-tools/src/pyqt6_linguistic_tools/`: toolkit scope,
  public API and implementation.
- `libs/pyqt6-linguistic-tools/docs/testing.md` and
  `libs/pyqt6-linguistic-tools/docs/platform-testing.md`: toolkit test layers
  and platform verification policy.
- `docs/reference/`: repository-only Ksnip and Notepad++ agent guides.
- `debian/`: Debian packaging, documentation installation and dependencies.
- `chordflow/tests/` and `chordpages/tests/`: current headless regression
  suites; `chordflow/tests/test_packaging_metadata.py` includes the Debian and
  reference-document exclusion checks.

## Repository and commit discipline

- The top-level repository is on `main`; the toolkit submodule is at its
  `v1.1.0` commit, with Spylls and PyThes on `master`.
- Verify the live state before editing:

```bash
git status --short
git submodule status --recursive
git -C libs/pyqt6-linguistic-tools status --short
git -C libs/pyqt6-linguistic-tools/libs/spylls status --short
git -C libs/pyqt6-linguistic-tools/libs/pythes status --short
```

- Commit and push from the deepest changed repository outward: Spylls/PyThes
  (when their code changes), then the toolkit, then GuitarChordStudio. Never
  force-reset a dirty submodule or include unrelated user work.
- Keep GitHub Actions manual-only. Do not restore push, pull-request, tag or
  scheduled triggers.
- Do not restore the removed top-level `dicts/`, `tools/` or
  `resources/hunspell/libhunspell.dll`; do not add the third-party study
  sources back as submodules.
- Keep `docs/reference/` out of application packages. The current packaging
  test enforces that policy.
- Update the counts and feature statements in this handoff when application
  code, tests or packaging change. The numbers above describe the current
  checked-out state, not a permanent guarantee.
