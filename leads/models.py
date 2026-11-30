from django.core.exceptions import ValidationError
from django.db import models
from wagtail.admin.panels import FieldPanel
from wagtail.fields import StreamField
from wagtail.search import index
from wagtail.snippets.models import register_snippet

from .blocks import FIELD_BLOCKS, RESERVED_NAMES, field_name

CHOICE_FIELDS = {"checkboxes", "radios", "dropdown"}


@register_snippet
class Form(index.Indexed, models.Model):
    """A lead form, written once and chosen in the Form sections of any page (home page or landing pages).

    The fields are blocks (leads/blocks.py); `form_class()` turns them into the Django form that checks a submission.
    """

    name = models.CharField(
        max_length=100, help_text="E.g. Comedy enquiry. Shown in Leads and in the subject of the notification email."
    )
    key = models.SlugField(
        "Form ID",
        max_length=50,
        unique=True,
        help_text="Used in the page’s HTML and to group leads, e.g. comedy-enquiry. Changing it doesn’t move earlier leads.",
    )
    fields = StreamField(FIELD_BLOCKS, use_json_field=True)
    error_text = models.CharField(
        "Error message",
        max_length=255,
        default="Please fill in the fields marked as required.",
        help_text="Shown when a required field is empty. Answers in the wrong format explain themselves.",
    )

    panels = [FieldPanel("name"), FieldPanel("key"), FieldPanel("fields"), FieldPanel("error_text")]
    search_fields = [index.SearchField("name"), index.AutocompleteField("name")]

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def field_blocks(self):
        """The question blocks, without the Step dividers."""
        return [block for block in self.fields if block.block_type != "step"]

    def clean(self):
        super().clean()
        names = []
        for block in self.field_blocks():
            # Give every field a stable Field ID, so renaming its label later doesn't change where answers are stored
            if not block.value.get("name"):
                block.value["name"] = field_name(block.value)
            names.append(block.value["name"])
            if block.block_type in CHOICE_FIELDS and not block.value.get("options"):
                raise ValidationError(f"“{block.value['label']}” needs at least one option.")
        duplicates = sorted({name for name in names if names.count(name) > 1})
        if duplicates:
            raise ValidationError(f"Two fields share the Field ID “{duplicates[0]}”. Give one of them another ID.")
        if reserved := sorted(RESERVED_NAMES & set(names)):
            raise ValidationError(f"“{reserved[0]}” is used by the form itself. Choose another Field ID.")
        if "" in names:
            raise ValidationError("Every field needs a label or a Field ID.")
        if not any(block.block_type == "email" and block.value.get("required") for block in self.field_blocks()):
            raise ValidationError("A form needs a required Email field, so we can reply.")
        steps = [i for i, block in enumerate(self.fields) if block.block_type == "step"]
        if steps and steps[0] != 0:
            raise ValidationError("A form with steps must start with a Step, which names the first step.")

    def form_class(self):
        """The Django form class that checks a submission of this form (leads/forms.py)."""
        from .forms import form_class_for

        return form_class_for(self)


class FormSubmission(models.Model):
    """One submission of a lead form, listed in the admin under Leads."""

    # The original hard-coded forms' names, for their leads if a Form with that ID is ever deleted
    class FormName(models.TextChoices):
        ASSESSMENT = "landing-page-assessment", "Landing page assessment"
        COMEDY_ENQUIRY = "comedy-enquiry", "Comedy enquiry"
        AGENT_AUDIT = "shopify-agent-audit", "Agent readiness audit"
        ACCESSIBILITY_AUDIT = "shopify-accessibility-audit", "Accessibility audit"
        LANDING_PAGE_ENQUIRY = "shopify-landing-page-enquiry", "Shopify landing page enquiry"

    # The form's Form ID (Form.key). Earlier leads keep the ID they were sent with.
    form_name = models.CharField("Form", max_length=50)
    page = models.ForeignKey(
        "wagtailcore.Page",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    page_title = models.CharField(max_length=255, blank=True, help_text="The page’s title when the form was sent.")
    name = models.CharField(max_length=255)
    email = models.EmailField()
    answers = models.TextField(help_text="Everything the person filled in.")
    data = models.JSONField(default=dict, help_text="The raw form values, keyed by field name.")
    submitted_at = models.DateTimeField("Received", auto_now_add=True, db_index=True)
    handled = models.BooleanField(default=False, help_text="Tick once you’ve replied.")
    is_spam = models.BooleanField(
        "Spam",
        default=False,
        db_index=True,
        help_text="Set by the spam checks (leads/spam.py). Untick to move a real lead back to Leads.",
    )
    spam_reason = models.CharField(max_length=500, blank=True, help_text="Why the spam checks flagged it.")
    ip_hash = models.CharField(
        max_length=64,
        blank=True,
        db_index=True,
        editable=False,
        help_text="A keyed hash of the sender’s IP address, for rate limiting. The address itself isn’t stored.",
    )

    class Meta:
        ordering = ["-submitted_at"]
        verbose_name = "lead"
        verbose_name_plural = "leads"

    def __str__(self):
        return f"{self.name} ({self.get_form_name_display()}, {self.submitted_at:%d %b %Y})"

    def get_form_name_display(self):
        """The form's name, from the Form snippet with this ID (or the names of the original forms)."""
        form = Form.objects.filter(key=self.form_name).only("name").first()
        if form:
            return form.name
        return dict(self.FormName.choices).get(self.form_name, self.form_name)

    get_form_name_display.short_description = "Form"
