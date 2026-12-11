from django.contrib.auth.backends import BaseBackend

from .models import User


class SessionBackend(BaseBackend):
    """Loads the signed-in user on each request. It can't check a password.

    Signing in happens through the outside login provider (task 1.4).
    """

    def get_user(self, user_id):
        return User.objects.filter(pk=user_id).first()
