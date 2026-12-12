from django.http import HttpResponse
from django.views.decorators.http import require_safe
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .serializers import LoginSerializer, RegisterSerializer, UserSummarySerializer


@require_safe
def home(request):
    """Return the starter welcome response for safe HTTP requests."""
    return HttpResponse('Hello, welcome to the Event Ticketing System!')


class RegisterView(APIView):
    """Register a new user account and return profile with JWT tokens."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = LoginSerializer.get_token(user)
        return Response(
            {
                'user': UserSummarySerializer(user).data,
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(TokenObtainPairView):
    """Authenticate credentials and issue access/refresh JWT tokens."""

    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = LoginSerializer


class CurrentUserView(APIView):
    """Return the authenticated user's profile."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(
            UserSummarySerializer(request.user).data,
            status=status.HTTP_200_OK,
        )
