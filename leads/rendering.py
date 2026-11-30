"""How a Form snippet's fields are laid out on a page: steps, rows (two half-width fields share one) and, for each
field, what the templates need (templates/includes/form_field.html and form_field_agency.html)."""

from .blocks import field_name

# Browser autofill and phone keyboards for each kind of single-line field
COMMON = {"enterkeyhint": "next"}
NO_CORRECTIONS = {"autocapitalize": "none", "autocorrect": "off", "spellcheck": "false"}
PURPOSE_ATTRS = {
    "name": {"autocomplete": "name", "autocapitalize": "words", "autocorrect": "off", "spellcheck": "false"},
    "given-name": {"autocomplete": "given-name", "autocapitalize": "words", "autocorrect": "off", "spellcheck": "false"},
    "family-name": {"autocomplete": "family-name", "autocapitalize": "words", "autocorrect": "off", "spellcheck": "false"},
    "organization": {"autocomplete": "organization"},
    "tel": {"autocomplete": "tel", "inputmode": "tel"},
    "url": {"autocomplete": "url", "inputmode": "url", **NO_CORRECTIONS},
}
INPUT_TYPES = {"text": "text", "email": "email", "website": "url", "date": "date", "time": "time"}


def field_context(block, form_key):
    value, kind = block.value, block.block_type
    name = field_name(value)
    field = {
        "type": kind,
        "label": value.get("label", ""),
        "name": name,
        "id": f"{form_key}-{name}",
        "required": bool(value.get("required")),
        "placeholder": value.get("placeholder") or "",
        "half": value.get("width") == "half",
        "input_type": INPUT_TYPES.get(kind, "text"),
        "attrs": {},
    }
    if kind == "text":
        field["attrs"] = {**PURPOSE_ATTRS.get(value.get("purpose") or "", {}), **COMMON}
        if value.get("purpose") == "tel":
            field["input_type"] = "tel"
    elif kind == "email":
        field["attrs"] = {"autocomplete": "email", "inputmode": "email", **NO_CORRECTIONS, **COMMON}
    elif kind == "website":
        # forms.js adds https:// to "example.com", which phones' URL keyboards don't type
        field["attrs"] = {"autocomplete": "url", "inputmode": "url", "pattern": r"https?://.+\..+", **NO_CORRECTIONS, **COMMON}
    elif kind in ("checkboxes", "radios"):
        field["columns"] = value.get("columns") or "1"
        field["options"] = [
            {
                "label": option["label"],
                "checked": bool(option.get("checked")),
                "packages": " ".join(code.strip() for code in (option.get("packages") or "").split(",") if code.strip()),
            }
            for option in value["options"]
        ]
    elif kind == "dropdown":
        field["options"] = [{"label": option} for option in value["options"]]
    elif kind == "paragraph":
        field["rows"] = value.get("rows") or 4
    elif kind == "date":
        # forms.js turns these into the date picker's min and max, counted from the visitor's today
        field["attrs"] = {"data-min-days": value["earliest"], "data-max-days": value["latest"]}
        if value.get("weekdays_only"):
            field["attrs"]["data-weekdays-only"] = ""
    elif kind == "time":
        field["attrs"] = {"min": f"{value['earliest']:%H:%M}", "max": f"{value['latest']:%H:%M}"}
    return field


def rows(fields):
    """Group fields into rows: two half-width fields in a row share it, everything else has a row of its own."""
    result, pending = [], None
    for field in fields:
        if field["half"]:
            if pending:
                result.append({"half": True, "fields": [pending, field]})
                pending = None
            else:
                pending = field
            continue
        if pending:
            result.append({"half": False, "fields": [pending]})
            pending = None
        result.append({"half": False, "fields": [field]})
    if pending:
        result.append({"half": False, "fields": [pending]})
    return result


def steps(form):
    """The form's steps, each {"title", "button_text", "rows"}. A form without Step dividers is one untitled step."""
    result = []
    current = {"title": "", "button_text": "", "fields": []}
    for block in form.fields:
        if block.block_type == "step":
            if current["fields"] or current["title"]:
                result.append(current)
            current = {"title": block.value["title"], "button_text": block.value["button_text"], "fields": []}
        else:
            current["fields"].append(field_context(block, form.key))
    result.append(current)
    for step in result:
        step["rows"] = rows(step.pop("fields"))
    return result
