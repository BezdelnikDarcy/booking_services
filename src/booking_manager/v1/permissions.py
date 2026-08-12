from rest_framework.permissions import BasePermission
from account.models.users import UserType


class IsClient(BasePermission):
    message = "Доступ разрешён только клиентам"

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.user_type == UserType.CLIENT
        )


class IsEmployee(BasePermission):
    message = "Доступ разрешён только мастерам."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.user_type == UserType.EMPLOYEE
        )


class IsAdmin(BasePermission):
    message = "Доступ разрешён только администраторам."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.user_type == UserType.ADMIN
        )

class CanAccessBooking(BasePermission):

    def has_object_permission(self, request, view, booking):
        user = request.user

        if not user.is_authenticated:
            return False

        if user.is_superuser or user.user_type == UserType.ADMIN:
            return True

        if user.user_type == UserType.EMPLOYEE:
            return booking.employee == user.employee_profile

        if user.user_type == UserType.CLIENT:
            return booking.client == user.client_profile

        return False