"""Desktop integration metadata for the Debian package."""

from __future__ import annotations

import configparser
import shutil
import subprocess
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
PACKAGING = ROOT / "packaging"
DESKTOP_FILES = (
    PACKAGING / "io.github.wachin.ChordFlow.desktop",
    PACKAGING / "io.github.wachin.ChordPages.desktop",
)
APPSTREAM_FILES = (
    PACKAGING / "io.github.wachin.ChordFlow.appdata.xml",
    PACKAGING / "io.github.wachin.ChordPages.appdata.xml",
)


def _desktop_entry(path: Path) -> configparser.ConfigParser:
    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str
    parser.read(path, encoding="utf-8")
    return parser


def test_launchers_register_plain_text_files():
    expected = {
        "io.github.wachin.ChordFlow.desktop": (
            "chordflow",
            "chordflow",
        ),
        "io.github.wachin.ChordPages.desktop": (
            "chordpages",
            "chordpages",
        ),
    }
    for path in DESKTOP_FILES:
        parser = _desktop_entry(path)
        entry = parser["Desktop Entry"]
        binary, icon = expected[path.name]
        assert entry["Type"] == "Application"
        assert entry["Exec"] == f"{binary} %F"
        assert entry["TryExec"] == binary
        assert entry["Icon"] == icon
        assert entry["Terminal"] == "false"
        assert "text/plain" in {
            mime.strip() for mime in entry["MimeType"].split(";") if mime
        }
        assert "Utility" in entry["Categories"]
        assert "TextEditor" in entry["Categories"]


def test_appstream_metadata_matches_desktop_entries():
    for path in APPSTREAM_FILES:
        root = ET.parse(path).getroot()
        component_id = root.findtext("id")
        assert root.attrib["type"] == "desktop-application"
        assert component_id == (
            path.name.removesuffix(".appdata.xml") + ".desktop"
        )
        assert component_id.endswith(".desktop")
        assert root.findtext("metadata_license") == "CC0-1.0"
        assert root.findtext("project_license") == "GPL-3.0-or-later"
        assert (
            root.findtext("launchable")
            == component_id
        )
        binary = root.findtext("provides/binary")
        assert binary in ("chordflow", "chordpages")
        assert root.findtext("developer/name")
        assert root.findtext("summary")
        assert root.findtext("description")


def test_debian_install_rules_cover_desktop_metadata_and_icons():
    install_path = ROOT / "debian" / "chordflow.install"
    lines = [
        line.split()
        for line in install_path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    ]
    sources = {source for source, _destination in lines}
    destinations = {destination for _source, destination in lines}

    for path in (*DESKTOP_FILES, *APPSTREAM_FILES):
        assert str(path.relative_to(ROOT)) in sources
    assert "usr/share/applications" in destinations
    assert "usr/share/metainfo" in destinations
    assert "usr/share/icons/hicolor/scalable/apps" in destinations
    assert "chordflow/assets/chordflow.svg" in sources
    assert "chordpages/assets/chordpages.svg" in sources
    assert all((ROOT / source).is_file() for source in sources)


def test_python_package_installs_both_applications():
    with (ROOT / "pyproject.toml").open("rb") as handle:
        data = tomllib.load(handle)
    assert set(data["project"]["gui-scripts"]) >= {
        "chordflow",
        "chordpages",
    }
    assert "guitarchordstudio_paths" in data["tool"]["setuptools"]["py-modules"]
    find = data["tool"]["setuptools"]["packages"]["find"]
    assert "libs/pyqt6-linguistic-tools/src" in find["where"]
    assert "libs/pyqt6-linguistic-tools/libs/spylls" in find["where"]
    assert "libs/pyqt6-linguistic-tools/libs/pythes" in find["where"]
    assert {"pyqt6_linguistic_tools*", "spylls*", "pythes*"} <= set(
        find["include"]
    )
    assert (
        "share/chordpages/translations"
        in data["tool"]["setuptools"]["data-files"]
    )
    assert (
        "share/chordflow/resources"
        not in data["tool"]["setuptools"]["data-files"]
    )
    assert not any(
        pattern.startswith("dicts/")
        for pattern in data["tool"]["setuptools"]["package-data"]["chordflow"]
    )
    rules = (ROOT / "debian" / "rules").read_text(encoding="utf-8")
    control = (ROOT / "debian" / "control").read_text(encoding="utf-8")
    depends = control.split("Depends:", 1)[1].split("Description:", 1)[0]
    assert "--buildsystem=pybuild" in rules
    assert "override_dh_auto_test" in rules
    assert "desktop-file-utils" in control
    assert "python3-pyqt6.qtsvg" in control
    assert "README.md" in (ROOT / "debian" / "docs").read_text(
        encoding="utf-8"
    )
    assert "hunspell" in depends
    assert "mythes" in depends
    for package in (
        "hunspell",
        "hunspell-es",
        "hunspell-en-us",
        "mythes",
        "mythes-es",
        "mythes-en-us",
    ):
        assert package in depends


def test_reference_guides_stay_out_of_packages():
    guides = (
        ROOT
        / "docs"
        / "reference"
        / "ksnip"
        / "AI_AGENT_GUIDE_tab_context_menu.md",
        ROOT
        / "docs"
        / "reference"
        / "notepad-plus-plus"
        / "AI_AGENT_GUIDE_notepadpp_features.md",
    )
    for guide in guides:
        assert guide.is_file()

    install_sources = {
        line.split()[0]
        for line in (ROOT / "debian" / "chordflow.install")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.strip() and not line.startswith("#")
    }
    assert not any(source.startswith("docs/") for source in install_sources)

    debian_docs = {
        line.strip()
        for line in (ROOT / "debian" / "docs")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.strip() and not line.startswith("#")
    }
    assert not any(path.startswith("docs/") for path in debian_docs)

    with (ROOT / "pyproject.toml").open("rb") as handle:
        data = tomllib.load(handle)
    setuptools = data["tool"]["setuptools"]
    assert all(
        not pattern.startswith("docs/")
        for patterns in setuptools["package-data"].values()
        for pattern in patterns
    )
    assert all(
        not destination.startswith("docs/")
        for destination in setuptools["data-files"]
    )

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for guide in guides:
        assert str(guide.relative_to(ROOT)) in readme


def test_legacy_dictionary_duplicates_and_tools_are_removed():
    assert (ROOT / "resources" / "dicts").is_dir()
    assert not (ROOT / "dicts").exists()
    assert not (ROOT / "resources" / "hunspell").exists()
    assert not (ROOT / "tools").exists()
    assert (ROOT / "guitarchordstudio_paths.py").is_file()


@pytest.mark.skipif(
    shutil.which("desktop-file-validate") is None,
    reason="desktop-file-validate is not installed",
)
def test_desktop_files_pass_desktop_file_validate():
    result = subprocess.run(
        ["desktop-file-validate", *map(str, DESKTOP_FILES)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.skipif(
    shutil.which("appstreamcli") is None,
    reason="appstreamcli is not installed",
)
def test_appstream_files_pass_appstream_validate():
    result = subprocess.run(
        [
            "appstreamcli",
            "validate",
            "--no-net",
            *map(str, APPSTREAM_FILES),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
