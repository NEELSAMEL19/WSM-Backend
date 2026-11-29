from rest_framework.permissions import BasePermission


class IsTechnicianOrAdmin(BasePermission):

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role in ('TECHNICIAN', 'ADMIN')
        )


class IsAuditorOrAdmin(BasePermission):

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role in ('AUDITOR', 'ADMIN')
        )
