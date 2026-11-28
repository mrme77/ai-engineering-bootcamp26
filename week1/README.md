# Week 1

The current Week 1 application remains at the repository root: `main.py`,
`credentials.py`, `requirements.txt`, and `tests/`. See
[the handoff](../docs/handoff.md) for local setup and previous verification.

## Submission checklist

Status updated on 2026-11-28 from the user's deployment confirmations. The agent
has not independently called the paid live endpoint or checked account settings.

- [x] Repository setup: the user created their own repository instead of forking
  the official starter. This is an intentional departure from the assignment.
- [x] Implement local FastAPI `/health` and `/ask` endpoints. The handoff records
  a successful local model call.
- [x] Ignore `.env` and local `.env` variants. Only `.env.example` is tracked.
- [x] Provider decision: the user chose to retain OpenRouter on 2026-11-26.
  `.env` loading is supported; the documented local setup uses macOS Keychain.
- [x] Return `answer`, `tokens_used`, and `cost_usd` from `/ask`, retaining `model`.
  Usage and cost come from OpenRouter's response and are validated.
- [x] Deploy to Render with `OPENAI_API_KEY` in its environment and verify a
  public HTTPS endpoint. The user confirmed `/health` succeeds and the UI works.
- [ ] Capture a successful live `/ask` curl response with all required fields.
- [x] Build a neon green Streamlit UI that calls `/ask` and displays usage and cost.
- [x] Deploy the Streamlit UI as a second Render service. The user confirmed it
  works after correcting the backend's key variable to `OPENAI_API_KEY`.
- [ ] Capture a successful real-provider UI screenshot for submission.
- [ ] Verify auto-recharge is off and configure a $5 to $10 budget with an alert
  in the provider account.
- [ ] Submit the live URL privately in Maven. Do not put the deployment URL in
  this repository, public posts, or public screenshots.

## Optional work

- Add `force_bad` to demonstrate output validation.
- Explain the model choice and per-call cost.
- Project setup and API documentation are now in the root README.
- Prepare a LinkedIn post with screenshots only, excluding secrets and the live URL.

When asking for debugging help, include the full error after removing credentials
and other private values.
