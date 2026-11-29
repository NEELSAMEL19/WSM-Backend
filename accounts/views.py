from django.db.models import Q
from django.conf import settings
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import generics, permissions, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .models import User
from .serializers import (
    AdminPasswordResetSerializer,
    AdminUserUpdateSerializer,
    RegisterSerializer,
    UserSerializer,
)
from .permissions import IsAdminRole


ACCESS_COOKIE = 'access_token'
REFRESH_COOKIE = 'refresh_token'


def _set_auth_cookies(response, access_token, refresh_token=None):
    cookie_options = {
        'httponly': True,
        'secure': settings.AUTH_COOKIE_SECURE,
        'samesite': settings.AUTH_COOKIE_SAMESITE,
        'path': '/',
    }

    response.set_cookie(
        ACCESS_COOKIE,
        access_token,
        max_age=int(api_settings.ACCESS_TOKEN_LIFETIME.total_seconds()),
        **cookie_options
    )
    if refresh_token:
        response.set_cookie(
            REFRESH_COOKIE,
            refresh_token,
            max_age=int(api_settings.REFRESH_TOKEN_LIFETIME.total_seconds()),
            **cookie_options
        )


def _delete_auth_cookies(response):
    response.delete_cookie(
        ACCESS_COOKIE,
        path='/',
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )
    response.delete_cookie(
        REFRESH_COOKIE,
        path='/',
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )


@method_decorator(csrf_protect, name='dispatch')
class LoginView(TokenObtainPairView):

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code != status.HTTP_200_OK:
            return response

        access_token = response.data.pop('access')
        refresh_token = response.data.pop('refresh')
        response.data = {'detail': 'Login successful'}
        _set_auth_cookies(response, access_token, refresh_token)
        return response


@method_decorator(csrf_protect, name='dispatch')
class RefreshTokenView(TokenRefreshView):

    def post(self, request, *args, **kwargs):
        refresh_token = request.COOKIES.get(REFRESH_COOKIE)
        if not refresh_token:
            return Response(
                {'detail': 'Refresh token cookie is required.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        serializer = TokenRefreshSerializer(data={'refresh': refresh_token})
        serializer.is_valid(raise_exception=True)
        token_data = serializer.validated_data

        response = Response({'detail': 'Token refreshed'})
        _set_auth_cookies(
            response,
            token_data['access'],
            token_data.get('refresh'),
        )
        return response


@method_decorator(csrf_protect, name='dispatch')
class LogoutView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):
        response = Response({'detail': 'Logout successful'})
        _delete_auth_cookies(response)
        return response


class CSRFTokenView(APIView):

    permission_classes = [AllowAny]

    def get(self, request):
        return Response({'csrfToken': get_token(request._request)})


class RegisterView(generics.CreateAPIView):

    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminRole]


class AdminUserListView(generics.ListCreateAPIView):

    serializer_class = UserSerializer
    permission_classes = [
        permissions.IsAuthenticated,
        IsAdminRole
    ]

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return RegisterSerializer
        return self.serializer_class

    def get_queryset(self):
        queryset = User.objects.all().order_by('-date_joined')

        # Filter by role
        role = self.request.query_params.get('role')
        if role:
            queryset = queryset.filter(role=role.upper())

        # Filter by account status
        account_status = self.request.query_params.get('status')
        if account_status == 'active':
            queryset = queryset.filter(is_active=True)
        elif account_status == 'inactive':
            queryset = queryset.filter(is_active=False)

        # Search by username or email
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(username__icontains=search) |
                Q(email__icontains=search)
            )

        return queryset


class AdminUserDetailView(generics.RetrieveUpdateDestroyAPIView):

    queryset = User.objects.all()
    serializer_class = AdminUserUpdateSerializer
    permission_classes = [
        permissions.IsAuthenticated,
        IsAdminRole
    ]

    def get_serializer_class(self):
        if self.request.method == 'GET':
            return UserSerializer
        return self.serializer_class

    def perform_destroy(self, instance):
        serializer = AdminUserUpdateSerializer(
            instance,
            data={'is_active': False},
            partial=True,
            context=self.get_serializer_context(),
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()


class AdminPasswordResetView(generics.GenericAPIView):

    queryset = User.objects.all()
    serializer_class = AdminPasswordResetSerializer
    permission_classes = [
        permissions.IsAuthenticated,
        IsAdminRole
    ]

    def post(self, request, *args, **kwargs):
        user = self.get_object()
        serializer = self.get_serializer(user, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({'detail': 'Password updated successfully.'})


class CurrentUserView(APIView):

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)