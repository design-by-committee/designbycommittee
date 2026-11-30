import django_filters
from django.utils.functional import cached_property
from wagtail import hooks
from wagtail.admin.filters import WagtailFilterSet
from wagtail.admin.views.generic import IndexView
from wagtail.admin.viewsets.base import ViewSetGroup
from wagtail.admin.viewsets.model import ModelViewSet
from wagtail.permission_policies import ModelPermissionPolicy

from .models import Form, FormSubmission


def form_choices():
    """The Forms (Snippets → Forms), plus any other form IDs earlier leads were sent with."""
    names = dict(Form.objects.values_list("key", "name"))
    for key in FormSubmission.objects.values_list("form_name", flat=True).distinct():
        names.setdefault(key, dict(FormSubmission.FormName.choices).get(key, key))
    return sorted(names.items(), key=lambda item: item[1].casefold())


class LeadFilterSet(WagtailFilterSet):
    form_name = django_filters.ChoiceFilter(label="Form", choices=form_choices)

    class Meta:
        model = FormSubmission
        fields = ["form_name", "handled"]


class SpamFilterSet(LeadFilterSet):
    class Meta(LeadFilterSet.Meta):
        fields = ["form_name"]


class LeadPermissionPolicy(ModelPermissionPolicy):
    """Leads come from the website forms only, so nobody can add one in the admin."""

    def user_has_permission(self, user, action):
        if action == "add":
            return False
        return super().user_has_permission(user, action)

    def user_has_any_permission(self, user, actions):
        return any(self.user_has_permission(user, action) for action in actions)


class InboxIndexView(IndexView):
    is_spam = False

    def get_base_queryset(self):
        return super().get_base_queryset().filter(is_spam=self.is_spam)


class SpamIndexView(InboxIndexView):
    is_spam = True


class LeadViewSet(ModelViewSet):
    """Real leads. Submissions flagged by the spam checks (leads/spam.py) are listed under Spam instead."""

    model = FormSubmission
    icon = "mail"
    menu_label = "Inbox"
    index_view_class = InboxIndexView

    list_display = ["name", "email", "get_form_name_display", "page_title", "submitted_at", "handled"]
    filterset_class = LeadFilterSet
    search_fields = ["name", "email", "answers"]
    search_backend_name = None  # plain database search, no search index needed
    ordering = ["-submitted_at"]

    list_export = ["submitted_at", "form_name", "name", "email", "page_title", "answers", "handled"]
    export_filename = "leads"

    # Everything else is what the visitor sent and stays read-only. Unticking Spam moves a lead back to the inbox.
    form_fields = ["handled", "is_spam"]

    inspect_view_enabled = True
    inspect_view_fields = [
        "submitted_at", "form_name", "name", "email", "page_title", "answers", "handled", "is_spam", "spam_reason"
    ]

    @cached_property
    def permission_policy(self):
        return LeadPermissionPolicy(self.model)


class SpamViewSet(LeadViewSet):
    icon = "warning"
    menu_label = "Spam"
    index_view_class = SpamIndexView
    list_display = ["name", "email", "get_form_name_display", "spam_reason", "submitted_at"]
    filterset_class = SpamFilterSet
    export_filename = "spam"


class LeadsGroup(ViewSetGroup):
    menu_label = "Leads"
    menu_icon = "mail"
    menu_order = 150
    items = [LeadViewSet("leads"), SpamViewSet("spam")]


@hooks.register("register_admin_viewset")
def register_lead_viewsets():
    return LeadsGroup()
