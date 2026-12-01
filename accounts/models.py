from django.db import models
from django.contrib.auth.models import AbstractUser
from django.db.models.functions import Lower

# Create your models here.
class CustomUser(AbstractUser):
    class Role(models.TextChoices):
        CUSTOMER = "CUSTOMER", "Donor"
        ORG_LEADER = "ORG_LEADER", "Organization leader"
        ADMIN = "ADMIN", "Admin"


    role = models.CharField(max_length=10,
        choices = Role.choices,
        default = Role.CUSTOMER)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                Lower("email"),
                condition=~models.Q(email=""),
                name="customuser_email_ci_unique",
            ),
        ]