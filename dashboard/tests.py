from datetime import timedelta

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import CustomUser

from .models import Campaign, Donation, Organization
from .views import custom_500


class DashboardBrandNavigationTests(TestCase):
    def test_brand_returns_each_authenticated_role_to_its_dashboard(self):
        role_dashboards = (
            (CustomUser.Role.CUSTOMER, "dashboard"),
            (CustomUser.Role.ORG_LEADER, "organization_dashboard"),
            (CustomUser.Role.ADMIN, "admin_dashboard"),
        )

        for index, (role, dashboard_name) in enumerate(role_dashboards):
            with self.subTest(role=role):
                user = CustomUser.objects.create_user(
                    username=f"branduser{index}",
                    password="StrongPassword123!",
                    role=role,
                )
                self.client.force_login(user)
                response = self.client.get(reverse(dashboard_name))

                self.assertEqual(response.status_code, 200)
                self.assertContains(
                    response,
                    f'<a href="{reverse(dashboard_name)}" class="brand">Berdeng Gubat.</a>',
                )
                self.assertContains(
                    response,
                    f'href="{reverse("organizations")}"',
                )
                self.assertNotContains(
                    response,
                    f'href="{reverse("campaigns")}"',
                )
                self.assertTrue(response.wsgi_request.user.is_authenticated)


class DonationFeatureTests(TestCase):
    def setUp(self):
        self.donor = CustomUser.objects.create_user(
            username="donor",
            password="StrongPassword123!",
            role=CustomUser.Role.CUSTOMER,
        )
        self.other_donor = CustomUser.objects.create_user(
            username="otherdonor",
            password="StrongPassword123!",
            role=CustomUser.Role.CUSTOMER,
        )
        self.leader = CustomUser.objects.create_user(
            username="leader",
            password="StrongPassword123!",
            role=CustomUser.Role.ORG_LEADER,
        )
        self.other_leader = CustomUser.objects.create_user(
            username="otherleader",
            password="StrongPassword123!",
            role=CustomUser.Role.ORG_LEADER,
        )
        self.organization = self.create_organization(self.leader, "Forest Care")
        self.other_organization = self.create_organization(
            self.other_leader, "River Care"
        )

    def create_organization(self, owner, name):
        return Organization.objects.create(
            name=name,
            description=f"Support {name}",
            partner_type=Organization.PartnerType.NGO,
            partner_name="Green Partners",
            location="Quezon City",
            created_by=owner,
        )

    def create_donation(self, donor=None, organization=None, amount="100.00"):
        return Donation.objects.create(
            donor=donor or self.donor,
            organization=organization or self.organization,
            amount=amount,
        )

    def create_campaign(self, organization=None, title="Native Forest Recovery"):
        return Campaign.objects.create(
            organization=organization or self.organization,
            title=title,
            description="Restore native forest habitat.",
            goal_amount="1000.00",
        )

    def test_donor_dashboard_shows_at_most_three_active_organizations(self):
        for index in range(4):
            self.create_organization(self.leader, f"Extra Organization {index}")
        inactive = self.create_organization(self.leader, "Inactive Organization")
        inactive.is_active = False
        inactive.save()
        self.client.force_login(self.donor)

        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["organizations"]), 3)
        self.assertNotContains(response, "Inactive Organization")

    def test_donor_dashboard_shows_all_active_campaigns(self):
        campaigns = [
            self.create_campaign(title=f"Reforestation {index}")
            for index in range(4)
        ]
        inactive = self.create_campaign(title="Inactive planting campaign")
        inactive.is_active = False
        inactive.save()
        self.client.force_login(self.donor)

        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["campaigns"]), 4)
        self.assertNotContains(response, "Inactive planting campaign")
        self.assertEqual(set(response.context["campaigns"]), set(campaigns))
        for campaign in campaigns:
            self.assertContains(response, campaign.title)

    def test_donor_tree_tracker_shows_a_whole_number_on_dashboard_and_profile(self):
        donation = self.create_donation(amount="350.00")
        self.client.force_login(self.donor)

        dashboard_response = self.client.get(reverse("dashboard"))

        self.assertEqual(dashboard_response.context["trees_planted_estimate"], 3)
        self.assertContains(dashboard_response, "Trees Planted!")
        self.assertRegex(
            dashboard_response.content.decode(),
            r'<div class="stat-value">\s*3\s*</div>',
        )
        self.assertContains(
            dashboard_response,
            "Estimated from saved donation records (PHP 100 per tree).",
        )

        self.client.post(
            reverse("donation_edit", kwargs={"pk": donation.pk}),
            {"amount": "100.00", "message": "Updated contribution"},
        )
        dashboard_response = self.client.get(reverse("dashboard"))
        self.assertEqual(dashboard_response.context["trees_planted_estimate"], 1)

        self.client.post(
            reverse("donation_edit", kwargs={"pk": donation.pk}),
            {"amount": "99.99", "message": "Below one tree"},
        )
        dashboard_response = self.client.get(reverse("dashboard"))
        self.assertEqual(dashboard_response.context["trees_planted_estimate"], 0)

        profile_response = self.client.get(reverse("profile"))
        self.assertEqual(profile_response.status_code, 200)
        self.assertRegex(
            profile_response.content.decode(),
            r'<div class="stat-value">\s*0\s*</div>',
        )
        self.assertContains(profile_response, "not a verified planting count")

        self.client.post(
            reverse("donation_delete", kwargs={"pk": donation.pk})
        )
        dashboard_response = self.client.get(reverse("dashboard"))
        self.assertEqual(dashboard_response.context["trees_planted_estimate"], 0)
        self.assertRegex(
            dashboard_response.content.decode(),
            r'<div class="stat-value">\s*0\s*</div>',
        )
        self.assertNotContains(dashboard_response, "0–0")
        self.assertNotContains(dashboard_response, "Members")

    def test_organization_tree_estimates_use_saved_donations_for_org_and_admin(self):
        campaign = self.create_campaign()
        campaign.goal_amount = "10000.00"
        campaign.save()
        self.client.force_login(self.donor)
        campaign_donation_url = reverse(
            "campaign_donation_create",
            kwargs={"campaign_id": campaign.pk},
        )
        self.client.post(campaign_donation_url, {"amount": "5000.00"})
        self.client.post(campaign_donation_url, {"amount": "1500.00"})
        self.create_donation(
            donor=self.other_donor,
            organization=self.other_organization,
            amount="1000.00",
        )

        self.client.force_login(self.leader)
        leader_dashboard = self.client.get(reverse("organization_dashboard"))
        self.assertEqual(leader_dashboard.context["trees_planted_total"], 65)
        self.assertEqual(
            leader_dashboard.context["organizations"][0].trees_planted_estimate,
            65,
        )
        organization_detail = self.client.get(
            reverse("organization_detail", kwargs={"pk": self.organization.pk})
        )
        self.assertEqual(organization_detail.context["trees_planted_estimate"], 65)
        self.assertEqual(
            self.client.get(reverse("profile")).context["trees_planted_total"],
            65,
        )

        self.client.force_login(
            CustomUser.objects.create_user(
                username="treeadmin",
                password="StrongPassword123!",
                role=CustomUser.Role.ADMIN,
            )
        )
        admin_dashboard = self.client.get(reverse("admin_dashboard"))
        self.assertEqual(admin_dashboard.context["trees_planted_total"], 75)
        self.assertContains(admin_dashboard, "Trees Planted!")
        self.assertEqual(
            self.client.get(reverse("profile")).context["trees_planted_total"],
            75,
        )

    def test_donors_and_admins_can_browse_organizations_and_fundraisers(self):
        campaign = self.create_campaign()
        admin = CustomUser.objects.create_user(
            username="browseadmin",
            password="StrongPassword123!",
            role=CustomUser.Role.ADMIN,
        )

        for user in (self.donor, admin):
            with self.subTest(role=user.role):
                self.client.force_login(user)

                organizations_response = self.client.get(reverse("organizations"))
                campaigns_response = self.client.get(reverse("campaigns"))

                self.assertContains(organizations_response, self.organization.name)
                self.assertContains(campaigns_response, campaign.title)

    def test_admin_can_create_organization_and_fundraiser(self):
        admin = CustomUser.objects.create_user(
            username="admin",
            password="StrongPassword123!",
            role=CustomUser.Role.ADMIN,
        )
        self.client.force_login(admin)

        dashboard_response = self.client.get(reverse("admin_dashboard"))
        self.assertContains(
            dashboard_response,
            f'href="{reverse("organization_create")}"',
        )
        self.assertContains(
            dashboard_response,
            f'href="{reverse("organizations")}"',
        )

        response = self.client.post(
            reverse("organization_create"),
            {
                "name": "Admin-managed Forest",
                "description": "Restore native tree cover.",
                "partner_type": Organization.PartnerType.NGO,
                "partner_name": "Green Partners",
                "location": "Quezon City",
            },
        )
        organization = Organization.objects.get(name="Admin-managed Forest")
        detail_url = reverse("organization_detail", kwargs={"pk": organization.pk})
        self.assertRedirects(response, detail_url)
        self.assertEqual(organization.created_by, admin)

        detail_response = self.client.get(detail_url)
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(detail_response, "Create fundraiser")

        response = self.client.post(
            reverse(
                "campaign_create",
                kwargs={"organization_id": organization.pk},
            ),
            {
                "title": "Community Reforestation Drive",
                "description": "Restore native tree cover.",
                "goal_amount": "5000.00",
                "deadline": "",
                "is_active": "on",
            },
        )
        self.assertRedirects(response, detail_url)
        self.assertContains(self.client.get(detail_url), "Community Reforestation Drive")

        campaign = Campaign.objects.get(title="Community Reforestation Drive")
        self.assertEqual(campaign.organization, organization)
        admin_dashboard = self.client.get(reverse("admin_dashboard"))
        self.assertContains(admin_dashboard, campaign.title)

        self.client.force_login(self.donor)
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(
            list(response.context["campaigns"].values_list("title", flat=True)),
            ["Community Reforestation Drive"],
        )

    def test_admin_dashboard_shows_only_own_active_fundraisers(self):
        admin = CustomUser.objects.create_user(
            username="campaignadmin",
            password="StrongPassword123!",
            role=CustomUser.Role.ADMIN,
        )
        admin_organization = self.create_organization(admin, "Admin forest")
        active_campaign = self.create_campaign(
            admin_organization, "Admin active fundraiser"
        )
        inactive_campaign = self.create_campaign(
            admin_organization, "Admin inactive fundraiser"
        )
        inactive_campaign.is_active = False
        inactive_campaign.save()
        other_campaign = self.create_campaign(
            self.organization, "Other organization's fundraiser"
        )
        self.client.force_login(admin)

        response = self.client.get(reverse("admin_dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["campaigns"]), [active_campaign])
        self.assertContains(response, active_campaign.title)
        self.assertNotContains(response, inactive_campaign.title)
        self.assertNotContains(response, other_campaign.title)

    def test_leader_can_create_update_and_delete_campaigns_for_owned_organization(self):
        self.client.force_login(self.leader)
        create_url = reverse(
            "campaign_create", kwargs={"organization_id": self.organization.pk}
        )
        response = self.client.post(
            create_url,
            {
                "title": "Plant a Native Forest",
                "description": "Reforest the hillside with native trees.",
                "goal_amount": "25000.00",
                "deadline": "",
                "is_active": "on",
            },
        )

        campaign = Campaign.objects.get(title="Plant a Native Forest")
        detail_url = reverse(
            "organization_detail", kwargs={"pk": self.organization.pk}
        )
        self.assertRedirects(response, detail_url)
        self.assertContains(self.client.get(detail_url), "Plant a Native Forest")
        self.assertEqual(campaign.organization, self.organization)

        edit_url = reverse("campaign_edit", kwargs={"pk": campaign.pk})
        response = self.client.post(
            edit_url,
            {
                "title": "Plant a Native Forest Updated",
                "description": "Updated planting plan.",
                "goal_amount": "30000.00",
                "deadline": "",
                "is_active": "on",
            },
        )
        self.assertRedirects(response, detail_url)
        self.assertContains(
            self.client.get(detail_url), "Plant a Native Forest Updated"
        )
        campaign.refresh_from_db()
        self.assertEqual(campaign.title, "Plant a Native Forest Updated")
        self.assertEqual(str(campaign.goal_amount), "30000.00")

        response = self.client.get(
            reverse(
                "campaign_edit",
                kwargs={
                    "pk": self.create_campaign(
                        self.other_organization, "Someone else's campaign"
                    ).pk
                },
            )
        )
        self.assertEqual(response.status_code, 404)

        response = self.client.post(
            reverse("campaign_delete", kwargs={"pk": campaign.pk})
        )
        self.assertRedirects(response, detail_url)
        self.assertFalse(Campaign.objects.filter(pk=campaign.pk).exists())

    def test_campaign_donation_is_linked_and_updates_progress(self):
        campaign = self.create_campaign()
        self.client.force_login(self.donor)
        response = self.client.post(
            reverse("campaign_donation_create", kwargs={"campaign_id": campaign.pk}),
            {"amount": "250.00", "message": "Plant more trees"},
        )

        self.assertRedirects(response, reverse("donations"))
        donation = Donation.objects.get()
        self.assertEqual(donation.campaign, campaign)
        self.assertEqual(donation.organization, self.organization)

        self.client.force_login(self.other_donor)
        response = self.client.get(reverse("campaigns"))
        listed_campaign = response.context["campaigns"].get(pk=campaign.pk)
        self.assertEqual(listed_campaign.raised_amount, donation.amount)
        self.assertEqual(listed_campaign.progress_percent, 25)

    def test_campaigns_from_inactive_organizations_cannot_receive_donations(self):
        campaign = self.create_campaign()
        self.organization.is_active = False
        self.organization.save()
        self.client.force_login(self.donor)

        response = self.client.get(
            reverse("campaign_donation_create", kwargs={"campaign_id": campaign.pk})
        )

        self.assertEqual(response.status_code, 404)

    def test_expired_campaigns_are_hidden_and_not_donatable(self):
        campaign = self.create_campaign(title="Expired fundraiser")
        campaign.deadline = timezone.localdate() - timedelta(days=1)
        campaign.save()
        self.client.force_login(self.donor)

        dashboard_response = self.client.get(reverse("dashboard"))
        list_response = self.client.get(reverse("campaigns"))
        detail_response = self.client.get(
            reverse("organization_detail", kwargs={"pk": self.organization.pk})
        )
        donation_response = self.client.get(
            reverse(
                "campaign_donation_create",
                kwargs={"campaign_id": campaign.pk},
            )
        )

        self.assertNotContains(dashboard_response, campaign.title)
        self.assertNotContains(list_response, campaign.title)
        self.assertNotContains(detail_response, campaign.title)
        self.assertEqual(donation_response.status_code, 404)

    def test_campaign_form_rejects_a_past_deadline(self):
        self.client.force_login(self.leader)

        response = self.client.post(
            reverse(
                "campaign_create",
                kwargs={"organization_id": self.organization.pk},
            ),
            {
                "title": "Past deadline fundraiser",
                "description": "This date must be rejected.",
                "goal_amount": "500.00",
                "deadline": (timezone.localdate() - timedelta(days=1)).isoformat(),
                "is_active": "on",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "The deadline cannot be in the past.")
        self.assertFalse(
            Campaign.objects.filter(title="Past deadline fundraiser").exists()
        )

    def test_donor_can_create_update_and_delete_their_donation(self):
        self.client.force_login(self.donor)
        create_url = reverse(
            "donation_create", kwargs={"organization_id": self.organization.pk}
        )
        response = self.client.post(
            create_url,
            {"amount": "125.50", "message": "For local planting"},
        )

        self.assertRedirects(response, reverse("donations"))
        donation = Donation.objects.get()
        self.assertEqual(donation.donor, self.donor)
        self.assertEqual(donation.organization, self.organization)
        self.assertEqual(str(donation.amount), "125.50")

        edit_url = reverse("donation_edit", kwargs={"pk": donation.pk})
        response = self.client.post(
            edit_url,
            {"amount": "200.00", "message": "Updated contribution"},
        )
        self.assertRedirects(response, reverse("donations"))
        donation.refresh_from_db()
        self.assertEqual(str(donation.amount), "200.00")
        self.assertEqual(donation.message, "Updated contribution")

        delete_url = reverse("donation_delete", kwargs={"pk": donation.pk})
        response = self.client.post(delete_url)
        self.assertRedirects(response, reverse("donations"))
        self.assertFalse(Donation.objects.filter(pk=donation.pk).exists())

    def test_donor_cannot_create_invalid_or_other_users_donations(self):
        self.client.force_login(self.donor)
        create_url = reverse(
            "donation_create", kwargs={"organization_id": self.organization.pk}
        )
        response = self.client.post(create_url, {"amount": "0", "message": ""})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Donation.objects.exists())

        donation = self.create_donation(donor=self.other_donor)
        edit_url = reverse("donation_edit", kwargs={"pk": donation.pk})
        self.assertEqual(self.client.get(edit_url).status_code, 404)

    def test_donation_form_rejects_amounts_outside_supported_range(self):
        self.client.force_login(self.donor)
        create_url = reverse(
            "donation_create", kwargs={"organization_id": self.organization.pk}
        )

        for amount in ("-1.00", "0.99", "not-a-number", "1.001", "1000000000.00"):
            with self.subTest(amount=amount):
                response = self.client.post(
                    create_url,
                    {"amount": amount, "message": "For local planting"},
                )

                self.assertEqual(response.status_code, 200)
                self.assertFalse(response.context["form"].is_valid())
                self.assertFalse(Donation.objects.exists())

    def test_donation_form_rejects_messages_over_500_characters(self):
        self.client.force_login(self.donor)
        create_url = reverse(
            "donation_create", kwargs={"organization_id": self.organization.pk}
        )

        response = self.client.post(
            create_url,
            {"amount": "10.00", "message": "x" * 501},
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["form"].is_valid())
        self.assertFalse(Donation.objects.exists())

    def test_donors_can_only_see_their_own_donations(self):
        own_donation = self.create_donation()
        other_donation = self.create_donation(
            donor=self.other_donor, organization=self.other_organization
        )
        self.client.force_login(self.donor)

        response = self.client.get(reverse("donations"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Forest Care")
        self.assertNotContains(response, "River Care")
        self.assertEqual(list(response.context["donations"]), [own_donation])
        self.assertNotIn(other_donation, response.context["donations"])

    def test_leader_can_create_and_manage_only_their_organizations(self):
        self.client.force_login(self.leader)
        response = self.client.post(
            reverse("organization_create"),
            {
                "name": "New Forest Project",
                "description": "Replant native trees.",
                "partner_type": Organization.PartnerType.BOTH,
                "partner_name": "Local NGO and LGU",
                "location": "Baguio",
            },
        )

        organization = Organization.objects.get(name="New Forest Project")
        self.assertRedirects(
            response,
            reverse("organization_detail", kwargs={"pk": organization.pk}),
        )
        self.assertEqual(organization.created_by, self.leader)
        self.assertTrue(organization.is_active)
        self.assertEqual(
            self.client.get(
                reverse("organization_edit", kwargs={"pk": self.other_organization.pk})
            ).status_code,
            404,
        )

    def test_leader_can_review_donations_for_their_organization_only(self):
        own_donation = self.create_donation()
        self.create_donation(
            donor=self.other_donor, organization=self.other_organization
        )
        self.client.force_login(self.leader)

        response = self.client.get(
            reverse(
                "organization_donations",
                kwargs={"organization_id": self.organization.pk},
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["donations"]), [own_donation])
        self.assertEqual(
            self.client.get(
                reverse(
                    "organization_donations",
                    kwargs={"organization_id": self.other_organization.pk},
                )
            ).status_code,
            404,
        )

    def test_organization_with_donations_cannot_be_deleted(self):
        self.create_donation()
        self.client.force_login(self.leader)

        response = self.client.post(
            reverse("organization_delete", kwargs={"pk": self.organization.pk})
        )

        self.assertRedirects(
            response,
            reverse("organization_detail", kwargs={"pk": self.organization.pk}),
        )
        self.assertTrue(Organization.objects.filter(pk=self.organization.pk).exists())

    def test_organization_without_donations_can_be_deleted(self):
        self.client.force_login(self.leader)

        response = self.client.post(
            reverse("organization_delete", kwargs={"pk": self.organization.pk})
        )

        self.assertRedirects(response, reverse("organizations"))
        self.assertFalse(Organization.objects.filter(pk=self.organization.pk).exists())

    def test_donors_cannot_create_organizations(self):
        self.client.force_login(self.donor)

        response = self.client.get(reverse("organization_create"))

        self.assertRedirects(response, reverse("dashboard"))
        self.assertFalse(
            Organization.objects.filter(created_by=self.donor).exists()
        )

    def test_donation_pages_require_login(self):
        response = self.client.get(reverse("donations"))

        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('donations')}",
        )

    def test_get_delete_url_only_shows_confirmation(self):
        donation = self.create_donation()
        self.client.force_login(self.donor)

        response = self.client.get(
            reverse("donation_delete", kwargs={"pk": donation.pk})
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(Donation.objects.filter(pk=donation.pk).exists())
        self.assertContains(response, "Delete donation record?")

    def test_other_donor_cannot_update_or_delete_a_donation(self):
        donation = self.create_donation()
        self.client.force_login(self.other_donor)

        edit_response = self.client.post(
            reverse("donation_edit", kwargs={"pk": donation.pk}),
            {"amount": "900.00", "message": "tampered"},
        )
        delete_response = self.client.post(
            reverse("donation_delete", kwargs={"pk": donation.pk})
        )

        self.assertEqual(edit_response.status_code, 404)
        self.assertEqual(delete_response.status_code, 404)
        donation.refresh_from_db()
        self.assertEqual(str(donation.amount), "100.00")
        self.assertEqual(donation.message, "")


class CustomErrorPageTests(TestCase):
    @override_settings(DEBUG=False, ALLOWED_HOSTS=["testserver"])
    def test_unknown_url_uses_custom_not_found_page(self):
        response = self.client.get("/not-a-real-page/")

        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "Page not found", status_code=404)
        self.assertNotContains(response, "Traceback", status_code=404)

    def test_server_error_handler_returns_generic_page(self):
        request = self.client.get("/").wsgi_request

        response = custom_500(request)

        self.assertEqual(response.status_code, 500)
        self.assertContains(
            response,
            "We could not complete your request.",
            status_code=500,
        )
        self.assertNotContains(response, "Traceback", status_code=500)
