"""The editing experience: converting old content, section labels and settings, colour swatches, and icons."""

import base64
import json
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, override_settings

from pages.blocks import SECTION_BLOCKS, ColumnsBlock, FormSectionBlock, plain_text
from pages.icons import clean_svg, render
from pages.migrations import _upgrade_sections as upgrade
from pages.models import Icon
from pages.tests import SiteTestCase


class ConvertMarkupTests(SimpleTestCase):
    """The old plain-text markup becomes rich text (migration 0021)."""

    def test_inline(self):
        self.assertEqual(
            upgrade.rich_inline("Use *bold*, _italic_ and [a link](https://example.com/?a=1&b=2)."),
            '<p>Use <b>bold</b>, <i>italic</i> and <a href="https://example.com/?a=1&amp;b=2">a link</a>.</p>',
        )
        self.assertEqual(upgrade.rich_inline("<b>x</b> & y"), "<b>x</b> & y")  # already HTML: left as it is
        self.assertEqual(upgrade.rich_inline(""), "")
        self.assertEqual(upgrade.rich_inline("a < b"), "<p>a &lt; b</p>")

    def test_unsafe_links_stay_as_text(self):
        self.assertEqual(upgrade.rich_inline("[x](javascript:alert(1))"), "<p>[x](javascript:alert(1))</p>")

    def test_paragraphs(self):
        self.assertEqual(upgrade.rich_prose("One\nline.\r\n\r\nTwo."), "<p>One<br/>line.</p><p>Two.</p>")

    def test_heading_stars_become_extra_bold(self):
        self.assertEqual(
            upgrade.rich_heading("*What agents need* from <your> store"),
            '<p><span class="text-extrabold">What agents need</span> from &lt;your&gt; store</p>',
        )


class ConvertSectionTests(SimpleTestCase):
    def test_landing_sections(self):
        old = [
            {"type": "screenshot_hero", "id": "h", "value": {
                "heading": "Hi", "lead": "*Lead*", "primary_button": {"text": "Go", "url": "#go"},
                "secondary_button": {"text": "", "url": ""}, "proof": "", "screenshot": {"image": 1},
                "screenshot_address": "x.com", "show_editor_mockup": False, "editor_mockup": "show", "caption": "",
            }},
            {"type": "cards", "id": "c", "value": {"heading": "Who", "anchor": "", "background": "", "layout": "cards",
                                                    "cards": [{"title": "A", "meta": "", "text": "t", "colour": "teal"}]}},
            {"type": "illustrated_checklist", "id": "k", "value": {"heading": "*Check*", "illustration": "champion",
                                                                    "items": [{"title": "T.", "text": "_x_"}]}},
            {"type": "shared_section", "id": "s", "value": 4},
        ]
        new = upgrade.convert_landing(old)
        self.assertEqual([block["type"] for block in new], ["hero", "columns", "checklist", "shared_section"])
        hero = new[0]["value"]
        self.assertEqual(hero["visual"][0]["type"], "screenshot")
        self.assertEqual(hero["visual"][0]["value"]["editor_mockup"], "")  # the mockup was switched off
        self.assertEqual(hero["lead"], "<p><b>Lead</b></p>")
        self.assertEqual(new[1]["value"]["columns"][0]["value"]["colour"], "teal")
        self.assertEqual(new[2]["value"]["items"][0]["value"], "<p><b>T.</b> <i>x</i></p>")
        self.assertEqual([block["id"] for block in new], ["h", "c", "k", "s"])  # ids are kept

    def test_content_stored_as_a_json_string(self):
        """Content saved through the cms command can be stored as a JSON string, even twice encoded."""
        blocks = [{"type": "steps", "id": "s", "value": {"heading": "How", "steps": [{"title": "One", "text": "x"}]}}]
        for stored in (json.dumps(blocks), json.dumps(json.dumps(blocks)), [json.dumps(blocks[0])]):
            new = upgrade.convert_landing(stored)
            self.assertEqual(new[0]["value"]["heading"], "<p>How</p>")
        self.assertEqual(upgrade.ConvertIcons().apply(json.dumps([{"type": "icon_grid", "value": {"items": [
            {"type": "item", "value": {"icon": "qr"}}]}}]))[0]["type"], "icon_grid")

    def test_home_sections(self):
        old = [
            {"type": "hero", "value": {"heading": "<p>Hi</p>", "lead": '<p><span class="text-bold">x</span></p>',
                                       "button": {"text": "Go", "url": "#grow"}}},
            {"type": "feature", "value": {"heading": "F", "illustration": "laptop", "illustration_side": "right",
                                          "lead": "<p>L</p>", "points": ["One & two"]}},
            {"type": "button", "value": {"button": {"text": "Call", "url": "#contact"}}},
            {"type": "intro", "value": {"anchor": "", "heading": "<p>Us</p>", "lead": "<p>We.</p>",
                                        "link": {"text": "More", "url": "https://x.com/", "new_tab": True}}},
            {"type": "testimonials", "value": {"testimonials": [1, 2]}},
            {"type": "form", "value": {"anchor": "contact", "heading": "<p>Book</p>", "lead": "<p>Now</p>", "form": 1,
                                       "submit_label": "Send", "done_title": "Done", "thanks_text": "Thanks!"}},
        ]
        new = upgrade.convert_home(old)
        self.assertEqual([block["type"] for block in new], ["hero", "checklist", "testimonials", "form"])
        self.assertEqual(new[0]["value"]["visual"][0]["value"]["illustration"], "moped")
        self.assertEqual(new[0]["value"]["lead"], "<p><b>x</b></p>")
        self.assertEqual(new[1]["value"]["button"], {"text": "Call", "url": "#contact"})  # the Centred button joined it
        self.assertEqual(new[1]["value"]["items"][0]["value"], "<p>One &amp; two</p>")
        # The intro before the carousel became its heading and introduction
        self.assertEqual(new[2]["value"]["heading"], "<p>Us</p>")
        self.assertIn('<a href="https://x.com/">More</a>', new[2]["value"]["lead"])
        self.assertEqual([item["value"] for item in new[2]["value"]["testimonials"]], [1, 2])
        self.assertEqual(new[3]["value"]["thanks_text"], "<p>Thanks!</p>")
        self.assertNotIn("_from_intro", json.dumps(new))


class SectionEditorTests(SimpleTestCase):
    def test_sections_start_with_their_heading_and_keep_settings_aside(self):
        for name, block in SECTION_BLOCKS:
            if not hasattr(block, "child_blocks"):
                continue
            self.assertEqual(list(block.child_blocks)[0], "heading", name)
            self.assertEqual(block.meta.label_format, "{heading}", name)
            layout = block.meta.form_layout
            if "anchor" in block.child_blocks:
                self.assertIn("anchor", layout.settings, name)
                self.assertIn("background", layout.settings, name)
                self.assertNotIn("anchor", layout.children, name)

    def test_section_specific_settings(self):
        self.assertIn("layout", FormSectionBlock().meta.form_layout.settings)
        self.assertIn("columns", ColumnsBlock().meta.form_layout.children)  # the list of columns is content

    def test_anchor_defaults_to_the_heading(self):
        block = ColumnsBlock()
        value = block.to_python({"heading": "<p>Why work with <b>us</b>?</p>", "columns": []})
        self.assertEqual(block.get_context(value)["section_id"], "why-work-with-us")
        value = block.to_python({"heading": "<p>Why</p>", "anchor": "why", "columns": []})
        self.assertEqual(block.get_context(value)["section_id"], "why")

    def test_plain_text(self):
        self.assertEqual(plain_text("<p>Fish &amp; <b>chips</b></p>"), "Fish & chips")


class SwatchTests(SiteTestCase):
    def test_background_and_card_colours_show_swatches(self):
        self.client.force_login(get_user_model().objects.create_superuser("editor", "e@example.com", "x"))
        html = self.client.get(f"/admin/pages/{self.comedy.pk}/edit/").content.decode()
        self.assertIn("Cream (#faf6f0)", html)
        self.assertIn("swatch-select__chip", html)
        self.assertIn("css/admin.css", html)
        from pages.models import CaseStudy

        case = CaseStudy.objects.first()
        html = self.client.get(f"/admin/snippets/pages/casestudy/edit/{case.pk}/").content.decode()
        self.assertIn('style="background-color: #00bcb8"', html)


class CleanSvgTests(SimpleTestCase):
    def test_keeps_shapes_and_draws_them_in_the_text_colour(self):
        svg = clean_svg(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><g fill="#123456"><path d="M0 0h10" /></g>'
            '<circle cx="5" cy="5" r="2" stroke="red" fill="none"/></svg>'
        )
        self.assertEqual(
            svg,
            '<svg xmlns="http://www.w3.org/2000/svg" fill="currentColor" viewBox="0 0 100 100">'
            '<g fill="currentColor"><path d="M0 0h10"/></g><circle cx="5" cy="5" r="2" stroke="currentColor" fill="none"/></svg>',
        )

    def test_removes_anything_that_isnt_a_shape(self):
        svg = clean_svg(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10" onload="alert(1)"><script>alert(1)</script>'
            '<style>*{}</style><a href="javascript:x"><path d="M1 1"/></a><text>Created by X</text>'
            '<path d="M0 0" onclick="x" style="fill:red" href="javascript:x" fill="url(#g)"/><image href="http://x/"/></svg>'
        )
        for bad in ("script", "style", "onload", "onclick", "javascript", "text", "image", "url(", "<a"):
            self.assertNotIn(bad, svg)
        self.assertIn('<path d="M0 0" fill="currentColor"/>', svg)

    def test_rejects_what_isnt_an_svg(self):
        for text in ("", "<html/>", "<svg/>", '<svg viewBox="0 0 1 1"></svg>',
                     '<!DOCTYPE x [<!ENTITY a "b">]><svg viewBox="0 0 1 1"><path d="M0"/></svg>'):
            with self.assertRaises(ValidationError, msg=text):
                clean_svg(text)

    def test_render(self):
        html = render('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="M0 0"/></svg>')
        self.assertTrue(html.startswith('<svg class="c-icon__svg" width="24" height="24" aria-hidden="true" focusable="false"'))
        self.assertEqual(render("<script>"), "")


NOUN_SEARCH = {
    "icons": [
        {"id": "12345", "term": "Rocket", "thumbnail_url": "https://static.thenounproject.com/png/12345-84.png",
         "creator": {"name": "Ada"}},
    ],
}
NOUN_SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><path d="M10 10h80v80z" fill="#000"/></svg>'


def fake_api(url, params=None, headers=None, timeout=None):
    assert headers["Authorization"].startswith('OAuth oauth_consumer_key="key"')
    response = mock.Mock(status_code=200)
    if url.endswith("/download"):
        response.json.return_value = {"base64_encoded_file": base64.b64encode(NOUN_SVG.encode()).decode()}
    else:
        response.json.return_value = NOUN_SEARCH if params["query"] == "rocket" else {"icons": []}
    return response


@override_settings(NOUN_PROJECT_KEY="key", NOUN_PROJECT_SECRET="secret")
class IconLibraryTests(SiteTestCase):
    def setUp(self):
        from django.core.cache import cache

        cache.clear()
        self.client.force_login(get_user_model().objects.create_superuser("editor", "e@example.com", "x"))

    def chooser(self, query=""):
        url = "/admin/snippets/choose/pages/icon/results/" if query else "/admin/snippets/choose/pages/icon/"
        response = self.client.get(url, {"q": query} if query else {})
        self.assertEqual(response.status_code, 200)
        return response.json()["html"] if not query else response.content.decode()

    def test_built_in_icons_are_in_the_library(self):
        self.assertEqual(Icon.objects.filter(source="built_in").count(), 19)
        self.assertIn("<svg", Icon.objects.get(name="Ticket").html())

    def test_chooser_shows_icons_and_finds_them_by_name_or_keyword(self):
        self.assertIn('class="icon-chooser__choice"', self.chooser())
        with mock.patch("pages.noun_project.requests.get", side_effect=fake_api):
            html = self.chooser("mailing")  # a keyword of Envelope
        self.assertIn(">Envelope</span>", html)

    def test_searching_also_shows_noun_project_icons_and_choosing_one_adds_it(self):
        with mock.patch("pages.noun_project.requests.get", side_effect=fake_api) as api:
            html = self.chooser("rocket")
            self.assertIn("From the Noun Project", html)
            self.assertIn('src="https://static.thenounproject.com/png/12345-84.png"', html)
            self.assertIn("/admin/icons/noun-project/12345/?name=Rocket&amp;creator=Ada", html)

            response = self.client.get("/admin/icons/noun-project/12345/", {"name": "Rocket", "creator": "Ada"}, follow=True)
            chosen = response.json()
            self.assertEqual(chosen["step"], "chosen")
            icon = Icon.objects.get(noun_project_id="12345")
            self.assertEqual(chosen["result"]["id"], str(icon.pk))
            self.assertEqual((icon.name, icon.creator, icon.source), ("Rocket", "Ada", "noun_project"))
            self.assertEqual(icon.svg, '<svg xmlns="http://www.w3.org/2000/svg" fill="currentColor" viewBox="0 0 100 100">'
                                       '<path d="M10 10h80v80z" fill="currentColor"/></svg>')

            # Choosing it again uses the library's copy, without downloading it again
            calls = api.call_count
            self.client.get("/admin/icons/noun-project/12345/", follow=True)
            self.assertEqual(api.call_count, calls)
            self.assertEqual(Icon.objects.filter(noun_project_id="12345").count(), 1)

        # A chosen icon comes first in the chooser ("recently used")
        self.assertLess(self.chooser().index(">Rocket</span>"), self.chooser().index(">Book</span>"))

    def test_api_errors_are_shown_in_the_chooser(self):
        def broken(*args, **kwargs):
            return mock.Mock(status_code=429)

        with mock.patch("pages.noun_project.requests.get", side_effect=broken):
            self.assertIn("usage limit", self.chooser("rocket"))
            response = self.client.get("/admin/icons/noun-project/999/", {"name": "rocket"})
        self.assertEqual(response.status_code, 302)
        self.assertIn("noun_project_error=", response["Location"])

    @override_settings(NOUN_PROJECT_KEY="", NOUN_PROJECT_SECRET="")
    def test_without_api_keys_the_chooser_says_how_to_add_them(self):
        with mock.patch("pages.noun_project.requests.get") as api:
            self.assertIn("NOUN_PROJECT_KEY", self.chooser("rocket"))
        api.assert_not_called()

    def test_icons_render_on_pages(self):
        from pages.content_ops import apply_changes

        icon = Icon.objects.create(name="Rocket", svg=NOUN_SVG)
        apply_changes(self.comedy, [{"op": "insert", "type": "icon_grid", "value": {
            "heading": "<p>Icons</p>", "items": [{"icon": icon.pk, "title": "Launch", "text": "<p>Fast.</p>"}],
        }}])
        self.comedy.save_revision().publish()
        self.assertContains(self.client.get("/comedy/"), '<path d="M10 10h80v80z" fill="currentColor"/>')

    def test_editors_must_be_allowed_to_add_icons(self):
        self.client.force_login(get_user_model().objects.create_user("viewer", "v@example.com", "x", is_staff=True))
        with mock.patch("pages.noun_project.requests.get", side_effect=fake_api) as api:
            response = self.client.get("/admin/icons/noun-project/12345/")
        self.assertIn(response.status_code, (302, 403))
        api.assert_not_called()
        self.assertFalse(Icon.objects.filter(noun_project_id="12345").exists())
