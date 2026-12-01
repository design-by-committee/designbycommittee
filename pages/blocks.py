"""The page sections: one library of full-width sections for every page (the home page and the landing pages).

Every section renders as a full-width <section> styled by comedy.css, plus light.css on pages with the Light design.
Sections start with their heading, so the editor and its outline name each section by its heading; the anchor and the
background live in the section's settings (the cog in its header).

Text that runs longer than a line is rich text, with the formatting each place can show:

    HEADING  headings: words can be made extra bold (the light design's style)
    INLINE   intros, captions, small print, card and step text: bold, italic and links
    PROSE    answers and other longer text: also paragraphs and lists
"""

from django.core.validators import RegexValidator
from django.utils.html import strip_tags
from django.utils.text import slugify
from wagtail import blocks
from wagtail.blocks.struct_block import BlockGroup
from wagtail.images.blocks import ImageBlock
from wagtail.snippets.blocks import SnippetChooserBlock

from core.widgets import SwatchSelect

HEADING = ["text-extrabold"]
INLINE = ["bold", "italic", "link"]
PROSE = ["bold", "italic", "link", "ol", "ul"]
TEXT = ["h3", "bold", "italic", "link", "ol", "ul"]

anchor_validator = RegexValidator(
    r"^[a-z0-9][a-z0-9-]*$",
    "Use lowercase letters, numbers and hyphens only, e.g. packages",
)


def anchor_block(default=""):
    return blocks.CharBlock(
        required=False,
        default=default,
        max_length=50,
        validators=[anchor_validator],
        label="Anchor",
        help_text="Lets links jump to this section, e.g. “packages” for #packages. Leave empty to make one from the heading.",
    )


def heading_block(**kwargs):
    kwargs.setdefault("help_text", "Select words and press B to show them in extra bold.")
    return blocks.RichTextBlock(features=HEADING, **kwargs)


def inline_text(**kwargs):
    return blocks.RichTextBlock(features=INLINE, **kwargs)


def prose_text(**kwargs):
    return blocks.RichTextBlock(features=PROSE, **kwargs)


def plain_text(value):
    """A rich text value (or a string) as plain text, e.g. for an anchor or a label."""
    from html import unescape

    source = getattr(value, "source", value)
    return " ".join(unescape(strip_tags(str(source or ""))).split())


LINK_HELP = "A full address (https://…), a path (/comedy/) or a section on this page (#quote)."


class LinkBlock(blocks.StructBlock):
    text = blocks.CharBlock()
    url = blocks.CharBlock(label="Link", help_text=LINK_HELP)

    class Meta:
        icon = "link"
        label = "Button"
        label_format = "{text}"


class OptionalLinkBlock(LinkBlock):
    text = blocks.CharBlock(required=False)
    url = blocks.CharBlock(required=False, label="Link", help_text=LINK_HELP)

    class Meta:
        icon = "link"
        label = "Link (optional)"


class FooterColumnBlock(blocks.StructBlock):
    """A titled group of links in the site footer (Settings → Site settings → Footer)."""

    heading = blocks.CharBlock(help_text="E.g. Websites for")
    links = blocks.ListBlock(LinkBlock(label="Link"))

    class Meta:
        icon = "list-ul"
        label = "Column"
        label_format = "{heading}"


# Colours -------------------------------------------------------------------------------------------------------------

# (stored value, name, swatch colour). The values are what the pages store; the names say what editors see.
BACKGROUNDS = [
    ("", "White", "#ffffff"),
    ("paper", "Cream", "#faf6f0"),
    ("blue", "Pale blue", "#f4f8fd"),
    ("pink", "Pale pink", "#fff7f7"),
    ("dark", "Charcoal (white text)", "#17191b"),
]
BACKGROUND_CLASSES = {"paper": "c-paper", "blue": "c-tint c-tint--blue", "pink": "c-tint c-tint--pink", "dark": "c-dark"}

CARD_COLOURS = [
    ("pink", "Pink", "#ffb3b9"),
    ("teal", "Turquoise", "#00bcb8"),
    ("blue", "Blue", "#c1d4ee"),
]


def colour_block(colours, *, blank=None, **kwargs):
    """A colour choice shown as swatches. `blank` adds a "none" option first: (name, swatch)."""
    options = ([("", *blank)] if blank else []) + list(colours)
    return blocks.ChoiceBlock(
        choices=[(value, f"{name} ({swatch})" if swatch else name) for value, name, swatch in options],
        widget=SwatchSelect(swatches={value: swatch for value, name, swatch in options}),
        **kwargs,
    )


# Illustrations -------------------------------------------------------------------------------------------------------

ILLUSTRATIONS = [
    ("detective", "Detective piggy"),
    ("champion", "Champion piggy"),
    ("laptop", "Laptop piggy"),
]
# Static files in static/img/ with their intrinsic sizes
ILLUSTRATION_SIZES = {"detective": (303, 385), "champion": (385, 391), "laptop": (384, 367)}


# The moped piggy is drawn in the hero template (an SVG with spinning wheels), alone or riding a revenue chart
MOPEDS = ("moped", "moped-chart")


def illustration(name):
    width, height = ILLUSTRATION_SIZES.get(name, ILLUSTRATION_SIZES["detective"])
    return {"name": name, "src": f"img/{name}.png", "width": width, "height": height}


# Sections ------------------------------------------------------------------------------------------------------------

class SectionBlock(blocks.StructBlock):
    """Fields shared by every section: a heading first, then the section's own fields, then its settings."""

    heading = heading_block()
    anchor = anchor_block()
    background = colour_block(BACKGROUNDS, default="", required=False)

    class Meta:
        label_format = "{heading}"
        collapsed = True
        # Fields shown in the section's settings (the cog in its header) rather than with its content
        settings = ("anchor", "background")

    def get_form_layout(self):
        if self.meta.form_layout is not None:
            return super().get_form_layout()
        names = list(self.child_blocks)
        settings = self.meta.settings
        return BlockGroup(
            children=[name for name in names if name not in settings],
            settings=[name for name in names if name in settings],
        )

    def get_context(self, value, parent_context=None):
        """Adds `section_id`, `title_id` (for aria-labelledby) and `background_class` to every section template."""
        context = super().get_context(value, parent_context)
        block_id = str((parent_context or {}).get("block_id") or "")
        section_id = value.get("anchor") or slugify(plain_text(value.get("heading")))[:50] or f"section-{block_id[:8]}"
        context["section_id"] = section_id
        context["title_id"] = f"{section_id}-title"
        context["background_class"] = BACKGROUND_CLASSES.get(value.get("background") or "", "")
        return context


# Hero ----------------------------------------------------------------------------------------------------------------


class HeroScreenshotBlock(blocks.StructBlock):
    screenshot = ImageBlock(label_format="", help_text="Shown in a browser frame. About 1120 pixels wide works best.")
    address = blocks.CharBlock(required=False, label="Address shown in the browser frame", help_text="E.g. madcowcomedy.nl")
    phone_screenshot = ImageBlock(
        label_format="",
        required=False,
        label="Phone screenshot (optional)",
        help_text="The same page on a phone, in a phone frame in front of the browser frame. 390×844 pixels (or double) works best.",
    )
    editor_mockup = blocks.ChoiceBlock(
        choices=[
            ("", "None"),
            ("show", "Edit show (date, doors, lineup, ticket link)"),
            ("review", "Add review (show, quote, source, star rating)"),
        ],
        default="",
        required=False,
        label="Editor mockup beside the screenshot",
    )
    caption = inline_text(required=False)

    class Meta:
        icon = "image"
        label = "Screenshot"
        label_format = "{address}"


class ReportRowBlock(blocks.StructBlock):
    STATUSES = [("ok", "✓ Done (teal)"), ("warn", "! Needs work (coral)"), ("todo", "○ Not started (grey)")]

    label = blocks.CharBlock(help_text="E.g. Shopify Catalog eligibility")
    status = blocks.ChoiceBlock(choices=STATUSES, default="ok")
    status_text = blocks.CharBlock(help_text="E.g. Eligible, Needs work, Not started")

    class Meta:
        icon = "list-ul"
        label = "Row"
        label_format = "{label}: {status_text}"


class HeroReportBlock(blocks.StructBlock):
    title = blocks.CharBlock(default="Agent readiness report", label="Report title")
    subtitle = blocks.CharBlock(required=False, label="Report subtitle", help_text="E.g. yourstore.com · Example")
    rows = blocks.ListBlock(ReportRowBlock(), label="Report rows")
    caption = inline_text(required=False, help_text="Under the report, e.g. what the report’s summary looks like.")

    class Meta:
        icon = "list-ul"
        label = "Sample report"
        label_format = "{title}"


class HeroIllustrationBlock(blocks.StructBlock):
    illustration = blocks.ChoiceBlock(
        choices=[
            ("moped", "Moped piggy (animated wheels)"),
            ("moped-chart", "Moped piggy riding a revenue chart"),
        ]
        + ILLUSTRATIONS,
        default="moped",
    )

    class Meta:
        icon = "image"
        label = "Illustration"
        label_format = "{illustration}"


class HeroBlock(blocks.StructBlock):
    """The opening section: heading, introduction, buttons, and a screenshot, sample report or illustration beside it."""

    heading = heading_block()
    lead = inline_text(label="Introduction")
    primary_button = LinkBlock(label="Main button")
    secondary_button = OptionalLinkBlock(label="Second button (optional)")
    proof = inline_text(required=False, label="Small print under the buttons")
    visual = blocks.StreamBlock(
        [
            ("screenshot", HeroScreenshotBlock()),
            ("report", HeroReportBlock()),
            ("illustration", HeroIllustrationBlock()),
        ],
        max_num=1,
        required=False,
        label="Beside the heading",
        help_text="A screenshot in a browser frame, a sample report or an illustration. Optional.",
    )

    class Meta:
        icon = "title"
        label = "Hero"
        label_format = "{heading}"
        collapsed = True
        group = "Opening"
        description = "The heading at the top of the page, with buttons and a screenshot, sample report or illustration."
        template = "blocks/sections/hero.html"

    def get_context(self, value, parent_context=None):
        context = super().get_context(value, parent_context)
        visual = value["visual"][0] if value.get("visual") else None
        context["visual"] = visual
        if visual is not None and visual.block_type == "illustration" and visual.value["illustration"] not in MOPEDS:
            context["illustration"] = illustration(visual.value["illustration"])
        return context


# Text and lists ------------------------------------------------------------------------------------------------------


class TextSectionBlock(SectionBlock):
    body = blocks.RichTextBlock(features=TEXT, label="Text")
    image = ImageBlock(
        label_format="",
        required=False,
        label="Photo (optional)",
        help_text="Shown beside the text on wide screens, under it on phones. PNGs with transparency work too.",
    )
    button = OptionalLinkBlock(label="Button (optional)")
    align = blocks.ChoiceBlock(
        choices=[("left", "Left"), ("centre", "Centred (without a photo)")],
        default="left",
        label="Text alignment",
    )

    class Meta:
        icon = "pilcrow"
        label = "Text"
        settings = ("anchor", "background", "align")
        group = "Text and lists"
        description = "A heading with free text (paragraphs, lists, links), an optional photo beside it and a button."
        template = "blocks/sections/text.html"


class ColumnBlock(blocks.StructBlock):
    title = blocks.CharBlock()
    text = inline_text()
    image = ImageBlock(
        label_format="",
        required=False,
        label="Picture (optional)",
        help_text="Shown above the title. A 3:2 picture (e.g. 1200×800) works best; use the same shape for every column.",
    )
    link = OptionalLinkBlock()
    colour = colour_block(
        CARD_COLOURS,
        blank=("No card", ""),
        default="",
        required=False,
        label="Card colour",
        help_text="Give the columns a colour to show them as cards with a coloured top edge.",
    )

    class Meta:
        icon = "doc-full"
        label = "Column"
        label_format = "{title}"


class ColumnsBlock(SectionBlock):
    lead = inline_text(required=False, label="Introduction (optional)")
    columns = blocks.ListBlock(ColumnBlock())
    testimonial = SnippetChooserBlock(
        "core.Testimonial",
        required=False,
        help_text="Optional quote card under the columns. Uses the testimonial’s short quote if it has one.",
    )

    class Meta:
        icon = "table"
        label = "Columns"
        group = "Text and lists"
        description = "Short points side by side, each with a title, text, and an optional picture, link and card colour."
        template = "blocks/sections/columns.html"

    def get_context(self, value, parent_context=None):
        context = super().get_context(value, parent_context)
        context["as_cards"] = any(column.get("colour") for column in value["columns"])
        return context


class IconItemBlock(blocks.StructBlock):
    icon = SnippetChooserBlock(
        "pages.Icon",
        help_text="Choose from the icon library, or search the Noun Project in the chooser to add a new icon.",
    )
    title = blocks.CharBlock()
    text = inline_text()

    class Meta:
        icon = "pick"
        label = "Item"
        label_format = "{title}"


class IconGridBlock(SectionBlock):
    lead = inline_text(required=False, label="Introduction (optional)")
    items = blocks.ListBlock(IconItemBlock())
    footnote = inline_text(required=False, label="Text under the grid (optional)")
    columns = blocks.ChoiceBlock(
        choices=[("3", "Three columns (short text)"), ("2", "Two columns (longer text)")],
        default="3",
        help_text="On wide screens. Phones always show one column.",
    )

    class Meta:
        icon = "pick"
        label = "Icon grid"
        settings = ("anchor", "background", "columns")
        group = "Text and lists"
        description = "Short items, each with an icon, a title and text, in two or three columns."
        template = "blocks/sections/icon_grid.html"


class ChecklistBlock(SectionBlock):
    """A list beside one of the site's piggy illustrations."""

    lead = inline_text(required=False, label="Introduction (optional)")
    items = blocks.ListBlock(
        inline_text(label="Item"),
        help_text="Put the first few words in bold to give an item a title, e.g. “Shopify Catalog eligibility: …”.",
    )
    button = OptionalLinkBlock(label="Button (optional)")
    illustration = blocks.ChoiceBlock(choices=ILLUSTRATIONS, default="detective")
    illustration_side = blocks.ChoiceBlock(
        choices=[("left", "Left"), ("right", "Right")],
        default="left",
        help_text="On wide screens. On phones the illustration sits under the heading.",
    )

    class Meta:
        icon = "list-ul"
        label = "Checklist with illustration"
        group = "Text and lists"
        description = "A list of points beside a piggy illustration (detective, champion or laptop)."
        template = "blocks/sections/checklist.html"

    def get_context(self, value, parent_context=None):
        context = super().get_context(value, parent_context)
        context["illustration"] = illustration(value["illustration"])
        return context


class IllustratedPointBlock(blocks.StructBlock):
    title = blocks.CharBlock()
    text = prose_text()
    image = ImageBlock(
        label_format="",
        label="Screenshot",
        help_text="Shown in a browser frame next to the text. About 1200×750 pixels works best.",
    )
    address = blocks.CharBlock(required=False, label="Address shown in the browser frame", help_text="E.g. yourname.com/gigs")

    class Meta:
        icon = "image"
        label = "Point"
        label_format = "{title}"


class IllustratedPointsBlock(SectionBlock):
    lead = inline_text(required=False, label="Introduction (optional)")
    points = blocks.ListBlock(IllustratedPointBlock())

    class Meta:
        icon = "image"
        label = "Points with screenshots"
        group = "Text and lists"
        description = "Short points, each with a screenshot in a browser frame, on alternating sides."
        template = "blocks/sections/illustrated_points.html"


class StepBlock(blocks.StructBlock):
    title = blocks.CharBlock()
    text = inline_text()

    class Meta:
        icon = "list-ol"
        label = "Step"
        label_format = "{title}"


class StepsBlock(SectionBlock):
    lead = inline_text(required=False, label="Introduction (optional)")
    steps = blocks.ListBlock(StepBlock())
    extra_title = blocks.CharBlock(
        required=False,
        label="Optional extra step: title",
        help_text="A separate, unnumbered step below the others, labelled “Optional extra”, e.g. Hosting and launch.",
    )
    extra_text = inline_text(required=False, label="Optional extra step: text")

    class Meta:
        icon = "list-ol"
        label = "Numbered steps"
        group = "Text and lists"
        description = "A process, numbered automatically, with an optional unnumbered extra step."
        template = "blocks/sections/steps.html"


class TimelineStepBlock(blocks.StructBlock):
    when = blocks.CharBlock()
    what = inline_text()

    class Meta:
        icon = "date"
        label = "Date"
        label_format = "{when}"


class TimelineBlock(SectionBlock):
    lead = inline_text(required=False, label="Introduction (optional)")
    timeline = blocks.ListBlock(TimelineStepBlock())
    panel_heading = blocks.CharBlock(label="Checklist panel heading")
    panel_items = blocks.ListBlock(inline_text(label="Item"), label="Checklist")
    panel_button = LinkBlock(label="Checklist panel button")
    panel_button_package = blocks.CharBlock(
        required=False,
        label="Package the panel button preselects",
        help_text="solo, fringe, show or venue: selects Performer, Performer, Showrunner or Venue owner in the quote form. Optional.",
    )
    footnote = inline_text(required=False, label="Text under the timeline (optional)")

    class Meta:
        icon = "date"
        label = "Timeline with checklist"
        group = "Text and lists"
        description = "A dated timeline next to a checklist panel with a button."
        template = "blocks/sections/timeline.html"


# Proof ---------------------------------------------------------------------------------------------------------------


class CaseStudiesBlock(SectionBlock):
    case_studies = blocks.ListBlock(
        SnippetChooserBlock("pages.CaseStudy", label="Case study"),
        help_text="Choose from Snippets → Case studies. Edit one there to change it on every page.",
    )
    testimonial = SnippetChooserBlock(
        "core.Testimonial",
        required=False,
        help_text="Optional quote card under the case studies. Uses the testimonial’s short quote if it has one.",
    )
    footnote = inline_text(required=False, label="Text under the case studies (optional)")

    class Meta:
        icon = "doc-full-inverse"
        label = "Case studies"
        group = "Proof"
        description = "Client projects from Snippets → Case studies, with an optional testimonial underneath."
        template = "blocks/sections/case_studies.html"


class TestimonialsBlock(SectionBlock):
    lead = inline_text(required=False, label="Introduction (optional)")
    testimonials = blocks.ListBlock(
        SnippetChooserBlock("core.Testimonial", label="Testimonial"),
        help_text="Choose from Snippets → Testimonials.",
    )

    class Meta:
        icon = "openquote"
        label = "Testimonials"
        group = "Proof"
        description = "Quotes from Snippets → Testimonials, side by side (a swipeable row on phones)."
        template = "blocks/sections/testimonials.html"


# Pricing and questions -----------------------------------------------------------------------------------------------


class PackageChoiceBlock(blocks.StructBlock):
    """A package (Snippets → Packages) as shown on this page: its card can be featured here and not elsewhere."""

    package = SnippetChooserBlock("pages.Package")
    featured = blocks.BooleanBlock(required=False, help_text="Highlight this package on this page (dark card).")
    badge = blocks.CharBlock(required=False, help_text="Label above the card, e.g. Best for Fringe runs")
    button_text = blocks.CharBlock(required=False, help_text="Defaults to “Choose” and the package name.")
    button_link = blocks.CharBlock(default="#quote", help_text="Usually the quote form’s anchor, e.g. #quote")

    class Meta:
        icon = "tag"
        label = "Package"
        label_format = "{package}"


class PackagesBlock(SectionBlock):
    lead = blocks.RichTextBlock(
        features=PROSE,
        required=False,
        label="Introduction (optional)",
        help_text="With a single package, it sits beside the card; with several, above them.",
    )
    packages = blocks.ListBlock(
        PackageChoiceBlock(),
        help_text="Choose from Snippets → Packages. Edit a package there to change it on every page.",
    )
    fine_print = inline_text(required=False, label="Small print (optional)")
    show_pounds = blocks.BooleanBlock(
        required=False,
        default=True,
        label="Show approximate prices in pounds",
        help_text="Next to euro prices, using the rate in Site settings.",
    )

    class Meta:
        icon = "tag"
        label = "Packages and prices"
        group = "Pricing and questions"
        description = "Pricing cards from Snippets → Packages; mark one as featured and give it a badge."
        template = "blocks/sections/packages.html"


class QuestionBlock(blocks.StructBlock):
    question = blocks.CharBlock()
    answer = prose_text()

    class Meta:
        label_format = "{question}"


class FaqBlock(SectionBlock):
    lead = inline_text(required=False, label="Introduction (optional)")
    questions = blocks.StreamBlock(
        [
            ("question", SnippetChooserBlock("pages.Question", label="Shared question", icon="help")),
            ("custom", QuestionBlock(label="One-off question", icon="edit")),
        ],
        help_text=(
            "Shared questions come from Snippets → Questions and change everywhere when edited there. Use a one-off "
            "question for something only this page needs."
        ),
    )

    class Meta:
        icon = "help"
        label = "Questions (FAQ)"
        group = "Pricing and questions"
        description = "Expandable questions: shared ones from Snippets → Questions, or one-off questions."
        template = "blocks/sections/faq.html"


# Forms ---------------------------------------------------------------------------------------------------------------


def form_context(context, value):
    """Template context for a Form section: the chosen Form snippet laid out in steps (leads/rendering.py)."""
    from leads.rendering import steps

    form = value.get("form")
    context["form_name"] = form.key if form else ""
    context["steps"] = steps(form) if form else []
    return context


class FormSectionBlock(SectionBlock):
    """A form chosen from Snippets → Forms. Its fields and error message are the form's; the words around it are the
    page's. Steps in the form are shown as one list."""

    lead = inline_text(required=False, label="Introduction (optional)")
    form = SnippetChooserBlock("leads.Form", help_text="Edit its fields under Snippets → Forms.")
    submit_label = blocks.CharBlock(default="Send", label="Button text")
    thanks_text = inline_text(label="Thank-you message")
    anchor = anchor_block(default="quote")
    layout = blocks.ChoiceBlock(
        choices=[("beside", "Introduction beside the form"), ("above", "Introduction above the form")],
        default="beside",
        help_text="On wide screens. Phones always show the introduction first.",
    )

    class Meta:
        icon = "form"
        label = "Form"
        settings = ("anchor", "background", "layout")
        group = "Forms"
        description = "A form from Snippets → Forms, with an introduction beside it or above it."
        template = "blocks/sections/form.html"

    def get_context(self, value, parent_context=None):
        return form_context(super().get_context(value, parent_context), value)


SHAREABLE_BLOCKS = [
    ("hero", HeroBlock()),
    ("text", TextSectionBlock()),
    ("columns", ColumnsBlock()),
    ("icon_grid", IconGridBlock()),
    ("checklist", ChecklistBlock()),
    ("illustrated_points", IllustratedPointsBlock()),
    ("steps", StepsBlock()),
    ("timeline", TimelineBlock()),
    ("case_studies", CaseStudiesBlock()),
    ("testimonials", TestimonialsBlock()),
    ("packages", PackagesBlock()),
    ("faq", FaqBlock()),
    ("form", FormSectionBlock()),
]


# Every page's sections: every section type, plus a Shared section (which holds one of the others)
SECTION_BLOCKS = SHAREABLE_BLOCKS + [
    (
        "shared_section",
        SnippetChooserBlock(
            "pages.SharedSection",
            icon="snippet",
            label="Shared section",
            group="Shared",
            description="A section written once under Snippets → Shared sections and placed on several pages.",
            template="blocks/sections/shared_section.html",
            help_text="A section written once under Snippets → Shared sections and used on several pages.",
        ),
    ),
]
