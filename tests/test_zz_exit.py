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
    assert re.search(r"^Version:\s+(\S+)", (root / "packaging/rpm/phosphor-doc-doc.spec").read_text(), re.M)[1] == v
    assert f'<release version="{v}"' in (root / "data/io.github.the_cate_tech.PhosphorDocDoc.metainfo.xml").read_text()
    assert f"## {v} " in (root / "CHANGELOG.md").read_text()
    assert f"/download/v{v}/phosphor-doc-doc-{v}-1.el10.x86_64.rpm" in (root / "README.md").read_text()


def test_every_capability_has_a_release():
    import re
    from pathlib import Path

    text = (Path(__file__).resolve().parent.parent / "docs/CAPABILITIES.md").read_text()
    rows = re.findall(r"^\| (\d+) \| .+? \| (done|\d\.\d) \| ", text, re.M)
    assert [int(n) for n, _ in rows] == list(range(1, 98))
