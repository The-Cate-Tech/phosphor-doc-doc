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
