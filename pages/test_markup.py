from django.test import SimpleTestCase

from pages.markup import inline, paragraphs, plain

from .tests import SiteTestCase


class MarkupTests(SimpleTestCase):
    def test_bold_italic_and_links(self):
        self.assertEqual(
            inline("Stop *wasting money* on **apps**, _today_. [Shopify](https://www.shopify.com/)"),
            'Stop <strong>wasting money</strong> on <strong>apps</strong>, <em>today</em>. '
            '<a href="https://www.shopify.com/">Shopify</a>',
        )

    def test_other_html_is_escaped(self):
        self.assertEqual(inline("<script>x</script> & *a & b*"), "&lt;script&gt;x&lt;/script&gt; &amp; <strong>a &amp; b</strong>")

    def test_text_that_only_looks_like_formatting_is_left_alone(self):
        for text in ("2 * 3 * 4", "snake_case_name", "a * b", "file_name_v2.txt"):
            self.assertEqual(inline(text), text)

    def test_only_safe_links(self):
        self.assertEqual(inline("[x](javascript:alert)"), "[x](javascript:alert)")
        self.assertEqual(inline("[quote](#quote)"), '<a href="#quote">quote</a>')
        self.assertEqual(inline('[x](/a"b)'), '<a href="/a&quot;b">x</a>')

    def test_underscores_in_link_addresses_stay(self):
        self.assertEqual(inline("[a](https://x.com/_b_/c_d)"), '<a href="https://x.com/_b_/c_d">a</a>')

    def test_paragraphs(self):
        self.assertEqual(paragraphs("One *a*\nline two\n\nPara _b_"), "<p>One <strong>a</strong><br>line two</p>\n<p>Para <em>b</em></p>")

    def test_plain(self):
        self.assertEqual(plain("Stop *wasting* **money**, _now_: [Shopify](https://shopify.com/)"), "Stop wasting money, now: Shopify")


class MarkupOnPagesTests(SiteTestCase):
    """Plain-text fields on landing pages show the formatting; FAQ structured data gets plain text."""

    def test_lead_caption_and_faq(self):
        from core.cms import pages as cms_pages

        image = self.comedy.body[0].value["screenshot"]
        cms_pages.create("/", "LandingPage", {
            "title": "Formatting", "slug": "formatting", "design": "light",
            "body": [
                {"type": "screenshot_hero", "value": {
                    "heading": "*Shopify* pages", "lead": "Stop *wasting money* on apps.",
                    "primary_button": {"text": "Quote", "url": "#quote"},
                    "proof": "_No_ monthly fee.", "caption": "See [the page](https://example.com/).",
                    "screenshot": {"image": image.id, "alt_text": "A page", "decorative": False},
                    "show_editor_mockup": False,
                }},
                {"type": "steps", "value": {"heading": "Steps", "steps": [{"title": "Brief", "text": "Tell us *what* you need."}]}},
                {"type": "faq", "value": {"anchor": "faq", "heading": "Questions", "questions": [
                    {"type": "custom", "value": {"question": "Cost?", "answer": "A *one-time* price.\n\nNo _monthly_ fee."}},
                ]}},
            ],
        }, draft=False, publish=True)

        html = self.client.get("/formatting/").content.decode()
        self.assertIn('<p class="c-hero__lead">Stop <strong>wasting money</strong> on apps.</p>', html)
        self.assertIn("<em>No</em> monthly fee.", html)
        self.assertIn('See <a href="https://example.com/">the page</a>.', html)
        self.assertIn("<p>Tell us <strong>what</strong> you need.</p>", html)
        self.assertIn("<p>A <strong>one-time</strong> price.</p>\n<p>No <em>monthly</em> fee.</p>", html)
        self.assertIn('"text":"A one-time price.\\n\\nNo monthly fee."', html.replace(": ", ":"))
        self.assertNotIn("*", html.split("</h1>")[1].split("<footer")[0].replace("*/", ""))
