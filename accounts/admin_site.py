"""Django's admin, using our sign-in instead of its own password pages."""

from django.contrib.admin import AdminSite
from django.contrib.auth.views import redirect_to_login
from django.http import Http404
from django.shortcuts import redirect
from django.urls import reverse


class BespokeAdminSite(AdminSite):
    def has_permission(self, request):
        return super().has_permission(request) and not request.user.is_suspended

    def login(self, request, extra_context=None):
        """Django sends everyone here who can't open an admin page."""
        index = reverse("admin:index")
        if self.has_permission(request):
            return redirect(index)
        if request.user.is_authenticated:
            # Signed in, but not an admin. Signing in again wouldn't help.
            raise Http404
        # sign_in checks that "next" is on our own site.
        return redirect_to_login(request.GET.get("next") or index)

    def logout(self, request, extra_context=None):
        # Imported here because views need the models, which load after this file.
        from .views import sign_out

        return sign_out(request)

    def password_change(self, request, extra_context=None):
        raise Http404

    def password_change_done(self, request, extra_context=None):
        raise Http404
