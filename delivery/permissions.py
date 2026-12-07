from time import time

from rest_framework.permissions import BasePermission, SAFE_METHODS

from delivery.models import Profile


def is_courier(user):
    profile = getattr(user, 'profile', None)
    return profile is not None and profile.role == Profile.Role.courier


class AdminWrites(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and (request.method in SAFE_METHODS or request.user.is_superuser)


class DeliveryEditor(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and (request.user.is_superuser or is_courier(request.user))


class TotpRequired(BasePermission):
    message = "Вы двойную авторизацию не прошли"

    def has_permission(self, request, view):
        totp_timeout = request.session.get('totp_timeout', 0)
        if totp_timeout <= time():
            return False

        return bool(request.user.is_authenticated and request.session.get('totp_activated', False))
