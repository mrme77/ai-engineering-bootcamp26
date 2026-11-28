# Project Handoff

## Current State

### Cohort authentication work (pending rollout)

On `feat/cohort-google-auth`, Google sign-in now gates the Streamlit question form.
The signed-in identity must have a verified Google email on the comma-separated
`COHORT_ALLOWED_EMAILS` allowlist. Configuration and membership are checked on
every rerun; missing settings or an empty allowlist deny access. Users can sign out.
This work does not alter the cohort curriculum or implement progress persistence.

FastAPI `/ask` now requires `Authorization: Bearer` with the shared `ASK_API_TOKEN`.
The token must be at least 32 characters and is compared without ordinary string
equality. Missing server configuration returns 503; missing or wrong caller tokens
return 401 before provider credential lookup or quota use. `/health` stays public.
`ask_client.py` attaches this token on server-side calls; the OpenRouter key is
still backend-only. Existing request, concurrency, input, and output limits remain.

`requirements.txt` enables `streamlit[auth]`. Native Google OIDC settings live in
ignored local `.streamlit/secrets.toml` or Render's secret file
`streamlit-secrets.toml`, loaded from `/etc/secrets/streamlit-secrets.toml`.
The tracked `.streamlit/secrets.example.toml` is blank. New environment variable
names are documented in `.env.example`; no real credentials were inspected or set.

`docs/cohort-auth.md` covers Google client creation, audience/test users, exact
callback registration, cookie signing, Render variables, and rollout ordering.
Real Google OAuth and the live deployment have not been tested or changed.
The user approved committing this authentication work and opening a PR. Review,
Google credentials, private Render configuration, and redeployment of both services
are required before it protects the live app. Configure the shared token on both
services before rollout, then deploy the backend followed by Streamlit.
The dated deployment notes below describe the earlier unauthenticated release.

All 73 tests passed with mocked Google identities and provider calls. They cover
sign-in and sign-out controls, cohort rejection, missing configuration, membership
revocation on rerun, token failures before model work, and authenticated API calls.
The real browser-based Google OAuth flow remains a deployment check.

`main.py` exports a FastAPI app. `GET /health` returns `{"status":"ok"}`.
`POST /ask` accepts `{"question":"..."}`, calls OpenRouter once, and returns
`answer`, `model`, `tokens_used`, and `cost_usd`. Token count and USD cost are
validated from OpenRouter's `usage.total_tokens` and `usage.cost`; missing,
negative, or nonfinite accounting returns a safe 502. A call may still be charged
when its response fails validation.

`streamlit_app.py` provides a neon green question form, answers, and usage metrics.
It calls `/ask` through `ask_client.py`; shared contracts live in `api_models.py`.
`.streamlit/config.toml` contains the theme. Runtime dependencies are in
`requirements.txt`; test dependencies are in `requirements-dev.txt`.

The development machine runs macOS with Python 3.14.7 and Git 2.54.0.
Python 3.11 or newer is required. Git was initialized on 2026-11-22;
the initial implementation is on `feat/ask-endpoint` for pull-request review.
Contributor guidance lives in `AGENTS.md`.

### Live deployment status (2026-11-28)

The user confirmed PR #3 was merged and manually redeployed the FastAPI backend
from `main`. The supplied Render log showed the service Live with one worker.
They then deployed a separate Streamlit Web Service and confirmed the application
works after correcting the backend environment-variable name.

- Backend start command: `uvicorn main:app --host 0.0.0.0 --port $PORT --workers 1`.
- Streamlit start command: `python -m streamlit run streamlit_app.py --server.address 0.0.0.0 --server.port $PORT --server.headless true`.
- Backend secret: `OPENAI_API_KEY`, containing the dedicated OpenRouter key.
- Streamlit configuration: `ASK_API_URL`, containing the backend HTTPS base URL,
  without `/ask` or `/health`. No provider key is required on Streamlit.
- Initial UI failure: the backend variable was named `OPENROUTER_API_KEY`, but
  `credentials.py` reads `OPENAI_API_KEY`. Renaming it and redeploying resolved
  the missing-key error, as confirmed by the user.

The deployment uses Render's Dashboard, independently of the agent plugin.
Both web-service URLs are public; repository visibility does not restrict them.
No password or API access token is configured. The merged limits are five calls
per rolling minute across the app, one active call, 2,000 input characters, and
500 output tokens. Live enforcement has not been independently tested by the
agent. The limiter resets on process restart; keep one worker and backend instance.

Deployment success is user-reported; the agent has not made a paid live request.
Deployment URLs and secret values are deliberately excluded from these notes.
Submission screenshots, live curl proof, wallet settings, and private Maven
submission remain unconfirmed.

After PR #3 was merged, the local checkout switched to `main` and fast-forwarded
to the remote merge commit. The user granted a one-time exception to commit this
deployment documentation directly to `main`. Future AI changes still require a
feature branch and reviewed PR. Check Git again before starting the next task.

## Run Locally

From the project root:

```zsh
# First-time setup only, if .venv is absent:
python3 -m venv .venv

source .venv/bin/activate
python -m pip install -r requirements.txt
```

Keep the existing OpenRouter key in macOS Keychain under the generic-password
service `OPENAI_API_KEY`. It does not need to move into `.env`. Also configure
the separate backend token and local Google sign-in using `docs/cohort-auth.md`.
Then run:

```zsh
python -m uvicorn main:app --reload
```

Keep the server terminal open. Stop it with Ctrl+C. If port 8000 is already
in use, stop the previous server first. Alternatively use `--port 8001` and
change the URLs below. If macOS prompts for Keychain access when calling `/ask`,
allow the Python process to read this credential.

In another terminal:

```zsh
curl -i http://127.0.0.1:8000/health
curl -i http://127.0.0.1:8000/ask \
  -H "Authorization: Bearer ${ASK_API_TOKEN}" \
  -H 'Content-Type: application/json' \
  -d '{"question":"Say hello in one sentence."}'
```

Expected result: HTTP 200 and `{"status":"ok"}`. Interactive API documentation
is at <http://127.0.0.1:8000/docs>.

Start the UI from the repository root in another activated terminal:

```zsh
python -m streamlit run streamlit_app.py
```

Open <http://localhost:8501>. Set `ASK_API_URL` in the environment or root `.env`
to change the backend; its default is `http://127.0.0.1:8000`. Keep deployed URLs
private. The UI needs no provider credential and makes requests only on submission.

## Verification and Known Gaps

On 2026-11-26, all 40 pytest tests passed after adding accounting and the UI.
Browser checks at widths of 375, 768, and 1280 pixels found no horizontal overflow.
The UI subsequently switched to Streamlit's wide layout at the user's request.
Checks at 375, 768, 1280, and 1920 pixels confirmed that the question form expands
with the browser window without horizontal overflow.
The local question form was visually inspected; the success and error flows were
verified with Streamlit AppTest and mocked HTTP responses. No paid provider call
was made for this change. Render deployment and real-provider submission
screenshots remain outstanding. Local browser artifacts are ignored by Git.

On 2026-11-22, the health endpoint passed a live HTTP check. Direct ASGI checks
also confirmed `/health` returns 200 and an unknown route returns 404.
Seventeen pytest tests passed after adding Keychain support, using mocked provider calls and
dummy credentials. They cover health, success with one call, invalid questions,
missing credentials, provider failures/timeouts, empty answers, and credential
resolution (environment precedence, Keychain success/failure, and other platforms). Run:

```zsh
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

The user successfully tested `/ask` locally with the existing credential setup:
the response contained an answer and `"model":"gpt-4o-mini"`. The agent did not
inspect the real credential or make an additional paid model call.

The initial browser connection failed because the server was not running.
Starting Uvicorn resolved it. A running server is session state; verify it
again when resuming work.

## OpenRouter Configuration

The user confirmed that the macOS Keychain credential named `OPENAI_API_KEY`
contains an OpenRouter key. The current integration uses:

- Environment variable: `OPENAI_API_KEY`
- Base URL: `https://openrouter.ai/api/v1`
- Model: `openai/gpt-4o-mini` (replaces the earlier GPT-4.1 mini plan)

`python-dotenv` loads `.env` beside `main.py` at startup. Existing environment
variables take precedence. If no nonempty key is available, `credentials.py`
uses `/usr/bin/security` to read the macOS Keychain generic-password service
`OPENAI_API_KEY`, capturing output privately. Lookup failures return a safe
503 response. Other platforms require environment or `.env` configuration.
`.env.example` documents the variable with no value; `.gitignore` permits that
template while excluding `.env` secrets. Never print or commit the key.

SDK retries are disabled and the timeout is 30 seconds. Invalid questions return
422, missing credentials return 503, provider failures or empty answers return
502, and provider timeouts return 504. Upstream error details are not exposed.

## Next Work

### 5-Week RAG-Ready Study Curriculum & Concept Bank (2026-11-28)

Added a portfolio-ready, senior-engineer study resource aligned to the Pre-Seed
Bootcamp Study Assistant specification (`pre-session-check-in/pre-seed-questions.md`)
at a 10-hour/week pace:

- `docs/study-roadmap.md`: Master 5-week architecture roadmap, Demo Day acceptance
  traceability matrix, RAG-ready document conventions, and curated frontier-lab index.
- `curriculum/concepts.json`: Machine-readable concept bank defining the 3 core
  Milestone 1 concepts (`structured-outputs-and-context-engineering`,
  `rag-vs-model-training-and-structured-state`,
  `stateful-agent-loops-and-cross-session-memory`) plus the Week 4 capstone concept,
  complete with learning objectives, misconception tags, and paired diagnostic +
  returning-session transfer exercises.
- `week1/README.md` through `week4/README.md`: RAG-ready concept deep-dives with
  explicit metadata headers, Mermaid architecture diagrams, repo evolution blueprints,
  misconception traps, self-assessment quizzes/rubrics, 10-hour schedules, and
  Definition-of-Done checklists (preserving the existing Week 1 submission checklist).
- `week5/README.md`: Demo Day live acceptance runbook (Criteria #1–#5), senior-engineer
  trade-off defense Q&A, and a local ~30B LLM evaluation protocol tailored to an
  Apple M4 MacBook Pro (48 GB unified memory) covering quantization budgets, MLX /
  `llama.cpp` / Ollama runtimes, benchmark metrics, and a local data-flow privacy audit.

No runtime Python code was modified in this documentation pass. Next engineering step
is completing the 4 remaining Week 1 submission checklist items and upgrading `/ask`
to the Session 1 stepping stone on a reviewed feature branch.

### Usage limits (2026-11-28)

The user reported a successful `/health` check on their manually deployed Render
backend. The deployment URL is deliberately not recorded here. They prefer
Dashboard deployment and do not need to connect the Render plugin to do so.
Streamlit deployment and live `/ask` proof are not yet confirmed.

On `feat/request-limits`, the user approved five accepted model requests per
rolling minute across the app, one active call, a 2,000-character question maximum,
and a 500-output-token cap. `usage_limits.py` uses a lock, rolling timestamps,
and a context-managed slot that is released even on provider failure. HTTP 429
responses include `Retry-After`. Invalid inputs and health checks use no quota;
provider failures count toward quota. `api_models.py` validates question length,
and `main.py` sends `max_completion_tokens=500`. Streamlit limits text entry and
explains HTTP 429 errors.

All 48 tests passed, covering rolling-window boundaries, thread contention,
failure cleanup, provider call counts, oversized input, and safe UI errors.
No paid calls were made and the live service has not been modified by this work.
The limiter resets on restart and applies per process. Use one Uvicorn worker and
one backend instance; add a shared limiter before scaling. `render.yaml` now
makes the one-worker setting explicit. A dedicated OpenRouter key spending cap
is still needed to bound total spending over time.

No password or API access token was added. The user wants to understand backend
token authentication before deciding on it. On 2026-11-28, the user approved
committing the limits and pending Render configuration and opening a PR. Review,
merge, and Render redeployment are still required before the limits take effect.

### Render setup preparation (2026-11-27)

Read Render's agent setup and desktop integration instructions. The Render
plugin was found but its installation and OAuth connection were not yet
confirmed. No manual MCP configuration or duplicate skills were installed.
Setup remains unverified until the plugin can successfully list workspaces.

`render.yaml` now defines Free API and Streamlit Web Services, manual deployment
from `main`, health checks, and private environment-variable entry. The root
`.python-version` selects Python 3.14. `docs/render-deployment.md` records the
deployment plan, cold-start behavior, credential configuration, and live checks.
No Render services have been created or deployed by this change. Confirm existing
services and the intended workspace after connecting, then review the
configuration through a PR before deploying it. The user approved committing this
configuration together with the usage limits on 2026-11-28.

The Blueprint passed validation against Render's published JSON schema.
Gitleaks found no secrets in the Blueprint, and `git diff --check` passed.
No application code changed; the application test suite was not rerun for this
configuration-only preparation. See the current deployment status above for the
subsequent manual deployment and credential-name fix.

### Week 1 submission review (2026-11-26)

Folders `week1/` through `week5/` now hold weekly notes. The application remains
at the repository root so existing imports and run commands still apply.
`week1/README.md` tracks the supplied submission checklist; later weeks are
placeholders pending their requirements.

Repository inspection confirmed `.env` and `.env.local` are ignored, with only
`.env.example` tracked among `.env` files. No tracked Render configuration,
Streamlit UI, or live submission evidence was found during the initial review.
The user confirmed this is their own repository rather than a starter fork.
Render deployment, Maven submission, and wallet settings remain unverified. Tests were inspected
but not rerun during this review; no paid provider requests were made.

The user subsequently chose to retain OpenRouter. Usage/cost reporting and the
Streamlit UI are now implemented, with tests for malformed accounting, zero-cost
responses through the real SDK type, form submission, blank inputs, HTTP errors,
transport errors, and invalid backend responses. No real keys are used by tests.
Complete deployment and real-provider screenshot proof before pursuing the
broader study-assistant scope below.

The selected project is now a bootcamp study assistant, replacing the summer-house
reservation idea. The updated scope is in `pre-session-check-in/pre-seed-questions.md`.
The intended benefit is a connected curriculum, saved learning progress, and
targeted practice across sessions. Explanations and quizzes alone do not provide
enough distinction from a general chat interface. The first milestone covers three
bootcamp concepts: assess understanding, save results by concept, and recommend
one next exercise based on those results. A returning session must reuse the
saved history. Course-note references and review of recurring misconceptions are
part of the Demo Day goal.

The user also wants to explore a local LLM of approximately 30 billion parameters.
The model and runtime are undecided. Check hardware, memory, quantization, context
capacity, latency, and study-task quality before selecting them. Verify the full
data flow before making local-only privacy claims. Keep retrieval and saved
progress independent of the inference model.

These are planned capabilities; the current `/ask` implementation remains the
generic OpenRouter endpoint described above. First adapt it to explain a concept,
give an example, and ask one understanding-check question. Then implement the
assessment, persistence, and next-exercise milestone, add course-note grounding,
and evaluate local inference.

PRs #1 and #2 were previously merged; the user confirmed PR #3 was also merged.
The dated setup and usage-limit sections above record earlier stages; the live
deployment status at the top supersedes their outstanding deployment steps.
Update this handoff after material changes to setup, behavior, or verification.
