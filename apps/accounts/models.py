from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('intern', 'Intern'),
    ]

    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='intern')
    phone = models.CharField(max_length=15, blank=True)
    joined_date = models.DateField(null=True, blank=True)

    @property
    def is_admin_user(self):
        return self.role == 'admin'

    @property
    def is_intern(self):
        return self.role == 'intern'

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.role})"
