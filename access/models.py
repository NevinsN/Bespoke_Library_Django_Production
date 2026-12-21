"""Who has access to what.

A Grant links a user to exactly one series, manuscript or draft. Draft grants
can only be reader. Ownership is never stored here: it comes from the series'
and manuscript's owner fields.
"""

import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class GrantRole(models.TextChoices):
    READER = "reader"
    AUTHOR = "author"


class Grant(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="grants"
    )
    series = models.ForeignKey(
        "library.Series", on_delete=models.CASCADE, null=True, blank=True, related_name="grants"
    )
    manuscript = models.ForeignKey(
        "library.Manuscript",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="grants",
    )
    draft = models.ForeignKey(
        "library.Draft", on_delete=models.CASCADE, null=True, blank=True, related_name="grants"
    )
    role = models.CharField(max_length=10, choices=GrantRole)
    granted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="grants_given"
    )
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    (
                        models.Q(series__isnull=False)
                        & models.Q(manuscript__isnull=True)
                        & models.Q(draft__isnull=True)
                    )
                    | (
                        models.Q(series__isnull=True)
                        & models.Q(manuscript__isnull=False)
                        & models.Q(draft__isnull=True)
                    )
                    | (
                        models.Q(series__isnull=True)
                        & models.Q(manuscript__isnull=True)
                        & models.Q(draft__isnull=False)
                    )
                ),
                name="grant_has_exactly_one_target",
                violation_error_message="A grant must point to exactly one series, book or draft.",
            ),
            models.CheckConstraint(
                condition=models.Q(role__in=GrantRole.values),
                name="grant_role_is_known",
            ),
            models.CheckConstraint(
                condition=models.Q(draft__isnull=True) | models.Q(role=GrantRole.READER),
                name="grant_on_draft_is_reader_only",
                violation_error_message="Draft grants can only be reader.",
            ),
            models.UniqueConstraint(
                fields=["user", "series"],
                condition=models.Q(series__isnull=False, revoked_at__isnull=True),
                name="grant_unique_active_user_series",
            ),
            models.UniqueConstraint(
                fields=["user", "manuscript"],
                condition=models.Q(manuscript__isnull=False, revoked_at__isnull=True),
                name="grant_unique_active_user_manuscript",
            ),
            models.UniqueConstraint(
                fields=["user", "draft"],
                condition=models.Q(draft__isnull=False, revoked_at__isnull=True),
                name="grant_unique_active_user_draft",
            ),
        ]

    def __str__(self):
        # Leaves out usernames and titles, so they can't end up in logs.
        return f"Grant {self.pk}"

    @property
    def is_active(self):
        return self.revoked_at is None
