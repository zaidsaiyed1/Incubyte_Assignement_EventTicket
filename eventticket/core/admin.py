from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Booking, Category, Event, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'role', 'is_deleted', 'is_staff')
    fieldsets = UserAdmin.fieldsets + (
        ('Role & Soft Delete', {'fields': ('role', 'is_deleted')}),
    )


admin.site.register(Category)
admin.site.register(Event)
admin.site.register(Booking)
