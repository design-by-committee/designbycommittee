"""Icons for Icon grid sections: the Icon library (Snippets → Icons), how icons are cleaned and how they're drawn.

Icons are stored as SVG. Whatever their source (the built-in line icons below, the Noun Project, or an SVG pasted in
the admin), an icon is cleaned before it's saved: only shapes and their geometry are kept (no scripts, styles, text,
links or embedded images), and every colour becomes the text colour (currentColor), so icons take the section's
colours like the built-in ones do.
"""

import re

from defusedxml import ElementTree
from django.core.exceptions import ValidationError
from django.utils.html import escape
from django.utils.safestring import mark_safe

SVG_NS = "http://www.w3.org/2000/svg"

# The original line icons: 24×24, drawn with a 2px round stroke in the current text colour. Migration 0022 adds them
# to the Icon library ({key: (name, SVG shapes)}).
BUILT_IN_ATTRS = 'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'

BUILT_IN = {
    "calendar": ("Calendar", '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>'),
    "calendar-x": (
        "Calendar with a cross",
        '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4M10 13.5l4 4M14 13.5l-4 4"/>',
    ),
    "lineup": (
        "People (lineup)",
        '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c0-3.6 2.9-6 6.5-6s6.5 2.4 6.5 6"/>'
        '<path d="M16 4.6a3.5 3.5 0 0 1 0 6.8M18 14.3c2.1.7 3.5 2.8 3.5 5.7"/>',
    ),
    "star": ("Star", '<path d="M12 3l2.8 5.7 6.2.9-4.5 4.4 1.1 6.2L12 17.3l-5.6 2.9 1.1-6.2L3 9.6l6.2-.9z"/>'),
    "qr": (
        "QR code",
        '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/>'
        '<rect x="3" y="14" width="7" height="7" rx="1"/><path d="M14 14h3v3h-3zM21 14v.01M14 21h.01M17.5 21H21v-3.5"/>',
    ),
    "camera": (
        "Camera (press photos)",
        '<path d="M4 8h3l2-3h6l2 3h3a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z"/>'
        '<circle cx="12" cy="13.5" r="3.5"/>',
    ),
    "mail": ("Envelope (mailing list)", '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3.5 7l8.5 6 8.5-6"/>'),
    "mute": ("Speaker with a cross", '<path d="M4 9h4l5-4v14l-5-4H4z"/><path d="M17 9.5l4 5M21 9.5l-4 5"/>'),
    "speed": ("Speed gauge", '<path d="M4 18a8 8 0 1 1 16 0"/><path d="M12 18l3.5-5.5M3 18h18"/>'),
    "lock": ("Padlock", '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>'),
    "phone": (
        "Phone",
        '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z"/>',
    ),
    "ticket": (
        "Ticket",
        '<path d="M3 7a1 1 0 0 1 1-1h16a1 1 0 0 1 1 1v3a2 2 0 0 0 0 4v3a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1v-3a2 2 0 0 0 0-4z"/>'
        '<path d="M14 6v2M14 11v2M14 16v2"/>',
    ),
    "video": ("Video", '<rect x="3" y="6" width="13" height="12" rx="2"/><path d="M16 10.5l5-3v9l-5-3z"/>'),
    "card": ("Payment card", '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 10h18M7 15h4"/>'),
    "tag": (
        "Price tag (product data)",
        '<path d="M20.6 13.4l-7.2 7.2a2 2 0 0 1-2.8 0L3 13V3h10l7.6 7.6a2 2 0 0 1 0 2.8z"/><circle cx="7.5" cy="7.5" r="1.5"/>',
    ),
    "book": ("Book (store facts)", '<path d="M4 19.5V5a2 2 0 0 1 2-2h14v16H6a2 2 0 0 0-2 2z"/><path d="M8 7h8M8 11h6"/>'),
    "cart": (
        "Shopping cart (checkout)",
        '<circle cx="9" cy="20" r="1.5"/><circle cx="18" cy="20" r="1.5"/>'
        '<path d="M2 3h3l2.7 12.4a2 2 0 0 0 2 1.6h8.6a2 2 0 0 0 2-1.6L22 7H6"/>',
    ),
    "report": (
        "Report (audit)",
        '<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4V2.5h6V4M9 11l2 2 4-4M9 17h6"/>',
    ),
    "wrench": (
        "Wrench (fixes)",
        '<path d="M14.7 6.3a4 4 0 0 0 5 5L21 13l-8 8-3-3 1.3-1.3a4 4 0 0 0-5-5L3 9l8-8 3 3z"/>',
    ),
}


def built_in_svg(key):
    name, shapes = BUILT_IN[key]
    return f'<svg xmlns="{SVG_NS}" viewBox="0 0 24 24" {BUILT_IN_ATTRS}>{shapes}</svg>'


# Cleaning --------------------------------------------------------------------------------------------------------------

SHAPES = {"g", "path", "circle", "ellipse", "rect", "line", "polyline", "polygon"}
GEOMETRY = {
    "d", "cx", "cy", "r", "rx", "ry", "x", "y", "x1", "y1", "x2", "y2", "width", "height", "points", "transform",
    "fill-rule", "clip-rule", "opacity", "fill-opacity", "stroke-opacity", "stroke-width", "stroke-linecap",
    "stroke-linejoin", "stroke-miterlimit", "stroke-dasharray", "stroke-dashoffset",
}
PAINT = {"fill", "stroke"}
ROOT = {"viewBox", "fill", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin"}
VIEWBOX = re.compile(r"^[-\d.eE]+(?:[ ,]+[-\d.eE]+){3}$")
SAFE_VALUE = re.compile(r"^[-\w.,#%() ]*$")


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _paint(value):
    """Colours become the text colour; "none" stays, so outlines stay outlines."""
    return "none" if value.strip().lower() == "none" else "currentColor"


def _attrs(element, allowed):
    out = []
    for name, value in element.attrib.items():
        name = _local(name)
        if name in PAINT:
            out.append((name, _paint(value)))
        elif name in allowed and SAFE_VALUE.match(value) and "url" not in value.lower():
            out.append((name, value))
    return "".join(f' {name}="{escape(value)}"' for name, value in out)


def _children(element):
    parts = []
    for child in element:
        tag = _local(child.tag)
        if tag not in SHAPES:
            continue  # title, text, style, script, defs, use, image, a, foreignObject...
        inner = _children(child) if tag == "g" else ""
        parts.append(f"<{tag}{_attrs(child, GEOMETRY)}>{inner}</{tag}>" if inner else f"<{tag}{_attrs(child, GEOMETRY)}/>")
    return "".join(parts)


def clean_svg(text):
    """`text` (an SVG document) reduced to its shapes, drawn in the text colour. Raises ValidationError if it isn't an
    SVG with at least one shape."""
    try:
        root = ElementTree.fromstring(str(text or "").strip().encode())
    except Exception as error:  # defusedxml raises its own errors for entities and external references
        raise ValidationError(f"This isn’t a valid SVG: {error}") from error
    if _local(root.tag) != "svg":
        raise ValidationError("This isn’t an SVG: it should start with <svg.")
    view_box = root.get("viewBox") or ""
    if not VIEWBOX.match(view_box.strip()):
        width, height = root.get("width", "").rstrip("px"), root.get("height", "").rstrip("px")
        if not (width.replace(".", "").isdigit() and height.replace(".", "").isdigit()):
            raise ValidationError("The SVG needs a viewBox (or a width and height) so it can be scaled.")
        view_box = f"0 0 {width} {height}"
    shapes = _children(root)
    if not shapes:
        raise ValidationError("The SVG has no shapes (paths, circles, rectangles...) to draw.")
    attrs = {"viewBox": view_box.strip()}
    for name in ROOT - {"viewBox"}:
        if root.get(name):
            attrs[name] = _paint(root.get(name)) if name in PAINT else root.get(name)
    if "fill" not in attrs and "stroke" not in attrs:
        attrs["fill"] = "currentColor"
    attr_html = "".join(f' {name}="{escape(value)}"' for name, value in sorted(attrs.items()) if SAFE_VALUE.match(value))
    return f'<svg xmlns="{SVG_NS}"{attr_html}>{shapes}</svg>'


def render(svg, css_class="c-icon__svg", size=24):
    """A cleaned SVG as inline markup for a page: sized, hidden from screen readers (the title next to it says what it
    means). Only cleaned SVG (Icon.svg is cleaned on save) may be passed in."""
    svg = str(svg or "")
    if not svg.startswith("<svg"):
        return ""
    opening = f'<svg class="{escape(css_class)}" width="{size}" height="{size}" aria-hidden="true" focusable="false"'
    return mark_safe(opening + svg[len("<svg"):])  # noqa: S308  (cleaned by clean_svg before it was saved)
