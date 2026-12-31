# ROADMAP — PyQt6 Linguistic Tools

## Project goal

Create a reusable, cross-platform linguistic toolkit for **Python + PyQt6** applications that provides:

- Spell checking.
- Spelling suggestions.
- Personal dictionaries.
- Ignore-word support.
- Thesaurus / synonyms.
- Unicode-safe text handling.
- Linux, Windows and macOS support.
- Integration with `QTextEdit`.
- Integration with `QPlainTextEdit`.
- Reusable architecture independent from GuitarChordStudio.

This repository must be designed as a reusable component that can be added as a Git submodule to multiple PyQt6 applications.

Agents continuing the implementation should first read
`docs/AGENT-HANDOFF.md`. It records the current checkpoint, the next locally
actionable objective, validation commands, deferred work, and the required
nested-submodule commit order. This roadmap remains the authoritative source
for product scope and completion criteria.

There will be **one repository and one public API** for every supported
platform:

```text
pyqt6-linguistic-tools
```

Do not create separate `pyqt6-linguistic-tools-Linux` and
`pyqt6-linguistic-tools-win` repositories. Platform differences belong in
replaceable providers and backends, not in copies of the Qt integration or
application-facing API.

The first portable implementation will use:

- **Spylls** for Hunspell-compatible spelling on Linux, Windows and macOS.
- **PyThes** for MyThes-compatible thesaurus lookup on Linux, Windows and
  macOS.
- System dictionary discovery on Linux, while still reading those dictionaries
  through the same portable backends.
- Managed/user dictionaries on Windows and macOS.

Native Hunspell and MyThes engines may be added later as optional performance
backends. They must never be required by the public API or by ChordFlow,
ChordPages, or another host application.

Current intended architecture:

```text
GuitarChordStudio
        │
        └── libs/
            └── pyqt6-linguistic-tools
                     │
                     ├── libs/
                     │      ├── spylls
                     │      └── pythes
                     │
                     ├── core/
                     │      ├── linguistic_service
                     │      ├── dictionary_registry
                     │      └── backends
                     │
                     └── qt/
                            ├── decorator
                            ├── spell_highlighter
                            ├── context_menu
                            └── thesaurus_dialog
```

---

# IMPORTANT ARCHITECTURAL REFERENCE: SONNET

The **Sonnet** source was studied from the temporary submodule at:

```text
libs/pyqt6-linguistic-tools/third-party/sonnet
```

It has since been removed to keep clones small. The detailed notes are in
`libs/pyqt6-linguistic-tools/docs/hunspell-sonnet-mythes-study.md`.

Sonnet was studied as an **architectural reference only**.

Sonnet is a mature Qt spell-checking framework and contains useful architectural ideas such as:

- Plugin/backend abstraction.
- Separation between the text editor and the spell-checking engine.
- Spell-check decorators for existing Qt text widgets.
- Multiple spell-checking backends.
- Language management.
- Automatic language detection concepts.
- Context-menu integration.
- Personal dictionary handling.
- Spell-checking dialogs and UI integration.


## Critical restriction

- [ ] DO NOT integrate Sonnet into this project.
- [ ] DO NOT compile Sonnet.
- [ ] DO NOT create Python bindings for Sonnet.
- [ ] DO NOT make Sonnet a runtime dependency.
- [ ] DO NOT call Sonnet from PyQt6.
- [ ] DO NOT copy C++ implementation code directly into Python.
- [ ] DO NOT make the project depend on KDE Frameworks or other Sonnet dependencies.

The reason is simple:

```text
Sonnet = C++ / Qt
pyqt6-linguistic-tools = Python / PyQt6
```

Sonnet therefore does not fit our runtime architecture.

Use Sonnet only to understand **good architectural patterns** and then implement equivalent concepts cleanly and idiomatically in Python.

The final product must remain a **Python-first PyQt6 library**.

---

# IMPORTANT ARCHITECTURAL REFERENCE: HUNSPELL

The **hunspell** source was studied from the temporary submodule at:

```text
libs/pyqt6-linguistic-tools/third-party/hunspell
```

It has since been removed; the study notes are in
`libs/pyqt6-linguistic-tools/docs/hunspell-sonnet-mythes-study.md`.

Hunspell was the behavioral and dictionary-format reference when reinforcing
Spylls, which is a Python port of Hunspell concepts. Native Hunspell remains a
possible optional backend and test oracle; it is not a runtime requirement for
the first portable release.

---

# IMPORTANT BEHAVIORAL REFERENCE: MYTHES

The original **MyThes** source was studied from the temporary submodule at:

```text
libs/pyqt6-linguistic-tools/third-party/mythes
```

It has since been removed; the study notes are in
`libs/pyqt6-linguistic-tools/docs/hunspell-sonnet-mythes-study.md`.

MyThes is the native C++ implementation on which PyThes is based. It was the
authoritative behavioral and file-format reference whenever the maintained
PyThes fork needed reinforcement, especially for:

- `.dat` parsing and meaning records.
- `.idx` generation, declared entry counts and byte offsets.
- Character-encoding behavior.
- Lookup edge cases and malformed-file handling.
- Compatibility tests that require comparison with the original engine.

PyThes remains the required portable thesaurus engine for the first release.
The MyThes submodule is a development reference and possible test oracle; it
must not become an implicit runtime dependency.

## Critical restriction

- [ ] DO NOT require MyThes to run PyThes or the toolkit.
- [ ] DO NOT compile or bundle MyThes in the first portable implementation.
- [ ] DO NOT expose native MyThes types through the public Python API.
- [ ] DO NOT copy C++ implementation code directly into Python.
- [ ] DO compare focused PyThes behavior with MyThes when resolving a verified
  compatibility defect.
- [ ] Keep any future native integration behind the optional
  `NativeMyThesBackend` interface.

---

# MANDATORY PRELIMINARY STAGE — Stabilize Spylls and PyThes

This stage comes before development of the toolkit itself because every higher
layer depends on these two portable engines. The currently selected upstream
projects have shown little or no recent development activity for approximately
two years. Therefore, the project must not assume that upstream will implement
missing behavior or fix compatibility problems on our schedule.

Only the minimum repository and pytest scaffolding from Phase 0 may be created
first when needed to execute this gate. Feature development above the engine
layer remains blocked until the exit criteria below are satisfied.

The copies under `libs/spylls` and `libs/pythes` are maintained forks. Their
improvement is part of this project, not an incidental task.

Before changing either fork:

- [x] Record the exact upstream repository, commit and license.
- [x] Create a branch/release policy for the maintained fork.
- [ ] Commit engine fixes and tests in each fork repository, then update the
  pinned submodule commit in `pyqt6-linguistic-tools`.
- [x] Define how future upstream changes will be reviewed and merged without
  losing local regression fixes.
- [x] Run the existing upstream tests unchanged and record the baseline.
- [x] Add a changelog containing every deviation from upstream.
- [ ] Add a regression test before fixing each discovered defect.
- [ ] Keep fixes focused so they can be proposed upstream when appropriate.
- [ ] Never hide an incompatibility by silently changing a source dictionary.

## Spylls stabilization gate

Spylls is the required initial spelling backend on all three platforms. It is a
port of Hunspell behavior, but it is not assumed to be fully equivalent to
native Hunspell.

- [ ] Review the complete Spylls fork.
- [x] Inventory parsed, implemented, partially implemented and ignored Hunspell
  directives.
- [x] Understand `.aff` parsing, `.dic` parsing, `lookup()` and `suggest()`.
- [ ] Verify Hunspell `SET` handling and Python codec-name normalization.
- [x] Test UTF-8, ISO-8859-1, ISO-8859-2, ISO-8859-7, ISO-8859-13,
  ISO-8859-15 and every other encoding found in the corpus.
- [ ] Test accented Spanish words, `ñ`, combining Unicode characters and
  scripts outside Western European alphabets.
- [ ] Compare representative results with native Hunspell using the same
  `.aff/.dic` files.
- [x] Cover compound rules, affix flags, forbidden words, capitalization,
  replacement tables, input conversion and output conversion.
- [ ] Audit incomplete behaviors documented by Spylls, including rare Hunspell
  directives and language-specific branches.
- [x] Benchmark dictionary loading, `lookup()` and `suggest()`.
- [x] Measure peak memory for small, medium and very large dictionaries.
- [ ] Never add arbitrary limits such as rejecting suggestions above 12
  characters.
- [x] Load dictionaries lazily and define a bounded cache policy.
- [ ] Add tests before changing Spylls behavior.
- [x] Document every deviation from upstream Spylls.
- [ ] Do not declare this gate complete merely because a dictionary loads; its
  representative morphology and suggestions must also pass.

## PyThes stabilization gate

PyThes is the required initial thesaurus backend on all three platforms. Its
handling of encodings and `.idx` byte offsets must be validated before building
the thesaurus UI.

- [x] Review the complete PyThes fork.
- [x] Understand `.dat` parsing, `.idx` parsing and lookup behavior.
- [x] Verify that `.idx` offsets are treated as byte offsets and remain correct
  for UTF-8 and legacy encodings.
- [x] Test UTF-8, ISO-8859-* and every other encoding found in the corpus.
- [x] Handle BOMs, CRLF/LF differences and encoding aliases safely.
- [x] Detect missing, truncated, malformed and stale indexes.
- [x] Validate index entry counts and verify that indexed words match `.dat`
  entries.
- [x] Regenerate an index from `.dat` when explicitly requested.
- [x] Allow a safe fallback without a usable `.idx`.
- [x] Preserve meanings, parts of speech, alternate senses and phrases.
- [x] Add Unicode normalization and bounded caching.
- [x] Modernize paths, typing, exceptions and structured result types.
- [x] Add tests before changing PyThes behavior.
- [x] Document every deviation from upstream PyThes.

## LibreOffice dictionary compatibility corpus

The collection is no longer a GuitarChordStudio submodule. Point the tests at
an external LibreOffice checkout with `LIBREOFFICE_DICTIONARIES_PATH` (or
`--dictionary-corpus`). The standalone library must never hard-code a parent
checkout path.

```text
LIBREOFFICE_DICTIONARIES_PATH
```

CI for the standalone repository may check out the dictionary collection in a
known test-data location.

Create these test levels under `tests/`:

### Fast suite — local development and manual CI

- [ ] Keep small, license-compatible fixtures covering each important encoding
  and Hunspell/MyThes feature.
- [ ] Run parser, lookup, suggestion and byte-offset regression tests.
- [ ] Keep execution time suitable for local development and manually requested
  CI runs.
- [ ] Convert every corpus failure into the smallest useful regression fixture,
  while preserving its required license and attribution.

### Curated integration suite — manual validation before milestones

- [x] Load a representative matrix of real LibreOffice dictionaries.
- [x] Include small, medium and large dictionaries.
- [ ] Include regional variants and spelling-only/thesaurus-only languages.
- [ ] Check representative correct words, incorrect words and suggestions.
- [ ] Check representative thesaurus entries and index offsets.

### Full corpus suite — explicit manual execution

- [ ] Discover every `.aff/.dic` and `.dat/.idx` pair in the collection.
- [ ] Validate every dictionary without converting its original encoding.
- [ ] Record load time, peak memory, warnings, failures and backend version.
- [x] Produce a machine-readable compatibility report by locale.
- [ ] Compare results against the previous baseline to detect regressions.
- [ ] Run outside the fast unit-test job because the full collection is large.

Dictionary licenses vary. Tests and packaged releases must preserve attribution
and must not assume that every file in the collection has identical
redistribution terms.

### Current corpus audit baseline — 2026-08-20

The encoding-agnostic Spylls audit tool scanned all 88 LibreOffice `.aff`
files currently available to GuitarChordStudio. It now finds 49 supported raw
directive names, 7 with partial behavior, 8 metadata or non-spelling
extensions, and one probable source typo (`SFT` inside a Mongolian `SFX`
block). No dictionary was rewritten. Historical aliases `COMPOUNDFIRST` and
`ONLYROOT`, present alongside their modern Hungarian equivalents, now have
focused regression tests. `FULLSTRIP` is now enforced for prefix and suffix
lookup, with tests covering enabled, disabled, and partial-strip behavior; all
nine real dictionaries that declare it load successfully. The more frequent
`WORDCHARS` belongs to the future shared tokenizer.

`CHECKCOMPOUNDPATTERN` replacement and special `0` boundary behavior are now
implemented, including `ONLYINCOMPOUND` linking-affix placement. The lookup
baseline is 105 passing, 2 explicitly pending, and 0 failing out of 107
scenarios.

A subprocess-isolated performance matrix now covers small, medium and
very-large Spylls and PyThes data sets. It records load time, Python allocation
peak, process RSS where available, hit/miss lookup latency, suggestion latency,
and cached thesaurus latency in machine-readable JSON. The 2026-08-20 baseline
and diagnostic budgets are documented in
`libs/pyqt6-linguistic-tools/docs/performance-budgets.md`. The measurements
require lazy background loading: `es_EC` used about 111 MiB RSS and 4.26 s to
load under instrumentation, while the 583,521-entry Mongolian dictionary used
about 1.0 GiB and 43.8 s.

## Exit criteria for the preliminary stage

- [ ] The fast and curated suites pass on Linux, Windows and macOS.
- [ ] Known incompatibilities have explicit expected-failure tests and tracked
  issues; they are not silent.
- [ ] Spylls and PyThes expose stable primitives needed by their toolkit
  backends.
- [x] Performance budgets are documented for dictionary loading, memory,
  lookup, suggestion and thesaurus lookup.
- [x] The compatibility report identifies which LibreOffice dictionaries are
  ready, limited or unsupported.

---

# Phase 0 — Repository foundation

- [x] Review the current repository structure.
- [x] Create a clean Python package structure.
- [x] Create `pyproject.toml`.
- [x] Define minimum supported Python version.
- [ ] Define minimum supported PyQt6 version.
- [x] Create `README.md`.
- [x] Create `CHANGELOG.md`.
- [x] Create `CONTRIBUTING.md`.
- [x] Keep this `ROADMAP—PyQt6_Linguistic_Tools.md` updated.
- [x] Add `.gitignore`.
- [ ] Add typing configuration.
- [x] Add `pytest`.
- [ ] Add basic logging infrastructure.
- [x] Define semantic versioning.
- [x] Start development version as `0.1.0-dev`.

---

# Phase 1 — Submodule structure

The library must own its linguistic engine dependencies.

Target structure:

```text
pyqt6-linguistic-tools/
│
├── libs/
│   ├── spylls/
│   └── pythes/
│
├── src/
│   └── pyqt6_linguistic_tools/
│
├── tests/
├── examples/
├── pyproject.toml
└── ROADMAP.md
```

- [x] Study `sonnet` as an architectural reference (the source was temporarily
  vendored under `third-party/` and later removed).
- [x] Use `hunspell` as the behavioral and dictionary-format reference for the
  `spylls` fork (the source was temporarily vendored and later removed).
- [x] Use `mythes` as the behavioral and file-format reference for the
  maintained `pythes` fork (the source was temporarily vendored and later
  removed).
- [x] Record the lessons in
  `libs/pyqt6-linguistic-tools/docs/hunspell-sonnet-mythes-study.md` and keep
  the reference sources out of the repository.
- [x] Ensure applications using this repository do not need to add Spylls and PyThes separately.

---

# Phase 2 — Study Sonnet architecture

The Sonnet source was studied from the temporary submodule at
`third-party/sonnet`; it was removed afterwards. The resulting notes and the
concept mapping live in
`libs/pyqt6-linguistic-tools/docs/hunspell-sonnet-mythes-study.md`.

Study points:

- [x] Backend/plugin architecture.
- [x] Spell-check decorator architecture.
- [x] Dictionary discovery logic.
- [x] Language selection.
- [x] Automatic language detection concepts.
- [x] Personal dictionary architecture.
- [x] Ignore-word architecture.
- [x] Suggestion APIs.
- [x] Context-menu integration.
- [x] Text-editor integration.
- [x] Configuration separation.
- [x] Error-handling design.
- [x] How Sonnet avoids coupling applications directly to Hunspell.

The development notes use this mapping, recorded in the study document:

```text
Sonnet concept
      ↓
Python/PyQt6 equivalent
```

Example:

```text
Sonnet SpellCheckDecorator
          ↓
LinguisticTextEditDecorator
```

No implementation was ported line by line.

---

# Phase 3 — Integrate the stabilized Spylls fork

The audit, improvement and compatibility work happens in the mandatory
preliminary stage. This phase exposes the stabilized fork through the toolkit
backend interface.

- [x] Implement `SpyllsBackend` without exposing Spylls types publicly.
- [x] Translate fork exceptions into structured toolkit errors.
- [x] Expose backend version, capabilities and active dictionary metadata.
- [x] Keep personal dictionaries and ignore lists outside the immutable source
  dictionary.
- [x] Verify that applications never need to import Spylls directly.
- [x] Reuse the preliminary compatibility tests as backend contract tests.
- [x] Make Spylls the default spelling backend on Linux, Windows and macOS for
  the first portable release.

---

# Phase 4 — Integrate the stabilized PyThes fork

The audit, improvement and compatibility work happens in the mandatory
preliminary stage. This phase exposes the stabilized fork through the toolkit
backend interface.

- [x] Implement `PyThesBackend` without exposing PyThes types publicly.
- [x] Translate fork exceptions into structured toolkit errors.
- [x] Return stable structured results for meanings, parts of speech and
  synonyms.
- [x] Expose backend version, capabilities and active thesaurus metadata.
- [x] Verify that applications never need to import PyThes directly.
- [x] Reuse the preliminary compatibility tests as backend contract tests.
- [x] Make PyThes the default thesaurus backend on Linux, Windows and macOS for
  the first portable release.

---

# Phase 5 — Preserve original dictionary encodings

Do not assume all dictionaries must be converted to UTF-8.

General rule:

```text
Original LibreOffice dictionary encoding
                ↓
Spylls / PyThes
                ↓
Python Unicode str
                ↓
PyQt6
```

- [x] Preserve original upstream encoding whenever the file is valid.
- [x] Do not mass-convert dictionaries to UTF-8.
- [x] Respect Hunspell `SET`.
- [x] Respect MyThes encoding declarations.
- [x] Ensure the application API always returns Python Unicode strings.
- [x] Add tests for legacy encodings.
- [x] Add tests for mixed-language collections.
- [x] Repair dictionary files only when demonstrably broken.

---

# Phase 6 — Dictionary validation tools

Create reusable validation utilities.

## Hunspell

- [x] Validate `.aff` existence.
- [x] Validate `.dic` existence.
- [x] Validate declared encoding.
- [x] Load dictionary through Spylls.
- [x] Test representative words.
- [x] Detect malformed rules.

## MyThes

- [x] Validate `.dat`.
- [x] Validate `.idx`.
- [x] Validate encoding.
- [x] Validate index entry count.
- [x] Validate every sampled byte offset.
- [x] Confirm that the indexed word matches the `.dat` entry.
- [x] Detect broken offsets caused by encoding conversion.
- [x] Regenerate index when requested.

Output statuses such as:

```text
PASS
WARNING
FAIL
```

---

# Phase 7 — Core backend interfaces

The rest of the library must never depend directly on Spylls or PyThes.

Create abstract APIs.

## SpellCheckerBackend

- [x] Create `SpellCheckerBackend`.
- [x] Define `load_dictionary()`.
- [x] Define `check_word()`.
- [x] Define `suggest()`.
- [x] Define `add_word()` where supported.
- [x] Define `remove_word()` where supported.
- [x] Define `available()`.
- [x] Define backend metadata.

Potential future implementations:

```text
SpellCheckerBackend
        │
        ├── SpyllsBackend
        ├── EnchantBackend
        ├── NativeHunspellBackend
        └── OtherBackend
```

Only `SpyllsBackend` is required initially.

Create a backend resolver without platform conditionals in host applications:

```text
Configured backend
        ↓
Available and compatible?
        ├── yes → use it
        └── no  → portable SpyllsBackend fallback
```

- [x] Default to `SpyllsBackend` on Linux, Windows and macOS in the first
  portable release.
- [x] Allow explicit backend selection for diagnostics and conformance tests.
- [x] Never silently change a document language when falling back between
  engines.
- [x] Report the selected backend and fallback reason through structured
  diagnostics.
- [x] Ensure adding a native backend does not change the public service or Qt
  APIs.

---

# Phase 8 — Thesaurus backend interface

Create:

```text
ThesaurusBackend
```

- [x] Define `load_dictionary()`.
- [x] Define `lookup()`.
- [x] Define `synonyms()`.
- [x] Preserve meanings.
- [x] Preserve parts of speech.
- [x] Preserve alternate senses.
- [x] Expose capabilities.
- [x] Implement `PyThesBackend`.

Potential future implementations must remain possible without changing the public API.

- [x] Default to `PyThesBackend` on Linux, Windows and macOS in the first
  portable release.
- [x] Keep a future `NativeMyThesBackend` optional and behind the same
  `ThesaurusBackend` interface.
- [x] Do not require `libmythes`, a DLL or a dylib for the first portable
  release.

---

# Phase 9 — DictionaryRegistry

Create a central `DictionaryRegistry`.

Example model:

```python
@dataclass
class DictionaryInfo:
    locale: str
    aff_path: Path | None
    dic_path: Path | None
    thesaurus_dat: Path | None
    thesaurus_idx: Path | None
    source: str
```

- [x] Discover spelling dictionaries.
- [x] Discover thesauri.
- [x] Pair files correctly by locale.
- [x] Support regional variants.
- [x] Detect spelling-only languages.
- [x] Detect thesaurus-only languages.
- [x] Detect languages providing both.
- [x] Handle duplicate dictionaries.
- [x] Define source priority.
- [x] Cache discovery results.
- [x] Provide human-readable language names.

---

# Phase 10 — Dictionary providers

Dictionary location must be separated from linguistic engines.

Create a provider interface.

```text
DictionaryProvider
        │
        ├── LinuxSystemDictionaryProvider
        ├── ManagedDictionaryProvider
        ├── UserDictionaryProvider
        └── future providers
```

A provider returning Linux system files does not imply use of a native engine.
For example, `LinuxSystemDictionaryProvider` may find
`/usr/share/hunspell/es_EC.aff`, and `SpyllsBackend` may read it. Providers and
backends must remain independently selectable.

The engine-independent `DictionaryProvider` contract and reusable
`DirectoryDictionaryProvider` are implemented. Platform-specific locations,
managed downloads, and user data policies remain in the following phases.

The cross-platform `ManagedDictionaryProvider` and `UserDictionaryProvider`
are implemented with shared `QStandardPaths` storage, an offline catalog
reader, and non-overwriting atomic manual import. Automatic downloads remain
deferred until release metadata provides cryptographic checksums.

---

# Phase 11 — Linux provider

Linux applications must use system dictionaries where possible.

Search locations such as:

```text
/usr/share/hunspell
/usr/share/myspell
/usr/share/myspell/dicts
/usr/share/mythes
```

- [x] Detect system Hunspell dictionaries.
- [x] Detect system MyThes thesauri.
- [x] Read discovered system dictionaries through Spylls/PyThes by default.
- [x] Do not require the Hunspell or MyThes shared libraries merely to use
  their installed dictionary files.
- [x] Never install Linux packages automatically.
- [x] Never request root privileges.
- [x] Never modify system dictionary files.
- [ ] Clearly report missing dictionaries.
- [ ] Allow applications to tell users which packages may need installation.
- [x] Support user-provided dictionaries in addition to system dictionaries.

Implemented with a read-only `LinuxSystemDictionaryProvider` which searches
the conventional system paths without creating missing directories. The
default service combines it with the higher-priority managed and user sources,
while the selected files are still loaded exclusively through portable
Spylls/PyThes. Missing-dictionary package guidance remains application- and
distribution-specific work; it must not trigger package installation.

---

# Phase 12 — Windows provider

- [x] Use application/user data directories.
- [x] Use `QStandardPaths` when Qt is available.
- [x] Support managed dictionaries.
- [x] Support manual import.
- [x] Prepare integration with `libreoffice-dictionaries-collection` through the `/dictionaries.json` file which contains the list to download and decompress all the dictionaries that were packaged from `/third-party/libreoffice-dictionaries-collection`
- [x] Do not require system-wide Hunspell.
- [x] Do not require DLL-based Hunspell.
- [x] Use Spylls and PyThes by default.

---

# Phase 13 — macOS provider

- [x] Use application/user data directories.
- [x] Use `QStandardPaths`.
- [x] Support managed dictionaries.
- [x] Support manual import.
- [x] Prepare integration with `libreoffice-dictionaries-collection` through the `/dictionaries.json` file which contains the list to download and decompress all the dictionaries that were packaged from `/third-party/libreoffice-dictionaries-collection`
- [x] Avoid native binary dependencies whenever possible.
- [x] Use Spylls and PyThes by default.

---

# Phase 14 — PersonalDictionary

Create a backend-independent personal dictionary.

Keep two clearly separated dictionary layers on every platform:

1. **Official/source dictionaries** are the Hunspell/LibreOffice dictionaries
   installed by the operating system, bundled with an application, downloaded
   by the managed provider or manually imported. Treat their `.aff`, `.dic`,
   `.dat` and `.idx` files as immutable and read-only even when the current
   process technically has permission to modify them. Package upgrades,
   reinstalls and dictionary refreshes may replace these files.
2. **Personal dictionaries** contain only words explicitly added by the user.
   Store them separately in toolkit-owned UTF-8 files and make only this layer
   editable, removable, exportable and importable.

A spelling lookup must accept a word when either the selected official
dictionary or the personal dictionary for the active locale accepts it. The
user-facing **Add to dictionary** action must therefore write only to the
personal dictionary; it must never append to a Hunspell `.dic` file or alter a
LibreOffice dictionary, including on Windows where bundled files may be
writable.

- [x] Store custom words by locale.
- [x] Add words.
- [x] Remove words.
- [x] List words.
- [x] Persist safely.
- [x] Use UTF-8 for our own generated personal dictionary files.
- [x] Support application-specific storage locations.
- [x] Support shared storage if explicitly configured.
- [x] Never modify LibreOffice/Hunspell source dictionaries.

---

# Phase 14A — Personal-dictionary backup and restore

Make words accumulated by users portable across reinstalls, computers,
operating systems, ChordFlow, ChordPages and other applications using the
toolkit.

- [x] Define a versioned, documented and platform-independent UTF-8 backup
  format.
- [x] Export the personal dictionary for the active locale.
- [x] Export all personal dictionaries in one backup.
- [x] Inspect and validate the complete backup before changing local data.
- [x] Provide import preview data containing locales and word counts for the
  future UI.
- [x] Import in **merge** mode: preserve existing personal words, add missing
  personal words and remove duplicates.
- [x] Import in explicit **replace** mode: replace only the selected personal
  dictionary or dictionaries; require the future UI to show a warning first.
- [x] Never merge into, replace or otherwise modify official Hunspell,
  LibreOffice or managed source dictionaries.
- [x] Normalize imported locale identifiers and words using the same rules as
  `PersonalDictionary`.
- [x] Reject unsupported versions, malformed data and unsafe paths without
  partially importing the backup.
- [x] Make restore transactional so a reported failure restores every existing
  personal dictionary unchanged.
- [x] Provide backend-independent APIs so ChordFlow and ChordPages can create
  and restore the same backup without duplicating logic.
- [x] Test merge conflicts, duplicate words, multiple locales, non-ASCII text,
  malformed backups, interrupted writes and Linux/Windows/macOS portability.

In this phase, the phrases **current dictionary**, **merge** and **replace**
always refer to the user's separate personal dictionary. They never refer to
the official spelling dictionaries used by Spylls, Hunspell or LibreOffice.

---

# Phase 15 — Ignore-word management

Implement separately from personal dictionaries.

- [x] Ignore once.
- [x] Ignore for current document.
- [x] Ignore for current session.
- [x] Clear ignored words.
- [x] Ensure ignored words do not modify permanent dictionaries.
- [x] Keep state isolated by normalized locale.
- [x] Use stable document and occurrence identifiers so repeated spell-check
  passes do not consume an ignore-once decision.
- [x] Keep the core implementation independent of Qt and filesystem storage.

---

# Phase 16 — Unicode tokenizer

Do not use limited patterns such as:

```python
[a-zA-ZÀ-ÿ]
```

Create Unicode-aware word tokenization.

Do not rely solely on `\b\w+\b`. The tokenizer must correctly preserve tokens
such as:

```text
Señor
creación
Straße
français
Москва
d’Artagnan
O'Connor
```

Evaluate Unicode properties such as `\p{L}` and `\p{M}` if the third-party
`regex` package provides a material correctness benefit. Avoid adding that
dependency if equivalent behavior can be implemented reliably with Python's
Unicode facilities.

- [x] Support Spanish accents.
- [x] Support `ñ`.
- [x] Support apostrophes.
- [x] Support linguistically valid hyphens.
- [x] Support Cyrillic.
- [x] Support Greek.
- [x] Prepare for additional scripts.
- [x] Exclude URLs.
- [x] Exclude email addresses.
- [x] Exclude numbers when appropriate.
- [x] Exclude configurable technical tokens.
- [x] Provide token positions in the original text.
- [x] Provide UTF-16 positions for future `QTextCursor` integration without
  losing exact Python source positions.
- [x] Preserve offsets exactly even when a token contains combining marks or a
  typographic apostrophe.
- [x] Provide a host-supplied token-filter interface so applications can exclude
  domain-specific tokens without coupling the core library to those domains.
- [x] Test `123`, `2026`, `x3`, URLs, `www` addresses and email addresses as
  configurable non-word exclusions.

---

# Phase 17 — LinguisticService

Create the main application-facing service.

Target API, example for spanish:

```python
service = LinguisticService(language="es_ES")

service.check_word("computadora")
service.suggestions("computdora")
service.synonyms("rápido")
```

- [x] Integrate `DictionaryRegistry`.
- [x] Integrate `SpellCheckerBackend`.
- [x] Integrate `ThesaurusBackend`.
- [x] Integrate `PersonalDictionary`.
- [x] Integrate ignore-word management.
- [x] Implement `set_language()`.
- [x] Implement `check_word()`.
- [x] Implement `suggestions()`.
- [x] Implement `synonyms()`.
- [x] Implement `available_languages()`.
- [x] Implement `capabilities(locale)`.
- [x] Add graceful error handling with bounded structured diagnostics and an
  opt-in strict mode.
- [x] Add bounded lazy backend caching; keep per-word result caching and
  revision invalidation in Phase 18.
- [x] Keep the service independent of widgets.
- [x] Keep spelling and thesaurus capabilities independently enableable.
- [x] Lazy-load thesaurus data only when synonyms are requested.
- [x] Ensure spell checking continues to work when no thesaurus exists for the
  active locale.

---

# Phase 18 — Caching

- [x] Cache spelling results by `(locale, word)`.
- [x] Cache suggestions by `(locale, word)`.
- [x] Cache thesaurus results by `(locale, word)`.
- [x] Invalidate caches when dictionaries change.
- [x] Invalidate relevant entries when personal dictionary changes.
- [x] Invalidate relevant entries when a personal word is removed.
- [x] Invalidate language-dependent caches whenever the language changes.
- [x] Use bounded caches.
- [x] Benchmark memory consumption.

---

# Phase 19 — Qt integration architecture

Create a separate Qt integration package.

Suggested structure:

```text
qt/
├── decorator.py
├── spell_highlighter.py
├── context_menu.py
├── thesaurus_dialog.py
├── dictionary_manager.py
└── settings.py
```

Core linguistic logic must remain usable without importing Qt widgets.

- [x] Create the separate `pyqt6_linguistic_tools.qt` package.
- [x] Establish module ownership for decorator, highlighter, context menu,
  thesaurus dialog, dictionary download manager and settings.
- [x] Keep imports one-directional from the optional Qt layer to the core.
- [x] Ensure importing the core never imports PyQt6.
- [x] Ensure importing the lightweight Qt boundary does not eagerly import
  `QtCore` or `QtWidgets`.
- [x] Add lazy PyQt6 runtime detection and stable optional-dependency errors.
- [x] Add a `PyQt6>=6.6` optional package extra without changing core
  dependencies.
- [x] Define validated shared UI defaults without persisting `QSettings` yet.
- [x] Document host ownership, translation, lifecycle and module boundaries.

---

# Phase 20 — Sonnet-inspired decorator

Implement a Python/PyQt6 equivalent of Sonnet's decorator concept.

Goal:

```python
editor = QTextEdit()

integration = LinguisticTextEditDecorator(
    editor,
    service
)
```


- [x] Do not require subclassing `QTextEdit`.
- [x] Do not require subclassing `QPlainTextEdit`.
- [x] Attach behavior to existing editors.
- [x] Allow removal/disabling of integration.
- [x] Preserve host application's existing context menu.
- [x] Preserve host application's signals and behavior.
- [x] Allow host applications to register custom context-action providers;
  Phase 25 invokes them when composing the visible menu.
- [x] Allow host applications to register domain-specific token filters.
- [x] Expose explicit enable/disable methods without requiring editor
  subclassing, for example `integration.set_spellcheck_enabled(False)`.
- [x] Allow thesaurus integration to be disabled independently.

---

# Phase 21 — QTextEdit support

- [x] Support existing `QTextEdit` instances.
- [x] Detect word under cursor with tokenizer-consistent Unicode boundaries and
  exact Qt UTF-16 positions.
- [x] Highlight misspellings through the shared `SpellCheckHighlighter`.
- [x] Replace misspelled words through a stale-safe, undoable `QTextCursor`
  edit that preserves surrounding rich text.
- [x] Integrate the additive context menu.
- [x] Open the reusable modeless thesaurus UI implemented in Phase 26.
- [x] Change each editor's language independently and refresh asynchronous
  highlighting without mutating a shared service's default language.
- [x] Enable/disable spell checking.

---

# Phase 22 — QPlainTextEdit support

- [x] Support existing `QPlainTextEdit` instances.
- [x] Provide parity with the current `QTextEdit` cursor operations: Unicode
  detection, checking, suggestions, replacement and independent enable state.
- [x] Test large plain-text documents with 20,001 blocks.
- [x] Tokenize only the cursor's current block and verify read-only queries do
  not edit the document or request viewport repainting.

---

# Phase 23 — QSyntaxHighlighter

Create:

```text
SpellCheckHighlighter
```

- [x] Use `QSyntaxHighlighter`.
- [x] Underline misspelled words.
- [x] Prefer a red wave underline where supported.
- [x] Do not perform expensive suggestion generation inside `highlightBlock()`.
- [x] Avoid re-checking unchanged words with a bounded per-locale LRU cache.
- [x] Rehighlight only blocks containing a specifically invalidated word.
- [x] Allow configurable visual style through a copied `QTextCharFormat`.
- [x] Allow disabling highlighting separately from linguistic services.
- [x] Keep the highlighter's responsibility narrow: tokenize, apply configured
  filters, query cached spelling status and underline misspellings.
- [x] Never download dictionaries, inspect package managers, rescan the whole
  filesystem or rebuild an engine from the highlighter.

---

# Phase 24 — Asynchronous spell checking

The UI must remain responsive.

- [x] Add single-shot debounce after typing.
- [x] Default to 300 ms through configurable `QtLinguisticSettings.debounce_ms`.
- [x] Move cache-miss engine operations outside the GUI thread.
- [x] Use `QThreadPool` for reusable worker infrastructure.
- [x] Use one `QRunnable` for each unique-word batch.
- [x] Never create one thread or runnable per word.
- [x] Signal cancellation to obsolete jobs and stop between word checks.
- [x] Ignore results with stale generations, locales or document lifetimes.
- [x] Test a 5,001-block plain-text document.
- [x] Test a 4,096-character word.
- [x] Test rapid typing, one-batch behavior and event-loop responsiveness.

---

# Phase 25 — Context menu

Create reusable context-menu integration.

For misspelled words, provide:

```text
Suggestion 1
Suggestion 2
Suggestion 3
────────────
Ignore
Ignore All
Add to Dictionary
────────────
Synonyms >
Open Thesaurus...
────────────
Language >
```

- [x] Keep standard, registered and provider-supplied application actions.
- [x] Insert linguistic actions cleanly and support host-built custom menus.
- [x] Replace words through the decorator's stale-safe cursor operation.
- [x] Support configurable suggestion count.
- [x] Support a bounded synonyms submenu.
- [x] Support a checked language submenu with localized display names.
- [x] Allow applications to disable individual actions.
- [x] Show spelling suggestions only for misspelled words.
- [x] Allow synonyms and language selection for correctly spelled words without
  manufacturing a spelling error.
- [x] Keep every library-owned action string translatable, using English source
  strings.
- [x] Bound inline suggestions and synonyms so context menus do not become
  enormous; `More synonyms…` opens the complete reusable dialog.

---

# Phase 26 — Thesaurus dialog

Create a reusable `ThesaurusDialog`.

- [x] Show the queried word.
- [x] Show meanings.
- [x] Show parts of speech.
- [x] Show nested synonyms.
- [x] Allow selecting a meaning or synonym.
- [x] Allow stale-safe replacement in the editor.
- [x] Allow searching the selected meaning or synonym.
- [x] Add branching navigation history.
- [x] Add Back.
- [x] Add Forward.
- [x] Handle no-result cases explicitly.
- [x] Keep every library-owned UI string translatable from English source text.
- [x] Replace exactly the original word under the cursor when selected.
- [x] Preserve simple capitalization where safe (`word`, `Word`, `WORD`).
- [x] Do not attempt unsupported morphological transformations that could
  produce an incorrect replacement.
- [x] Hide the "Part of speech" column and show a note when a MyThes data set
  (such as the Spanish LibreOffice thesaurus) uses `-` and provides no
  grammatical categories.
- [x] Copy the result in one action as HTML/RTF with bold meaning groups and
  synonym bullets for LibreOffice, plus Markdown with `**bold**` groups and
  `-` bullets for Markdown editors.

---

# Phase 27 — Language selection

- [x] Show available locales.
- [x] Show friendly language names.
- [x] Show spelling availability.
- [x] Show thesaurus availability.
- [x] Support regional variants.
- [x] Remember default language.
- [x] Allow per-document language so editors sharing one service do not change
  each other's active locale.
- [x] Store settings using an optional host-provided `QSettings` adapter in the
  Qt layer, without imposing application or organization identifiers.
- [x] On language changes, cancel obsolete asynchronous work, load the relevant
  personal dictionary, invalidate the editor's locale-bound spelling status
  cache, and update thesaurus availability when the menu is rebuilt. Preserve
  reusable service results by their locale keys; the bounded backend LRU
  unloads a portable dictionary only when it is actually evicted.
- [x] Test repeated sequences such as
  `es_ES → de_DE → ru_RU → fr_FR → es_ES`.

---

# Phase 28 — Automatic language detection

Inspired by Sonnet, but implemented independently in Python.

This is not required for the first stable release.

- [ ] Design language detector interface.
- [ ] Do not tightly couple detection to spell checking.
- [ ] Evaluate lightweight Python solutions.
- [ ] Allow applications to disable automatic detection.
- [ ] Support manual language override.
- [ ] Test mixed-language documents.
- [ ] Avoid changing language aggressively while users type.

---

# Phase 29 — Dictionary Download Manager

Create reusable UI for dictionaries.

- [x] List detected languages, including application-owned bundles shadowed by
  a higher-priority source.
- [x] Show locale.
- [x] Show dictionary source.
- [x] Show spelling status.
- [x] Show thesaurus status.
- [x] Show file paths in an advanced/details view.
- [x] Allow manual dictionary import with deep validation outside the GUI
  thread.
- [x] Allow removal of direct app-managed and manually imported bundles with
  explicit confirmation and path-containment checks.
- [x] Never remove Linux system dictionaries: generic/system providers expose
  no removal method and their rows keep the removal action disabled.
- [x] Provide a host-delegated Qt signal and an in-app verified downloader:
  HTTPS streaming, exact size/SHA-256 checks, safe extraction, deep validation,
  and atomic publication. The base manager retains the host-delegated mode.
- [x] Integrate the validated `dictionaries.json` metadata from
  `libreoffice-dictionaries-collection`. The 57-entry catalog now ships as
  package data in the toolkit and is loaded with
  `load_bundled_dictionary_catalog()`. Regenerate it with SHA-256 checksums and
  `spelling`/`thesaurus` capability flags; entries without SHA-256 remain
  visibly unverified and non-downloadable, and hosts can now enable verified
  downloads.
- [x] Provide embeddable `DictionaryDownloadManagerWidget` and a large
  1180×720 `DictionaryDownloadManagerDialog` wrapper with search,
  state/component filters, capability badges, installed/available groups, a
  details panel, progress, and install/remove actions.
- [x] Integrate the Dictionary Download Manager into ChordFlow and ChordPages so
  both can install spelling and thesaurus bundles on Windows and macOS, refresh
  their shared service, and attach the toolkit decorator to every editor.
- [x] Make the download window modeless, movable, resizable from any corner,
  minimizable/maximizable, screen-aware on small displays, and persistent across
  sessions through saved geometry.
- [x] Ship toolkit-owned Spanish and English `.ts` sources and compiled `.qm`
  catalogs plus `install_toolkit_translations()`, while keeping host
  translators independent and override-capable.

---

# Phase 30 — Error handling

- [x] Never crash the host application because one dictionary is malformed;
  tolerant services return conservative spelling, suggestion and thesaurus
  fallbacks while strict mode remains available for tests and tools.
- [x] Return bounded `LinguisticServiceDiagnostic` values with operation,
  locale, component, backend, path, disabled state, and original cause.
- [x] Log backend failures through the reusable standard-library
  `logging_diagnostic_handler` bridge without imposing host logging policy.
- [x] Detect missing files through typed backend and provider errors.
- [x] Detect encoding errors during validation and preserve runtime causes in
  diagnostics.
- [x] Detect malformed Hunspell dictionaries through deep Spylls validation
  and runtime `DictionaryLoadError` isolation.
- [x] Detect malformed MyThes files through deep PyThes validation and runtime
  `DictionaryLoadError` isolation.
- [x] Disable only the failing exact `(locale, spelling/thesaurus)` component,
  suppress repeated load attempts, and allow explicit retry or registry
  refresh after repair.
- [x] Keep other components, languages and healthy providers available when a
  backend or provider fails.

---

# Phase 31 — Tests

The engine-level fast, curated and full-corpus suites are defined in the
mandatory preliminary stage. This phase adds toolkit service and Qt integration
coverage on top of those suites.

## Unit tests

- [x] Tokenizer.
- [x] Registry, including priority, regional fallback, caching, refresh,
  tolerant service discovery and strict direct discovery.
- [x] Directory, managed and user providers, including safe import/removal.
- [x] Personal dictionary.
- [x] Ignore-word management.
- [x] Spylls backend, including lazy load, unload, lookup, suggestions, missing
  pairs, malformed dictionaries and real-corpus contracts.
- [x] PyThes backend, including lazy load, unload, lookup, missing entries,
  meanings, synonyms, malformed data and real-corpus contracts.
- [x] LinguisticService.
- [x] Caching.
- [x] UTF-8 and legacy encoding handling through small validation fixtures and
  real Spylls/PyThes corpus matrices.
- [x] Backend resolver selection, unavailable/unknown requests, diagnostics,
  fallback control and invalid backend factories.
- [x] Portable backend contracts that do not expose concrete Spylls/PyThes
  implementation types.
- [x] Unicode tokenizer cases: `Señor`, `creación`, `Straße`, `français`,
  `Москва`, `d’Artagnan` and `O'Connor`.
- [x] Language switching, cache invalidation and personal-dictionary reload.
- [x] Spell-check-only languages, thesaurus-only languages and missing optional
  resources.
- [x] Explicit skips with a setup reason when the optional corpus is absent;
  tests must not pretend that a resource exists.
- [x] PyThes lookup for existing/missing Unicode words, multiple meanings and
  duplicate synonyms.
- [x] Verify that the service layer exposes backend suggestions unchanged;
  do not hard-code results that are not guaranteed by the selected dictionary
  version.

## Qt tests

- [x] QTextEdit cursor detection, checking, suggestions and exact replacement.
- [x] QPlainTextEdit cursor-operation parity and large-document behavior.
- [x] QSyntaxHighlighter behavior, caching, style and targeted invalidation.
- [x] Context-menu preservation, action scopes, bounds and extension hooks.
- [x] Thesaurus display, navigation, no-result and editor-replacement behavior.
- [x] Language changes, including independent editors, regional variants,
  repeated switching, persistence, and explicit locale routing.
- [x] Cleanup/decorator removal.
- [x] Enable/disable spelling and thesaurus independently.
- [x] Exact replacement under the cursor and safe capitalization preservation.
- [x] Bounded suggestion/synonym menus and translatable actions.

---

# Phase 32 — Language test matrix

Start with:

- [x] English (`en_US`).
- [x] Spanish (`es_EC`).
- [x] French (`fr`).
- [x] German (`de_DE_frami`).
- [x] Italian (`it_IT`).
- [x] Portuguese (`pt_BR` and `pt_PT` as independent regional cases).
- [x] Dutch (`nl_NL`).

Then extend to:

- [x] Polish (`pl_PL`).
- [x] Russian (`ru_RU`).
- [x] Ukrainian (`uk_UA`).
- [x] Greek (`el_GR`).
- [x] Turkish (`tr_TR`).
- [x] Other available LibreOffice languages through complete registry
  discovery, including explicit checks for Afrikaans, Arabic, Bulgarian,
  Hebrew, Hindi, Korean, Thai and Vietnamese and at least twenty languages
  beyond the curated acceptance matrix.

Representative acceptance words should include, when the corresponding real
dictionary is available:

```text
Spanish: Canta, Toda, maravillas, creación, Señor
German:  Haus, Straße, schön, Deutschland
Russian: Москва, привет, Россия
French:  français, création, école
```

Use clearly invented misspellings alongside valid words. Expected results must
come from the pinned real dictionary or its recorded compatibility baseline,
not from a second hard-coded word list in the application.

Implemented in `tests/corpus/test_language_matrix.py`: every curated locale
checks all recorded valid words plus a clearly invented `zzqxx…` word against
the portable Spylls backend and verifies the loaded locale and encoding.

---

# Phase 33 — Platform test matrix

## Linux

- [x] Debian 13 base (local AVL-MXe 25.2 execution).
- [ ] Ubuntu.
- [x] MX Linux family (local AVL-MXe 25.2 execution).
- [x] System Hunspell dictionaries.
- [x] System MyThes dictionaries.
- [x] User dictionaries.
- [x] Spylls/PyThes reading system-installed dictionary files.
- [ ] Portable fallback when native shared libraries are absent.

The local platform smoke test passed with the packaged `es_EC` Hunspell and
MyThes files and selected only the `spylls` and `pythes` backends. This host
does contain `libhunspell` and `libmythes`, so absence of those shared libraries
is deliberately left unchecked until it is executed in a suitable clean image.
See `docs/platform-testing.md` in the toolkit repository.

## Windows

- [ ] Windows 10.
- [ ] Windows 11.
- [ ] Virtual environment.
- [ ] App-managed dictionaries.
- [ ] Packaged executable.
- [ ] Spylls/PyThes operation without Hunspell/MyThes DLLs.

## macOS

- [ ] Intel macOS where available.
- [ ] Apple Silicon where available.
- [ ] Virtual environment.
- [ ] App-managed dictionaries.
- [ ] Packaged application.
- [ ] Spylls/PyThes operation without bundled native linguistic libraries.

---

# Phase 34 — GitHub Actions

- [x] Linux CI.
- [x] Windows CI.
- [x] macOS CI.
- [x] Multiple supported Python versions.
- [x] Run `pytest`.
- [x] Run typing checks.
- [x] Test Spylls loading.
- [x] Test PyThes loading.
- [x] Test Unicode.
- [x] Test representative legacy encodings.
- [x] Run the fast engine suite on every job.
- [x] Make the curated LibreOffice corpus suite available by manual dispatch.
- [x] Make the full corpus suite available by manual dispatch.
- [x] Upload the machine-readable dictionary compatibility report.
- [x] Run Qt tests headlessly where possible.
- [ ] Prevent stable releases when critical tests fail.

Implemented in the standalone toolkit with separate manual-only fast and
corpus workflows. No workflow runs on pushes, pull requests, tags, or a
schedule. Corpus report uploads are opt-in and retained for only three days to
control GitHub Actions storage and notifications.
Only the Spylls and PyThes runtime submodules are initialized, avoiding the
unnecessary Hunspell, MyThes, and Sonnet reference-source downloads. Corpus
jobs can optionally upload the richer locale-by-locale compatibility report
alongside the existing JUnit XML. Release protection remains visible work
rather than being bypassed. Static typing now checks the complete core and Qt
source tree under the Python 3.10 contract, with no toolkit-package exclusions;
see `docs/continuous-integration.md`.

---

# Phase 35 — Examples

Create standalone examples that do not depend on GuitarChordStudio.

- [x] `basic_qtextedit.py`.
- [x] `basic_qplaintextedit.py`.
- [x] `spellcheck_demo.py`.
- [x] `thesaurus_demo.py`.
- [x] `dictionary_manager_demo.py`.
- [x] `full_demo.py`.

The full demo should prove that another PyQt6 application can integrate the toolkit with minimal code.

---

# Phase 36 — Public API

Target a clean public API such as:

```python
from pyqt6_linguistic_tools import LinguisticService
from pyqt6_linguistic_tools.qt import LinguisticTextEditDecorator

service = LinguisticService(language="en_US")

decorator = LinguisticTextEditDecorator(
    editor,
    service
)
```

or:

```python
from pyqt6_linguistic_tools import LinguisticService
from pyqt6_linguistic_tools.qt import LinguisticTextEditDecorator

service = LinguisticService(language="es_ES")

decorator = LinguisticTextEditDecorator(
    editor,
    service
)
```

- [x] Define public modules.
- [x] Hide implementation details.
- [x] Document stable APIs.
- [x] Use semantic versioning.
- [x] Add deprecation policy.
- [x] Avoid breaking applications unnecessarily.

---

# Phase 37 — Documentation

- [x] Architecture overview.
- [x] Create `docs/linguistics-architecture.md`.
- [x] Installation.
- [x] Submodule installation.
- [x] Recursive cloning.
- [x] Spylls backend.
- [x] PyThes backend.
- [x] Portable default backend policy.
- [x] LibreOffice corpus test configuration.
- [x] Dictionary formats.
- [x] Encoding behavior.
- [x] Linux dictionary discovery.
- [x] Windows dictionary handling.
- [x] macOS dictionary handling.
- [x] QTextEdit integration.
- [x] QPlainTextEdit integration.
- [x] Context-menu customization.
- [x] Thesaurus usage.
- [x] Personal dictionary.
- [x] Host-application integration.

---

# Phase 38 — Integration into GuitarChordStudio

Only integrate after the standalone library is functional.

- [x] Initialize the nested submodules recursively.
- [x] Import `pyqt6-linguistic-tools`.
- [x] Use the same `LinguisticService` and Qt integration in ChordFlow and
  ChordPages.
- [x] Keep backend and platform selection out of ChordFlow and ChordPages.
- [x] Keep GuitarChordStudio-specific code outside the library.
- [x] Remove duplicated linguistic logic from GuitarChordStudio where appropriate.
- [x] Integrate spell checking.
- [x] Integrate suggestions.
- [x] Integrate personal dictionary.
- [x] Integrate ignore-word actions.
- [x] Integrate synonyms.
- [x] Integrate thesaurus dialog, including ChordPages' Tools → Synonyms
  action for the selected page word.
- [x] Use a compact 540×480 thesaurus window, make it resizable, and remember
  the user's last position and size.
- [x] Match LibreOffice's thesaurus controls: current word, installed
  thesaurus language selector, numbered alternatives, editable replacement
  field, and Replace/Cancel actions.
- [x] Bring the same tab context menu and icon set to ChordFlow.
- [x] Add the Ksnip-style ChordPages tab context menu with custom tab/action
  icons, safe close/prompt behavior, save/rename/copy/delete and folder opening.
- [x] Add `chardet`-backed legacy text detection to ChordPages and a dedicated
  encoding/line-ending chooser for ChordFlow's Save Encoding As.
- [x] Add ChordPages recent-file reopening plus persistent encoding and
  line-ending status.
- [x] Add ChordPages edit-action toolbar icons, compact controls, a clickable
  zoom percentage menu, and Ctrl+wheel zoom.
- [x] Add ChordFlow's persisted dark/light/system theme selector and a matching
  About dialog with credits, clickable links, and theme-aware colors.
- [x] Move application catalogs to the shared root `translations/` directory
  and add the ChordPages About dialog with credits and clickable links.
- [x] Add ChordPages Options/Edit menus, configurable icon sizes, compact tabs
  and toolbar, 140% default zoom, page centering, and dark page colors.
- [x] Store both applications' settings in `settings.json`, add optional
  Enchant `.dic` import/export, and expose the dictionary folder plus personal
  backup/restore actions.
- [x] Move both applications to one shared `GuitarChordStudio` configuration
  and data root, remove the LibreOffice corpus submodule, and make dictionary
  downloads use the shared managed/user/personal directories.
- [x] Remove the context-menu language submenu from ChordFlow and ChordPages
  while keeping language selection in the main menus.
- [x] Repair ChordPages' page-editor spelling highlighter and add a
  regression test covering chords, system dictionaries and typing.
- [x] Consolidate ChordPages on the toolkit's Linux/system dictionary
  provider, remove its legacy ChordFlow fallback, show dictionary sources, and
  cover system-only discovery.
- [x] Expose the thesaurus as the embeddable `ThesaurusWidget` plus a thin
  `ThesaurusDialog`, and add `create_service()` plus a no-pip Git-submodule
  bootstrap for third-party PyQt6 applications.
- [x] Integrate language settings.
- [x] Implement a GuitarChordStudio-owned `is_chord_token(token)` filter using
  the existing chord parser/grammar rather than duplicating it with a new
  regular expression inside the linguistic library.
- [x] Pass that filter through the library's generic host token-filter API.
- [x] Confirm that chord symbols such as `A`, `Am`, `A#m`, `Bb`, `C#m7`,
  `Fmaj7`, `Gsus4`, `D/F#` and `Cadd9` are never sent to Spylls. The shared
  chord grammar lives in `chordflow.chord_transposer` (`is_chord_symbol`) and
  the filter reconstructs the source chunk, so the `m` fragment that the
  tokenizer splits out of `A#m`/`C#m7` is excluded as well.
- [x] Add a GuitarChordStudio integration acceptance test using a realistic
  lyrics-and-chords document:

  ```text
  INTRO X3
  A#m   G#   F#

  VERSE
  C#       G#       A#m      G#    F#
  Mi Cristo, mi Rey, nadie es como tú
  C#       F#       G#
  Toda mi vida, quiero exaltar,
  A#m      B        G#
  las maravillas de tu amor
  ```

- [x] Verify that chords/non-word markers are ignored while ordinary Spanish
  words are checked according to the active dictionary. Verified on Linux by
  `chordflow/tests/test_integration_acceptance.py` with the pinned LibreOffice
  `es_ES` dictionary: only the lyric words survive the token filter and every
  one of them is accepted.
- [x] Verify that a misspelling such as `marabillas` exposes the suggestions
  returned by the active pinned dictionary, including `maravillas` when that
  dictionary actually provides it. Verified on Linux: the test skips when the
  active dictionary does not accept `maravillas` and otherwise requires it in
  the suggestion list.
- [x] Test Linux.
- [ ] Test Windows.
- [ ] Test macOS.
- [ ] Verify no regressions in existing GuitarChordStudio features. The
  automated ChordFlow suite passes; a manual GUI regression pass is still
  pending.

---

# Phase 39 — Reuse in another PyQt6 application

This is a mandatory milestone before version `1.0.0`.

- [x] Integrate the library into at least one second PyQt6 program.
- [x] Confirm that no GuitarChordStudio imports exist.
- [x] Confirm application-specific settings stay isolated.
- [x] Confirm the library works as a Git submodule.
- [x] Confirm nested Spylls and PyThes submodules initialize correctly.
- [x] Document the reuse procedure.

---

# Phase 40 — First stable release

Target:

```text
1.0.0
```

Requirements:

- [x] Spell checking works on Linux.
- [ ] Spell checking works on Windows.
- [ ] Spell checking works on macOS.
- [x] Spylls is the tested portable spelling backend on all three platforms.
- [x] PyThes is the tested portable thesaurus backend on all three platforms.
- [x] Linux automatically discovers and uses supported system dictionaries.
- [x] Windows and macOS do not require native Hunspell/MyThes libraries.
- [x] Suggestions work.
- [x] MyThes thesaurus works.
- [x] Personal dictionaries work.
- [x] Ignore-word support works.
- [x] QTextEdit integration works.
- [x] QPlainTextEdit integration works.
- [x] Context menu works.
- [x] Thesaurus dialog works.
- [x] Unicode handling is robust.
- [x] Legacy dictionary encodings are supported.
- [x] Automated tests pass.
- [x] Documentation is complete.
- [x] Standalone demo works.
- [x] GuitarChordStudio integration works.
- [x] At least one additional PyQt6 application uses the library successfully.
- [x] Publish release `1.0.0`.

---

# Architectural principles that must not be violated

- [x] Keep linguistic engines separate from Qt widgets.
- [x] Keep dictionary discovery separate from dictionary parsing.
- [x] Keep platform differences inside providers.
- [x] Do not place Windows/Linux/macOS conditionals throughout editor code.
- [x] Maintain one repository and one public API for every platform.
- [x] Use Spylls and PyThes as the initial portable backends on every platform.
- [x] Do not require native Hunspell DLL/SO/dylib for the initial architecture.
- [x] Treat native Hunspell/MyThes engines as optional replaceable backends.
- [x] Do not require Sonnet.
- [x] Do not require KDE Frameworks.
- [x] Do not convert all dictionaries to UTF-8 unnecessarily.
- [x] Do not subclass QTextEdit merely to obtain spell checking when a decorator/integration layer can be used.
- [x] Do not tightly couple applications to Spylls.
- [x] Do not tightly couple applications to PyThes.
- [x] Keep backends replaceable.
- [x] Keep the public API small.
- [x] Preserve Unicode internally.
- [x] Fail gracefully when a dictionary is unavailable or malformed.
- [x] Do not hard-code a GuitarChordStudio path in the standalone library.

---

# Final target architecture

```text
Host PyQt6 application
          │
          ▼
pyqt6-linguistic-tools
          │
          ├──────────── Qt Integration ────────────┐
          │                                         │
          │     LinguisticTextEditDecorator         │
          │     SpellCheckHighlighter               │
          │     ContextMenuIntegration              │
          │     ThesaurusDialog                     │
          │                                         │
          └──────────────────┬──────────────────────┘
                             │
                             ▼
                    LinguisticService
                             │
            ┌──────────────┼──────────────┐
            │              │              │
            ▼              ▼              ▼
   BackendResolver  DictionaryRegistry  Settings/PersonalDictionary
            │              │
      ┌─────┴─────┐        ┌───────┼───────┐
      ▼           ▼        ▼       ▼       ▼
 SpellCheckerBackend  ThesaurusBackend  Linux  Managed  User
      │           │        system   files   files
 ┌───┴───┐   ┌───┴────┐
 ▼       ▼   ▼        ▼
Spylls  Native* PyThes  Native*
 │               │
 ▼               ▼
.aff/.dic         .dat/.idx

* Optional and deferred; portable Spylls/PyThes remain the fallback.
```

Sonnet was only an architectural reference and is outside this runtime
architecture. It was studied from a temporary submodule that has been removed;
the notes are in
`libs/pyqt6-linguistic-tools/docs/hunspell-sonnet-mythes-study.md`.

---

# Phase 41 — OPTIONAL POST-1.0 native Linux backends (last)

This is deliberately the final and optional phase. Do not spend implementation
or investigation effort here until the complete Spylls/PyThes path works to the
quality required by version `1.0.0` in ChordFlow, ChordPages and the independent
reuse example.

Discovering Linux system dictionary **files** earlier in the roadmap does not
activate this phase: Spylls and PyThes can read those files without loading
`libhunspell.so` or `libmythes.so`.

## Go/no-go decision before implementation

- [ ] Confirm that every portable `1.0.0` requirement and test passes first.
- [ ] Measure an actual performance, memory, compatibility or distribution
  problem that a native backend could solve.
- [ ] Estimate implementation, CI, packaging, security, licensing and ongoing
  maintenance cost.
- [ ] Decide explicitly whether the measured benefit justifies that cost.
- [ ] If no material benefit exists, close this phase as `not planned`; native
  integration is not required for project completeness.

## Native work, only after a positive go decision

- [ ] Implement `NativeHunspellBackend` only behind `SpellCheckerBackend`.
- [ ] Prefer distribution-provided Hunspell libraries on Linux; never install
  packages automatically or request root privileges.
- [ ] Implement `NativeMyThesBackend` only behind `ThesaurusBackend` and only if
  separate measurements justify it.
- [ ] Keep native dependencies optional at installation and runtime.
- [ ] Fall back safely to Spylls/PyThes when a native engine cannot load.
- [ ] Run the same backend contracts and LibreOffice dictionary conformance
  tests against portable and native implementations.
- [ ] Add native lifecycle stress tests covering repeated create, check,
  suggest, result release, destruction and language switching.
- [ ] Check for leaks, invalid frees, stale handles and encoding changes.
- [ ] Document behavioral differences instead of pretending portable and
  native engines are identical.
- [ ] Do not change the public service, Qt integration, ChordFlow or ChordPages
  APIs to accommodate a native backend.
- [ ] Do not create Linux- or Windows-specific copies of the core, Qt layer,
  registry, settings, tests or documentation.
- [ ] If native packaging needs a separate distribution, publish a small
  optional plugin such as `pyqt6-linguistic-tools-native-hunspell`, not a fork
  of the complete toolkit.
- [ ] Consider native backends for Windows or macOS only in a later proposal
  supported by separate evidence; they are outside this phase.
