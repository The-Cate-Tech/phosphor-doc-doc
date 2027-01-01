# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Phosphor Docs' own code must not be able to open a network connection (docs/PRIVACY.md)."""

import re
from pathlib import Path

FORBIDDEN = re.compile(
    r"^\s*(?:import|from)\s+(socket|ssl|urllib|http|requests|httpx|aiohttp|ftplib|smtplib|xmlrpc|websockets?)\b"
    r"|QtNetwork|QtWebSockets|QtWebEngine|QNetworkAccessManager",
    re.M,
)


def test_package_has_no_network_code():
    package = Path(__file__).resolve().parent.parent / "src" / "phosphor_doc_doc"
    offenders = [str(p.relative_to(package)) for p in package.rglob("*.py") if FORBIDDEN.search(p.read_text())]
    assert offenders == []


def test_shim_has_no_network_code():
    shim = (Path(__file__).resolve().parent.parent / "native" / "lokshim.c").read_text()
    assert not re.search(r"<sys/socket\.h>|<netdb\.h>|<curl/|connect\s*\(|getaddrinfo", shim)
