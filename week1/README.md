# Week 1: Engineer Against a Model (APIs, Structured Outputs, Cost & Context)

> **RAG Metadata**
> | Field | Value |
> | --- | --- |
> | `concept_id` | `structured-outputs-and-context-engineering` |
> | `week` | `1` |
> | `milestone_group` | `milestone_1_core` |
> | `repo_baseline` | `main.py`, `api_models.py`, `usage_limits.py`, `credentials.py`, `ask_client.py`, `streamlit_app.py` |
> | `demo_day_criteria` | `#1` (Assessment schema), `#2` (Honest uncertainty & no fabricated notes), `#3` (Recommendation schema) |

The current Week 1 v0 application remains at the repository root: `main.py`, `api_models.py`, `usage_limits.py`, `credentials.py`, `ask_client.py`, `streamlit_app.py`, `requirements.txt`, and `tests/`. See [the handoff](../docs/handoff.md) for local setup and deployment verification, and [the master roadmap](../docs/study-roadmap.md) for the 5-week arc.

---

## 1. Current Repo Status & Week 1 Submission Checklist

Status updated on 2026-11-28 from deployment confirmations. The agent has not independently called the paid live endpoint or checked account settings.

- [x] Repository setup: own repository created rather than forking the starter (intentional departure).
- [x] Implement local FastAPI `/health` and `/ask` endpoints (`docs/handoff.md` records a successful local model call).
- [x] Ignore `.env` and local `.env` variants; only `.env.example` is tracked.
- [x] Provider decision: retained OpenRouter (`https://openrouter.ai/api/v1`, model `openai/gpt-4o-mini`); `.env` and macOS Keychain (`OPENAI_API_KEY`) supported.
- [x] Return `answer`, `tokens_used`, and `cost_usd` from `/ask`, retaining `model`. Usage and cost come from OpenRouter's response and are strictly validated.
- [x] Deploy to Render with `OPENAI_API_KEY` in its environment and verify a public HTTPS endpoint (`/health` succeeds and UI works).
- [ ] **Remaining:** Capture a successful live `/ask` `curl` response with all required fields.
- [x] Build a neon green Streamlit UI (`streamlit_app.py`) calling `/ask` over HTTP and displaying usage and cost.
- [x] Deploy the Streamlit UI as a second Render service (`ASK_API_URL`).
- [ ] **Remaining:** Capture a successful real-provider UI screenshot for submission.
- [ ] **Remaining:** Verify auto-recharge is off and configure a \$5 to \$10 budget with an alert in the OpenRouter account.
- [ ] **Remaining:** Submit the live URL privately in Maven (never commit the live URL or put it in public posts/screenshots).

### Optional Week 1 Extensions
- Add a `force_bad` flag to demonstrate output validation and safe HTTP 502 handling.
- Document model choice (`openai/gpt-4o-mini`) and per-call cost breakdown.
- Prepare a LinkedIn post with screenshots only, excluding secrets and the live URL.

---

## 2. 10-Hour Weekly Pacing Schedule (Picking Up From Live v0)

Your v0 service is already deployed with 48 passing mocked tests. Spend Week 1's 10 hours closing the 4 remaining admin/proof items and evolving `/ask` into the **Session 1 Study Assistant stepping stone**:

| Block | Hours | Focus | Concrete Deliverable |
| --- | --- | --- | --- |
| **Session A** | 1.5 h | Close v0 Submission Proof | Run 1 live `/ask` `curl`, capture real-provider Streamlit screenshot, verify OpenRouter spend cap / auto-recharge off, submit URL privately in Maven. |
| **Session B** | 2.5 h | Frontier Lab Deep Study | Read OpenAI Text Generation + Structured Outputs docs and Anthropic Context Engineering + Tool Use docs; annotate failure modes. |
| **Session C** | 3.0 h | Upgrade `/ask` to Session 1 Stepping Stone | Add system prompt + Pydantic structured output schema (`explanation`, `practical_example`, `check_question`, `uncertainty_note`, `grounded_in_course_notes=False`). |
| **Session D** | 2.0 h | Define Milestone 1 Domain Schemas + Tests | Add Pydantic contracts for `AssessmentResult`, `MisconceptionTag`, and `NextExerciseRecommendation`; add mocked pytest coverage for invalid/malformed outputs and `force_bad`. |
| **Session E** | 1.0 h | Self-Assessment & PR Review | Complete Section 6 quiz cold (closed-book), grade against rubrics, update `docs/handoff.md`, open feature branch PR. |

---

## 3. Core Concept Guide: Structured Outputs, Schema Validation & Context Engineering

### Learning Objectives

- **LO-1.1:** Distinguish constrained JSON Schema decoding from prompt-only JSON formatting and enforce runtime invariants with Pydantic.
- **LO-1.2:** Separate schema validity from semantic truthfulness and enforce strict course-note grounding rules.
- **LO-1.3:** Design system prompts and context payloads that respect finite attention budgets and prevent context rot.
- **LO-1.4:** Control LLM cost and tail latency using token budgets, zero-retry fail-fast boundaries, and provider-reported usage accounting.

### Core Mechanics & Mental Models

#### 1. Three Distinct Layers of Output Reliability

Senior AI engineers never collapse formatting, type safety, and factual truth into a single check:

| Layer | Mechanism | What It Guarantees | What It Does **Not** Guarantee |
| --- | --- | --- | --- |
| **1. Constrained Decoding** | Provider-side JSON Schema / CFG token masking (`response_format` with `strict: true`) | Syntactically valid JSON matching required keys, enums, and primitive types | Domain invariants (e.g., `cost >= 0`, non-finite floats, valid `concept_id` foreign keys) |
| **2. Runtime Boundary Validation** | Application-side Pydantic (`BaseModel`, `strict=True`, `allow_inf_nan=False`, custom `@field_validator`) | Type-safe Python objects, range bounds, whitespace stripping, fail-closed HTTP 502 on drift | Factual accuracy or true grounding in source notes |
| **3. Semantic & Grounding Invariants** | Application cross-checks + evals (e.g., rejecting citations when `notes_provided=False`) | Claims correspond to real retrieved evidence; abstention when evidence is missing | Coverage of unseen edge cases without ongoing error analysis |

Notice how your existing [`api_models.py`](../api_models.py) already models Layer 2 cleanly: `ProviderUsage` uses `Field(strict=True, ge=0, allow_inf_nan=False)` so missing, negative, `NaN`, or string-coerced OpenRouter accounting fails closed with HTTP 502 in [`main.py`](../main.py).

#### 2. Constrained Decoding Traps & Schema Design for Honesty

When you enforce a strict JSON Schema, the decoder **masks out all tokens that would violate the schema**. This creates a subtle failure mode: **forced hallucination**.

- **Bad schema:** `course_note_citation: str` (required, non-empty). If no notes were passed, the decoder *must* emit characters to satisfy the schema—forcing the model to invent a plausible-sounding citation.
- **Good schema:** Pair an explicit grounding flag (`grounded_in_course_notes: bool`) with nullable/empty evidence fields (`citations: list[str] = Field(default_factory=list)`) and an optional `uncertainty_note: str | None`. Better yet, in Week 1—before RAG exists—validate in Python that `grounded_in_course_notes` is `False` and `citations` is empty whenever no notes were supplied in the request.

#### 3. Context Engineering & The Finite Attention Budget

Modern models expose 128k–1M+ token windows, yet empirical retrieval and instruction-following accuracy degrades as irrelevant tokens accumulate—a phenomenon Anthropic calls **context rot**.

Treat the context window as a **scarce working-memory register**, not a dumping ground:
- **System / Developer Role:** High-signal, minimal invariants (role, pedagogical structure, strict honesty/grounding rules). Avoid contradictory or redundant formatting prose once Structured Outputs enforce JSON shape.
- **Dynamic Context Payload:** Only the minimum relevant context for the current turn (e.g., current concept objective or top-$k$ reranked note chunks in Week 2—never raw multi-turn dumps).
- **Tool & Schema Overhead:** Every tool definition and verbose field description consumes input tokens on *every* turn and competes for attention. Keep schema descriptions concise and unambiguous.

#### 4. Token Economics, Latency & Failure Boundaries

LLM service latency breaks into two components:
- **TTFT (Time to First Token):** Dominated by prefill compute over input tokens (`system + context + user`). Bloated context directly inflates TTFT and input spend.
- **TPOT (Time Per Output Token):** Autoregressive decode cost; output tokens are typically 3x–5x more expensive than input tokens and dominate total wall-clock latency.

Your v0 baseline in [`usage_limits.py`](../usage_limits.py) and [`main.py`](../main.py) enforces four sound production guardrails:
1. `MAX_QUESTION_CHARACTERS = 2_000` (bounds input prefill).
2. `MAX_OUTPUT_TOKENS = 500` via `max_completion_tokens=500` (bounds decode cost and latency).
3. `max_retries=0` and `timeout=30.0` (prevents hidden retry amplification on paid APIs).
4. Rolling rate + concurrency cap (`5 calls / 60s`, `1 active call`) where failed upstream calls still consume quota because OpenRouter may still bill them.

### Architecture Diagram: Week 1 Request & Validation Boundary

```mermaid
sequenceDiagram
    participant UI as "Streamlit UI (streamlit_app.py)"
    participant API as "FastAPI /ask (main.py)"
    participant Lim as "ModelRequestLimiter (usage_limits.py)"
    participant LLM as "OpenRouter (openai/gpt-4o-mini)"
    participant Val as "Pydantic & Domain Guards (api_models.py)"

    UI->>API: POST /ask (question <= 2000 chars)
    API->>Val: Validate AskRequest (422 if invalid, 0 quota used)
    API->>Lim: Reserve single in-flight slot + 5/min rolling window
    alt Busy or Over Quota
        Lim-->>API: HTTP 429 + Retry-After header
        API-->>UI: Safe rate-limit message
    else Slot Acquired
        API->>LLM: Single call (max_retries=0, timeout=30s, max_completion_tokens=500, JSON Schema)
        LLM-->>API: Structured JSON + usage.total_tokens + usage.cost
        API->>Val: Validate StudyAnswer + ProviderUsage + No-Notes Grounding Invariant
        Val-->>API: Validated payload (or HTTP 502 fail-closed)
        API->>Lim: Release in-flight slot (finally block)
        API-->>UI: Structured response + exact OpenRouter accounting
    end
```

---

## 4. Repo Evolution Blueprint (Session 1 Stepping Stone)

Keep all inference-specific wiring isolated so `api_models.py` owns provider-agnostic product contracts:

```python
from typing import Literal
from pydantic import BaseModel, Field


class StudySteppingStoneAnswer(BaseModel):
    """Session 1 /ask contract: teach, illustrate, check understanding, stay honest."""

    explanation: str = Field(min_length=1, description="Clear, concise concept explanation.")
    practical_example: str = Field(min_length=1, description="Concrete engineering example.")
    check_question: str = Field(min_length=1, description="Single check-for-understanding question.")
    uncertainty_note: str | None = Field(
        default=None,
        description="Explicit caveat when information is uncertain or course notes were not supplied.",
    )
    grounded_in_course_notes: Literal[False] = False  # Enforced False until Week 2 RAG supplies notes


class MisconceptionTag(BaseModel):
    """Structured diagnostic tag persisted across sessions."""

    concept_id: str = Field(min_length=1)
    tag: str = Field(min_length=1)
    evidence_excerpt: str = Field(min_length=1)


class AssessmentResult(BaseModel):
    """Validated per-concept assessment outcome decoupled from any LLM vendor."""

    concept_id: str = Field(min_length=1)
    mastery_level: Literal["novice", "developing", "proficient"]
    score: float = Field(ge=0.0, le=1.0, allow_inf_nan=False)
    misconceptions: list[MisconceptionTag] = Field(default_factory=list)
    feedback: str = Field(min_length=1)


class NextExerciseRecommendation(BaseModel):
    """Single highest-value next practice action with explicit reasoning."""

    concept_id: str = Field(min_length=1)
    exercise_id: str = Field(min_length=1)
    rationale: str = Field(min_length=1)
    citations: list[str] = Field(default_factory=list)
```

> **Note on `MAX_OUTPUT_TOKENS`:** When upgrading `/ask` to return multi-field structured JSON, monitor truncation! A truncated JSON string at 500 tokens will fail parsing and trigger HTTP 502. Keep prompt instructions concise or budget output tokens intentionally with explicit test coverage for truncated responses.

---

## 5. Practical Examples & Common Misconception Traps

### Practical Example: Safe vs. Unsafe Grounding Behavior

- **Prompt:** *"What is retrieval-augmented generation (RAG), and when would I use it?"* (No course notes supplied in Week 1.)
- **Compliant Session 1 Output:**
  - `explanation`: Explains that RAG retrieves external text at query time and injects it into the model's context window without modifying model weights.
  - `practical_example`: Indexing changing bootcamp notes in a vector/hybrid index so `/ask` cites exact sections rather than relying on training cutoff knowledge.
  - `check_question`: *"If your bootcamp instructor updates Week 2's RAG notes five minutes ago, why does RAG handle that update better than fine-tuning?"*
  - `uncertainty_note`: *"No course notes were provided to this request, so this explanation reflects general AI engineering principles rather than your specific bootcamp notes."*
  - `grounded_in_course_notes`: `false`
- **Non-Compliant Output (Fail Condition):** *"According to your Week 2 Bootcamp Notes, RAG..."* -> Violates the Pre-Seed honesty rule and must be prevented by prompt + schema + code assertion.

### Common Misconception Traps

1. **`schema_equals_truth` — "Structured Outputs eliminate hallucinations."**
   - *Reality:* Constrained decoding only restricts syntax/types. A model can emit 100% schema-valid JSON filled with fabricated facts or nonexistent filenames. Always separate syntax validation from semantic/grounding verification.
2. **`infinite_context_fallacy` — "With 128k–1M context windows, prompt bloat doesn't matter."**
   - *Reality:* Unused tokens degrade retrieval/instruction adherence (context rot), increase prefill TTFT, and multiply per-request cost.
3. **`local_token_estimate_billing` — "Approximating tokens with `len(text) / 4` is good enough for cost tracking."**
   - *Reality:* Tokenization varies across models and structured JSON syntax; cached/reasoning tokens and provider markups make provider-reported `usage.total_tokens` and `usage.cost` the only reliable accounting source.
4. **"Setting `max_retries=3` makes LLM endpoints more resilient."**
   - *Reality:* Hidden SDK retries silently multiply latency (blowing past frontend/proxy timeouts) and can double-bill on timeout/5xx edge cases. Keep `max_retries=0` and handle retries explicitly only when idempotency and spend caps permit.

---

## 6. Self-Assessment Quiz & Answer Rubrics

Answer these closed-book before inspecting the rubrics below.

### Questions

1. **Constrained Decoding vs. Domain Invariants:** Your `/ask` endpoint uses OpenAI-compatible Structured Outputs (`strict: true`). Give two concrete failure modes that can *still* slip past provider-side schema enforcement and explain how your FastAPI layer should catch them.
2. **Forced Hallucination via Schema Design:** You add `source_citation: str` as a required field to your study assistant schema. When a learner asks about a topic not covered in the notes, the model invents `"week2/notes.md#L42"`. Why did the schema cause this, and how do you redesign it?
3. **Truncation Under Structured Outputs:** Your `usage_limits.py` caps `max_completion_tokens=500`. What happens operationally if the model hits the 500-token cap mid-JSON, and what HTTP status code should `main.py` return?
4. **Context Rot vs. Context Limit:** A teammate suggests concatenating all 5 weeks of notes plus the full 30-turn chat transcript into the system prompt because total length is only 22k tokens (< 128k limit). Give three engineering objections.
5. **Accounting & Quota Edge Case:** OpenRouter returns HTTP 200 with a valid answer, `usage.total_tokens = 310`, and `usage.cost = null`. Should your backend return 200 with `cost_usd = 0.0`, or fail closed? Should the call consume one of the 5 rolling-minute quota slots?

### Answer Rubrics

- **Q1 Rubric (Tests `LO-1.1`, `LO-1.2`, trap: `schema_equals_truth`):**
  - *Proficient:* Names (a) **semantic/grounding failures** (valid string that fabricates a fact or nonexistent citation ID) and (b) **runtime/domain invariants** not expressed in JSON Schema (e.g., `concept_id` not present in `curriculum/concepts.json`, `NaN`/missing upstream `usage.cost`, or `finish_reason == "length"`). Recommends Pydantic `strict=True` + domain cross-checks in Python before returning 200.
- **Q2 Rubric (Tests `LO-1.2`):**
  - *Proficient:* Explains that constrained decoding masks out any completion lacking a non-empty string for `source_citation`, mathematically forcing confabulation. Fix: make citations a default-empty list (`list[str]`), add an explicit `grounded_in_course_notes: bool` / `insufficient_notes: bool` flag, and assert in application code that citations are empty when no notes were supplied (or every returned citation exists in the retrieved chunk IDs).
- **Q3 Rubric (Tests `LO-1.4`):**
  - *Proficient:* The response cuts off mid-object (`finish_reason="length"`), producing malformed JSON that fails Pydantic validation. `main.py` must fail closed with HTTP 502 (upstream malformed response), log the failure safely without leaking payloads/keys, release the `request_limiter` slot in `finally`, and *still* count the call against rolling quota because OpenRouter bills generated tokens.
- **Q4 Rubric (Tests `LO-1.3`, trap: `infinite_context_fallacy`):**
  - *Proficient:* Cites (1) **Attention degradation / context rot** (stale turns and irrelevant notes dilute focus on current instructions and misconceptions), (2) **Cost amplification** (paying input tokens for 22k tokens on every turn), and (3) **Latency inflation** (higher prefill TTFT on every request, worse still on a local ~30B model).
- **Q5 Rubric (Tests `LO-1.4`, trap: `local_token_estimate_billing`):**
  - *Proficient:* Fail closed with HTTP 502—never silently coerce `null` cost to `0.0`, which corrupts spend telemetry and hides billing anomalies. Yes, it *must* consume quota because the provider completed inference and likely billed the account.

---

## 7. Week 1 Definition of Done

- [ ] All 4 remaining v0 submission items checked off (live `/ask` curl, real-provider UI screenshot, OpenRouter budget/auto-recharge verified, private Maven submission).
- [ ] `/ask` upgraded to the Session 1 stepping-stone contract: clear explanation, practical example, one check-for-understanding question, honest uncertainty, and strict `grounded_in_course_notes=False` enforcement.
- [ ] Milestone 1 Pydantic schemas (`AssessmentResult`, `MisconceptionTag`, `NextExerciseRecommendation`) defined and covered by mocked unit tests (including malformed JSON / `force_bad` / truncation tests).
- [ ] `python -m pytest -q` passes with zero live network calls or real credentials.
- [ ] Changes reviewed via feature branch PR with `docs/handoff.md` updated.

---

## 8. Frontier Lab Resources

### Documentation & Articles
- **OpenAI — Text Generation Guide:** https://developers.openai.com/api/docs/guides/text
- **OpenAI — Prompt Engineering Guide:** https://developers.openai.com/api/docs/guides/prompt-engineering
- **OpenAI — Structured Outputs Guide:** https://developers.openai.com/api/docs/guides/structured-outputs
- **OpenAI — Introducing Structured Outputs in the API:** https://openai.com/index/introducing-structured-outputs-in-the-api/
- **Anthropic — Effective Context Engineering for AI Agents:** https://www.anthropic.com/research/effective-context-engineering-for-ai-agents
- **Anthropic — Tool Use Overview:** https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview
- **Anthropic — Advanced Tool Use:** https://www.anthropic.com/research/advanced-tool-use

### Video Walkthroughs
- **Anthropic — AI Prompt Engineering: A Deep Dive (YouTube):** https://www.youtube.com/watch?v=T9aRN5JkmL8
