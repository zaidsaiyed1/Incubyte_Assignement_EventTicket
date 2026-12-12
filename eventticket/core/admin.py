from django.contrib import admin

from .models import Booking, Category, Event


admin.site.register(Category)
admin.site.register(Event)
admin.site.register(Booking)
