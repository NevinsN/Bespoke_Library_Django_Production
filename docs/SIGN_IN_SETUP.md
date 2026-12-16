# Setting up sign-in

People sign in with Google or Microsoft. Auth0 sits in between, so this site never handles a password. These steps set it up for your own computer. The site runs without them, but nobody can sign in.

Dashboards change, so a button may have a slightly different name. Checked against the providers' docs on 2026-12-11, except where a step says otherwise.

**Keep secrets out of the repo.** A client secret goes in only two places: Auth0's dashboard, or your own `.env` file, which Git ignores. Don't paste one into a chat, an issue or a commit.

## 1. Create the Auth0 application

1. Sign up at [auth0.com](https://auth0.com/). The free plan needs no credit card. The tenant name you pick appears in the sign-in address, so don't use anything private.
2. Go to **Applications > Applications > Create Application**. Name it `Bespoke Library (development)` and choose **Regular Web Application**.
3. On its **Settings** tab, fill in these two boxes and save:

   | Box | Value |
   |---|---|
   | Allowed Callback URLs | `http://localhost:8000/sign-in/callback/` |
   | Allowed Logout URLs | `http://localhost:8000/` |

   They must match exactly, including the final `/`.

## 2. Add Google

1. In the [Google Cloud console](https://console.cloud.google.com/), create a project, then open **Google Auth Platform**. Set it up with the user type **External**, and add `auth0.com` as an authorized domain.
2. Go to **Clients > New Client** and choose **Web application**. `YOUR_DOMAIN` is the **Domain** on your Auth0 application's Settings tab.

   | Box | Value |
   |---|---|
   | Authorized JavaScript origins | `https://YOUR_DOMAIN` |
   | Authorized redirect URIs | `https://YOUR_DOMAIN/login/callback` |

3. In Auth0, go to **Authentication > Social > Create Connection > Google / Gmail**. Enter Google's client ID and secret. Check for a space at the start or end of each, because Google answers `invalid_client` if there is one. Leave every optional permission off.
4. Turn the connection on for `Bespoke Library (development)`.

If Google says the app is in testing, add your own Google account as a test user.

## 3. Turn off passwords

Open your Auth0 application's **Connections** tab. Turn **off** `Username-Password-Authentication`, and leave only the social connections on.

## 4. Fill in `.env`

Copy these from the Auth0 application's Settings tab into `.env`:

| Setting | Value |
|---|---|
| `OIDC_ISSUER` | `https://YOUR_DOMAIN/` |
| `OIDC_CLIENT_ID` | Client ID |
| `OIDC_CLIENT_SECRET` | Client Secret |

Restart `runserver`, open <http://localhost:8000> and choose **Sign in**. Use `localhost`, not `127.0.0.1`, because the address has to match the one in Auth0. Auth0 may show an extra confirmation page for `localhost`; that's expected.

After choosing a username, make yourself an admin and author:

```
uv run python manage.py set_role <username> --admin --author
```

## 5. Add Microsoft

Microsoft asks for an Azure account with an active subscription to register an app. The same account is needed later for hosting, so this step can wait until then.

1. In the [Entra admin center](https://entra.microsoft.com/), go to **Entra ID > App registrations > New registration**.
2. For the supported account types, choose **Any Entra ID Tenant + Personal Microsoft accounts**.
3. Add a **Web** redirect URI: `https://YOUR_DOMAIN/login/callback`.
4. Create a client secret under **Certificates & secrets**. Copy its **Value**, not its Secret ID. It expires, so put the date in your calendar: Microsoft sign-in stops working that day.
5. In Auth0, go to **Authentication > Social > Create Connection > Microsoft Account**. Enter the Application (client) ID and the secret's value, then turn the connection on for your application.

Steps 3 to 5 weren't confirmed in the docs. Compare them with the setup guide Auth0 shows on that page.

## 6. Always ask which account

Without this, signing out and choosing Google or Microsoft again signs straight back in to the last account. `scripts/auth0_select_account.py` makes both connections show their account picker (it sets `prompt=select_account` on `google-oauth2` and `windowslive`). Run it once per tenant:

1. In Auth0, go to **Applications > APIs > Auth0 Management API > API Explorer** and copy the token. It has full access to the tenant, so never paste it anywhere else.
2. From the repo folder, run `python scripts/auth0_select_account.py YOUR_AUTH0_DOMAIN` and paste the token at the hidden prompt. Both connections should print `{"prompt": {"value": "select_account"}}`.
3. Sign out and in with each provider; each should show "Choose an account".
4. Delete the **API Explorer Application** from Auth0's Applications list.

Run it again if a connection is recreated, or if its settings are changed in a way that clears the upstream parameters.

## Before the live site

- Create a second Auth0 application, `Bespoke Library (production)`, with the live addresses. Never reuse the development one. Auth0's free plan has one tenant, so both applications live in it. Check the tenant name in the dashboard's top-left corner first: if you're signed in to Auth0 with a different email, you'll be in a different tenant, and Google answers `redirect_uri_mismatch` because its Authorized redirect URI names the other tenant.
- In the Azure portal, changing a **secret** (such as `oidc-client-secret`) doesn't create a new revision, so the running app keeps the old value. Restart the active revision (Application > Revisions and replicas > Restart) after any secret change. Changing environment variables does create a new revision. A stale or wrong client secret shows "That sign-in was cancelled, or took too long." after Google.
- **Decide on an Auth0 custom domain before real people sign up.** It changes `OIDC_ISSUER`, and each person's login is stored against that address, so changing it later would make everyone look new.

## The custom domains (done 2026-12-16)

The live site is `https://bespoke.nicholasnevins.com`, and Auth0 answers at `https://login.bespoke.nicholasnevins.com`. Both have CNAME records in Cloudflare, set to **DNS only**: with the proxy on, neither Azure nor Auth0 can issue its certificate.

- **The site:** the Container App's Custom domains page, with a managed certificate (free). Azure also asks for a TXT record, `asuid.bespoke`. The certificate stayed on Pending for over 25 minutes before it was issued; it needs the app awake, so open the site first.
- **Auth0:** Settings > Custom Domains, with Auth0-managed certificates. It asks for a card to verify you, but doesn't charge.
- **The production application** lists `https://bespoke.nicholasnevins.com/sign-in/callback/` and `https://bespoke.nicholasnevins.com/` as its callback and logout addresses.
- **Google and Microsoft** use the custom domain: origin `https://login.bespoke.nicholasnevins.com` and redirect `https://login.bespoke.nicholasnevins.com/login/callback`. Google also lists `nicholasnevins.com` as an authorized domain.
- **Azure:** `OIDC_ISSUER` is `https://login.bespoke.nicholasnevins.com/`, and the new address is in `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS`.
- The development application still uses the tenant's own Auth0 address. That's fine: it only signs in to `localhost`.
