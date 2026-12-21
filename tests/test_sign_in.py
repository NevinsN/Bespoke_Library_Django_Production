"""Signing in and out, against a pretend login provider.

Only the network is replaced. Authlib still does all its real checks.
"""

import base64
import hashlib
import json
import time
from urllib.parse import parse_qs, urlsplit

import pytest
import requests
from django.contrib.sessions.models import Session
from joserfc import jwt
from joserfc.jwk import RSAKey

from accounts.models import Identity, User
from accounts.oidc import get_provider

pytestmark = pytest.mark.django_db

ISSUER = "https://login.example.com/"
KEY = RSAKey.generate_key(2048, {"kid": "test-key"}, private=True)
OTHER_KEY = RSAKey.generate_key(2048, {"kid": "test-key"}, private=True)


class FakeProvider:
    """Answers the requests Django sends to Auth0."""

    def __init__(self):
        self.subject = "google|1"
        self.claims = {}  # Changes to the ID token, to make bad ones
        self.signing_key = KEY
        self.down = False
        self.asked = None

    def visit(self, location):
        """Stand in for the browser visiting the provider. Returns our callback address."""
        self.asked = {k: v[0] for k, v in parse_qs(urlsplit(location).query).items()}
        return f"/sign-in/callback/?code=one-time-code&state={self.asked['state']}"

    def send(self, session, request, **kwargs):
        if self.down:
            raise requests.ConnectionError
        path = urlsplit(request.url).path
        if path == "/.well-known/openid-configuration":
            return self.reply(
                {
                    "issuer": ISSUER,
                    "authorization_endpoint": ISSUER + "authorize",
                    "token_endpoint": ISSUER + "oauth/token",
                    "jwks_uri": ISSUER + "jwks",
                    "end_session_endpoint": ISSUER + "oidc/logout",
                    "id_token_signing_alg_values_supported": ["HS256", "RS256"],
                }
            )
        if path == "/jwks":
            return self.reply({"keys": [KEY.as_dict(private=False)]})
        assert path == "/oauth/token"
        return self.token(parse_qs(request.body))

    def token(self, form):
        # The PKCE check a real provider makes.
        digest = hashlib.sha256(form["code_verifier"][0].encode()).digest()
        assert (
            base64.urlsafe_b64encode(digest).rstrip(b"=").decode() == self.asked["code_challenge"]
        )
        now = int(time.time())
        claims = {
            "iss": ISSUER,
            "sub": self.subject,
            "aud": "test-client",
            "iat": now,
            "exp": now + 600,
            "nonce": self.asked["nonce"],
            "sid": "provider-session-1",
            **self.claims,
        }
        id_token = jwt.encode({"alg": "RS256", "kid": "test-key"}, claims, self.signing_key)
        return self.reply({"access_token": "a", "token_type": "Bearer", "id_token": id_token})

    @staticmethod
    def reply(data):
        response = requests.Response()
        response.status_code = 200
        response._content = json.dumps(data).encode()
        return response


@pytest.fixture
def provider(monkeypatch):
    fake = FakeProvider()
    monkeypatch.setattr(requests.Session, "send", lambda *a, **k: fake.send(*a, **k))
    get_provider.cache_clear()
    yield fake
    get_provider.cache_clear()


@pytest.fixture
def wren():
    user = User.objects.create_user("Wren")
    Identity.objects.create(user=user, issuer=ISSUER, subject="google|1")
    return user


def sign_in(client, provider, next_url="/"):
    """Go to the provider and back. Returns the reply to the callback."""
    start = client.get("/sign-in/", {"next": next_url})
    assert start.status_code == 302
    return client.get(provider.visit(start["Location"]))


def signed_in_as(client):
    return client.get("/").context["user"].username


def test_new_person_signs_in_chooses_a_username_and_lands_on_their_page(client, provider):
    reply = sign_in(client, provider, "/some/invite/?code=abc")
    assert reply["Location"] == "/sign-in/username/"
    assert User.objects.count() == 0  # No half-made accounts
    assert client.get("/sign-in/username/").status_code == 200

    reply = client.post("/sign-in/username/", {"username": "Wren"})
    assert reply["Location"] == "/some/invite/?code=abc"
    assert signed_in_as(client) == "Wren"
    identity = Identity.objects.get()
    assert (identity.issuer, identity.subject) == (ISSUER, "google|1")
    assert identity.user.username == "Wren"


def test_returning_person_goes_straight_to_their_page(client, provider, wren):
    before = wren.identities.get().last_used
    assert sign_in(client, provider, "/somewhere/")["Location"] == "/somewhere/"
    assert signed_in_as(client) == "Wren"
    assert wren.identities.get().last_used > before


def test_asks_for_an_id_only_and_uses_every_protection(client, provider, wren):
    sign_in(client, provider)
    assert provider.asked["scope"] == "openid"
    assert provider.asked["response_type"] == "code"
    assert provider.asked["code_challenge_method"] == "S256"
    assert provider.asked["state"] and provider.asked["nonce"]


@pytest.mark.parametrize(
    "bad", ["https://evil.example/", "//evil.example/", "/\\evil.example", "javascript:alert(1)"]
)
def test_only_returns_people_to_our_own_site(client, provider, wren, bad):
    assert sign_in(client, provider, bad)["Location"] == "/"
    # The same when they're already signed in.
    assert client.get("/sign-in/", {"next": bad})["Location"] == "/"


@pytest.mark.parametrize(
    "claims",
    [
        {"nonce": "wrong"},
        {"aud": "another-app"},
        {"iss": "https://evil.example/"},
        {"exp": 1},
        {"sub": ""},
    ],
    ids=["nonce", "audience", "issuer", "expired", "no-subject"],
)
def test_bad_id_tokens_are_refused(client, provider, wren, claims):
    provider.claims = claims
    assert sign_in(client, provider).status_code == 400
    assert signed_in_as(client) == ""


def test_id_token_signed_by_someone_else_is_refused(client, provider, wren):
    provider.signing_key = OTHER_KEY
    assert sign_in(client, provider).status_code == 400
    assert signed_in_as(client) == ""


def test_reply_this_browser_did_not_ask_for_is_refused(client, provider, wren):
    client.get("/sign-in/")
    assert client.get("/sign-in/callback/?code=x&state=made-up").status_code == 400
    assert client.get("/sign-in/callback/").status_code == 400
    assert signed_in_as(client) == ""


def test_a_reply_works_only_once(client, provider, wren):
    callback = provider.visit(client.get("/sign-in/")["Location"])
    assert client.get(callback).status_code == 302
    assert client.get(callback).status_code == 400


def test_cancelling_shows_a_page_without_the_providers_text(client, provider):
    reply = client.get("/sign-in/callback/?error=access_denied&error_description=Call+555-0100")
    assert reply.status_code == 400
    assert b"555-0100" not in reply.content


def test_provider_not_answering_shows_a_page(client, provider):
    provider.down = True
    assert client.get("/sign-in/").status_code == 503


def test_site_without_sign_in_settings_says_so(client, settings):
    settings.OIDC_CLIENT_SECRET = ""
    reply = client.get("/sign-in/")
    assert reply.status_code == 503
    assert b"set up" in reply.content


@pytest.mark.parametrize("username", ["admin", "SUPPORT", "wren", "WREN", "no", "has space"])
def test_unavailable_usernames_are_refused(client, provider, wren, username):
    provider.subject = "google|2"
    sign_in(client, provider)
    reply = client.post("/sign-in/username/", {"username": username})
    assert reply.status_code == 200
    assert reply.context["form"].errors
    assert User.objects.count() == 1


def test_username_page_needs_a_sign_in_first(client):
    assert client.get("/sign-in/username/")["Location"] == "/sign-in/"
    client.post("/sign-in/username/", {"username": "Wren"})
    assert User.objects.count() == 0


def test_username_page_expires(client, provider):
    sign_in(client, provider)
    session = client.session
    session["sign_in_pending"] = {**session["sign_in_pending"], "expires": time.time() - 1}
    session.save()
    reply = client.post("/sign-in/username/", {"username": "Wren"})
    assert reply["Location"] == "/sign-in/"
    assert "sign_in_pending" not in client.session
    assert User.objects.count() == 0


def test_pending_username_session_expires_at_browser_close(client, provider):
    reply = sign_in(client, provider)
    assert reply["Location"] == "/sign-in/username/"
    assert client.session.get_expire_at_browser_close() is True
    cookie = client.cookies["sessionid"]
    assert cookie["max-age"] == ""
    assert cookie["expires"] == ""

    # Completing sign-up restores the normal session lifetime.
    client.post("/sign-in/username/", {"username": "Wren"})
    assert client.session.get_expire_at_browser_close() is False
    assert int(client.cookies["sessionid"]["max-age"]) > 0


def test_cancel_sign_in_clears_pending_state_and_ends_provider_session(client, provider):
    sign_in(client, provider)
    page = client.get("/sign-in/username/")
    assert b'action="/sign-in/cancel/"' in page.content
    assert b"Cancel" in page.content

    reply = client.post("/sign-in/cancel/")
    url = urlsplit(reply["Location"])
    query = parse_qs(url.query)
    assert url.geturl().startswith(ISSUER + "oidc/logout?")
    assert query["client_id"] == ["test-client"]
    assert query["logout_hint"] == ["provider-session-1"]
    assert query["post_logout_redirect_uri"] == ["http://testserver/"]
    assert "sign_in_pending" not in client.session
    assert User.objects.count() == 0
    assert client.get("/sign-in/username/")["Location"] == "/sign-in/"


def test_cancel_sign_in_requires_post(client, provider):
    sign_in(client, provider)
    assert client.get("/sign-in/cancel/").status_code == 405
    assert "sign_in_pending" in client.session


def test_cancel_sign_in_still_clears_pending_state_if_provider_is_down(client, provider):
    sign_in(client, provider)
    # Clear cached provider metadata so cancel has to reach the provider again.
    get_provider.cache_clear()
    provider.down = True
    reply = client.post("/sign-in/cancel/", follow=True)
    assert b"cancelled here" in reply.content
    assert "sign_in_pending" not in client.session
    assert User.objects.count() == 0


def test_cancel_sign_in_does_not_sign_out_an_existing_user(client, provider, wren):
    sign_in(client, provider)
    reply = client.post("/sign-in/cancel/")
    assert reply["Location"] == "/"
    assert signed_in_as(client) == "Wren"


def test_no_token_is_kept_anywhere(client, provider, wren):
    sign_in(client, provider)
    for session in Session.objects.all():
        data = json.dumps(session.get_decoded())
        assert "eyJ" not in data  # How every ID token starts
        assert "access_token" not in data
    assert all("eyJ" not in cookie.value for cookie in client.cookies.values())


def test_session_id_changes_at_sign_in(client, provider, wren):
    client.get("/sign-in/")
    before = client.session.session_key
    sign_in(client, provider)
    assert client.session.session_key != before


def test_sign_out_ends_both_sessions(client, provider, wren):
    sign_in(client, provider)
    reply = client.post("/sign-out/")
    url = urlsplit(reply["Location"])
    query = parse_qs(url.query)
    assert url.geturl().startswith(ISSUER + "oidc/logout?")
    assert query["client_id"] == ["test-client"]
    assert query["logout_hint"] == ["provider-session-1"]
    assert query["post_logout_redirect_uri"] == ["http://testserver/"]
    assert "id_token_hint" not in query
    assert "state" not in query  # It would end up in the home page's address
    assert signed_in_as(client) == ""


def test_opening_a_link_cannot_sign_you_out(client, provider, wren):
    sign_in(client, provider)
    assert client.get("/sign-out/").status_code == 405
    assert signed_in_as(client) == "Wren"


def test_sign_out_still_works_here_if_the_provider_is_down(client, provider, wren):
    client.force_login(wren)
    provider.down = True
    reply = client.post("/sign-out/", follow=True)
    assert b"signed out here" in reply.content
    assert signed_in_as(client) == ""
