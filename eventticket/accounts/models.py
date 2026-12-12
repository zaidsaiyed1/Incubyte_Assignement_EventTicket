from django.contrib.auth.models import AbstractUser
from django.db import models


class UserRole(models.TextChoices):
    USER = 'user', 'User'
    ADMIN = 'admin', 'Admin'


class User(AbstractUser):
    """Custom user model with explicit role and soft-delete history tracking."""

    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.USER,
    )
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'user'

    def save(self, *args, **kwargs):
        update_fields = kwargs.get('update_fields')
        fields_to_sync = set(update_fields) if update_fields is not None else None

        if self.is_superuser:
            self.role = UserRole.ADMIN
            if fields_to_sync is not None:
                fields_to_sync.add('role')
        if self.role == UserRole.ADMIN:
            self.is_staff = True
            if fields_to_sync is not None:
                fields_to_sync.add('is_staff')
        if self.is_deleted:
            self.is_active = False
            if fields_to_sync is not None:
                fields_to_sync.add('is_active')

        if fields_to_sync is not None:
            kwargs['update_fields'] = list(fields_to_sync)
        super().save(*args, **kwargs)
