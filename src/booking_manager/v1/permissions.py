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
            (request.user.is_authenticated
            and request.user.user_type == UserType.ADMIN) or request.user.is_superuser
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

class CanAccessEmployeeDayOff(BasePermission):

    def has_object_permission(self, request, view, employee_day_off):
        user = request.user

        if not user.is_authenticated:
            return False

        if user.is_superuser or user.user_type == UserType.ADMIN:
            return True

        if user.user_type == UserType.EMPLOYEE:
            return employee_day_off.employee == user.employee_profile

        return False


class CanAccessEditReview(BasePermission):

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.user_type == UserType.CLIENT
        )

    def has_object_permission(self, request, view, review):
        user = request.user

        if not user.is_authenticated:
            return False

        if user.user_type == UserType.CLIENT and review.is_moderated == False:
            return review.client == user.client_profile

        return False