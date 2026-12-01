from django.test import TestCase
from django.urls import reverse
from .models import CustomUser


class SignUpViewTests(TestCase):
    def test_success_message_is_shown_after_sign_up(self):
        response = self.client.post(
            reverse("signup"),
            {
                "username": "newstudent",
                "email": "student@example.com",
                "first_name": "New",
                "last_name": "Student",
                "role": CustomUser.Role.CUSTOMER,
                "password1": "StrongPassword123!",
                "password2": "StrongPassword123!",
            },
            follow=True,
        )

        self.assertRedirects(response, reverse("login"))
        self.assertContains(response, "Account created successfully")
        self.assertTrue(CustomUser.objects.filter(username="newstudent").exists())

    def test_organization_leader_can_sign_up_and_is_redirected_to_their_dashboard(self):
        response = self.client.post(
            reverse("signup"),
            {
                "username": "leader",
                "email": "leader@example.com",
                "role": CustomUser.Role.ORG_LEADER,
                "password1": "StrongPassword123!",
                "password2": "StrongPassword123!",
            },
        )
        self.assertRedirects(response, reverse("login"))
        user = CustomUser.objects.get(username="leader")
        self.assertEqual(user.role, CustomUser.Role.ORG_LEADER)

        response = self.client.post(
            reverse("login"),
            {"username": "leader", "password": "StrongPassword123!"},
        )
        self.assertRedirects(response, reverse("organization_dashboard"))

    def test_public_signup_cannot_create_an_admin(self):
        response = self.client.post(
            reverse("signup"),
            {
                "username": "newadmin",
                "email": "admin@example.com",
                "role": CustomUser.Role.ADMIN,
                "password1": "StrongPassword123!",
                "password2": "StrongPassword123!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(CustomUser.objects.filter(username="newadmin").exists())


class ProfileUpdateViewTests(TestCase):
    def setUp(self):
        self.user = CustomUser.objects.create_user(
            username="student",
            password="StrongPassword123!",
            email="old@example.com",
        )

    def test_authenticated_user_can_update_their_profile(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("profile_edit"),
            {
                "username": "updatedstudent",
                "email": "updated@example.com",
                "first_name": "Updated",
                "last_name": "Student",
                "role": CustomUser.Role.ADMIN,
            },
        )

        self.assertRedirects(response, reverse("profile"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "updatedstudent")
        self.assertEqual(self.user.email, "updated@example.com")
        self.assertEqual(self.user.first_name, "Updated")
        self.assertEqual(self.user.last_name, "Student")
        self.assertEqual(self.user.role, CustomUser.Role.CUSTOMER)

    def test_profile_update_requires_authentication(self):
        response = self.client.get(reverse("profile_edit"))

        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('profile_edit')}",
        )

    def test_profile_update_rejects_duplicate_email_case_insensitively(self):
        CustomUser.objects.create_user(
            username="existing",
            password="StrongPassword123!",
            email="taken@example.com",
        )
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("profile_edit"),
            {
                "username": self.user.username,
                "email": "TAKEN@example.com",
                "first_name": "",
                "last_name": "",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["form"].is_valid())
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "old@example.com")

    def test_profile_update_shows_success_message(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("profile_edit"),
            {
                "username": self.user.username,
                "email": "new@example.com",
                "first_name": "New",
                "last_name": "Name",
            },
            follow=True,
        )

        self.assertRedirects(response, reverse("profile"))
        self.assertContains(response, "Your profile was updated successfully.")


class LogoutViewTests(TestCase):
    def test_logout_requires_post(self):
        user = CustomUser.objects.create_user(
            username="logoutuser",
            password="StrongPassword123!",
        )
        self.client.force_login(user)

        response = self.client.get(reverse("logout"))

        self.assertEqual(response.status_code, 405)
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_logout_post_ends_session(self):
        user = CustomUser.objects.create_user(
            username="logoutuser",
            password="StrongPassword123!",
        )
        self.client.force_login(user)

        response = self.client.post(reverse("logout"), follow=True)

        self.assertRedirects(response, reverse("login"))
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertContains(response, "You have been logged out.")
