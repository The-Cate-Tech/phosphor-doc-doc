# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Runs last. The engine crashes in its own exit handlers when its host process exits the
normal way, so the test run reports its result and leaves directly, as the app does."""


def test_fetch_script_paths():
    import importlib.util
    from pathlib import Path

    spec = importlib.util.spec_from_file_location("fetch_engine", Path(__file__).resolve().parent.parent / "scripts/fetch_engine.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.strip_prefix("./opt/libreoffice26.2/program/soffice.bin") == "program/soffice.bin"
    assert mod.strip_prefix("./usr/share/doc/x") is None
    assert mod.strip_prefix("../../etc/passwd") is None
    assert mod.wanted("DEBS/libobasis26.2-writer_26.2.7.3-3_amd64.deb")
    assert not mod.wanted("DEBS/libobasis26.2-onlineupdate_26.2.7.3-3_amd64.deb")
    assert not mod.wanted("DEBS/libobasis26.2-pyuno_26.2.7.3-3_amd64.deb")
    assert len(mod.SHA256) == 64


def test_one_version_everywhere():
    """The release script reads pyproject.toml, the app __init__.py, rpm the spec, people the README."""
    import re
    from pathlib import Path

    from phosphor_doc_doc import __version__ as v

    root = Path(__file__).resolve().parent.parent
    assert re.search(r'^version = "(.*)"', (root / "pyproject.toml").read_text(), re.M)[1] == v
    assert re.search(r"^Version:\s+(\S+)", (root / "packaging/rpm/phosphor-docs.spec").read_text(), re.M)[1] == v
    assert f'<release version="{v}"' in (root / "data/io.github.the_cate_tech.PhosphorDocDoc.metainfo.xml").read_text()
    assert f"## {v} " in (root / "CHANGELOG.md").read_text()
    assert f"/download/v{v}/phosphor-docs-{v}-1.el10.x86_64.rpm" in (root / "README.md").read_text()


def test_the_first_name_still_works():
    """The program was Phosphor Doc-Docs until 0.1.2 (DECISIONS D65). What an installed computer already
    points at keeps its name, and the package takes the old one's place. Don't tidy these away."""
    import re
    import tomllib
    from pathlib import Path

    from phosphor_doc_doc import settings, updates
    from phosphor_doc_doc.ui.main_window import APP_NAME

    root = Path(__file__).resolve().parent.parent
    assert APP_NAME == "Phosphor Docs" and updates.PACKAGE == "phosphor-docs"
    spec = (root / "packaging/rpm/phosphor-docs.spec").read_text()
    assert len(list((root / "packaging/rpm").glob("*.spec"))) == 1          # a second spec stops rpmbuild -ta
    assert re.search(r"^Name:\s+phosphor-docs$", spec, re.M)
    assert "%global firstname phosphor-doc-doc" in spec
    assert re.search(r"^Provides:\s+%\{firstname\} = %\{version\}-%\{release\}$", spec, re.M)
    assert re.search(r"^Obsoletes:\s+%\{firstname\} < 0\.1\.3$", spec, re.M)
    assert "%{_bindir}/%{firstname}" in spec and "%{_bindir}/%{name}" in spec      # both commands
    desktop = (root / "data/phosphor-doc-doc.desktop").read_text()                # the menu entry keeps its file name
    assert "Name=Phosphor Docs\n" in desktop and "Exec=phosphor-docs %f\n" in desktop and "Icon=phosphor-doc-doc\n" in desktop
    listing = (root / "data/io.github.the_cate_tech.PhosphorDocDoc.metainfo.xml").read_text()
    assert "<id>io.github.the_cate_tech.PhosphorDocDoc</id>" in listing and "<name>Phosphor Docs</name>" in listing
    assert "phosphor-doc-doc.desktop</launchable>" in listing and "The-Cate-Tech/phosphor-docs" in listing
    assert "The-Cate-Tech/phosphor-doc-doc" not in listing + spec + (root / "README.md").read_text()
    scripts = tomllib.loads((root / "pyproject.toml").read_text())["project"]["scripts"]
    assert scripts["phosphor-docs"] == scripts["phosphor-doc-doc"]
    assert settings.config_dir().name == "phosphor-doc-doc"            # settings are where they always were
    # Nothing people see says the old name, except the one line in About that explains it.
    said = [path.name for path in (root / "src").rglob("*.py") for _ in range(path.read_text().count("Doc-Docs"))]
    assert said == ["main_window.py"], said


def test_every_capability_has_a_release():
    import re
    from pathlib import Path

    text = (Path(__file__).resolve().parent.parent / "docs/CAPABILITIES.md").read_text()
    rows = re.findall(r"^\| (\d+) \| .+? \| (done|\d\.\d) \| ", text, re.M)
    assert [int(n) for n, _ in rows] == list(range(1, 98))
