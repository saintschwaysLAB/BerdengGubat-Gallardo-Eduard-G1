from django.urls import reverse_lazy
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView
from django.db.models import Sum
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST
from django.shortcuts import redirect
from django.views.generic import CreateView, DetailView, UpdateView
from dashboard.models import Organization
from dashboard.tree_tracker import estimate_tree_count
from .forms import (
    CustomUserCreationForm,
    StyledAuthenticationForm,
    UserProfileForm,
)
from .models import CustomUser


@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, _("You have been logged out."))
    return redirect("login")


class ProfileDetailView(LoginRequiredMixin, DetailView):
    model = CustomUser
    template_name = "accounts/profile.html"

    def get_object(self, queryset=None):
        return self.request.user

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        if user.is_superuser or user.role == CustomUser.Role.ADMIN:
            context["trees_planted_total"] = sum(
                estimate_tree_count(organization.donation_total)
                for organization in Organization.objects.annotate(
                    donation_total=Sum("donations__amount")
                )
            )
            context["tree_tracker_note"] = (
                _("Estimated from organization donation records at PHP 100 per tree.")
            )
        elif user.role == CustomUser.Role.ORG_LEADER:
            context["trees_planted_total"] = sum(
                estimate_tree_count(organization.donation_total)
                for organization in Organization.objects.filter(
                    created_by=user
                ).annotate(donation_total=Sum("donations__amount"))
            )
            context["tree_tracker_note"] = (
                _("Estimated from your organizations' donation records at PHP 100 per tree.")
            )
        else:
            donation_total = user.donations.aggregate(total=Sum("amount"))["total"]
            context["trees_planted_estimate"] = estimate_tree_count(donation_total)
            context["tree_tracker_is_estimate"] = True
            context["tree_tracker_note"] = (
                _(
                    "Estimated from your donation records at PHP 100 per tree; "
                    "not a verified planting count."
                )
            )
        return context


class SignUpView(CreateView):
    form_class = CustomUserCreationForm
    template_name = "registration/signup.html"
    success_url = reverse_lazy("login")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(
            self.request,
            _("Account created successfully. You can now log in."),
        )
        return response


class StyledLoginView(LoginView):
    form_class = StyledAuthenticationForm
    template_name = "registration/login.html"

    def form_invalid(self, form):
        messages.error(self.request, _("Invalid username or password."))
        return super().form_invalid(form)

    def form_valid(self, form):
        response = super().form_valid(form)
        user = self.request.user
        if user.role == CustomUser.Role.ADMIN:
            return redirect("admin_dashboard")
        if user.role == CustomUser.Role.ORG_LEADER:
            return redirect("organization_dashboard")
        return redirect("dashboard")


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    model = CustomUser
    form_class = UserProfileForm
    template_name = "accounts/profile_form.html"
    success_url = reverse_lazy("profile")

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        messages.success(self.request, _("Your profile was updated successfully."))
        return super().form_valid(form)