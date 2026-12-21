"""Every page is private unless it's on this list."""

import re

import pytest
from django.contrib.auth.decorators import login_not_required
from django.http import HttpResponse
from django.urls import URLResolver, get_resolver, include, path, resolve
from django.urls.resolvers import RoutePattern

pytestmark = pytest.mark.django_db

# Adding a page here makes it visible to anyone on the internet. Think first.
PUBLIC = {
    "/",
    "/sign-in/",
    "/sign-in/callback/",
    "/sign-in/username/",
    "/sign-in/cancel/",
    "/sign-out/",
}

SIGN_IN = ("/sign-in/?next=", "/admin/login/?next=")

EXAMPLES = {"int": "1", "uuid": "00000000-0000-0000-0000-000000000000"}


def example_addresses(patterns=None, prefix="/"):
    """Yield a working example of every address on the site."""
    for item in get_resolver().url_patterns if patterns is None else patterns:
        if isinstance(item.pattern, RoutePattern):
            # "<uuid:id>/" becomes "00000000-.../", and "<name>/" becomes "x/".
            part = re.sub(r"<(?:(\w+):)?\w+>", lambda m: EXAMPLES.get(m[1], "x"), str(item.pattern))
        else:
            # "^(?P<app>auth|other)/$" becomes "auth/", and "(?P<url>.*)$" becomes "x".
            part = re.sub(
                r"\(\?P<\w+>(\w*)[^)]*\)", lambda m: m[1] or "x", str(item.pattern)
            ).strip("^$")
        if isinstance(item, URLResolver):
            yield from example_addresses(item.url_patterns, prefix + part)
        else:
            address = prefix + part
            # If this fails, teach this function about the new kind of address.
            assert resolve(address).func == item.callback, f"Bad example for {item}: {address}"
            yield address


def is_private(reply):
    return reply.status_code in (401, 403) or (
        reply.status_code == 302 and reply["Location"].startswith(SIGN_IN)
    )


def public_addresses(client):
    return {
        address
        for address in example_addresses()
        if not (is_private(client.get(address)) and is_private(client.post(address)))
    }


@pytest.fixture(autouse=True)
def no_provider(settings):
    settings.OIDC_CLIENT_ID = ""  # So opening /sign-in/ doesn't use the network


def test_only_approved_pages_are_public(client):
    assert public_addresses(client) == PUBLIC


def test_admin_login_only_redirects(client):
    for reply in (client.get("/admin/login/"), client.post("/admin/login/")):
        assert reply["Location"] == "/sign-in/?next=/admin/"


def test_the_check_covers_the_admin(client):
    addresses = set(example_addresses())
    assert "/admin/" in addresses
    assert len(addresses) > len(PUBLIC) + 5


def test_the_check_notices_a_new_public_page(client, settings):
    def page(request, **kwargs):
        return HttpResponse("hello")

    @login_not_required
    def leak(request, **kwargs):
        return HttpResponse("hello")

    settings.ROOT_URLCONF = (
        path("", include("accounts.urls")),
        path("books/<uuid:id>/", page),
        path("books/<uuid:id>/leak/", leak),
    )
    leaked = public_addresses(client) - PUBLIC
    assert leaked == {"/books/00000000-0000-0000-0000-000000000000/leak/"}
