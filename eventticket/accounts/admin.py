from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'role', 'is_deleted', 'is_staff')
    fieldsets = UserAdmin.fieldsets + (
        ('Role & Soft Delete', {'fields': ('role', 'is_deleted')}),
    )
