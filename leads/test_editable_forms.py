from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.exceptions import ValidationError
from django.test import override_settings
from django.utils import timezone
from wagtail.models import Site

from core.models import SiteSettings
from leads.forms import FORMS
from leads.models import Form, FormSubmission
from pages.tests import SiteTestCase

ORIGIN = {"HTTP_ORIGIN": "http://testserver"}
JSON = {"HTTP_ACCEPT": "application/json", **ORIGIN}


def weekday_ahead(days):
    day = timezone.localdate() + timedelta(days=days)
    while day.weekday() >= 5:
        day += timedelta(days=1)
    return day.isoformat()


ASSESSMENT = {
    "form-name": "landing-page-assessment",
    "url": "example.com",
    "interests": ["Test a new offer or price point on my landing page"],
    "first-name": "Sam",
    "last-name": "Tester",
    "email": "sam@example.com",
    "date": weekday_ahead(3),
    "time": "10:30",
    "timezone": "Europe/Amsterdam",
    "fill-time": "60",
}

ENQUIRY = {
    "form-name": "comedy-enquiry",
    "name": "Jo Comic",
    "email": "jo@example.com",
    "client-type": "Performer",
    "fill-time": "40",
}


class OriginalFormsTests(SiteTestCase):
    """The data migration turns the five hard-coded forms into Form snippets with the same IDs and field names."""

    def test_same_ids_and_field_names(self):
        for key, legacy in FORMS.items():
            form = Form.objects.get(key=key)
            names = set(form.form_class().base_fields) - {"bot-field"}
            legacy_names = set(legacy.base_fields) - {"bot-field"}
            if key == "landing-page-assessment":
                # The eight yes/no interests are one Checkboxes field now
                legacy_names = legacy_names - {"factors", "offer", "ux", "cpa", "mobile", "content", "speed", "ai"}
                legacy_names |= {"interests"}
            self.assertEqual(names, legacy_names, key)

    def test_package_codes_pick_the_comedy_options(self):
        radios = next(block for block in Form.objects.get(key="comedy-enquiry").fields if block.block_type == "radios")
        packages = {option["label"]: option["packages"] for option in radios.value["options"]}
        self.assertEqual(packages["Performer"], "solo, fringe")
        self.assertEqual(packages["Venue owner"], "venue")


@override_settings(LEAD_EMAILS_IN_BACKGROUND=False)
class FormSectionTests(SiteTestCase):
    """Form sections on a landing page and on the home page."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        from core.cms import pages as cms_pages
        from pages.content_ops import apply_changes

        cls.enquiry = Form.objects.get(key="comedy-enquiry")
        cls.assessment = Form.objects.get(key="landing-page-assessment")
        cms_pages.create("/", "LandingPage", {
            "title": "Forms", "slug": "forms", "design": "light",
            "body": [{"type": "form", "value": {
                "heading": "Get a *quote*", "lead": "Tell us *more*.", "form": cls.enquiry.pk,
                "submit_label": "Send it", "thanks_text": "Thanks!", "layout": "above",
            }}],
        }, draft=False, publish=True)

        apply_changes(cls.home, [
            {"op": "insert", "type": "form", "value": {
                "anchor": "contact", "heading": "<p>Book a call</p>", "lead": "<p>Two steps.</p>",
                "form": cls.assessment.pk, "submit_label": "Send My Request", "done_title": "Appointment Confirmed",
                "thanks_text": "Talk soon.",
            }},
            {"op": "remove", "block": "assessment_form"},
        ])
        cls.home.save_revision().publish()

    def setUp(self):
        settings = SiteSettings.for_site(Site.objects.get(is_default_site=True))
        settings.lead_notification_email = "leads@example.com"
        settings.save()

    def test_landing_page_form(self):
        html = self.client.get("/forms/").content.decode()
        self.assertIn('<section class="c-section  c-audit" id="quote"', html)
        self.assertIn('<h2 id="quote-title">Get a <b>quote</b></h2>', html)
        self.assertIn('<p class="c-lead">Tell us <strong>more</strong>.</p>', html)
        self.assertIn('name="form-name" value="comedy-enquiry"', html)
        self.assertIn('data-error-text="Please add your name, a valid email address, and tell us what kind of act you are."', html)
        # name and email share a row; the required radio group needs one choice; package codes are on the options
        self.assertRegex(html, r'<div class="c-form__row">\s*<label for="comedy-enquiry-name">Your name')
        self.assertIn('<fieldset class="c-form__group" data-required-group>', html)
        self.assertIn('value="Performer" data-packages="solo fringe"', html)
        self.assertIn('autocomplete="name"', html)
        self.assertIn('Current website <span class="optional">(optional)</span>', html)
        self.assertIn(">Send it</button>", html)
        self.assertIn("js/forms.js", html)

    def test_home_page_form_with_steps(self):
        html = self.client.get("/").content.decode()
        self.assertIn('data-form="steps"', html)
        self.assertIn('<span class="step__title">Project details</span>', html)
        self.assertIn('<span class="step__title">Appointment Confirmed</span>', html)
        self.assertEqual(html.count("<section data-step"), 2)
        self.assertIn(">Continue to Next Step</button>", html)
        self.assertIn('<div class="form__pair">', html)
        self.assertRegex(html, r'type="date" id="landing-page-assessment-date" name="date" data-min-days="1" data-max-days="14" data-weekdays-only="" required')
        self.assertRegex(html, r'type="time" id="landing-page-assessment-time" name="time" min="09:00" max="18:00" required')
        self.assertIn('id="landing-page-assessment-interests-1" name="interests" value="Discover which factors', html)
        self.assertIn("data-timezone", html)

    def test_home_page_submission(self):
        response = self.client.post("/", ASSESSMENT, **JSON)
        self.assertEqual(response.json(), {"ok": True})
        lead = FormSubmission.objects.get()
        self.assertEqual((lead.form_name, lead.name, lead.email, lead.is_spam), ("landing-page-assessment", "Sam Tester", "sam@example.com", False))
        self.assertEqual(lead.data["url"], "https://example.com")
        self.assertIn("I want to…: Test a new offer or price point on my landing page", lead.answers)
        self.assertEqual(mail.outbox[0].subject, "New landing page assessment from Sam Tester")

    def test_landing_page_submission(self):
        response = self.client.post("/forms/", ENQUIRY, **JSON)
        self.assertEqual(response.json(), {"ok": True})
        lead = FormSubmission.objects.get()
        self.assertEqual(lead.get_form_name_display(), "Comedy enquiry")
        self.assertIn("I’m a…: Performer", lead.answers)
        self.assertEqual(mail.outbox[0].subject, "New comedy enquiry from Jo Comic")

    def test_required_fields(self):
        self.assertEqual(self.client.post("/forms/", {**ENQUIRY, "client-type": ""}, **JSON).status_code, 400)
        self.assertEqual(self.client.post("/forms/", {**ENQUIRY, "client-type": "Juggler"}, **JSON).status_code, 400)
        self.assertEqual(self.client.post("/", {**ASSESSMENT, "interests": []}, **JSON).status_code, 400)
        self.assertEqual(self.client.post("/", {**ASSESSMENT, "url": "not a url"}, **JSON).status_code, 400)
        self.assertFalse(FormSubmission.objects.exists())

    def test_spam_checks_for_dates_times_and_names(self):
        cases = {
            "date": weekday_ahead(30), "time": "22:00", "last-name": "Sam",
        }
        for field, value in cases.items():
            self.client.post("/", {**ASSESSMENT, field: value}, **JSON)
        reasons = list(FormSubmission.objects.values_list("spam_reason", flat=True))
        self.assertTrue(all(FormSubmission.objects.values_list("is_spam", flat=True)))
        self.assertTrue(any("outside the dates" in reason for reason in reasons))
        self.assertTrue(any("outside 09:00–18:00" in reason for reason in reasons))
        self.assertTrue(any("same first and last name" in reason for reason in reasons))
        self.assertEqual(len(mail.outbox), 0)

    def test_weekend_is_spam(self):
        day = timezone.localdate() + timedelta(days=2)
        while day.weekday() != 5:
            day += timedelta(days=1)
        self.client.post("/", {**ASSESSMENT, "date": day.isoformat()}, **JSON)
        self.assertIn("weekend", FormSubmission.objects.get().spam_reason)

    def test_a_page_only_takes_its_own_forms(self):
        self.assertEqual(self.client.post("/forms/", ASSESSMENT, **JSON).status_code, 400)
        self.assertEqual(self.client.post("/", ENQUIRY, **JSON).status_code, 400)

    def test_without_javascript(self):
        response = self.client.post("/forms/", {**ENQUIRY, "email": "nope"}, **ORIGIN)
        self.assertRedirects(response, "/forms/?error=comedy-enquiry#comedy-enquiry", fetch_redirect_response=False)
        page = self.client.get("/forms/?error=comedy-enquiry").content.decode()
        self.assertIn("and tell us what kind of act you are.</p>", page)
        sent = self.client.get("/?sent=landing-page-assessment").content.decode()
        self.assertRegex(sent, r'<section class="step__done" data-step-done>')

    def test_editing_a_form_changes_every_page(self):
        fields = self.enquiry.fields.raw_data
        fields.append({"type": "text", "value": {"label": "Company", "name": "", "required": True, "width": "full", "placeholder": "", "purpose": "organization"}})
        self.enquiry.fields = fields
        self.enquiry.full_clean()
        self.enquiry.save()
        self.assertIn('name="company"', self.client.get("/forms/").content.decode())
        self.assertEqual(self.client.post("/forms/", ENQUIRY, **JSON).status_code, 400)
        self.assertEqual(self.client.post("/forms/", {**ENQUIRY, "company": "Acme"}, **JSON).json(), {"ok": True})
        self.assertEqual(FormSubmission.objects.get().data["company"], "Acme")


class FormValidationTests(SiteTestCase):
    def make(self, fields):
        return Form(name="Test", key="test", fields=fields)

    def email(self, name="email"):
        return {"type": "email", "value": {"label": "Email", "name": name, "required": True}}

    def test_blank_field_ids_come_from_labels(self):
        form = self.make([self.email(), {"type": "text", "value": {"label": "Company name", "name": "", "required": False}}])
        form.full_clean()
        self.assertEqual(form.fields[1].value["name"], "company-name")

    def test_problems_are_reported(self):
        problems = {
            "share the Field ID": [self.email(), self.email()],
            "used by the form itself": [self.email(), self.email("bot-field")],
            "required Email field": [{"type": "text", "value": {"label": "Name", "name": "name", "required": True}}],
            "must start with a Step": [self.email(), {"type": "step", "value": {"title": "Two", "button_text": "Go"}}],
            "at least one option": [self.email(), {"type": "dropdown", "value": {"label": "Size", "name": "size", "options": []}}],
        }
        for message, fields in problems.items():
            with self.assertRaisesMessage(ValidationError, message):
                self.make(fields).clean()


class FormAdminTests(SiteTestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_superuser("editor", "e@example.com", "x"))

    def test_form_snippet_screens(self):
        form = Form.objects.get(key="landing-page-assessment")
        self.assertEqual(self.client.get("/admin/snippets/leads/form/").status_code, 200)
        self.assertEqual(self.client.get("/admin/snippets/leads/form/add/").status_code, 200)
        self.assertEqual(self.client.get(f"/admin/snippets/leads/form/edit/{form.pk}/").status_code, 200)

    def test_leads_list_filters_by_form(self):
        FormSubmission.objects.create(form_name="comedy-enquiry", name="Jo", email="jo@example.com", answers="x")
        FormSubmission.objects.create(form_name="old-form", name="Al", email="al@example.com", answers="x")
        response = self.client.get("/admin/leads/?form_name=comedy-enquiry")
        self.assertContains(response, "Comedy enquiry")
        self.assertContains(response, "jo@example.com")
        self.assertNotContains(response, "al@example.com")
        self.assertContains(self.client.get("/admin/leads/"), "old-form")
