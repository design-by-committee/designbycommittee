"""Lead forms: the Django forms that check a submission of a Form snippet (leads.models.Form).

`form_class_for` builds one from the snippet's field blocks (leads/blocks.py), keyed by their Field IDs. Field IDs
match the original Netlify forms (including hyphenated names such as "first-name"), so exported submissions keep the
same keys.
"""

from datetime import date, time

from django import forms
from django.utils import timezone

HONEYPOT = "bot-field"


class LeadForm(forms.Form):
    """Base for lead forms: a honeypot field, and helpers to describe a submission."""

    form_name = ""  # matches the form's form-name / HTML name attribute
    title = ""

    def is_spam(self):
        """True if the honeypot is filled in: certainly a bot, so the submission is dropped."""
        return bool(self.data.get(HONEYPOT))

    def spam_reasons(self):
        """Form-specific signs of spam in the cleaned data (see leads/spam.py for the checks shared by all forms)."""
        return []

    def submitter(self):
        """(name, email) for listing the submission."""
        raise NotImplementedError

    def answer_items(self):
        """(label, value) pairs of what the visitor filled in, in form order. Empty fields and unticked boxes are
        left out; ticked boxes read "Yes" and choices show their label."""
        items = []
        for name, field in self.fields.items():
            if name == HONEYPOT:
                continue
            value = self.cleaned_data.get(name)
            if value in (None, "", []):
                continue
            if isinstance(field, forms.BooleanField):
                if not value:
                    continue
                value = "Yes"
            elif isinstance(field, forms.MultipleChoiceField):
                value = ", ".join(str(dict(field.choices).get(item, item)) for item in value or [])
            elif isinstance(field, forms.ChoiceField):
                value = dict(field.choices).get(value, value)
            if value in (None, ""):
                continue
            items.append((field.label, str(value).strip()))
        return items

    def answers(self):
        """Compact "Label: value" lines, stored with the submission for the admin and exports."""
        return "\n".join(f"{label}: {value}" for label, value in self.answer_items())

    def email_answers(self):
        """The answers for the notification email, with a blank line between fields so they're easy to tell apart."""
        return "\n\n".join(f"{label}: {value}" for label, value in self.answer_items())


def build_form(class_name, base, fields):
    """Create a form class from a dict, so fields can keep hyphenated HTML names."""
    attrs = {HONEYPOT: forms.CharField(required=False, label="Leave this empty if you’re human")}
    attrs.update(fields)
    return type(base)(class_name, (base,), attrs)


class EditableLeadForm(LeadForm):
    """Base for the forms built from a Form snippet's fields by `form_class_for`."""

    definition = None  # the Form snippet
    error_text = ""

    def _blocks(self, block_type, purpose=None):
        return [
            block.value
            for block in self.definition.field_blocks()
            if block.block_type == block_type and (purpose is None or block.value.get("purpose") == purpose)
        ]

    def _answer(self, block_type, purpose=None):
        """The first non-empty answer to a field of this type (and purpose)."""
        from .blocks import field_name

        for value in self._blocks(block_type, purpose):
            answer = (self.cleaned_data.get(field_name(value)) or "").strip()
            if answer:
                return answer
        return ""

    def submitter(self):
        email = self._answer("email")
        name = self._answer("text", "name") or " ".join(
            part for part in (self._answer("text", "given-name"), self._answer("text", "family-name")) if part
        )
        return name or email, email

    # Date and time answers come from fields the page limits (lead_form fields, forms.js): one outside those limits was
    # sent without them. A day of slack covers time zones.
    def spam_reasons(self):
        from .blocks import field_name

        reasons = []
        first, last = self._answer("text", "given-name"), self._answer("text", "family-name")
        if first and last and first.casefold() == last.casefold():
            reasons.append("same first and last name")

        for value in self._blocks("date"):
            answer = self.cleaned_data.get(field_name(value))
            if not answer:
                continue
            try:
                day = date.fromisoformat(answer)
            except ValueError:
                reasons.append(f"“{value['label']}” isn’t a date")
                continue
            offset = (day - timezone.localdate()).days
            if not value["earliest"] - 1 <= offset <= value["latest"] + 1:
                reasons.append(f"date {day.isoformat()} is outside the dates the form allows")
            elif value.get("weekdays_only") and day.weekday() >= 5:
                reasons.append("date is a weekend")

        for value in self._blocks("time"):
            answer = self.cleaned_data.get(field_name(value))
            if not answer:
                continue
            try:
                at = time.fromisoformat(answer)
            except ValueError:
                reasons.append(f"“{value['label']}” isn’t a time")
                continue
            if not value["earliest"] <= at <= value["latest"]:
                reasons.append(f"time {at:%H:%M} is outside {value['earliest']:%H:%M}–{value['latest']:%H:%M}")
        return reasons


NAME_PURPOSES = {"name", "given-name", "family-name"}


def django_field(block):
    """The Django form field that checks the answer to one field block (leads/blocks.py)."""
    value, kind = block.value, block.block_type
    options = dict(label=value["label"], required=bool(value.get("required")))
    if kind == "text":
        return forms.CharField(max_length=200 if value.get("purpose") in NAME_PURPOSES else 500, **options)
    if kind == "email":
        return forms.EmailField(max_length=254, **options)
    if kind == "website":
        return forms.URLField(max_length=500, assume_scheme="https", **options)
    if kind == "paragraph":
        return forms.CharField(max_length=5000, **options)
    if kind == "checkboxes":
        choices = [(option["label"], option["label"]) for option in value["options"]]
        return forms.MultipleChoiceField(choices=choices, widget=forms.CheckboxSelectMultiple, **options)
    if kind == "radios":
        choices = [(option["label"], option["label"]) for option in value["options"]]
        return forms.ChoiceField(choices=choices, widget=forms.RadioSelect, **options)
    if kind == "dropdown":
        return forms.ChoiceField(choices=[(option, option) for option in value["options"]], **options)
    if kind in ("date", "time"):
        return forms.CharField(max_length=20, **options)
    if kind == "timezone":
        return forms.CharField(label=value["label"], required=False, max_length=100)
    raise ValueError(f"Unknown form field type {kind!r}")


def form_class_for(definition):
    """A LeadForm class for a Form snippet: one Django field per field block, keyed by its Field ID."""
    from .blocks import field_name

    fields = {field_name(block.value): django_field(block) for block in definition.field_blocks()}
    form_class = build_form(f"{definition.key.title().replace('-', '')}Form", EditableLeadForm, fields)
    form_class.form_name = definition.key
    form_class.title = definition.name
    form_class.definition = definition
    form_class.error_text = definition.error_text
    return form_class
