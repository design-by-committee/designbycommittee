"""Admin customisations: the headings' "Bold" button and the admin stylesheet.

Headings mark their key words with <span class="text-extrabold"> (weight 800, the design's emphasis) rather than <b>,
so that style is registered as its own Draftail inline style. Its toolbar button is a plain "B": in a heading, bold
means the design's extra bold.
"""

from django.templatetags.static import static
from django.utils.html import format_html
from wagtail import hooks
from wagtail.admin.rich_text.converters.html_to_contentstate import InlineStyleElementHandler
from wagtail.admin.rich_text.editors.draftail import features as draftail_features

EMPHASIS_STYLES = [
    # (feature name, Draftail style type, toolbar label, description, CSS class)
    ("text-extrabold", "TEXT_EXTRABOLD", "B", "Bold (the design’s extra bold)", "text-extrabold"),
]


@hooks.register("register_rich_text_features")
def register_emphasis_features(features):
    for feature_name, style_type, label, description, css_class in EMPHASIS_STYLES:
        features.register_editor_plugin(
            "draftail",
            feature_name,
            draftail_features.InlineStyleFeature(
                # style: how the words look in the editor
                {"type": style_type, "label": label, "description": description, "style": {"fontWeight": "800"}},
            ),
        )
        features.register_converter_rule(
            "contentstate",
            feature_name,
            {
                "from_database_format": {f'span[class="{css_class}"]': InlineStyleElementHandler(style_type)},
                "to_database_format": {
                    "style_map": {style_type: {"element": "span", "props": {"class": css_class}}},
                },
            },
        )


@hooks.register("insert_global_admin_css")
def admin_css():
    return format_html('<link rel="stylesheet" href="{}">', static("css/admin.css"))
