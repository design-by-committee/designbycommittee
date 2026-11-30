"""The site's lead forms.

Field names match the original Netlify forms (including hyphenated names such as "first-name"), so the HTML,
the JavaScript and exported submissions keep the same keys. Labels and choices are defined here once and used by
the templates, the notification email and the admin.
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


# Landing page assessment (home page) -------------------------------------------------------------------------------

ASSESSMENT_INTERESTS = [
    # (field name, label, checked by default)
    ("factors", "Discover which factors have the most powerful influence on my visitors", True),
    ("offer", "Test a new offer or price point on my landing page", False),
    ("ux", "Update my landing page to fix UX issues and increase conversions", False),
    ("cpa", "Lower the average cost-per-acquisition (CPA) in my ad campaigns", False),
    ("mobile", "Optimize my landing page to convert on mobile devices", False),
    ("content", "Personalize my content to more closely match my visitor’s intent", False),
    ("speed", "Reduce load time on my landing page to improve PageSpeed scores", False),
    ("ai", "Utilize machine learning to identify new opportunities for growth", False),
]


class AssessmentFormBase(LeadForm):
    form_name = "landing-page-assessment"
    title = "Landing page assessment"

    def clean(self):
        cleaned = super().clean()
        if not any(cleaned.get(name) for name, _label, _checked in ASSESSMENT_INTERESTS):
            raise forms.ValidationError("Check at least one thing you want to do.", code="no_interest")
        return cleaned

    def submitter(self):
        name = f"{self.cleaned_data['first-name']} {self.cleaned_data['last-name']}".strip()
        return name, self.cleaned_data["email"]

    # The page's date and time fields only allow a weekday from tomorrow to two weeks ahead, 09:00 to 18:00
    # (assessment_form.html and main.js). Anything else was sent without them. A day of slack covers time zones.
    EARLIEST_DAY, LATEST_DAY = -1, 15
    OPENS, CLOSES = time(9), time(18)

    def spam_reasons(self):
        reasons = []
        data = self.cleaned_data
        if data["first-name"].strip().casefold() == data["last-name"].strip().casefold():
            reasons.append("same first and last name")

        try:
            day = date.fromisoformat(data["date"])
        except ValueError:
            reasons.append("date isn’t a date")
        else:
            offset = (day - timezone.localdate()).days
            if not self.EARLIEST_DAY <= offset <= self.LATEST_DAY:
                reasons.append(f"date {day.isoformat()} is outside the next two weeks")
            elif day.weekday() >= 5:
                reasons.append("date is a weekend")

        try:
            at = time.fromisoformat(data["time"])
        except ValueError:
            reasons.append("time isn’t a time")
        else:
            if not self.OPENS <= at <= self.CLOSES:
                reasons.append(f"time {at:%H:%M} is outside 09:00–18:00")
        return reasons


AssessmentForm = build_form(
    "AssessmentForm",
    AssessmentFormBase,
    {
        "url": forms.URLField(label="Landing page URL", max_length=500, assume_scheme="https"),
        **{
            name: forms.BooleanField(label=label, required=False, initial=checked)
            for name, label, checked in ASSESSMENT_INTERESTS
        },
        "details": forms.CharField(label="Project details", required=False, max_length=5000),
        "first-name": forms.CharField(label="First name", max_length=150),
        "last-name": forms.CharField(label="Last name", max_length=150),
        "email": forms.EmailField(label="Email"),
        "date": forms.CharField(label="Preferred date", max_length=20),
        "time": forms.CharField(label="Preferred time", max_length=20),
        "timezone": forms.CharField(label="Time zone", required=False, max_length=100),
    },
)


# Comedy enquiry (/comedy/) -----------------------------------------------------------------------------------------

CLIENT_TYPES = [(label, label) for label in ["Performer", "Showrunner", "Venue owner", "Something else"]]

# The comedy page's pricing buttons carry a package code; clicking one selects this "I’m a…" option (comedy.js)
PACKAGE_CLIENT_TYPES = {"solo": "Performer", "fringe": "Performer", "show": "Showrunner", "venue": "Venue owner"}


class ComedyEnquiryFormBase(LeadForm):
    form_name = "comedy-enquiry"
    title = "Comedy enquiry"

    def submitter(self):
        return self.cleaned_data["name"], self.cleaned_data["email"]


ComedyEnquiryForm = build_form(
    "ComedyEnquiryForm",
    ComedyEnquiryFormBase,
    {
        "name": forms.CharField(label="Your name", max_length=200),
        "email": forms.EmailField(label="Email"),
        "client-type": forms.ChoiceField(label="I’m a…", choices=CLIENT_TYPES),
        "link": forms.CharField(label="Current website, if any", required=False, max_length=500),
        "details": forms.CharField(label="Tell us about your show, venue or act", required=False, max_length=5000),
    },
)


# Agent readiness audit (/shopify-ai-agents/) -------------------------------------------------------------------------

PRODUCT_COUNTS = [(label, label) for label in ["Under 100", "100–1,000", "1,000–10,000", "Over 10,000"]]
COUNTRIES = [
    (label, label) for label in ["United States", "Canada", "United Kingdom", "European Union", "Australia", "Other"]
]
HELP_TOPICS = [
    (label, label)
    for label in [
        "Catalog eligibility",
        "Product data and taxonomy",
        "Structured data",
        "Knowledge base and policies",
        "Selling in AI channels",
    ]
]


class AgentAuditFormBase(LeadForm):
    form_name = "shopify-agent-audit"
    title = "Agent readiness audit request"

    def submitter(self):
        return self.cleaned_data["name"], self.cleaned_data["email"]


AgentAuditForm = build_form(
    "AgentAuditForm",
    AgentAuditFormBase,
    {
        "name": forms.CharField(label="Your name", max_length=200),
        "email": forms.EmailField(label="Email"),
        "store": forms.CharField(label="Store URL", max_length=500),
        "products": forms.ChoiceField(label="Number of products", choices=PRODUCT_COUNTS, required=False),
        "countries": forms.MultipleChoiceField(label="Countries you sell to", choices=COUNTRIES, required=False),
        "help": forms.MultipleChoiceField(label="I want help with", choices=HELP_TOPICS, required=False),
        "details": forms.CharField(label="Anything else", required=False, max_length=5000),
    },
)


# Shopify service forms (/shopify-accessibility/, /shopify-landing-pages/) -------------------------------------------
# Rendered from their fields by templates/blocks/sections/lead_form.html, so a new one needs no template of its own.

TEXT_ATTRS = {"autocorrect": "off", "spellcheck": "false", "enterkeyhint": "next"}


def name_field():
    return forms.CharField(
        label="Your name", max_length=200, widget=forms.TextInput({"autocomplete": "name", "autocapitalize": "words", **TEXT_ATTRS})
    )


def email_field():
    return forms.EmailField(
        label="Email",
        widget=forms.EmailInput({"autocomplete": "email", "inputmode": "email", "autocapitalize": "none", **TEXT_ATTRS}),
    )


def store_field():
    # A text field with the URL keyboard: yourstore.com without https:// is fine
    return forms.CharField(
        label="Store URL",
        max_length=500,
        widget=forms.TextInput(
            {"placeholder": "e.g. yourstore.com", "inputmode": "url", "autocomplete": "url", "autocapitalize": "none", **TEXT_ATTRS}
        ),
    )


def choices_field(label, choices):
    return forms.MultipleChoiceField(label=label, choices=choices, required=False, widget=forms.CheckboxSelectMultiple)


def details_field(label):
    return forms.CharField(label=label, required=False, max_length=5000, widget=forms.Textarea({"rows": 4}))


class ShopifyLeadFormBase(LeadForm):
    """A Shopify service form: name and email side by side, the store's address, then the form's own questions."""

    error_text = "Please add your name, a valid email address and your store’s address."
    row_fields = ("name", "email")  # shown side by side on wide screens
    three_column_fields = ("countries",)  # short checkbox labels, three to a row

    def submitter(self):
        return self.cleaned_data["name"], self.cleaned_data["email"]


ACCESSIBILITY_TOPICS = [
    (label, label)
    for label in [
        "A full accessibility audit",
        "Fixing problems we already know about",
        "Colour contrast with our brand colours",
        "Screen reader and keyboard use",
        "A new page, section or theme",
        "A complaint or a legal letter",
    ]
]


class AccessibilityAuditFormBase(ShopifyLeadFormBase):
    form_name = "shopify-accessibility-audit"
    title = "Accessibility audit request"


AccessibilityAuditForm = build_form(
    "AccessibilityAuditForm",
    AccessibilityAuditFormBase,
    {
        "name": name_field(),
        "email": email_field(),
        "store": store_field(),
        "countries": choices_field("Countries you sell to", COUNTRIES),
        "help": choices_field("I want help with", ACCESSIBILITY_TOPICS),
        "details": details_field("Anything else"),
    },
)

CAMPAIGN_TYPES = [
    (label, label)
    for label in [
        "Winback or reactivation emails",
        "Paid social or search ads",
        "A product launch",
        "A sale or seasonal promotion",
        "Subscriptions",
        "Moving pages off a page builder app",
        "Something else",
    ]
]
CAMPAIGN_TIMINGS = [(label, label) for label in ["In the next month", "In 1–3 months", "Later, or not sure yet"]]


class LandingPageEnquiryFormBase(ShopifyLeadFormBase):
    form_name = "shopify-landing-page-enquiry"
    title = "Landing page enquiry for a Shopify store"


LandingPageEnquiryForm = build_form(
    "LandingPageEnquiryForm",
    LandingPageEnquiryFormBase,
    {
        "name": name_field(),
        "email": email_field(),
        "store": store_field(),
        "campaigns": choices_field("The pages are for", CAMPAIGN_TYPES),
        "timing": forms.ChoiceField(label="First campaign goes out", choices=CAMPAIGN_TIMINGS, required=False),
        "details": details_field("Tell us about the campaign"),
    },
)


# Editable forms (leads.models.Form) ---------------------------------------------------------------------------------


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


FORMS = {
    form.form_name: form
    for form in (AssessmentForm, ComedyEnquiryForm, AgentAuditForm, AccessibilityAuditForm, LandingPageEnquiryForm)
}
