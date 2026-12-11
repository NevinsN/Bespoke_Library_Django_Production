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

## Before the live site

- Create a second Auth0 application, `Bespoke Library (production)`, with the live addresses. Never reuse the development one. Auth0's free plan has one tenant, so both applications live in it.
- **Decide on an Auth0 custom domain before real people sign up.** It changes `OIDC_ISSUER`, and each person's login is stored against that address, so changing it later would make everyone look new.
