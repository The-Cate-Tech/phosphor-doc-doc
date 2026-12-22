# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Printing: the page list, the command handed to CUPS, and the print window on a real PDF."""

import os

import pytest

from phosphor_doc_doc import pasting, printing


def test_page_lists():
    assert printing.parse_pages("1-3, 7", 9) == [1, 2, 3, 7]
    assert printing.parse_pages("8-", 9) == [8, 9]
    assert printing.parse_pages("-2", 9) == [1, 2]
    assert printing.ranges([7, 1, 2, 3]) == "1-3,7"
    for bad in ("", "0", "12", "3-1", "a", "1-2-3", "-"):
        with pytest.raises(ValueError):
            printing.parse_pages(bad, 9)


def test_command():
    job = printing.Job(printer="Office", copies=3, collate=False, pages=[1, 2, 5], sides="two-sided-long-edge", paper="A4", per_sheet=2,
                       scaling="fit", extra={"ColorModel": "Gray"}, title="My letter.odt")
    assert printing.command(job, "/tmp/a b.pdf") == [
        "lp", "-d", "Office", "-n", "3", "-t", "My letter.odt", "-P", "1-2,5", "-o", "collate=false", "-o", "sides=two-sided-long-edge",
        "-o", "print-scaling=fit", "-o", "media=A4", "-o", "number-up=2", "-o", "ColorModel=Gray", "--", "/tmp/a b.pdf"]


def test_printer_option_lines():
    found = printing.parse_options("PageSize/Media Size: *Letter A4 Custom.WIDTHxHEIGHT\nDuplex/2-Sided: None *DuplexNoTumble\nOne/Only: *Yes\nnonsense")
    assert [(o.key, o.label, o.choices, o.current) for o in found] == [
        ("PageSize", "Media Size", ["Letter", "A4"], "Letter"), ("Duplex", "2-Sided", ["None", "DuplexNoTumble"], "DuplexNoTumble")]


def test_print_window(tmp_path, monkeypatch):
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication

    from phosphor_doc_doc.engine import lok
    from phosphor_doc_doc.ui.windows import PrintWindow

    app = QApplication.instance() or QApplication([])
    # Stand-ins for CUPS that write down what they were asked.
    log = tmp_path / "log"
    for name, body in {"lpstat": 'case "$1" in -e) echo Alpha; echo Beta;; -d) echo "system default destination: Beta";; esac',
                       "lpoptions": 'echo "ColorModel/Colour: *RGB Gray"', "lp": f'printf "%s\\n" "$@" > {log}'}.items():
        f = tmp_path / "bin" / name
        f.parent.mkdir(exist_ok=True)
        f.write_text(f"#!/bin/sh\n{body}\n")
        f.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path / 'bin'}:{os.environ['PATH']}")
    doc = lok.Document.new()
    doc.type_text("A page")
    doc.command(".uno:InsertPagebreak")
    doc.type_text("another")
    pdf = tmp_path / "p.pdf"
    assert doc.save_as(pdf, "pdf")
    doc.close()
    w = PrintWindow(str(pdf), "Untitled", 2)
    assert w.printer.currentText() == "Beta" and w.preview.count == 2
    w.show()
    app.processEvents()
    assert not w.preview.grab().isNull()
    shades = {w.preview.image(1, 800).pixelColor(x, y).lightness() for x in range(60, 200) for y in range(60, 130)}
    assert max(shades) == 255 and min(shades) < 160         # white paper with ink on it
    w.which.setText("9")
    w.some.setChecked(True)
    assert not w.go.isEnabled() and "2 pages" in w.note.text()
    w.which.setText("2")
    assert w.go.isEnabled() and w.preview.pages == [2]
    w._show_options()
    w._options["ColorModel"][0].setCurrentText("Gray")
    w.go.click()
    sent = log.read_text().split("\n")
    assert "Beta" in sent and "2" in sent and "ColorModel=Gray" in sent and sent[-2] == str(pdf)


def test_cleaning_pasted_text():
    dirty = '<b onclick="x()">a</b><script>evil()</script><img src="http://x/y.png"><img src="data:image/png;base64,AA=="><a href="javascript:x">j</a>&lt;tag&gt;'
    clean = pasting.clean(dirty)
    assert "evil" not in clean and "onclick" not in clean and "http://x" not in clean and "javascript" not in clean
    assert "data:image/png" in clean and "&lt;tag&gt;" in clean and "<b>a</b>" in clean
    tag_soup = pasting.clean("<table><tr><td colspan=2 width=9>x", match=True)
    assert 'colspan="2"' in tag_soup and "width" not in tag_soup
