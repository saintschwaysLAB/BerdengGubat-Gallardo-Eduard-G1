from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.forms import ModelForm
from django.utils.translation import gettext_lazy as _
from .models import CustomUser


class StyledAuthenticationForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"


class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True, label=_("Email"))
    role = forms.ChoiceField(
        choices=(
            (CustomUser.Role.CUSTOMER, _("Donor")),
            (CustomUser.Role.ORG_LEADER, _("Organization leader")),
        ),
        label=_("Role"),
        initial=CustomUser.Role.CUSTOMER,
        required=False,
    )

    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ("username", "email", "first_name", "last_name", "role")
        labels = {
            "username": _("Username"),
            "first_name": _("First name"),
            "last_name": _("Last name"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"

    def clean_email(self):
        email = self.cleaned_data.get("email")
        email = email.strip() if email else email
        if CustomUser.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(_("This email is already registered."))
        return email

    def clean_role(self):
        return self.cleaned_data.get("role") or CustomUser.Role.CUSTOMER

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get("password1")
        password2 = cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            self.add_error("password2", _("Passwords do not match."))
        return cleaned_data


class UserProfileForm(ModelForm):
    class Meta:
        model = CustomUser
        fields = ("username", "email", "first_name", "last_name")
        labels = {
            "username": _("Username"),
            "email": _("Email"),
            "first_name": _("First name"),
            "last_name": _("Last name"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"

    def clean_email(self):
        email = self.cleaned_data.get("email")
        email = email.strip() if email else email
        if email and CustomUser.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError(_("This email is already registered."))
        return email