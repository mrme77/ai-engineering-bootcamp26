# Render deployment

Authentication now requires additional private configuration before redeploying:
the shared `ASK_API_TOKEN` on both services, `COHORT_ALLOWED_EMAILS` on Streamlit,
and its Google OIDC secret file. Follow [the cohort auth guide](cohort-auth.md).
The steps below also document the original unauthenticated deployment.

On 2026-11-28, the user confirmed PR #3 was merged, the backend redeployed with
one worker, and the separate Streamlit service works. The backend's initial
missing-key error was resolved by renaming `OPENROUTER_API_KEY` to
`OPENAI_API_KEY` and redeploying. The UI uses `ASK_API_URL` and needs no provider
key. URLs and secret values are not recorded here. The instructions below are
the reproducible setup; submission screenshots and live curl proof remain pending.

The root `render.yaml` defines two Python Web Services on the Free compute plan.
Both use `main` and `.python-version` to select Python 3.14. Automatic deployments
are disabled; deploy reviewed changes manually. No database or disk is configured.

| Service | Purpose | Environment variable |
| --- | --- | --- |
| `bootcamp-study-api` | FastAPI `/health` and `/ask` | `OPENAI_API_KEY`: the OpenRouter key |
| `bootcamp-study-ui` | Streamlit question form | `ASK_API_URL`: the backend's actual HTTPS base URL |

Both bind to `0.0.0.0` and Render's `PORT`. API health checks use `/health`; UI
health checks use `/_stcore/health`. Health checks do not make model requests.

Secrets and deployment URLs are entered in Render, not committed to Git.
`sync: false` prompts for each variable during initial Blueprint creation.
For existing services, configure the variables in their Environment settings.

## Optional agent connection

The user can deploy directly in Render's Dashboard without connecting the agent.
To enable agent-managed deployment, install the Render plugin and complete its browser-based OAuth approval.
Verify the connection by listing workspaces. If multiple workspaces are returned,
choose the intended workspace before creating services. OAuth may need renewed
approval when it expires. Do not paste Render credentials into chat.

The plugin owns its connection and skills. Do not also add a manual MCP entry or
install duplicate skills. See [Render's agent setup](https://render.com/agents.md)
and [desktop setup](https://render.com/agents/codex-desktop.md).

## Deploy and verify

1. Review and merge the deployment configuration through a pull request.
2. Connect the GitHub repository in Render. Private repositories are supported.
3. Check for existing services before applying the Blueprint, avoiding duplicates.
   Confirm the selected workspace and Free plan on both services.
4. Configure the API's `OPENAI_API_KEY` privately in Render with the OpenRouter key.
5. Deploy the API and verify `/health` returns HTTP 200 with `{"status":"ok"}`.
6. Set the UI's `ASK_API_URL` to the actual API HTTPS base URL, without `/ask`.
   Deploy the UI and verify its health endpoint.
7. After checking wallet settings, send one live `/ask` request and confirm
   `answer`, `tokens_used`, and `cost_usd`. Capture the curl proof privately.
8. Submit a UI question and capture its answer and usage. This is another paid
   model request. Submit the deployment URL privately in Maven.

Free services sleep after inactivity, and waking can take about a minute.
Wake the backend via `/health` before the demo so its cold start does not exhaust
the UI's 45-second request timeout. Two active services share the workspace's
free instance-hour allowance. OpenRouter charges are separate from hosting.

Keep deployed URLs out of public repository documentation and screenshots.

## Deploy the usage limits

The user reported the manually deployed backend's `/health` returns `status: ok`.
This does not verify that the new usage limits are live. After reviewing and
merging these changes, manually redeploy the backend's latest `main` commit.
Use this backend start command in Render's Settings:

```bash
python -m uvicorn main:app --host 0.0.0.0 --port $PORT --workers 1
```

Keep one backend instance. The in-memory limiter resets on restart and is not
shared between workers or instances. It accepts five model calls per rolling
minute, one at a time. Question length is capped at 2,000 characters and each
completion at 500 output tokens. Direct callers and the UI share this quota.
No Streamlit password or backend access token has been added.

Redeploy Streamlit too, so its input limit, help text, and rate-limit error messages
match the backend. `/health` can be checked without cost; live question requests
still incur OpenRouter charges.

References: [Web Services](https://render.com/docs/web-services),
[Blueprint specification](https://render.com/docs/blueprint-spec),
[Free tier](https://render.com/docs/free).
