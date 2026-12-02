from django.urls import path
from .views import (
    CSRFTokenView,
    CurrentUserView,
    LoginView,
    LogoutView,
    RegisterView,
    RefreshTokenView,
)

urlpatterns = [
    # Authentication
    path('csrf/', CSRFTokenView.as_view(), name='csrf'),
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('token/refresh/', RefreshTokenView.as_view(), name='token_refresh'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('me/', CurrentUserView.as_view(), name='current_user'),
]
