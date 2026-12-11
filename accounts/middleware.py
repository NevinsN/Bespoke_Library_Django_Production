from django.shortcuts import render
from django.urls import reverse
from django.utils.cache import add_never_cache_headers


class SuspendedUserMiddleware:
    """Shows suspended people one page, whatever they ask for, except signing out.

    Django loads the user from the database on every request, so a suspension
    takes effect on the person's next click.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        if user.is_authenticated and user.is_suspended and request.path != reverse("sign_out"):
            response = render(request, "accounts/suspended.html", status=403)
            add_never_cache_headers(response)
            return response
        return self.get_response(request)
