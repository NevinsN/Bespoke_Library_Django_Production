"""People, and the outside logins (Google, Microsoft and so on) they sign in with."""

import uuid

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.core.validators import RegexValidator
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone


class UserManager(BaseUserManager):
    def create_user(self, username, **fields):
        """Check every rule, including the username's, then save the new user."""
        user = self.model(username=username, **fields)
        user.full_clean()
        user.save(using=self._db)
        return user

    def get_by_natural_key(self, username):
        """Find someone by username, ignoring capitals."""
        return self.get(username__iexact=username)


class User(AbstractBaseUser):
    """A person. Holds no email address and no password."""

    # Setting an inherited field to None removes it, so these columns don't exist.
    password = None
    last_login = None  # Identity.last_used records this instead.

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = models.CharField(
        max_length=20,
        unique=True,
        validators=[
            RegexValidator(
                r"\A[A-Za-z0-9_]{3,20}\Z",
                "Use 3 to 20 letters, numbers or underscores.",
            )
        ],
    )
    is_author = models.BooleanField(default=False)
    # Django's name for "can use the admin site". We call these people admins.
    is_staff = models.BooleanField(default=False)
    suspended_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    objects = UserManager()

    USERNAME_FIELD = "username"

    class Meta:
        constraints = [
            # unique=True above would still allow both "Wren" and "wren".
            models.UniqueConstraint(
                Lower("username"),
                name="user_username_unique_ignoring_case",
                violation_error_message="That username is taken.",
            )
        ]

    @property
    def is_suspended(self):
        return self.suspended_at is not None

    # The Django admin asks these two. Admins can do everything there, so we
    # don't use Django's per-user permissions and groups.
    def has_perm(self, perm, obj=None):
        return self.is_staff and not self.is_suspended

    def has_module_perms(self, app_label):
        return self.is_staff and not self.is_suspended

    # Nobody has a password, so none can be set and none is ever right.
    def set_password(self, raw_password):
        raise NotImplementedError("This site doesn't store passwords.")

    def check_password(self, raw_password):
        return False

    def has_usable_password(self):
        return False


class Identity(models.Model):
    """One outside login belonging to a user. A user can have several.

    This is the only place the login provider's ID for someone is stored.
    Everything else points to User.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="identities")
    # OpenID Connect names: who vouches for the person, and their ID for them.
    issuer = models.CharField(max_length=255)
    subject = models.CharField(max_length=255)
    last_used = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        verbose_name_plural = "identities"
        constraints = [
            models.UniqueConstraint(
                fields=["issuer", "subject"], name="identity_belongs_to_one_user"
            )
        ]

    def __str__(self):
        # Leaves out the subject, so it can't end up in logs.
        return f"Identity {self.pk}"
