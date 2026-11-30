"""The five forms that were written in code (leads/forms.py), as Form snippets with the same Form IDs and field IDs,
so the pages can switch to Form sections and earlier and new leads store answers under the same names.

The home page's eight "I want to..." checkboxes, each its own yes/no field before, become one Checkboxes field
("interests") that lists the ticked options.
"""

import uuid

from django.db import migrations


def item(value):
    return {"type": "item", "value": value, "id": str(uuid.uuid4())}


def block(kind, **value):
    return {"type": kind, "value": value, "id": str(uuid.uuid4())}


def text(label, name, *, required=False, width="full", purpose="", placeholder=""):
    return block("text", label=label, name=name, required=required, width=width, placeholder=placeholder, purpose=purpose)


def email(label="Email", *, width="full", placeholder=""):
    return block("email", label=label, name="email", required=True, width=width, placeholder=placeholder)


def paragraph(label, rows=4):
    return block("paragraph", label=label, name="details", required=False, rows=rows)


def checkboxes(label, name, options, *, required=False, columns="1", checked=()):
    return block(
        "checkboxes", label=label, name=name, required=required, columns=columns,
        options=[item({"label": option, "checked": option in checked}) for option in options],
    )


def dropdown(label, name, options):
    return block("dropdown", label=label, name=name, required=False, width="full", options=[item(o) for o in options])


COUNTRIES = ["United States", "Canada", "United Kingdom", "European Union", "Australia", "Other"]
INTERESTS = [
    "Discover which factors have the most powerful influence on my visitors",
    "Test a new offer or price point on my landing page",
    "Update my landing page to fix UX issues and increase conversions",
    "Lower the average cost-per-acquisition (CPA) in my ad campaigns",
    "Optimize my landing page to convert on mobile devices",
    "Personalize my content to more closely match my visitor’s intent",
    "Reduce load time on my landing page to improve PageSpeed scores",
    "Utilize machine learning to identify new opportunities for growth",
]
STORE_ERROR = "Please add your name, a valid email address and your store’s address."


def shopify_contact():
    return [
        text("Your name", "name", required=True, width="half", purpose="name"),
        email(width="half"),
        text("Store URL", "store", required=True, purpose="url", placeholder="e.g. yourstore.com"),
    ]


FORMS = [
    {
        "key": "landing-page-assessment",
        "name": "Landing page assessment",
        "error_text": "Please check the landing page URL, choose at least one interest and fill in your name, email, "
        "date and time.",
        "fields": [
            block("step", title="Project details", button_text="Continue to Next Step"),
            block("website", label="My landing page URL", name="url", required=True, width="full", placeholder="https://"),
            checkboxes("I want to…", "interests", INTERESTS, required=True, checked=INTERESTS[:1]),
            paragraph("Additional details about my project", rows=5),
            block("step", title="Book Appointment", button_text="Continue"),
            text("First name", "first-name", required=True, width="half", purpose="given-name"),
            text("Last name", "last-name", required=True, width="half", purpose="family-name"),
            email("My email", placeholder="Email address"),
            block("date", label="Preferred date", name="date", required=True, width="half", earliest=1, latest=14,
                  weekdays_only=True),
            block("time", label="Preferred time", name="time", required=True, width="half", earliest="09:00:00",
                  latest="18:00:00"),
            block("timezone", label="Time zone", name="timezone"),
        ],
    },
    {
        "key": "comedy-enquiry",
        "name": "Comedy enquiry",
        "error_text": "Please add your name, a valid email address, and tell us what kind of act you are.",
        "fields": [
            text("Your name", "name", required=True, width="half", purpose="name"),
            email(width="half"),
            block("radios", label="I’m a…", name="client-type", required=True, columns="2", options=[
                item({"label": "Performer", "packages": "solo, fringe"}),
                item({"label": "Showrunner", "packages": "show"}),
                item({"label": "Venue owner", "packages": "venue"}),
                item({"label": "Something else", "packages": ""}),
            ]),
            text("Current website", "link", purpose="url", placeholder="e.g. yourname.com"),
            paragraph("Tell us about your show, venue or act"),
        ],
    },
    {
        "key": "shopify-agent-audit",
        "name": "Agent readiness audit",
        "error_text": STORE_ERROR,
        "fields": [
            *shopify_contact(),
            dropdown("Number of products", "products", ["Under 100", "100–1,000", "1,000–10,000", "Over 10,000"]),
            checkboxes("Countries you sell to", "countries", COUNTRIES, columns="3"),
            checkboxes("I want help with", "help", [
                "Catalog eligibility", "Product data and taxonomy", "Structured data", "Knowledge base and policies",
                "Selling in AI channels",
            ], columns="2"),
            paragraph("Anything else"),
        ],
    },
    {
        "key": "shopify-accessibility-audit",
        "name": "Accessibility audit",
        "error_text": STORE_ERROR,
        "fields": [
            *shopify_contact(),
            checkboxes("Countries you sell to", "countries", COUNTRIES, columns="3"),
            checkboxes("I want help with", "help", [
                "A full accessibility audit", "Fixing problems we already know about",
                "Colour contrast with our brand colours", "Screen reader and keyboard use",
                "A new page, section or theme", "A complaint or a legal letter",
            ], columns="2"),
            paragraph("Anything else"),
        ],
    },
    {
        "key": "shopify-landing-page-enquiry",
        "name": "Shopify landing page enquiry",
        "error_text": STORE_ERROR,
        "fields": [
            *shopify_contact(),
            checkboxes("The pages are for", "campaigns", [
                "Winback or reactivation emails", "Paid social or search ads", "A product launch",
                "A sale or seasonal promotion", "Subscriptions", "Moving pages off a page builder app", "Something else",
            ], columns="2"),
            dropdown("First campaign goes out", "timing", ["In the next month", "In 1–3 months", "Later, or not sure yet"]),
            paragraph("Tell us about the campaign"),
        ],
    },
]


def create_forms(apps, schema_editor):
    Form = apps.get_model("leads", "Form")
    for definition in FORMS:
        if not Form.objects.filter(key=definition["key"]).exists():
            Form.objects.create(**definition)


def delete_forms(apps, schema_editor):
    apps.get_model("leads", "Form").objects.filter(key__in=[definition["key"] for definition in FORMS]).delete()


class Migration(migrations.Migration):
    dependencies = [("leads", "0005_form_snippet")]

    operations = [migrations.RunPython(create_forms, delete_forms)]
