from django.contrib.admin.apps import AdminConfig


class BespokeAdminConfig(AdminConfig):
    """Tells Django to use our version of the admin site."""

    default_site = "accounts.admin_site.BespokeAdminSite"
