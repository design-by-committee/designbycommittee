"""Admin widgets."""

from django import forms


class SwatchSelect(forms.RadioSelect):
    """Radio buttons that each show a colour swatch before the colour's name, for background and card colours.

    `swatches` maps each choice's value to a CSS colour; a choice without one (e.g. "No card") shows an empty swatch.
    """

    template_name = "core/widgets/swatch_select.html"
    option_template_name = "core/widgets/swatch_option.html"

    def __init__(self, attrs=None, choices=(), swatches=None):
        super().__init__(attrs, choices)
        self.swatches = swatches or {}

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex, attrs)
        option["swatch"] = self.swatches.get(str(value) if value is not None else "", "")
        return option
