from time import time

from rest_framework.permissions import BasePermission


class TotpRequired(BasePermission):
    message = "Вы двойную авторизацию не прошли"

    def has_permission(self, request, view):
        totp_timeout = request.session.get('totp_timeout', 0)
        if totp_timeout <= time():
            return False

        return bool(request.user.is_authenticated and request.session.get('totp_activated', False))
