"""Signing in and out.

1. ``sign_in`` sends the browser to the login provider.
2. The provider sends it back to ``sign_in_callback`` with a one-time code, which
   Django exchanges directly with the provider. No token reaches the browser.
3. Someone we know is signed in. Someone new goes to ``choose_username`` first,
   and only then is their account created.
"""

import logging
import time
from urllib.parse import urlencode

from authlib.common.errors import AuthlibBaseError
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_not_required
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from joserfc.errors import JoseError
from requests import RequestException

from .forms import UsernameForm
from .models import Identity
from .oidc import get_provider, is_configured

logger = logging.getLogger(__name__)

# Session keys. Sessions are stored in our database; the browser only holds an ID.
NEXT = "sign_in_next"
PENDING = "sign_in_pending"
PROVIDER_SESSION = "provider_session"

# How long a new person has to choose a username before signing in again.
PENDING_SECONDS = 60 * 60


@login_not_required
@never_cache
@require_GET
def home(request):
    return render(request, "home.html")


@login_not_required
@never_cache
@require_GET
def sign_in(request):
    next_url = _safe_next(request, request.GET.get("next", ""))
    if request.user.is_authenticated:
        return redirect(next_url)
    if not is_configured():
        return _sign_in_failed(request, "Sign-in isn't set up on this copy of the site yet.", 503)

    callback = request.build_absolute_uri(reverse("sign_in_callback"))
    try:
        response = get_provider().authorize_redirect(request, callback)
    except (AuthlibBaseError, RequestException) as error:
        logger.warning("Couldn't reach the login provider: %s", type(error).__name__)
        return _sign_in_failed(request, "The sign-in service isn't answering.", 503)
    request.session[NEXT] = next_url
    return response


@login_not_required
@never_cache
@require_GET
def sign_in_callback(request):
    if not is_configured():
        return redirect("sign_in")
    try:
        claims = get_provider().authorize_access_token(request).get("userinfo") or {}
    except (AuthlibBaseError, JoseError, RequestException) as error:
        # Only the kind of error: its text could include a token or an ID.
        logger.warning("Sign-in failed: %s", type(error).__name__)
        return _sign_in_failed(request, "That sign-in was cancelled, or took too long.", 400)

    issuer, subject = claims.get("iss"), claims.get("sub")
    if not issuer or not subject:
        logger.warning("Sign-in failed: the ID token had no issuer or subject")
        return _sign_in_failed(request, "The sign-in service sent an incomplete reply.", 400)

    next_url = _safe_next(request, request.session.get(NEXT, ""))
    # Start a clean session with a new ID, so nothing from before carries over.
    request.session.flush()
    # Auth0's ID for its own session. Sign-out uses it to end that session too.
    provider_session = claims.get("sid")

    identity = _find_identity(issuer, subject)
    if identity:
        return _finish(request, identity, next_url, provider_session)

    request.session[PENDING] = {
        "issuer": issuer,
        "subject": subject,
        "next": next_url,
        "provider_session": provider_session,
        "expires": time.time() + PENDING_SECONDS,
    }
    # Make this a browser-session cookie so closing the browser drops the pending sign-in.
    request.session.set_expiry(0)
    return redirect("choose_username")


@login_not_required
@never_cache
@require_http_methods(["GET", "POST"])
def choose_username(request):
    pending = request.session.get(PENDING)
    if not pending or pending["expires"] < time.time():
        if not request.user.is_authenticated and PENDING in request.session:
            request.session.flush()
        return redirect("home" if request.user.is_authenticated else "sign_in")

    form = UsernameForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        identity = _create_account(form, pending["issuer"], pending["subject"])
        if identity:
            del request.session[PENDING]
            return _finish(request, identity, pending["next"], pending["provider_session"])
        form.add_error("username", "That username is taken.")
    return render(request, "accounts/choose_username.html", {"form": form})


@login_not_required
@never_cache
@require_POST
def cancel_sign_in(request):
    """Discard a pending account setup and end the provider's session too."""
    pending = request.session.get(PENDING)
    if not pending:
        return redirect("home")
    provider_session = pending.get("provider_session")
    request.session.flush()
    if not is_configured():
        return redirect("home")
    return _end_provider_session(
        request,
        provider_session,
        "Sign-in was cancelled here, but the sign-in service didn't answer. "
        "On a shared computer, close the browser too.",
    )


@login_not_required
@never_cache
@require_POST
def sign_out(request):
    """End our session first, then the provider's."""
    provider_session = request.session.get(PROVIDER_SESSION)
    was_signed_in = request.user.is_authenticated
    logout(request)
    if not was_signed_in or not is_configured():
        return redirect("home")
    return _end_provider_session(
        request,
        provider_session,
        "You're signed out here, but the sign-in service didn't answer. "
        "On a shared computer, close the browser too.",
    )


def _safe_next(request, url):
    """Return url if it's on our own site, or the home page if it isn't."""
    if url_has_allowed_host_and_scheme(
        url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return url
    return reverse("home")


def _find_identity(issuer, subject):
    return Identity.objects.select_related("user").filter(issuer=issuer, subject=subject).first()


def _create_account(form, issuer, subject):
    """Create the user and identity together. Returns None if the username was just taken."""
    try:
        # atomic: if either can't be saved, neither is.
        with transaction.atomic():
            return Identity.objects.create(user=form.save(), issuer=issuer, subject=subject)
    except IntegrityError:
        # Submitting twice gets here too. Then the account already exists, so use it.
        return _find_identity(issuer, subject)


def _end_provider_session(request, provider_session, failure_message):
    params = {
        "client_id": settings.OIDC_CLIENT_ID,
        "post_logout_redirect_uri": request.build_absolute_uri(reverse("home")),
    }
    if provider_session:
        params["logout_hint"] = provider_session
    try:
        endpoint = get_provider().load_server_metadata()["end_session_endpoint"]
    # KeyError: the provider doesn't offer a sign-out address.
    except (AuthlibBaseError, RequestException, KeyError) as error:
        logger.warning("Couldn't sign out of the login provider: %s", type(error).__name__)
        messages.warning(request, failure_message)
        return redirect("home")
    return redirect(f"{endpoint}?{urlencode(params)}")


def _finish(request, identity, next_url, provider_session):
    identity.last_used = timezone.now()
    identity.save(update_fields=["last_used"])
    login(request, identity.user)
    # Restore normal session lifetime if this login came from a pending browser-only session.
    request.session.set_expiry(None)
    request.session[PROVIDER_SESSION] = provider_session
    return redirect(next_url)


def _sign_in_failed(request, reason, status):
    return render(request, "accounts/sign_in_failed.html", {"reason": reason}, status=status)
