from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('api/categories', views.CategoryListCreateView.as_view(), name='category-list-create'),
    path('api/categories/<int:category_id>', views.CategoryDetailView.as_view(), name='category-detail'),
    path('api/events', views.EventListCreateView.as_view(), name='event-list-create'),
    path('api/events/search', views.EventSearchView.as_view(), name='event-search'),
    path('api/events/<int:event_id>', views.EventDetailView.as_view(), name='event-detail'),
    path('api/events/<int:event_id>/book', views.BookEventView.as_view(), name='event-book'),
    path('api/events/<int:event_id>/add-seats', views.AddEventSeatsView.as_view(), name='event-add-seats'),
    path('api/bookings/me', views.MyBookingsView.as_view(), name='my-bookings'),
    path('api/bookings/<int:booking_id>/cancel', views.CancelBookingView.as_view(), name='booking-cancel'),
]
