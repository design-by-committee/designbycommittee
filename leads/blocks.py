"""The fields of an editable form (leads.models.Form), as StreamField blocks.

Each block describes one question. `field_name()` is the name the answer is posted and stored under: the block's
"Field ID", or one made from its label. Forms keep the field IDs of the original hard-coded forms, so earlier leads
and new ones store their answers under the same names.
"""

from datetime import time

from django.core.validators import RegexValidator
from django.utils.text import slugify
from wagtail import blocks

FIELD_ID_HELP = (
    "The name the answer is stored under, e.g. company. Leave empty to make one from the label. Changing it later "
    "only affects new leads."
)
field_id_validator = RegexValidator(r"^[a-z][a-z0-9-]*$", "Use lowercase letters, numbers and hyphens, e.g. company")

# Names the form itself uses; a field can't take them
RESERVED_NAMES = {"form-name", "bot-field", "fill-time", "csrfmiddlewaretoken"}

WIDTHS = [("full", "Full width"), ("half", "Half width (two half-width fields share a row)")]

# What a single-line field is for: sets the browser's autofill and the phone keyboard
PURPOSES = [
    ("", "Anything"),
    ("name", "Full name"),
    ("given-name", "First name"),
    ("family-name", "Last name"),
    ("organization", "Organisation or company"),
    ("tel", "Phone number"),
    ("url", "Website or social link (any text is fine)"),
]

COLUMNS = [("1", "One column"), ("2", "Two columns"), ("3", "Three columns (short options)")]


def field_name(value):
    """The posted name of a field block's answer: its Field ID, or one made from its label."""
    return (value.get("name") or slugify(value.get("label") or ""))[:50]


class FieldBlock(blocks.StructBlock):
    label = blocks.CharBlock(max_length=200)
    name = blocks.CharBlock(
        required=False, max_length=50, label="Field ID", help_text=FIELD_ID_HELP, validators=[field_id_validator]
    )
    required = blocks.BooleanBlock(required=False, default=False)

    class Meta:
        icon = "form"


class SizedFieldBlock(FieldBlock):
    width = blocks.ChoiceBlock(choices=WIDTHS, default="full")


class TextFieldBlock(SizedFieldBlock):
    placeholder = blocks.CharBlock(required=False, help_text="Example text shown in the empty field, e.g. yourname.com")
    purpose = blocks.ChoiceBlock(
        choices=PURPOSES, default="", required=False, help_text="Lets browsers fill it in and shows the right keyboard."
    )

    class Meta:
        icon = "pilcrow"
        label = "Single line"


class EmailFieldBlock(SizedFieldBlock):
    placeholder = blocks.CharBlock(required=False)
    required = blocks.BooleanBlock(required=False, default=True)

    class Meta:
        icon = "mail"
        label = "Email"


class WebsiteFieldBlock(SizedFieldBlock):
    placeholder = blocks.CharBlock(required=False, default="https://")

    class Meta:
        icon = "link"
        label = "Web address (must be a real address)"


class ParagraphFieldBlock(FieldBlock):
    rows = blocks.IntegerBlock(default=4, min_value=2, max_value=12, help_text="Height of the box, in lines.")

    class Meta:
        icon = "doc-full"
        label = "Paragraph"


class CheckboxOptionBlock(blocks.StructBlock):
    label = blocks.CharBlock(max_length=200)
    checked = blocks.BooleanBlock(required=False, label="Ticked to start with")

    class Meta:
        icon = "tick"


class CheckboxesFieldBlock(FieldBlock):
    required = blocks.BooleanBlock(required=False, default=False, help_text="At least one must be ticked.")
    options = blocks.ListBlock(CheckboxOptionBlock())
    columns = blocks.ChoiceBlock(choices=COLUMNS, default="1")

    class Meta:
        icon = "tick-inverse"
        label = "Checkboxes (any number)"


class RadioOptionBlock(blocks.StructBlock):
    label = blocks.CharBlock(max_length=200)
    packages = blocks.CharBlock(
        required=False,
        help_text="Package codes whose buttons pick this option, e.g. solo, fringe. Leave empty for none.",
    )

    class Meta:
        icon = "radio-full"


class RadiosFieldBlock(FieldBlock):
    options = blocks.ListBlock(RadioOptionBlock())
    columns = blocks.ChoiceBlock(choices=COLUMNS, default="2")

    class Meta:
        icon = "radio-full"
        label = "Radio buttons (one choice)"


class DropdownFieldBlock(SizedFieldBlock):
    options = blocks.ListBlock(blocks.CharBlock(label="Option", max_length=200))

    class Meta:
        icon = "list-ul"
        label = "Dropdown (one choice)"


class DateFieldBlock(SizedFieldBlock):
    earliest = blocks.IntegerBlock(default=1, min_value=0, help_text="Earliest date, in days from today (0 = today).")
    latest = blocks.IntegerBlock(default=14, min_value=0, help_text="Latest date, in days from today.")
    weekdays_only = blocks.BooleanBlock(required=False, default=True, label="Weekdays only")

    class Meta:
        icon = "date"
        label = "Date"


class TimeFieldBlock(SizedFieldBlock):
    earliest = blocks.TimeBlock(default=time(9), format="%H:%M")
    latest = blocks.TimeBlock(default=time(18), format="%H:%M")

    class Meta:
        icon = "time"
        label = "Time"


class TimezoneFieldBlock(blocks.StructBlock):
    """Not shown: the visitor's browser fills in its time zone, e.g. Europe/Amsterdam."""

    label = blocks.CharBlock(default="Time zone", max_length=200, help_text="Shown with the answer in Leads.")
    name = blocks.CharBlock(default="timezone", max_length=50, label="Field ID", validators=[field_id_validator])

    class Meta:
        icon = "site"
        label = "Visitor’s time zone (hidden)"


class StepBlock(blocks.StructBlock):
    """Starts a step. Fields below it, up to the next step, are shown together, with a button to the next step."""

    title = blocks.CharBlock(max_length=60, help_text="Shown in the step list, e.g. Project details")
    button_text = blocks.CharBlock(
        default="Continue", max_length=60, help_text="The button to the next step. The last step uses the form section’s button text."
    )

    class Meta:
        icon = "arrow-right"
        label = "Step (home page design)"


FIELD_BLOCKS = [
    ("text", TextFieldBlock()),
    ("email", EmailFieldBlock()),
    ("website", WebsiteFieldBlock()),
    ("paragraph", ParagraphFieldBlock()),
    ("checkboxes", CheckboxesFieldBlock()),
    ("radios", RadiosFieldBlock()),
    ("dropdown", DropdownFieldBlock()),
    ("date", DateFieldBlock()),
    ("time", TimeFieldBlock()),
    ("timezone", TimezoneFieldBlock()),
    ("step", StepBlock()),
]
