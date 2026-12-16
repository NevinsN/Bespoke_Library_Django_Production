"""Make Google and Microsoft always ask which account to use.

Auth0 adds ``prompt=select_account`` to every sign-in through these connections
(an "upstream parameter"). Without it, Google and Microsoft quietly reuse
whichever account the browser last signed in with.

Usage, from your own terminal:
    python scripts/auth0_select_account.py YOUR_AUTH0_DOMAIN

It asks for a Management API token without showing it, and prints only
connection names and their upstream parameters, never their settings,
which include each provider's client secret.
"""

import getpass
import json
import sys
import urllib.parse
import urllib.request

CONNECTIONS = ("google-oauth2", "windowslive")
UPSTREAM = {"prompt": {"value": "select_account"}}


def call(method, url, token, body=None):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(  # noqa: S310 - the address is always https, checked below
        url,
        data=data,
        method=method,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=20) as response:  # noqa: S310
        return json.load(response)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    domain = sys.argv[1].removeprefix("https://").strip("/")
    api = f"https://{domain}/api/v2/connections"
    token = getpass.getpass("Management API token (hidden): ").strip()

    for name in CONNECTIONS:
        found = call("GET", f"{api}?{urllib.parse.urlencode({'name': name})}", token)
        if len(found) != 1:
            print(f"{name}: not found, skipped")
            continue
        connection = found[0]
        # Auth0 replaces the whole options object on update, so send back
        # everything it has, with only upstream_params added.
        options = connection["options"]
        options["upstream_params"] = {**options.get("upstream_params", {}), **UPSTREAM}
        updated = call("PATCH", f"{api}/{connection['id']}", token, {"options": options})
        print(f"{name}: upstream_params = {json.dumps(updated['options'].get('upstream_params'))}")


if __name__ == "__main__":
    main()
