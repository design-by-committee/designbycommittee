"""Inline formatting for plain-text fields on landing pages: a small Markdown subset.

    *bold* or **bold**       → <strong>bold</strong>
    _italic_                 → <em>italic</em>
    [link text](https://…)   → <a href="https://…">link text</a>

Editors already put *asterisks* around the key words in headings (the |emphasis filter); this lets every other text
field use the same habit. The text is HTML-escaped before anything is added, so a field can't carry other HTML, and
links only go to http(s), mailto: and tel: addresses or to paths and anchors on this site.

`plain()` removes the markers again, for places that need plain text such as structured data.
"""

import re

from django.utils.html import escape
from django.utils.safestring import mark_safe

LINK = re.compile(r"\[([^\]\n]+)\]\(([^()\s]+)\)")
BOLD = re.compile(r"\*\*(?=\S)(.+?)(?<=\S)\*\*|\*(?=\S)([^*\n]+?)(?<=\S)\*")
# Underscores only count at word edges, so snake_case and URLs keep theirs
ITALIC = re.compile(r"(?<![\w_])_(?=\S)([^_\n]+?)(?<=\S)_(?![\w_])")
SAFE_URL = re.compile(r"^(?:https?://|mailto:|tel:|/|#)", re.IGNORECASE)
PARAGRAPH_BREAK = re.compile(r"\r?\n\s*\r?\n")
PLACEHOLDER = re.compile("\x00(\\d+)\x00")


def _styles(escaped):
    escaped = BOLD.sub(lambda m: f"<strong>{m.group(1) or m.group(2)}</strong>", escaped)
    return ITALIC.sub(r"<em>\1</em>", escaped)


def _inline(text):
    """Escape `text` and apply the formatting. Returns an HTML string (not yet marked safe)."""
    links = []

    def keep_link(match):
        label, url = match.groups()
        if not SAFE_URL.match(url):
            return match.group(0)
        links.append((label, url))
        return f"\x00{len(links) - 1}\x00"

    # Links are set aside first, so underscores or asterisks in an address aren't read as formatting
    text = LINK.sub(keep_link, str(text or "").replace("\x00", ""))
    html = _styles(escape(text))

    def link(match):
        label, url = links[int(match.group(1))]
        return f'<a href="{escape(url)}">{_styles(escape(label))}</a>'

    return PLACEHOLDER.sub(link, html)


def inline(text):
    """One run of text, e.g. a lead paragraph or a caption."""
    return mark_safe(_inline(text))  # noqa: S308  (escaped in _inline before any tags are added)


def paragraphs(text):
    """Text that may have several paragraphs: a blank line starts a new <p>, a single line break becomes <br>."""
    parts = [part.strip() for part in PARAGRAPH_BREAK.split(str(text or "")) if part.strip()]
    return mark_safe("\n".join(f"<p>{_inline(part).replace(chr(10), '<br>')}</p>" for part in parts))  # noqa: S308


def plain(text):
    """The text without the formatting markers: links keep their text, bold and italic their words."""
    text = LINK.sub(lambda m: m.group(1), str(text or ""))
    text = BOLD.sub(lambda m: m.group(1) or m.group(2), text)
    return ITALIC.sub(r"\1", text)
