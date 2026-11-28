# Cohort authentication

Google sign-in identifies the learner. The UI separately checks the verified email
against `COHORT_ALLOWED_EMAILS` on every rerun before rendering the question form.
The Streamlit server then sends its private `ASK_API_TOKEN` to FastAPI. Direct
`/ask` calls without that token are rejected before credential lookup or model work.

`/health` remains public for Render health checks. Existing usage limits still
apply to authenticated calls. No learner accounts or progress database are added.
The backend token identifies the trusted UI server, not an individual learner.

## 1. Configure Google

In Google Cloud Console, select or create a project and open Google Auth Platform:

1. Configure the app branding and consent screen.
2. Configure the audience. While the app is in Testing, add your own Google email
   and each reviewer or cohort member as a test user.
3. Create an OAuth client with application type **Web application**.
4. Register the UI's exact HTTPS URL with `/oauth2callback` appended as an
   authorized redirect URI. This is the Streamlit service, not the backend.
5. For local development, also register `http://localhost:8501/oauth2callback`.
6. Store the client ID and client secret privately. Do not paste them into chat.

Google audience restrictions and the application's allowlist are separate checks.
Publishing the Google consent app does not grant membership in this cohort.

## 2. Configure Render privately

Generate two independent random values on your own machine, one for the backend
token and one for cookie signing. Run this command separately for each value:

```bash
python3 -c 'import secrets; print(secrets.token_urlsafe(32))'
```

Do not reuse your OpenRouter key for either value.

| Service | Setting | Value to enter privately |
| --- | --- | --- |
| Backend | `OPENAI_API_KEY` | Existing dedicated OpenRouter key |
| Backend | `ASK_API_TOKEN` | Random backend token, at least 32 characters |
| Streamlit | `ASK_API_URL` | Existing HTTPS backend base URL |
| Streamlit | `ASK_API_TOKEN` | Exactly the same backend token |
| Streamlit | `COHORT_ALLOWED_EMAILS` | Comma-separated approved Google emails, including your own |

On the Streamlit service, open **Environment > Secret Files** and add a file
named `streamlit-secrets.toml`. Copy the structure from
[the blank template](../.streamlit/secrets.example.toml), then fill in its values
privately in Render:

- `redirect_uri`: the exact Google-authorized UI callback URL.
- `cookie_secret`: the separate random cookie-signing value, at least 32 characters.
- `client_id` and `client_secret`: the Google OAuth client's credentials.
- `server_metadata_url`: retain the Google discovery URL from the template.

The project config reads this Render file at
`/etc/secrets/streamlit-secrets.toml`. Do not upload it to GitHub or set it on the
backend. Keep the real service URL out of the committed example.

## 3. Review, merge, and deploy

The current authentication work is on `feat/cohort-google-auth` and must go
through a reviewed PR. Configure both Render services before deploying the code.
Deploy the backend's latest merged commit, then the UI's latest merged commit.
Between these deploys, the old UI may temporarily receive 401 responses.

The app fails closed: missing or short server tokens, missing Google settings,
and an empty membership allowlist do not grant access. There is no bypass flag.
Leave Streamlit's CORS and XSRF protections enabled.

Confirm the following after rollout:

- Both services' health checks still pass without signing in.
- Signed-out visitors see Google sign-in and cannot submit questions.
- Your approved Google account can submit a question and see usage and cost.
- An unapproved account cannot reach the question form.
- A direct `/ask` request without the backend token returns 401 and makes no model call.
- Signing out returns to the login screen.

Live question checks incur provider charges. A health check or rejected request
does not. The real Google redirect and consent flow requires the private client
configuration and cannot be verified by mocked tests alone.

## Local setup and maintenance

Install `requirements-dev.txt`, which includes Streamlit's auth dependencies.
Put local Google settings in ignored `.streamlit/secrets.toml`, using the local
callback URL. Put `ASK_API_TOKEN` and `COHORT_ALLOWED_EMAILS` in ignored root
`.env` or the process environment; both local services must share the same token.

For authenticated curl checks, export `ASK_API_TOKEN` in that terminal and send
`Authorization: Bearer` with its value. Keep token values out of screenshots.
The interactive FastAPI docs also provide an Authorize control for Bearer access.

To revoke cohort access, remove the email and redeploy the UI. Rotating the backend
token requires updating and redeploying both services. Native Streamlit login
cookies can persist for 30 days; cohort membership is still checked per rerun.

References: [Streamlit authentication](https://docs.streamlit.io/develop/concepts/connections/authentication),
[Google setup](https://docs.streamlit.io/develop/tutorials/authentication/google),
[Render secret files](https://render.com/docs/configure-environment-variables#secret-files).
