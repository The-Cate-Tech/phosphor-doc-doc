# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Printing through CUPS, the print system every Linux desktop here uses.

The engine writes the document as a PDF; that same file is what the preview shows and what the
printer gets, so the two cannot differ. CUPS's own `lp` sends it, which means every printer the
desktop knows works here with the options its driver offers.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field


def _run(args: list[str], timeout: int = 10) -> tuple[int, str]:
    # The bundled program's library path must not leak into the system's tools.
    env = {k: v for k, v in os.environ.items() if k not in ("LD_LIBRARY_PATH", "PYTHONHOME", "PYTHONPATH")}
    env["LC_ALL"] = "C"
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, env=env)
        return r.returncode, r.stdout if r.returncode == 0 else (r.stderr or r.stdout)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)


def available() -> bool:
    return bool(shutil.which("lp") and shutil.which("lpstat"))


def printers() -> tuple[list[str], str]:
    """(names, the default one or "")."""
    code, out = _run(["lpstat", "-e"])
    names = out.split() if code == 0 else []
    code, out = _run(["lpstat", "-d"])
    default = out.rpartition(":")[2].strip() if code == 0 and ":" in out else ""
    return names, default if default in names else ""


@dataclass
class Option:
    key: str
    label: str
    choices: list[str]
    current: str


def parse_options(text: str) -> list[Option]:
    """`lpoptions -l` lines such as 'PageSize/Media Size: *Letter A4 Legal'."""
    found = []
    for line in text.splitlines():
        m = re.match(r"([^/:\s]+)/([^:]*):\s*(.+)$", line)
        if not m:
            continue
        choices = m[3].split()
        current = next((c[1:] for c in choices if c.startswith("*")), "")
        choices = [c.lstrip("*") for c in choices if not c.lstrip("*").startswith("Custom.")]
        if len(choices) > 1:
            found.append(Option(m[1], m[2] or m[1], choices, current))
    return found


def printer_options(name: str) -> list[Option]:
    code, out = _run(["lpoptions", "-p", name, "-l"])
    return parse_options(out) if code == 0 else []


def parse_pages(text: str, count: int) -> list[int]:
    """'1-3, 7' as page numbers. Raises ValueError with a message fit to show."""
    pages: list[int] = []
    for part in re.split(r"[,;\s]+", text.strip()):
        if not part:
            continue
        m = re.fullmatch(r"(\d+)?(-)?(\d+)?", part)
        if not m or not (m[1] or m[3]):
            raise ValueError(f"“{part}” isn't a page or a range like 2-5.")
        first = int(m[1] or 1)
        last = int(m[3] or (count if m[2] else first))
        if first < 1 or last < first or first > count:
            raise ValueError(f"This document has {count} page{'s' if count != 1 else ''}; “{part}” doesn't fit.")
        pages += range(first, min(last, count) + 1)
    if not pages:
        raise ValueError("Type the pages to print, like 1-3, 7.")
    return list(dict.fromkeys(pages))


def ranges(pages: list[int]) -> str:
    out: list[list[int]] = []
    for p in sorted(pages):
        if out and p == out[-1][1] + 1:
            out[-1][1] = p
        else:
            out.append([p, p])
    return ",".join(str(a) if a == b else f"{a}-{b}" for a, b in out)


@dataclass
class Job:
    printer: str = ""
    copies: int = 1
    collate: bool = True
    pages: list[int] = field(default_factory=list)      # empty: all
    sides: str = "one-sided"                            # two-sided-long-edge, two-sided-short-edge
    paper: str = ""                                     # empty: the printer's own setting
    per_sheet: int = 1
    scaling: str = "none"                               # none, fit, fill
    extra: dict[str, str] = field(default_factory=dict)
    title: str = "Document"


def command(job: Job, pdf: str) -> list[str]:
    args = ["lp"]
    if job.printer:
        args += ["-d", job.printer]
    args += ["-n", str(job.copies), "-t", job.title]
    if job.pages:
        args += ["-P", ranges(job.pages)]
    args += ["-o", f"collate={'true' if job.collate else 'false'}", "-o", f"sides={job.sides}", "-o", f"print-scaling={job.scaling}"]
    if job.paper:
        args += ["-o", f"media={job.paper}"]
    if job.per_sheet > 1:
        args += ["-o", f"number-up={job.per_sheet}"]
    for key, value in job.extra.items():
        args += ["-o", f"{key}={value}"]
    return args + ["--", pdf]


def send(job: Job, pdf: str) -> tuple[bool, str]:
    code, out = _run(command(job, pdf), timeout=60)
    return code == 0, out.strip()
