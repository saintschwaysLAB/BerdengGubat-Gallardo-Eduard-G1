from django import forms
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .models import Campaign, Donation, Organization


class StyledModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "partner_type" in self.fields:
            self.fields["partner_type"].choices = [
                (value, _(label) if value else label)
                for value, label in self.fields["partner_type"].choices
            ]
        for field in self.fields.values():
            widget_class = (
                "form-check-input"
                if isinstance(field.widget, forms.CheckboxInput)
                else "form-control"
            )
            field.widget.attrs["class"] = widget_class


class OrganizationForm(StyledModelForm):
    class Meta:
        model = Organization
        fields = (
            "name",
            "description",
            "partner_type",
            "partner_name",
            "location",
            "is_active",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
        }
        labels = {
            "name": _("Organization name"),
            "description": _("Description"),
            "partner_type": _("Partner type"),
            "partner_name": _("Partner name"),
            "location": _("Location"),
            "is_active": _("Active"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "is_active" in self.fields:
            self.fields["is_active"].help_text = (
                _("Active organizations and campaigns are visible to donors.")
            )
class OrganizationCreateForm(OrganizationForm):
    class Meta(OrganizationForm.Meta):
        fields = (
            "name",
            "description",
            "partner_type",
            "partner_name",
            "location",
        )


class CampaignForm(StyledModelForm):
    class Meta:
        model = Campaign
        fields = (
            "title",
            "description",
            "goal_amount",
            "deadline",
            "is_active",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "goal_amount": forms.NumberInput(attrs={"min": "1.00", "step": "0.01"}),
            "deadline": forms.DateInput(attrs={"type": "date"}),
        }
        labels = {
            "title": _("Campaign title"),
            "description": _("Description"),
            "goal_amount": _("Fundraising goal (PHP)"),
            "deadline": _("Deadline"),
            "is_active": _("Active"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["goal_amount"].label = _("Fundraising goal (PHP)")
        self.fields["is_active"].help_text = (
            _("Active campaigns are visible to donors.")
        )

    def clean_deadline(self):
        deadline = self.cleaned_data.get("deadline")
        if (
            deadline
            and deadline < timezone.localdate()
            and (not self.instance.pk or deadline != self.instance.deadline)
        ):
            raise forms.ValidationError(_("The deadline cannot be in the past."))
        return deadline


class DonationForm(StyledModelForm):
    class Meta:
        model = Donation
        fields = ("amount", "message")
        widgets = {
            "amount": forms.NumberInput(attrs={"min": "1.00", "step": "0.01"}),
            "message": forms.Textarea(attrs={"rows": 3}),
        }
        labels = {
            "amount": _("Amount (PHP)"),
            "message": _("Message"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["amount"].help_text = _("Enter an amount of at least PHP 1.00.")
