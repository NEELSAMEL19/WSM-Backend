from django.urls import path
from .views import (
    CSRFTokenView,
    CurrentUserView,
    LoginView,
    LogoutView,
    RefreshTokenView,
    RegisterView,
    AdminPasswordResetView,
    AdminUserDetailView,
    AdminUserListView,
)

urlpatterns = [
    # Authentication
    path('register/', RegisterView.as_view(), name='register'),
    path('csrf/', CSRFTokenView.as_view(), name='csrf'),
    path('login/', LoginView.as_view(), name='login'),
    path('token/refresh/', RefreshTokenView.as_view(), name='token_refresh'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('me/', CurrentUserView.as_view(), name='current_user'),

    # Admin - User Management
    path('admin/users/', AdminUserListView.as_view(), name='admin-users'),
    path(
        'admin/users/<int:pk>/',
        AdminUserDetailView.as_view(),
        name='admin-user-detail',
    ),
    path(
        'admin/users/<int:pk>/password/',
        AdminPasswordResetView.as_view(),
        name='admin-user-password',
    ),
]
