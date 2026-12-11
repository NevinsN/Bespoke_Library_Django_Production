"""Our connection to the login provider (Auth0), using OpenID Connect.

Authlib does the security-critical work. It creates and checks:
- ``state``: the reply belongs to a sign-in this browser started
- ``nonce``: the reply was made for this sign-in and isn't a replay
- PKCE: a stolen one-time code is useless without a secret kept in our session
- the ID token's signature, issuer, audience and expiry
"""

from functools import cache

from authlib.integrations.django_client import OAuth
from django.conf import settings


def is_configured():
    return bool(settings.OIDC_ISSUER and settings.OIDC_CLIENT_ID and settings.OIDC_CLIENT_SECRET)


@cache
def get_provider():
    return OAuth().register(
        "login",
        client_id=settings.OIDC_CLIENT_ID,
        client_secret=settings.OIDC_CLIENT_SECRET,
        server_metadata_url=settings.OIDC_ISSUER.rstrip("/") + "/.well-known/openid-configuration",
        client_kwargs={
            # Only "openid": we need an ID for the person, not a name or email.
            "scope": "openid",
            "code_challenge_method": "S256",
            "default_timeout": 10,
        },
    )
