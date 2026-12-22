# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Cleans text copied from other programs before the engine sees it.

Two jobs. First, privacy: the engine downloads the pictures that pasted web text points to,
which tells that website the text was pasted (measured; see TESTING.md). Everything that
points outside the clipboard is removed here, so a paste never touches the network. Second,
"match this document": drops fonts, sizes and colours but keeps the structure and emphasis.
"""

from __future__ import annotations

import html
from html.parser import HTMLParser

_DROP_WITH_CONTENT = {"script", "iframe", "object", "applet", "frameset", "noscript", "template", "svg", "video", "audio", "canvas"}
_DROP_TAG = {"link", "base", "embed", "source", "track", "frame", "input", "button", "form", "bgsound"}
_VOID = {"br", "hr", "img", "col", "meta", "area", "wbr", "param"} | _DROP_TAG
_KEEP_PLAIN = {"b", "strong", "i", "em", "u", "s", "strike", "del", "sub", "sup", "a", "p", "br", "div", "ul", "ol", "li",
               "table", "tbody", "thead", "tfoot", "tr", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "pre", "hr"}
_FETCHING = {"src", "background", "srcset", "poster", "data", "lowsrc", "dynsrc", "longdesc", "classid", "codebase", "cite", "profile"}


class _Cleaner(HTMLParser):
    def __init__(self, match: bool):
        super().__init__(convert_charrefs=True)
        self.match, self.out, self.skip, self.style = match, [], 0, False

    def handle_starttag(self, tag, attrs):
        if tag in _DROP_WITH_CONTENT:
            self.skip += 1
        if self.skip or tag in _DROP_TAG or tag == "meta":
            return
        if tag in ("style", "title"):
            self.style = True
            return
        if self.match and tag not in _KEEP_PLAIN:
            weight = dict(attrs).get("style") or ""
            if tag != "span" or not ("bold" in weight or "italic" in weight):
                return
        kept = []
        for name, value in attrs:
            value = value or ""
            low = value.strip().lower()
            if name.startswith("on"):
                continue
            if name in _FETCHING and not low.startswith("data:image/"):
                continue
            if name == "style":
                if self.match:
                    value = ";".join(p for p in value.split(";") if p.strip().lower().startswith(("font-weight", "font-style")))
                else:
                    value = ";".join(p for p in value.split(";") if "url(" not in p.lower() and "@import" not in p.lower() and "\\" not in p)
                if not value:
                    continue
            elif self.match and name not in ("href", "colspan", "rowspan"):
                continue
            if name == "href" and not low.startswith(("http:", "https:", "mailto:", "#")):
                continue
            kept.append(f' {name}="{html.escape(value, quote=True)}"')
        if tag == "img" and not any(k.startswith(" src=") for k in kept):
            return
        self.out.append(f"<{tag}{''.join(kept)}>")

    def handle_startendtag(self, tag, attrs):
        if tag in _DROP_WITH_CONTENT:
            return
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag in _DROP_WITH_CONTENT:
            self.skip = max(0, self.skip - 1)
        elif tag in ("style", "title"):
            self.style = False
        elif not self.skip and tag not in _VOID and (not self.match or tag in _KEEP_PLAIN or tag == "span"):
            self.out.append(f"</{tag}>")

    def handle_data(self, data):
        if not self.skip and not self.style:
            self.out.append(html.escape(data, quote=False))


def clean(source: str, match: bool = False) -> str:
    """HTML that is safe to hand to the engine. `match` drops everything but the structure."""
    start, end = source.find("<!--StartFragment-->"), source.rfind("<!--EndFragment-->")
    if 0 <= start < end:
        source = source[start:end]
    c = _Cleaner(match)
    c.feed(source)
    c.close()
    return '<html><head><meta charset="utf-8"></head><body>' + "".join(c.out) + "</body></html>"
