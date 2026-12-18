# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
import pytest

pytest.importorskip("PySide6")
from phosphor_doc_doc.ui import canvas, theme  # noqa: E402


def test_flip_lightness_keeps_hue():
    # BGRA pixels: white, black, pure red, mid grey
    buf = bytearray([255, 255, 255, 255,  0, 0, 0, 255,  0, 0, 255, 255,  128, 128, 128, 255])
    canvas._flip_lightness(buf)
    assert list(buf[0:3]) == [0, 0, 0]          # white -> black
    assert list(buf[4:7]) == [255, 255, 255]    # black -> white
    assert list(buf[8:11]) == [0, 0, 255]       # red stays red
    assert abs(buf[12] - 127) <= 1              # grey stays grey
    assert buf[3] == buf[7] == 255              # alpha untouched


def test_ints_parses_engine_payloads():
    assert canvas._ints("284, 284, 11906, 16838") == [284, 284, 11906, 16838]
    assert canvas._ints("1, 2, 3, 4; 5, 6, 7, 8") == [1, 2, 3, 4, 5, 6, 7, 8]
    assert canvas._ints("EMPTY") == []


def test_page_modes_are_complete():
    assert theme.DEFAULT_PAGE_MODE in theme.PAGE_MODES
    for mode in theme.PAGE_MODES.values():
        assert {"label", "invert", "tint", "paper", "ink"} <= set(mode)
