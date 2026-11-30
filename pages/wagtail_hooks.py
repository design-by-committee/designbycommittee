"""The icon library in the admin (Snippets → Icons) and its visual chooser.

The chooser shows the library's icons as a grid, recently used first. Searching in it also searches the Noun Project
(pages/noun_project.py); choosing one of those icons saves it into the library (once) and puts it in the field.
"""

from urllib.parse import urlencode

from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Q
from django.shortcuts import redirect
from django.urls import path, reverse
from django.utils import timezone
from wagtail import hooks
from wagtail.admin.ui.tables import Column
from wagtail.snippets.models import register_snippet
from wagtail.snippets.views.chooser import ChooseResultsView, ChooseView, SnippetChooserViewSet, SnippetChosenView
from wagtail.snippets.views.snippets import SnippetViewSet

from . import noun_project
from .icons import clean_svg
from .models import Icon


def search_icons(icons, query):
    """Icons whose name or keywords contain every word of `query`. A plain database match rather than the search
    index, so icons added by migrations or imports are found without reindexing."""
    for word in str(query or "").split():
        icons = icons.filter(Q(name__icontains=word) | Q(keywords__icontains=word))
    return icons


class IconChooserMixin:
    results_template_name = "admin/icons/chooser_results.html"

    @property
    def search_query(self):
        return (self.filter_form.cleaned_data.get("q") or "").strip() if self.filter_form.is_valid() else ""

    def filter_object_list(self, objects):
        return search_icons(objects, self.search_query)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        query = self.search_query
        context["search_query"] = query
        context["is_searching"] = bool(query)
        context["chosen_url_name"] = self.chosen_url_name
        context["noun_project_configured"] = noun_project.is_configured()
        context["noun_project_icons"] = []
        context["noun_project_error"] = self.request.GET.get("noun_project_error", "")[:200]
        if query and noun_project.is_configured():
            try:
                known = set(Icon.objects.exclude(noun_project_id="").values_list("noun_project_id", flat=True))
                context["noun_project_icons"] = [
                    {
                        **icon,
                        "import_url": reverse("icons_noun_project_import", args=[icon["id"]])
                        + "?"
                        + urlencode({"name": icon["name"], "creator": icon["creator"]}),
                    }
                    for icon in noun_project.search(query)
                    if icon["id"] not in known
                ]
            except noun_project.NounProjectError as error:
                context["noun_project_error"] = str(error)
        return context


class IconChooseView(IconChooserMixin, ChooseView):
    pass


class IconChooseResultsView(IconChooserMixin, ChooseResultsView):
    pass


class IconChosenView(SnippetChosenView):
    """Choosing an icon moves it to the front of the chooser ("recently used")."""

    def get(self, request, pk):
        Icon.objects.filter(pk=pk).update(last_used_at=timezone.now())
        return super().get(request, pk)


class IconChooserViewSet(SnippetChooserViewSet):
    choose_view_class = IconChooseView
    choose_results_view_class = IconChooseResultsView
    chosen_view_class = IconChosenView
    per_page = 48


class IconPreviewColumn(Column):
    cell_template_name = "admin/icons/preview_cell.html"


class IconViewSet(SnippetViewSet):
    model = Icon
    icon = "pick"
    list_display = [IconPreviewColumn("preview", label="Icon", accessor="html"), "name", "source", "keywords"]
    list_filter = ["source"]
    search_fields = ["name", "keywords"]
    search_backend_name = None  # a database match on search_fields (see search_icons)
    chooser_viewset_class = IconChooserViewSet


register_snippet(IconViewSet)


def import_from_noun_project(request, icon_id):
    """Save Noun Project icon `icon_id` into the library (unless it's there already) and choose it.

    Opened from the chooser's search results; answers with the chooser's own "chosen" response.
    """
    if not request.user.has_perm("pages.add_icon"):
        raise PermissionDenied
    icon = Icon.objects.filter(noun_project_id=icon_id).first()
    if icon is None:
        try:
            svg = clean_svg(noun_project.download_svg(icon_id))
        except (noun_project.NounProjectError, ValidationError) as error:
            # Back to the chooser, still searching, with the reason
            message = error.messages[0] if isinstance(error, ValidationError) else str(error)
            choose = reverse(Icon.snippet_viewset.chooser_viewset.get_url_name("choose"))
            return redirect(f"{choose}?{urlencode({'q': request.GET.get('name', ''), 'noun_project_error': message})}")
        icon = Icon.objects.create(
            name=request.GET.get("name", "")[:120] or f"Noun Project icon {icon_id}",
            keywords=request.GET.get("name", "")[:255],
            svg=svg,
            source=Icon.Source.NOUN_PROJECT,
            noun_project_id=icon_id,
            creator=request.GET.get("creator", "")[:255],
        )
    return redirect(reverse(Icon.snippet_viewset.chooser_viewset.get_url_name("chosen"), args=[icon.pk]))


@hooks.register("register_admin_urls")
def icon_urls():
    return [
        path(
            "icons/noun-project/<str:icon_id>/",
            import_from_noun_project,
            name="icons_noun_project_import",
        ),
    ]
