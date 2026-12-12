from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('api/auth/register', views.RegisterView.as_view(), name='auth-register'),
    path('api/auth/login', views.LoginView.as_view(), name='auth-login'),
    path(
        'api/auth/refresh',
        TokenRefreshView.as_view(authentication_classes=[]),
        name='auth-refresh',
    ),
    path('api/auth/me', views.CurrentUserView.as_view(), name='auth-me'),
]
