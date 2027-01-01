# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The Phosphor Modern look, with Phosphor Docs' page colours.

The interface colours are the same tokens Phosphor Photo uses, so the suite reads as one
family. The page colours are Phosphor Docs' own: the sheet being written on sits a gentle step
above the dark interface instead of glaring white.
"""

from __future__ import annotations

from pathlib import Path

FONT = '"Inter", "Noto Sans", "Cantarell", "DejaVu Sans", sans-serif'

PANEL_BG = "#0d0f13"
PANEL_FACE = "#171a21"
PANEL_EDGE = "#262b35"
VIEW_BG = "#111318"
INPUT_BG = "#14171d"
STATUS_BG = "#0b0d10"
LABEL = "#c4c9d4"
DIM = "#737b8a"
DISABLED = "#4b515d"
HOVER_FG = "#ffffff"
ACCENT = "#8ab4ff"
SELECT_BG = "#24314a"
BTN = "#1b1f27"
BTN_EDGE = "#2a303b"
RED = "#f26b6b"
GREEN = "#4ade80"
AMBER = "#f2b25c"

# Page modes: how the sheet is shown. None of them changes the file.
#   night  the sheet's lightness is flipped (white paper becomes dark, black ink becomes
#          light) while colours keep their hue, then the dark is lifted to "paper" so the
#          sheet sits a gentle step above the window instead of being a black hole.
#   soft   the true page, multiplied by a warm tint so white doesn't glare.
#   white  the true page, untouched: what a printer or a Word user will see.
PAGE_MODES = {
    "night": {"label": "Night sheet", "invert": True, "tint": None, "paper": "#1b1f27", "ink": "#e8ebf0"},
    "soft": {"label": "Soft paper", "invert": False, "tint": "#d9d6cf", "paper": None, "ink": "#111318"},
    "white": {"label": "True white", "invert": False, "tint": None, "paper": None, "ink": "#000000"},
}
DEFAULT_PAGE_MODE = "night"
PAGE_EDGE = "#2f3541"


_CHEVRON = (Path(__file__).resolve().parent.parent / "assets" / "chevron.svg").as_posix()
_CHEVRON_UP = _CHEVRON.replace("chevron.svg", "chevron-up.svg")


def stylesheet() -> str:
    return f"""
* {{ font-family: {FONT}; font-size: 12px; }}
QMainWindow, QDialog, QWidget {{ background: {PANEL_BG}; color: {LABEL}; }}
QToolTip {{ background: {PANEL_FACE}; color: {HOVER_FG}; border: 1px solid {PANEL_EDGE}; padding: 4px; }}

QToolBar {{ background: {STATUS_BG}; border: none; border-bottom: 1px solid {PANEL_EDGE}; spacing: 2px; padding: 4px 6px; }}
QToolBar::separator {{ background: {PANEL_EDGE}; width: 1px; margin: 4px 6px; }}
QToolButton {{ background: transparent; border: 1px solid transparent; border-radius: 5px; padding: 4px 6px; color: {LABEL}; }}
QToolButton:hover {{ background: {BTN}; border-color: {BTN_EDGE}; color: {HOVER_FG}; }}
QToolButton:checked {{ background: {SELECT_BG}; border-color: {ACCENT}; color: {HOVER_FG}; }}
QToolButton:disabled {{ color: {DISABLED}; }}

QMenuBar {{ background: {STATUS_BG}; color: {LABEL}; padding: 2px 4px; }}
QMenuBar::item {{ padding: 4px 9px; border-radius: 4px; background: transparent; }}
QMenuBar::item:selected {{ background: {SELECT_BG}; color: {HOVER_FG}; }}
QMenu {{ background: {PANEL_FACE}; border: 1px solid {PANEL_EDGE}; padding: 4px; }}
QMenu::item {{ padding: 5px 22px 5px 12px; border-radius: 4px; }}
QMenu::item:selected {{ background: {SELECT_BG}; color: {HOVER_FG}; }}
QMenu::item:disabled {{ color: {DISABLED}; }}
QMenu::separator {{ height: 1px; background: {PANEL_EDGE}; margin: 4px 6px; }}

QPushButton {{ background: {BTN}; border: 1px solid {BTN_EDGE}; border-radius: 5px; padding: 5px 12px; color: {LABEL}; }}
QPushButton:hover {{ border-color: {ACCENT}; color: {HOVER_FG}; }}
QPushButton:pressed, QPushButton:checked {{ background: {SELECT_BG}; border-color: {ACCENT}; }}
QPushButton:disabled {{ color: {DISABLED}; border-color: {PANEL_EDGE}; }}

QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit {{ background: {INPUT_BG}; border: 1px solid {BTN_EDGE}; border-radius: 5px; padding: 4px 8px; color: {HOVER_FG}; selection-background-color: {SELECT_BG}; }}
QSpinBox::up-button, QSpinBox::down-button {{ background: transparent; border: none; width: 18px; }}
QSpinBox::up-arrow {{ image: url({_CHEVRON_UP}); width: 9px; height: 9px; }}
QSpinBox::down-arrow {{ image: url({_CHEVRON}); width: 9px; height: 9px; }}
QComboBox:hover, QLineEdit:focus {{ border-color: {ACCENT}; }}
QComboBox::drop-down {{ border: none; width: 18px; }}
QComboBox::down-arrow {{ image: url({_CHEVRON}); width: 10px; height: 10px; }}
QComboBox QAbstractItemView {{ background: {PANEL_FACE}; border: 1px solid {PANEL_EDGE}; selection-background-color: {SELECT_BG}; outline: 0; }}

QSlider::groove:horizontal {{ height: 3px; background: {PANEL_EDGE}; border-radius: 1px; }}
QSlider::sub-page:horizontal {{ background: {SELECT_BG}; border-radius: 1px; }}
QSlider::handle:horizontal {{ background: {ACCENT}; width: 11px; height: 11px; margin: -4px 0; border-radius: 6px; }}
QSlider::handle:horizontal:hover {{ background: {HOVER_FG}; }}

QAbstractScrollArea {{ border: none; }}
QScrollBar:vertical {{ background: {PANEL_BG}; width: 9px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {PANEL_EDGE}; min-height: 24px; border-radius: 4px; }}
QScrollBar::handle:vertical:hover {{ background: {BTN_EDGE}; }}
QScrollBar:horizontal {{ background: {PANEL_BG}; height: 9px; margin: 0; }}
QScrollBar::handle:horizontal {{ background: {PANEL_EDGE}; min-width: 24px; border-radius: 4px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}

QRadioButton, QCheckBox {{ spacing: 7px; }}
QStatusBar {{ background: {STATUS_BG}; color: {DIM}; border-top: 1px solid {PANEL_EDGE}; }}
QStatusBar::item {{ border: none; }}
QStatusBar QLabel {{ color: {DIM}; background: transparent; padding: 0 6px; }}
QLabel#value {{ color: {HOVER_FG}; background: transparent; }}
QLabel#dim {{ color: {DIM}; background: transparent; }}
"""
