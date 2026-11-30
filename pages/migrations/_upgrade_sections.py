"""Convert page content from the old two block sets to the one section library (migration 0021).

Old content had home page ("agency") blocks and landing page blocks whose text fields were plain text with a small
markup: *bold*, _italic_ and [links](https://…) in text, and *starred* words in headings for extra bold. The new
sections use rich text everywhere text runs long, and the home page uses the same sections as every other page.

Everything here works on the raw JSON that StreamFields store, so it runs the same on pages, their revisions and the
shared sections. Missing fields are tolerated, because old revisions predate some of them.

The module name starts with an underscore, so Django doesn't load it as a migration.
"""

import json
import re
import uuid

from django.utils.html import escape

# Markup in plain text fields (was pages/markup.py) ---------------------------------------------------------------------

LINK = re.compile(r"\[([^\]\n]+)\]\(([^()\s]+)\)")
BOLD = re.compile(r"\*\*(?=\S)(.+?)(?<=\S)\*\*|\*(?=\S)([^*\n]+?)(?<=\S)\*")
ITALIC = re.compile(r"(?<![\w_])_(?=\S)([^_\n]+?)(?<=\S)_(?![\w_])")
SAFE_URL = re.compile(r"^(?:https?://|mailto:|tel:|/|#)", re.IGNORECASE)
PARAGRAPH_BREAK = re.compile(r"\r?\n\s*\r?\n")
PLACEHOLDER = re.compile("\x00(\\d+)\x00")
HEADING_STARS = re.compile(r"\*([^*]+)\*")


def _styles(escaped):
    escaped = BOLD.sub(lambda m: f"<b>{m.group(1) or m.group(2)}</b>", escaped)
    return ITALIC.sub(r"<i>\1</i>", escaped)


def _inline(text):
    links = []

    def keep_link(match):
        label, url = match.groups()
        if not SAFE_URL.match(url):
            return match.group(0)
        links.append((label, url))
        return f"\x00{len(links) - 1}\x00"

    text = LINK.sub(keep_link, str(text or "").replace("\x00", ""))
    html = _styles(escape(text))

    def link(match):
        label, url = links[int(match.group(1))]
        return f'<a href="{escape(url)}">{_styles(escape(label))}</a>'

    return PLACEHOLDER.sub(link, html)


def is_html(text):
    return str(text or "").lstrip().startswith("<")


def rich_inline(text):
    """A plain-text field with markup as one rich text paragraph (line breaks kept as <br/>)."""
    if is_html(text):
        return text
    text = str(text or "").strip()
    if not text:
        return ""
    return "<p>" + "<br/>".join(_inline(line) for line in text.splitlines()) + "</p>"


def rich_prose(text):
    """A plain-text field with markup as rich text paragraphs: a blank line starts a new paragraph."""
    if is_html(text):
        return text
    parts = [part.strip() for part in PARAGRAPH_BREAK.split(str(text or "")) if part.strip()]
    return "".join("<p>" + "<br/>".join(_inline(line) for line in part.splitlines()) + "</p>" for part in parts)


def rich_heading(text):
    """A plain-text heading with *starred* words as a rich text heading with those words in extra bold."""
    if is_html(text):
        return text
    text = str(text or "").strip()
    if not text:
        return ""
    return "<p>" + HEADING_STARS.sub(r'<span class="text-extrabold">\1</span>', escape(text)) + "</p>"


def plain_heading(text):
    return "<p>" + escape(str(text or "").strip()) + "</p>" if text and not is_html(text) else (text or "")


def bold_spans(html):
    """The home page's text-bold / text-extrabold spans in body text as ordinary bold."""
    return re.sub(r'<span class="text-(?:extra)?bold">(.*?)</span>', r"<b>\1</b>", str(html or ""), flags=re.DOTALL)


# Raw StreamField helpers ---------------------------------------------------------------------------------------------


def as_stream(value):
    """Stream data as a list. Content saved as a JSON string (e.g. through the `cms` command) is stored as a string,
    sometimes twice encoded, and the blocks in it may be strings too."""
    while isinstance(value, str):
        value = json.loads(value) if value.strip() else []
    blocks = []
    for block in value or []:
        while isinstance(block, str):
            block = json.loads(block)
        if isinstance(block, dict):
            blocks.append(block)
    return blocks


def new_id():
    return str(uuid.uuid4())


def list_values(items):
    """The values of a ListBlock, in either storage format (plain values, or {type: item, value, id})."""
    values = []
    for item in items or []:
        if isinstance(item, dict) and item.get("type") == "item" and "value" in item:
            values.append(item["value"])
        else:
            values.append(item)
    return values


def as_list(values):
    return [{"type": "item", "value": value, "id": new_id()} for value in values]


def link(value):
    value = value or {}
    return {"text": value.get("text") or "", "url": value.get("url") or ""}


def image(value):
    """An ImageBlock value; old content may have stored a bare image id."""
    if isinstance(value, dict):
        return value
    return {"image": value, "alt_text": None, "decorative": None}


def section(value, **fields):
    """The fields every section has (heading, anchor, background), then the section's own."""
    return {
        "heading": rich_heading(value.get("heading")),
        "anchor": value.get("anchor") or "",
        "background": value.get("background") or "",
        **fields,
    }


# Section conversions -------------------------------------------------------------------------------------------------


def screenshot_hero(value):
    mockup = value.get("editor_mockup") or "show"
    return "hero", {
        "heading": rich_heading(value.get("heading")),
        "lead": rich_inline(value.get("lead")),
        "primary_button": link(value.get("primary_button")),
        "secondary_button": link(value.get("secondary_button")),
        "proof": rich_inline(value.get("proof")),
        "visual": [{
            "type": "screenshot",
            "value": {
                "screenshot": image(value.get("screenshot")),
                "address": value.get("screenshot_address") or "",
                "phone_screenshot": image(value.get("phone_screenshot")),
                "editor_mockup": mockup if value.get("show_editor_mockup", True) else "",
                "caption": rich_inline(value.get("caption")),
            },
            "id": new_id(),
        }],
    }


def report_hero(value):
    return "hero", {
        "heading": rich_heading(value.get("heading")),
        "lead": rich_inline(value.get("lead")),
        "primary_button": link(value.get("primary_button")),
        "secondary_button": link(value.get("secondary_button")),
        "proof": rich_inline(value.get("proof")),
        "visual": [{
            "type": "report",
            "value": {
                "title": value.get("report_title") or "",
                "subtitle": value.get("report_subtitle") or "",
                "rows": as_list(list_values(value.get("rows"))),
                "caption": rich_inline(value.get("caption")),
            },
            "id": new_id(),
        }],
    }


def agency_hero(value):
    return "hero", {
        "heading": value.get("heading") or "",
        "lead": bold_spans(value.get("lead")),
        "primary_button": link(value.get("button")),
        "secondary_button": link(None),
        "proof": "",
        "visual": [{"type": "illustration", "value": {"illustration": "moped"}, "id": new_id()}],
    }


def agency_intro(value):
    body = bold_spans(value.get("lead"))
    more = value.get("link") or {}
    if more.get("text") and more.get("url"):
        body += f'<p><a href="{escape(more["url"])}">{escape(more["text"])}</a></p>'
    return "text", {
        "heading": value.get("heading") or "",
        "anchor": value.get("anchor") or "",
        "background": "",
        "body": body,
        "image": image(None),
        "button": link(None),
        "align": "centre",
    }


def feature(value):
    return "checklist", {
        "heading": plain_heading(value.get("heading")),
        "anchor": "",
        "background": "",
        "lead": bold_spans(value.get("lead")),
        "items": as_list([f"<p>{escape(point)}</p>" for point in list_values(value.get("points")) if point]),
        "button": link(None),
        "illustration": value.get("illustration") or "detective",
        "illustration_side": value.get("illustration_side") or "left",
    }


def illustrated_checklist(value):
    items = []
    for item in list_values(value.get("items")):
        title, text = escape(item.get("title") or ""), _inline(item.get("text") or "")
        items.append(f"<p><b>{title}</b> {text}</p>" if text else f"<p><b>{title}</b></p>")
    return "checklist", section(
        value,
        lead=rich_inline(value.get("lead")),
        items=as_list(items),
        button=link(None),
        illustration=value.get("illustration") or "detective",
        illustration_side="left",
    )


def agency_form(value):
    return "form", {
        "heading": value.get("heading") or "",
        "anchor": value.get("anchor") or "contact",
        "background": "",
        "lead": bold_spans(value.get("lead")),
        "form": value.get("form"),
        "submit_label": value.get("submit_label") or "Send",
        "thanks_text": rich_inline(value.get("thanks_text")),
        "layout": "above",
    }


def cards(value):
    columns = []
    for card in list_values(value.get("cards")):
        text = card.get("text") or ""
        if card.get("meta"):
            text = f"{card['meta']}. {text}"
        columns.append({
            "title": card.get("title") or "",
            "text": rich_inline(text),
            "image": image(card.get("image")),
            "link": link(card.get("link")),
            "colour": card.get("colour") or "pink",
        })
    return "columns", section(value, lead="", columns=as_list(columns), testimonial=value.get("testimonial"))


def columns(value):
    items = [
        {
            "title": column.get("title") or "",
            "text": rich_inline(column.get("text")),
            "image": image(column.get("image")),
            "link": link(column.get("link")),
            "colour": column.get("colour") or "",
        }
        for column in list_values(value.get("columns"))
    ]
    return "columns", section(value, lead=rich_inline(value.get("lead")), columns=as_list(items), testimonial=value.get("testimonial"))


def icon_grid(value):
    items = [
        {"icon": item.get("icon") or "star", "title": item.get("title") or "", "text": rich_inline(item.get("text"))}
        for item in list_values(value.get("items"))
    ]
    return "icon_grid", section(
        value,
        lead=rich_inline(value.get("lead")),
        items=as_list(items),
        footnote=rich_inline(value.get("footnote")),
        columns=value.get("columns") or "3",
    )


def illustrated_points(value):
    points = [
        {
            "title": point.get("title") or "",
            "text": rich_prose(point.get("text")),
            "image": image(point.get("image")),
            "address": point.get("address") or "",
        }
        for point in list_values(value.get("points"))
    ]
    return "illustrated_points", section(value, lead=rich_inline(value.get("lead")), points=as_list(points))


def steps(value):
    items = [{"title": step.get("title") or "", "text": rich_inline(step.get("text"))} for step in list_values(value.get("steps"))]
    return "steps", section(
        value,
        lead=rich_inline(value.get("lead")),
        steps=as_list(items),
        extra_title=value.get("extra_title") or "",
        extra_text=rich_inline(value.get("extra_text")),
    )


def timeline(value):
    dates = [{"when": step.get("when") or "", "what": rich_inline(step.get("what"))} for step in list_values(value.get("timeline"))]
    return "timeline", section(
        value,
        lead=rich_inline(value.get("lead")),
        timeline=as_list(dates),
        panel_heading=value.get("panel_heading") or "",
        panel_items=as_list([rich_inline(item) for item in list_values(value.get("panel_items"))]),
        panel_button=link(value.get("panel_button")),
        panel_button_package=value.get("panel_button_package") or "",
        footnote=rich_inline(value.get("footnote")),
    )


def case_studies(value):
    return "case_studies", section(
        value,
        case_studies=value.get("case_studies") or [],
        testimonial=value.get("testimonial"),
        footnote=rich_inline(value.get("footnote")),
    )


def packages(value):
    return "packages", section(
        value,
        lead=value.get("lead") or "",
        packages=value.get("packages") or [],
        fine_print=rich_inline(value.get("fine_print")),
        show_pounds=value.get("show_pounds", True),
    )


def faq(value):
    questions = []
    for item in value.get("questions") or []:
        if item.get("type") == "custom":
            answer = item.get("value") or {}
            item = {**item, "value": {"question": answer.get("question") or "", "answer": rich_prose(answer.get("answer"))}}
        questions.append(item)
    lead = value.get("lead") or ""
    return "faq", section(value, lead=lead if is_html(lead) else rich_inline(lead), questions=questions)


def text(value):
    return "text", section(
        value,
        body=value.get("body") or "",
        image=image(value.get("image")),
        button=link(value.get("button")),
        align=value.get("align") or "left",
    )


def form(value):
    return "form", section(
        value,
        anchor=value.get("anchor") or "quote",
        lead=rich_inline(value.get("lead")),
        form=value.get("form"),
        submit_label=value.get("submit_label") or "Send",
        thanks_text=rich_inline(value.get("thanks_text")),
        layout=value.get("layout") or "beside",
    )


LANDING = {
    "screenshot_hero": screenshot_hero,
    "report_hero": report_hero,
    "cards": cards,
    "columns": columns,
    "icon_grid": icon_grid,
    "illustrated_checklist": illustrated_checklist,
    "illustrated_points": illustrated_points,
    "steps": steps,
    "timeline": timeline,
    "case_studies": case_studies,
    "packages": packages,
    "faq": faq,
    "text": text,
    "form": form,
}

HOME = {
    "hero": agency_hero,
    "intro": agency_intro,
    "feature": feature,
    "form": agency_form,
}


def convert_landing(stream):
    """A landing page's (or shared section's) blocks in the new library."""
    result = []
    for block in as_stream(stream):
        convert = LANDING.get(block.get("type"))
        if convert is None:  # shared_section, and blocks already converted
            result.append(block)
            continue
        block_type, value = convert(block.get("value") or {})
        result.append({"type": block_type, "value": value, "id": block.get("id") or new_id()})
    return result


def convert_home(stream):
    """The home page's agency blocks as sections.

    A Centred button joins the section before it (as that section's button). A Testimonial carousel takes over the
    Centred heading and text before it, which introduced it, as its heading and introduction.
    """
    result = []
    for block in as_stream(stream):
        block_type, value = block.get("type"), block.get("value") or {}
        previous = result[-1] if result else None
        if block_type == "button":
            if previous and "button" in previous["value"] and not previous["value"]["button"].get("text"):
                previous["value"]["button"] = link(value.get("button"))
            continue
        if block_type == "testimonials":
            testimonials = as_list(list_values(value.get("testimonials")))
            if previous and previous["type"] == "text" and previous.get("_from_intro"):
                intro = result.pop()["value"]
                new = {"heading": intro["heading"], "anchor": intro["anchor"], "background": "", "lead": intro["body"]}
            else:
                new = {"heading": "<p>What our clients say</p>", "anchor": "", "background": "", "lead": ""}
            result.append({"type": "testimonials", "value": {**new, "testimonials": testimonials}, "id": block.get("id") or new_id()})
            continue
        convert = HOME.get(block_type)
        if convert is None:
            convert = LANDING.get(block_type)
        if convert is None:
            result.append(block)
            continue
        new_type, new_value = convert(value)
        converted = {"type": new_type, "value": new_value, "id": block.get("id") or new_id()}
        if block_type == "intro":
            converted["_from_intro"] = True
        result.append(converted)
    for block in result:
        block.pop("_from_intro", None)
    return result


# Migration operations ------------------------------------------------------------------------------------------------

from django.utils.deconstruct import deconstructible  # noqa: E402
from wagtail.blocks.migrations.operations import BaseBlockOperation  # noqa: E402


@deconstructible
class ConvertSections(BaseBlockOperation):
    """For MigrateStreamData on the whole stream (block path ""): the home page's or a landing page's blocks."""

    def __init__(self, home=False):
        super().__init__()
        self.home = home

    def apply(self, block_value):
        return convert_home(block_value) if self.home else convert_landing(block_value)

    @property
    def operation_name_fragment(self):
        return "convert_sections"


def convert_snippet_text(apps, schema_editor):
    """Case study texts and question answers: from plain text with markup to rich text."""
    for model_name, field in (("CaseStudy", "text"), ("Question", "answer")):
        model = apps.get_model("pages", model_name)
        for obj in model.objects.all():
            setattr(obj, field, rich_prose(getattr(obj, field)))
            obj.save(update_fields=[field])


# Icons (migration 0022): the built-in icons into the icon library, and Icon grid items pointing at them -----------------

ICON_IDS = {}  # built-in icon key ("calendar") → Icon id, filled by seed_icons for ConvertIcons in the same migration


def seed_icons(apps, schema_editor):
    from pages.icons import BUILT_IN, built_in_svg

    Icon = apps.get_model("pages", "Icon")
    for key, (label, _) in BUILT_IN.items():
        name, _, keywords = label.partition(" (")
        icon = Icon.objects.create(
            name=name, keywords=keywords.rstrip(")"), svg=built_in_svg(key), source="built_in"
        )
        ICON_IDS[key] = icon.pk


@deconstructible
class ConvertIcons(BaseBlockOperation):
    """Icon grid items: the built-in icon's key ("calendar") becomes the id of that icon in the library."""

    def apply(self, block_value):
        block_value = as_stream(block_value)
        for block in block_value:
            if block.get("type") != "icon_grid":
                continue
            for item in block.get("value", {}).get("items", []):
                value = item.get("value", item) if isinstance(item, dict) else {}
                if isinstance(value.get("icon"), str):
                    value["icon"] = ICON_IDS.get(value["icon"])
        return block_value

    @property
    def operation_name_fragment(self):
        return "convert_icons"
