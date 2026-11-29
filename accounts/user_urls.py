from django.urls import path

from .views import AdminPasswordResetView, AdminUserDetailView, AdminUserListView

urlpatterns = [
    path('', AdminUserListView.as_view(), name='user-list'),
    path('<int:pk>/', AdminUserDetailView.as_view(), name='user-detail'),
    path(
        '<int:pk>/reset-password/',
        AdminPasswordResetView.as_view(),
        name='user-reset-password',
    ),
]
