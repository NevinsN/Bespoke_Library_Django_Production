"""The Content Security Policy: a list, sent with every page, of what the browser may load.

If someone ever got a script into a page, for example through a chapter or a
comment, the browser would refuse to run it.
"""

from urllib.parse import urlsplit

from django.utils.csp import CSP


def content_security_policy(login_provider=""):
    """login_provider is the Auth0 address, which sign-out has to reach."""
    form_targets = [CSP.SELF]
    if login_provider:
        # Browsers also apply form-action to where a form redirects. The sign-out
        # button posts to us, and we redirect to the provider.
        parts = urlsplit(login_provider)
        form_targets.append(f"{parts.scheme}://{parts.netloc}")

    return {
        "default-src": [CSP.SELF],
        # Only script files from our own site. Never add UNSAFE_INLINE here.
        "script-src": [CSP.SELF],
        # The nonce is a one-time code that lets Django's admin use one <style> block.
        "style-src": [CSP.SELF, CSP.NONCE],
        "form-action": form_targets,
        "frame-ancestors": [CSP.NONE],  # No site can show ours inside a frame
        "base-uri": [CSP.NONE],
        "object-src": [CSP.NONE],
    }
