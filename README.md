<p align="center">
  <h1 align="center">GuitarChordStudio</h1>
  <p align="center">
    A suite of guitar chord editing applications for musicians, singers and songwriters
  </p>
</p>

<p align="center">
  <a href="LICENSE">
    <img src="https://img.shields.io/badge/License-GPL%20v3-blue.svg?style=flat-square" alt="License: GPL v3">
  </a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/Platform-Linux%20%7C%20Windows%20%7C%20macOS-9cf?style=flat-square" alt="Platform">
  <img src="https://img.shields.io/badge/GUI-PyQt6-41CD52?style=flat-square&logo=qt&logoColor=white" alt="PyQt6">
  <img src="https://img.shields.io/badge/Code%20Style-PEP%208-ff69b4?style=flat-square" alt="PEP 8">
</p>

---

# Overview

This repository is organized as a suite of applications for working with guitar
chord lyrics, similar to how WPS Office bundles multiple tools. It currently
includes:

| Application | Description |
|---|---|
| **chordflow** | Single-page lyrics and chords editor with autoscroll for rehearsals and performances |
| **chordpages** | Page-oriented WYSIWYG editor with multi-page layout, configurable margins, and print-ready output |


## Quick Start

```bash
# Run chordflow
python3 -m chordflow

# Run chordpages
python3 -m chordpages
```

After installing the Python package, the same commands work as system-wide
launchers:

```bash
chordflow
chordpages
```

---

## Table of Contents

- [ChordFlow — Autoscroll Editor](#chordflow-application)
- [ChordPages — WYSIWYG Page Editor](#chordpages-application)
- [Development Dependencies](#development-dependencies)
- [Roadmap](#roadmap)
- [License](#license)

---

# ChordFlow Application

A tabbed text editor for guitarists, singers and musicians who work with song
lyrics and chords in plain text files. Open songs, transpose chords, scroll
automatically during practice, search across multiple files, and look up
synonyms using system Mythes dictionaries.

Designed for **Debian 12**, **MX Linux 23**, **antiX 23** and derivative
distributions.

## Features

- Tabbed text editor with drag-and-drop support
- Remembers window position/size; default window size matches the reference capture (690×583)
- Automatic encoding and line-ending detection
- Chord transposition by semitones (sharps/flats toggle)
- Autoscroll with adjustable speed for hands-free rehearsals
- Search and replace within a document or across multiple files
- Compact Kate-style find/replace bar (`Ctrl+F` and `Ctrl+R`) with custom
  previous, next, match-case, regular-expression and close icons
- Thesaurus integration via system Mythes dictionaries
- Spell-checking with red underline via system Hunspell dictionaries
- Customizable monospaced font
- Save with encoding selection (UTF-8, UTF-16, ANSI, ISO-8859-1, etc.)
- Recent files list with timestamps, configurable limit and full-path option
- Automatic session restore for clean, modified and untitled tabs
- Reload from disk and detection of files changed by other programs
- Encoding and line-ending conversion
- Save a Copy As without changing the current file
- Contextual “?” buttons in the File menu, with examples, for Save, Save As,
  Save Encoding As, Reload from Disk and Save a Copy As
- Pinned tabs and close-all-unchanged actions
- Command-line options for opening files, read-only mode and cursor position
- Undo/redo support

## Installing Dependencies

Clone the repository:

```bash
git clone https://github.com/wachin/guitarchordstudio
git submodule update --init --recursive
```

On Debian 12, MX Linux 23, antiX 23 and derivatives:

```bash
sudo apt-get update
sudo apt-get install python3 python3-pyqt6 python3-chardet \
    qt6-translations-l10n fonts-noto-mono \
    hunspell-es hunspell-en-us \
    mythes mythes-en-us mythes-es
```

### Spell-checking dictionaries (Hunspell)

The following dictionaries are available in Debian and Ubuntu. Install one or
more of them to enable spell-checking (red underline on misspelled words):

|           Package           |              Language               |
| --------------------------- | ----------------------------------- |
| `hunspell-af`               | Afrikaans                           |
| `hunspell-an`               | Aragonese                           |
| `hunspell-ar`               | Arabic                              |
| `hunspell-be`               | Belarusian                          |
| `hunspell-bg`               | Bulgarian                           |
| `hunspell-bn`               | Bengali                             |
| `hunspell-bo`               | Classical Tibetan                   |
| `hunspell-br`               | Breton                              |
| `hunspell-bs`               | Bosnian                             |
| `hunspell-ca`               | Catalan                             |
| `hunspell-cs`               | Czech                               |
| `hunspell-da`               | Danish                              |
| `hunspell-de-at`            | German (Austria)                    |
| `hunspell-de-at-frami`      | German (Austria, frami variant)     |
| `hunspell-de-ch`            | German (Switzerland)                |
| `hunspell-de-ch-frami`      | German (Switzerland, frami variant) |
| `hunspell-de-de`            | German (Germany)                    |
| `hunspell-de-de-frami`      | German (Germany, frami variant)     |
| `hunspell-de-med`           | German (medical)                    |
| `hunspell-dz`               | Dzongkha                            |
| `hunspell-el`               | Modern Greek                        |
| `hunspell-en-au`            | English (Australia)                 |
| `hunspell-en-ca`            | English (Canada)                    |
| `hunspell-en-gb`            | English (United Kingdom)            |
| `hunspell-en-med`           | English (medical)                   |
| `hunspell-en-us`            | English (United States)             |
| `hunspell-en-za`            | English (South Africa)              |
| `hunspell-eo`               | Esperanto                           |
| `hunspell-es`               | Spanish                             |
| `hunspell-eu`               | Basque                              |
| `hunspell-fr`               | French                              |
| `hunspell-fr-classical`     | French (classical)                  |
| `hunspell-fr-comprehensive` | French (comprehensive)              |
| `hunspell-fr-revised`       | French (revised)                    |
| `hunspell-gd`               | Scottish Gaelic                     |
| `hunspell-gl`               | Galician                            |
| `hunspell-gu`               | Gujarati                            |
| `hunspell-gug`              | Guarani                             |
| `hunspell-he`               | Hebrew                              |
| `hunspell-hi`               | Hindi                               |
| `hunspell-hr`               | Croatian                            |
| `hunspell-hu`               | Hungarian                           |
| `hunspell-id`               | Indonesian                          |
| `hunspell-is`               | Icelandic                           |
| `hunspell-it`               | Italian                             |
| `hunspell-kk`               | Kazakh                              |
| `hunspell-kmr`              | Kurdish Kurmanji                    |
| `hunspell-ko`               | Korean                              |
| `hunspell-lo`               | Lao                                 |
| `hunspell-lt`               | Lithuanian                          |
| `hunspell-lv`               | Latvian                             |
| `hunspell-ml`               | Malayalam                           |
| `hunspell-mn`               | Mongolian                           |
| `hunspell-ne`               | Nepali                              |
| `hunspell-nl`               | Dutch                               |
| `hunspell-no`               | Norwegian                           |
| `hunspell-oc`               | Occitan                             |
| `hunspell-pl`               | Polish                              |
| `hunspell-pt-br`            | Portuguese (Brazil)                 |
| `hunspell-pt-pt`            | Portuguese (Portugal)               |
| `hunspell-ro`               | Romanian                            |
| `hunspell-ru`               | Russian                             |
| `hunspell-si`               | Sinhalese                           |
| `hunspell-sk`               | Slovak                              |
| `hunspell-sl`               | Slovenian                           |
| `hunspell-sr`               | Serbian                             |
| `hunspell-sv`               | Swedish                             |
| `hunspell-sw`               | Swahili                             |
| `hunspell-te`               | Telugu                              |
| `hunspell-th`               | Thai                                |
| `hunspell-tr`               | Turkish                             |
| `hunspell-uk`               | Ukrainian                           |
| `hunspell-uz`               | Uzbek                               |
| `hunspell-vi`               | Vietnamese                          |

### Thesaurus dictionaries (Mythes)

The following dictionaries are available in Debian and Ubuntu. Install one or
more of them to enable the Thesaurus feature (`Tools > Thesaurus...`):

| Package | Language |
|---|---|
| `mythes-ar` | Arabic |
| `mythes-bg` | Bulgarian |
| `mythes-ca` | Catalan |
| `mythes-cs` | Czech |
| `mythes-da` | Danish |
| `mythes-de` | German |
| `mythes-de-ch` | Swiss German |
| `mythes-en-au` | Australian English |
| `mythes-en-us` | American English |
| `mythes-es` | Spanish |
| `mythes-fr` | French |
| `mythes-gl` | Galician |
| `mythes-gug` | Guarani |
| `mythes-hu` | Hungarian |
| `mythes-id` | Indonesian |
| `mythes-is` | Icelandic |
| `mythes-it` | Italian |
| `mythes-lv` | Latvian |
| `mythes-ne` | Nepali |
| `mythes-no` | Norwegian |
| `mythes-pl` | Polish |
| `mythes-pt-br` | Brazilian Portuguese |
| `mythes-pt-pt` | European Portuguese |
| `mythes-ro` | Romanian |
| `mythes-ru` | Russian |
| `mythes-sk` | Slovak |
| `mythes-sl` | Slovenian |
| `mythes-sv` | Swedish |
| `mythes-uk` | Ukrainian |

Example — install both English and Spanish dictionaries:

```bash
sudo apt-get install hunspell-en-us hunspell-es mythes-en-us mythes-es
```

## Running

```bash
python3 -m chordflow
```

## Basic Usage

### Opening Songs

- Drag a `.txt` file onto the window.
- Or use `File > Open`.

Example songs are included in the `Ejemplo/` folder.

### Transposing Chords

Use the `Transpose` button to raise or lower semitones. In `Options` you can
choose between sharps or flats.

### Autoscroll

| Action | Description |
|---|---|
| `Start` | Begins automatic scrolling |
| `Pause` | Stops scrolling |
| Speed slider | Adjusts the scroll speed |
| `Options > Change max speed` | Adjusts the speed range |

### Search and Replace

The `Edit` menu provides `Find`, `Replace`, and `Find/Replace in files...` for
searching across a folder. Supports case-sensitive matching and regular
expressions.

### Thesaurus

Select a word and use `Tools > Thesaurus...` or `Ctrl+F7` to look up synonyms
via system Mythes dictionaries.

## Saving Files

| Option | Description |
|---|---|
| **Save** | Saves using the original encoding and line ending |
| **Save As...** | Saves to a new location preserving original encoding |
| **Save Encoding As...** | Saves with a chosen encoding and line ending |

Available encodings: UTF-8, UTF-16 LE, UTF-16 BE, UTF-8 with BOM, ANSI,
ISO-8859-1.

Available line endings: Windows (CRLF), Unix (LF), Mac (CR).

## Keyboard Shortcuts

| Function | Shortcut |
|---|---|
| New file | `Ctrl+N` |
| Open file | `Ctrl+O` |
| Save file | `Ctrl+S` |
| Save as | `Ctrl+Shift+S` |
| Quit | `Ctrl+Q` |
| Find | `Ctrl+F` |
| Replace | `Ctrl+R` |
| Reload from disk | `Ctrl+Shift+R` |
| Find/Replace in files | `Ctrl+Shift+F` |
| Thesaurus | `Ctrl+F7` |
| Select all | `Ctrl+A` |
| Change font | `Ctrl+Alt+F` |
| Change max speed | `Ctrl+Shift+V` |
| Undo | `Ctrl+Z` |
| Redo | `Ctrl+Shift+Z` |
| Start/Pause scroll | `Ctrl+Space` |

## Recommended Songbook

The [Cancionero](https://github.com/wachin/Cancionero) repository provides a
collection of lyrics and chords compatible with this program.

## Fonts

Monospaced fonts are recommended for chord alignment. The default is
`Noto Mono`. Other options include Consolas, Iosevka, Liberation Mono, and
DejaVu Sans Mono.

## Dependency Notes

- **`python3`** — Python interpreter required to run the program.
- **`python3-pyqt6`** — GUI framework providing the user interface (windows,
  buttons, menus, text editor, file dialogs, etc.).
- **`python3-chardet`** — Automatically detects text file encoding on open
  (UTF-8, ISO-8859-1, Windows-1252, etc.). Without it, the user would have to
  specify the encoding manually. Also used in the "Find/Replace in files"
  feature to read files with any encoding.
- **`qt6-translations-l10n`** — Translations for native Qt dialogs (Open, Save,
  Cancel buttons appear in the system language).
- **`fonts-noto-mono`** — Default monospaced font for the editor.
- **`mythes`** — Base support for thesaurus dictionaries (the same ones used by
  LibreOffice). Without this package, the Thesaurus feature has no dictionaries
  to load.
- **`mythes-es`** — Spanish thesaurus dictionary. For other languages, install
  the corresponding package from the table above.

---

# ChordPages Application

A WYSIWYG page-oriented editor for songs with guitar lyrics and chords. Unlike
`chordflow`, which displays text in a single scrollable view, ChordPages
organizes content into real pages (A4, Letter, custom sizes) that appear on
screen exactly as they would be printed.

Designed for composers, arrangers, and musicians who prefer a real page layout
with configurable margins and a multi-page view.

## Features

- WYSIWYG editing on real pages with background, border, and shadow
- 3-up view: three pages per row within a vertical scroll
- View modes: one page, two pages, or three pages per row
- Configurable margins in millimeters with presets (normal, narrow, moderate,
  wide, mirror)
- Page size support: A4, Letter, Legal, landscape/portrait, and custom
- Zoom: zoom in, zoom out, 100%, fit to width, fit to page — font scales with
  zoom (like LibreOffice)
- Basic editing: typing, Enter, Tab, Backspace, Delete, mouse/keyboard selection
- Copy, cut, paste, select all, undo/redo
- Open and save files in `.mchord` and plain text formats
- PDF export through Qt's printing system
- Built-in paginator that splits text into pages
- Automatic reflow when changing zoom, paper, font, or margins
- Cursor measured with `QTextLayout` for precise alignment
- Application theme: system, light, and dark
- Preferences dialog with live language selection
- Automatic session restore for open saved, modified, and untitled tabs
- Periodic session backups while editing
- Compact Kate-style Find and Replace bars (`Ctrl+F` and `Ctrl+R`) that search
  across pages, with custom icons and translated labels
- Find/Replace in Files (`Ctrl+Shift+F`) for recursive search and replacement
  across folders, with case, whole-word and regular-expression options
- Reload from disk and detection of files changed by other programs
- Save Encoding As, encoding/line-ending conversion and Save a Copy As
- Contextual “?” buttons in the File menu, with translated examples, for Save,
  Save As, Save Encoding As, Reload from Disk and Save a Copy As
- Pinned tabs and close-all-unchanged actions
- Configurable recent-file history and command-line options
- Automatic backups before overwriting documents
- Version snapshots for restorable `.mchord` history
- Spanish and English translations via Qt Linguist
- Drag-and-drop file support
- Spell-checking with red underline via system Hunspell dictionaries

## Installing Dependencies

### Debian / MX Linux

```bash
sudo apt-get update
sudo apt-get install python3 python3-pyqt6 \
    qt6-translations-l10n
```

### Windows

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install PyQt6 pytest
```

### macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install PyQt6 pytest
```

## Running

```bash
python3 -m chordpages
```

## Ksnip inspiration and credit

Most tab context menu features in ChordPages and ChordFlow were adapted from
the PyQt6 port of [Ksnip v0.5.0](https://github.com/wachin/ksnip/releases/tag/v0.5.0).
The 13-action menu and its behavior — close, close others/all/left/right,
save, save as, save all, rename, open containing folder, copy, copy path and
delete — follow that Ksnip implementation and its [tab-context-menu
implementation guide](https://github.com/wachin/guitarchordstudio/blob/main/docs/reference/ksnip/AI_AGENT_GUIDE_tab_context_menu.md).
The guide is kept in the repository for consultation and is not included in the
packaged applications.

## Notepad++ inspiration and credit

ChordPages and ChordFlow borrow several session, file-workflow and additional
tab-menu ideas from
[Notepad++ v8.9.9.1](https://github.com/notepad-plus-plus/notepad-plus-plus/releases/tag/v8.9.9.1):

- automatic document/session snapshots every 7 seconds;
- restoration of modified saved tabs;
- restoration of untitled tabs;
- reopening of clean saved files;
- no recovery-confirmation dialog;
- Reload from Disk and detection of files changed by other programs;
- encoding and line-ending conversion, Save Encoding As and Save a Copy As;
- additional tab-menu improvements such as Pin/Unpin Tab and Close All
  Unchanged;
- configurable recent-file settings;
- command-line options modeled on Notepad++'s `-nosession`, `-ro`, `-n` and
  `-c` flags: `--nosession`, `--readonly`, `--line` and `--column`.

The implementation is an independent PyQt6 adaptation; Notepad++ is GPLv3
(with its published clarifications and exceptions), and its source was used as
behavioral reference only. Relevant reference points in the Notepad++ source
tree include `PowerEditor/src/ScintillaComponent/Buffer.cpp`,
`PowerEditor/src/NppIO.cpp`, `PowerEditor/src/tabContextMenu_example.xml`,
`PowerEditor/src/NppNotification.cpp`, `PowerEditor/src/winmain.cpp` and
`PowerEditor/src/Notepad_plus.rc`.

The [Notepad++ feature adaptation
guide](https://github.com/wachin/guitarchordstudio/blob/main/docs/reference/notepad-plus-plus/AI_AGENT_GUIDE_notepadpp_features.md)
documents these behaviors, their source references and independent PyQt6
patterns. Like the Ksnip guide, it is kept in the repository for consultation
and is not included in the packaged applications.

## Kate / KTextEditor inspiration and credit

The compact bottom Find/Replace bars in ChordFlow and ChordPages are modeled
on the search and replace bars of KDE
[Kate v26.12.0](https://github.com/KDE/kate/releases/tag/v26.12.0) and its
KTextEditor framework. The Linux desktop metadata layout also follows Kate's
`apps/kate/data/org.kde.kate.desktop` and `org.kde.kate.appdata.xml` as a
packaging reference.

The PyQt6 implementation, labels and all search-bar SVG icons are original
work; no Kate or KTextEditor code or icon assets are bundled. Reference points
in KDE sources include `src/search/katesearchbar.cpp`,
`src/search/searchbarincremental.ui` and `src/search/searchbarpower.ui` from
KTextEditor, plus Kate's desktop and AppStream metadata files.

## Command-line options

Both applications accept the same basic options:

```bash
python3 -m chordflow [--nosession] [--readonly] [--line N] [--column N] [files...]
python3 -m chordpages [--nosession] [--readonly] [--line N] [--column N] [files...]
```

- `--nosession` starts without restoring and without saving the automatic session.
- `--readonly` opens the supplied documents in read-only mode.
- `--line` and `--column` place the cursor at the requested position in the first document.
- Positional arguments are document paths to open at startup.
- `--help` and `--version` are provided by Qt.

These options work on Linux, Windows and macOS because they are parsed with
`QCommandLineParser`. The same session, reload, external-change, encoding,
pinned-tab and Save a Copy features are available in both applications.

## Debian and Ubuntu packages

The `chordflow` Debian package installs both ChordFlow and ChordPages, their
shared linguistic toolkit, translations, hicolor icons, AppStream metadata and
desktop entries. Both applications are registered as handlers for
`text/plain`, so `.txt` files can be opened from the file manager.

The package depends on the system `hunspell` and `mythes` engines and includes
the Spanish and English dictionary packages (`hunspell-es`, `mythes-es`,
`hunspell-en-us` and `mythes-en-us`). It does not bundle dictionaries; install
additional language packages if you need them.

Build the package from the repository root:

```bash
sudo apt install build-essential dpkg-dev debhelper dh-python python3-all \
  pybuild-plugin-pyproject pyqt6-dev-tools
dpkg-buildpackage -us -uc -b
sudo apt install ../chordflow_*_all.deb
```

The generated package name includes its version, for example
`chordflow_0.2.0-1_all.deb`. The desktop launchers are installed in
`/usr/share/applications` and their metadata in `/usr/share/metainfo`; the
icons use the hicolor theme.

## Running the Tests

```bash
pytest -q chordpages/tests/
```

## Translation Workflow

ChordPages and ChordFlow use Qt Linguist for translations. The catalogs live in the shared
root-level `translations/` directory so ChordFlow, ChordPages, and future
applications can keep their own `<application>_<locale>.ts` files side by side.
Update translation files after changing user-visible strings:

```bash
pylupdate6 chordpages/ --ts translations/chordpages_es.ts
pylupdate6 chordpages/ --ts translations/chordpages_en.ts
```

Edit with Qt Linguist and compile:

```bash
linguist-qt6 translations/chordpages_es.ts
lrelease translations/chordpages_es.ts -qm translations/chordpages_es.qm
lrelease translations/chordpages_en.ts -qm translations/chordpages_en.qm
```

ChordFlow's About dialog has its own catalog:

```bash
pylupdate6 chordflow/ui/about_dialog.py --ts translations/chordflow_es.ts
lrelease translations/chordflow_es.ts -qm translations/chordflow_es.qm
```

---

# Development Dependencies

These packages are only required for running tests or working with translations,
not for running the applications themselves.

### Debian / MX Linux

```bash
sudo apt-get install python3-pytest python3-pytest-qt \
    pyqt6-dev-tools qt6-l10n-tools
```

- **`python3-pytest`** — Test runner for the test suite.
- **`python3-pytest-qt`** — Provides the `qtbot` fixture for testing Qt widgets
  (opening windows, clicking, typing, etc.).
- **`pyqt6-dev-tools`** — Provides `pylupdate6` for extracting translatable
  strings from source code.
- **`qt6-l10n-tools`** — Provides `linguist-qt6` (translation editor) and
  `lrelease` (`.ts` to `.qm` compiler).

### Windows / macOS

```bash
pip install pytest pytest-qt
```

---

# Configuration and shared data

Both applications use one per-user `GuitarChordStudio` root. Linux follows the
XDG specification, so configuration and data are separate; Windows and macOS
use the visible `GuitarChordStudio` folder under their application-data
directory. Linux uses lowercase names, while Windows and macOS use
`GuitarChordStudio`, `ChordFlow`, and `ChordPages`.

| Content | Linux | Windows | macOS |
|---|---|---|---|
| ChordFlow settings | `~/.config/guitarchordstudio/chordflow/settings.json` | `%APPDATA%\GuitarChordStudio\ChordFlow\settings.json` | `~/Library/Application Support/GuitarChordStudio/ChordFlow/settings.json` |
| ChordPages settings | `~/.config/guitarchordstudio/chordpages/settings.json` | `%APPDATA%\GuitarChordStudio\ChordPages\settings.json` | `~/Library/Application Support/GuitarChordStudio/ChordPages/settings.json` |
| Dictionaries | `~/.local/share/guitarchordstudio/dictionaries/` | `%LOCALAPPDATA%\GuitarChordStudio\dictionaries\` | `~/Library/Application Support/GuitarChordStudio/dictionaries/` |
| Session, backups, snapshots | `~/.local/share/guitarchordstudio/chordpages/` | `%APPDATA%\GuitarChordStudio\ChordPages\` | `~/Library/Application Support/GuitarChordStudio/ChordPages/` |

The managed dictionary layout is:

```text
dictionaries/
├── managed/     downloaded bundles
├── user/        manually imported bundles
└── personal/    words added by the user
```

Linux dictionaries belong in `~/.local/share`, not `~/.config`; `.config` is
reserved for settings. Windows keeps dictionaries under `%LOCALAPPDATA%`
because they are downloaded data and can be large; configuration stays in
`%APPDATA%`. The old `~/.config/guitarchs` and `~/.local/share/ChordFlow`
directories are no longer used and may be deleted.

For a Windows installer, install both executables under
`C:\Program Files\GuitarChordStudio` and keep user settings and dictionaries
under `%APPDATA%\GuitarChordStudio`, never under Program Files.

---

# Roadmap

See [ROADMAP.md](ROADMAP.md) for the current implementation status and planned
features for both applications.

---

# License

<p align="center">
  <img src="https://www.gnu.org/graphics/gplv3-127x51.png" alt="GPL v3 Logo">
</p>

This project is intended to be released under the **GNU General Public License
v3**. See the [LICENSE](LICENSE) file for details.

---

*God bless you.*
