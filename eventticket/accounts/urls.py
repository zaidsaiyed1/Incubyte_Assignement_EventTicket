from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from . import views

urlpatterns = [
    path('auth/register', views.RegisterView.as_view(), name='auth-register'),
    path('auth/login', views.LoginView.as_view(), name='auth-login'),
    path(
        'auth/refresh',
        TokenRefreshView.as_view(authentication_classes=[]),
        name='auth-refresh',
    ),
    path('auth/me', views.CurrentUserView.as_view(), name='auth-me'),
]
