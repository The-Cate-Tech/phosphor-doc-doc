# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The engine layer against a real LibreOffice: open, type, render, save, reopen.

The engine can be started once per process and crashes in its own exit handlers when the
host process exits normally, so every test shares one process and the session ends with
os._exit (see conftest's pytest_sessionfinish in test_zz_exit.py).
"""

import re
import time
import zipfile

import pytest

from phosphor_doc_doc.engine import lok

SENTENCE = "Typed by the test."


def _wait(doc, seconds=0.6):
    time.sleep(seconds)
    return doc.events()


@pytest.fixture(scope="module")
def seed(tmp_path_factory):
    """One document saved in every format Phosphor Docs writes, made by the engine itself."""
    folder = tmp_path_factory.mktemp("seed")
    doc = lok.Document.new()
    doc.type_text("Seed paragraph.")
    _wait(doc)
    paths = {}
    for ext in ("odt", "docx", "doc", "rtf", "txt"):
        paths[ext] = folder / f"seed.{ext}"
        assert doc.save_as(paths[ext], ext)
    doc.close()
    return paths


def test_new_document_has_one_page():
    doc = lok.Document.new()
    w, h = doc.size()
    assert w > 5000 and h > 5000
    assert len(doc.page_rects()) == 1
    doc.close()


def test_paint_returns_paper_pixels():
    doc = lok.Document.new()
    buf = doc.paint(64, 64, 2000, 2000, 1000, 1000)
    assert len(buf) == 64 * 64 * 4
    assert buf[0] > 200 and buf[1] > 200 and buf[2] > 200   # blank paper is white
    doc.close()


@pytest.mark.parametrize("ext", ["odt", "docx", "doc", "rtf", "txt"])
def test_open_edit_save_each_format(seed, tmp_path, ext):
    doc = lok.Document(seed[ext])
    doc.paint(64, 64, 0, 0, 4000, 4000)   # the engine reports changes only to areas it has painted
    doc.command(".uno:GoToEndOfDoc")
    doc.type_text("\n" + SENTENCE)
    events = _wait(doc)
    assert any(kind == lok.INVALIDATE_TILES for kind, _ in events)
    out = tmp_path / f"out.{ext}"
    assert doc.save_as(out, ext, take_ownership=True)
    doc.close()
    again = lok.Document(out)
    again.command(".uno:SelectAll")
    _wait(again, 0.4)
    text = again.selection()
    again.close()
    assert "Seed paragraph." in text and SENTENCE in text


def test_docx_is_real_docx(seed):
    xml = zipfile.ZipFile(seed["docx"]).read("word/document.xml").decode()
    assert "Seed paragraph." in re.sub(r"<[^>]+>", "", xml)


def test_pdf_export(seed, tmp_path):
    doc = lok.Document(seed["odt"])
    out = tmp_path / "out.pdf"
    assert doc.save_as(out, "pdf")
    doc.close()
    assert out.read_bytes()[:5] == b"%PDF-"


def test_unknown_format_is_refused(seed, tmp_path):
    doc = lok.Document(seed["odt"])
    with pytest.raises(lok.EngineError):
        doc.save_as(tmp_path / "out.xyz")
    doc.close()


def test_missing_file_raises(tmp_path):
    with pytest.raises(lok.EngineError):
        lok.Document(tmp_path / "nope.docx")
