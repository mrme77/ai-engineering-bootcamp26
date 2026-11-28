# Week 4: Evals, Compound Memory & Persistent Capstone Ship

> **RAG Metadata**
> | Field | Value |
> | --- | --- |
> | `concept_id` | `production-evals-and-compound-memory` |
> | `week` | `4` |
> | `milestone_group` | `milestone_2_capstone` |
> | `repo_baseline` | Full FastAPI + Streamlit + RAG + LangGraph Study Assistant on Render |
> | `demo_day_criteria` | `#1`–`#5` (End-to-end persistence, CI-gated quality, and production hardening) |

Week 4 closes the gap between a working prototype and a **production-grade, defensible capstone**. You will capture structured execution traces, run systematic error analysis to build a layered evaluation suite (deterministic CI assertions + calibrated LLM-as-a-judge + multi-turn trajectory evals), implement compound memory with consolidation, and deploy restart-safe persistence on Render so returning sessions genuinely survive cold starts and redeploys.

---

## 1. 10-Hour Weekly Pacing Schedule

| Block | Hours | Focus | Concrete Deliverable |
| --- | --- | --- | --- |
| **Session A** | 2.0 h | Frontier Lab Eval Study | Read OpenAI *Evaluation Best Practices* and Anthropic *Demystifying Evals for AI Agents*; design your golden + held-out eval split. |
| **Session B** | 2.5 h | Trace Capture & Error Analysis | Instrument every study turn with structured JSON traces (`trace_id`, `retrieved_chunk_ids`, `latency_ms`, `tokens_used`, `cost_usd`, `state_before`, `state_after`); inspect 15–20 real/simulated runs and tag concrete failure modes. |
| **Session C** | 2.5 h | Layered CI Eval Suite | Build zero-cost deterministic `pytest` gates (schema, citation membership, abstention, Criterion #5 state-mutation proof) + a calibrated LLM-as-a-judge script with a human-labeled calibration split + multi-turn trajectory test. |
| **Session D** | 2.0 h | Compound Memory & Render Persistence | Add hybrid concept-graph + episodic-vector memory with consolidation; wire restart-safe persistent DB on Render (managed Postgres or persistent volume, never ephemeral container disk) and verify restart survival. |
| **Session E** | 1.0 h | Self-Assessment & Pre-Demo Readiness | Complete Section 6 quiz closed-book, run full CI + live smoke check, update `docs/handoff.md`, open capstone PR. |

---

## 2. Core Concept Guide: Trace-Driven Evals, CI Quality Gates & Compound Memory

### Learning Objectives

- **LO-4.1:** Capture structured execution traces and perform error analysis to turn real production failures into eval test cases.
- **LO-4.2:** Combine deterministic code assertions, validated LLM-as-a-judge rubrics, and multi-turn trajectory evals in CI.
- **LO-4.3:** Design hybrid graph + vector compound memory with periodic consolidation so cross-session context stays compact and accurate.
- **LO-4.4:** Persist learner state across Render restarts/redeploys and verify model-swapping portability.

### Core Mechanics & Mental Models

#### 1. Trace Capture & Bottom-Up Error Analysis

Do not invent eval metrics in a vacuum. Senior AI engineers follow a strict **Trace -> Error Analysis -> Eval -> Fix** loop:

1. **Instrument Every Span:** Log a structured trace per request (never logging secrets or raw API keys):
   - Inputs: `learner_id`, `session_id`, `concept_id`, `prompt_version`
   - Retrieval span: `query`, `retrieved_chunk_ids`, `rerank_scores`, `abstained: bool`, `retrieval_ms`
   - Model span: `model`, `tokens_used`, `cost_usd`, `inference_ms`, `finish_reason`
   - State span: `mastery_before`, `mastery_after`, `misconceptions_added`, `next_exercise_before`, `next_exercise_after`
2. **Open-Code Failures:** Read 20–30 real traces and cluster recurring failure modes (e.g., *"cited chunk exists but doesn't support the misconception diagnosis"*, *"transfer question repeated an example from Session 1"*, *"over-verbose explanation truncated at 500 tokens"*).
3. **Promote Every Real Bug Into a Permanent Regression Case:** Every failure fixed without adding an eval case will regress silently on the next prompt or model update.

#### 2. The Production Eval Pyramid (CI vs. Scheduled Live Evals)

| Tier | Execution Cadence | Cost | What It Checks | Examples in This Repo |
| --- | --- | --- | --- | --- |
| **Tier 1: Deterministic Code Assertions** | Every PR / commit (`pytest`) | \$0 (mocked LLM) | Contracts, invariants, grounding IDs, state transitions, usage limits | `AskRequest` validation; `citations <= retrieved_chunk_ids`; out-of-corpus abstention; **Criterion #5** (`next_exercise_after != next_exercise_before` after saving a failed assessment) |
| **Tier 2: Validated LLM-as-a-Judge** | On prompt/model change & nightly | Low (bounded eval budget) | Nuanced pedagogical quality, misconception diagnosis accuracy, faithfulness | Rubric-graded binary pass/fail on explanation clarity & example accuracy against a **held-out** test set |
| **Tier 3: Multi-Turn Trajectory Evals** | Pre-release / weekly | Moderate | End-to-end state transitions across multiple turns & sessions | Session 1 fails RAG concept -> persistence -> Session 2 (new `thread_id`) serves transfer scenario -> learner improves -> mastery updates & next exercise advances |

#### 3. Validating LLM-as-a-Judge (Preventing "Vibes Automated")

An uncalibrated LLM judge is just another noisy prompt. Before gating deploys on a judge:
- **Use Binary / Narrow Rubric Criteria** (Pass/Fail per dimension: *grounded*, *addresses misconception*, *appropriate transfer difficulty*) rather than vague 1–10 Likert scales.
- **Calibrate Against Human Labels:** Hand-label 20–30 representative outputs yourself, run the judge, and compute precision, recall, and agreement (e.g., Cohen's kappa). Iterate the judge rubric until it agrees with your human judgments (> 85–90% alignment).
- **Guard Against Known Judge Biases:** Mitigate **verbosity bias** (judges preferring longer answers), **position bias** (in pairwise comparisons), and **self-preference bias** (using a different model family or strict ground-truth rubric to judge outputs).
- **Maintain a Held-Out Split:** Never iterate your system prompt against 100% of your eval set; keep a strict held-out split to detect prompt overfitting.

#### 4. Compound Memory (Graph + Vector Hybrid & Consolidation)

As study history grows across weeks, neither a flat SQL table nor a raw vector dump of old transcripts scales cleanly. **Compound memory** (exemplified by hybrid architectures like **GBrain**) combines three complementary layers:

1. **Structured Concept & Prerequisite Graph:** Explicit typed nodes and edges—`Concept --[PREREQUISITE_OF]--> Concept`, `Learner --[EXHIBITED_MISCONCEPTION {count, last_seen}]--> MisconceptionTag`, `Exercise --[TESTS]--> Concept`. Enables deterministic graph traversal (*"Learner struggles with RAG grounding -> check prerequisite structured-output understanding"*).
2. **Episodic Vector Memory:** Embedded concise summaries of *past explanations and analogies that worked* (or failed) for this learner—so the assistant avoids repeating an analogy that already confused them.
3. **Memory Consolidation & Reusable Skills:** Periodically distill raw multi-turn transcripts into compact, durable mastery records, misconception counts, and reusable pedagogical patterns—keeping active prompt context tight and eliminating context rot.

#### 5. Persistent Deployment on Render

A critical production pitfall on PaaS platforms like Render:
- **Ephemeral Container Filesystems:** Writing SQLite or JSON files to a standard Render Web Service working directory looks persistent during a single process lifetime, **then silently wipes on every redeploy, restart, or free-tier spin-down**.
- **Restart-Safe Architecture:** Store learner progress, misconception history, and consolidated memory in a **managed external database (e.g., Render Postgres / Neon / Supabase Postgres)** via `DATABASE_URL`, keeping `ProgressStore` behind an abstract repository interface so local `pytest` uses in-memory/temp SQLite while production survives cold starts and deploys.
- **Process-Local Limiter Caveat:** Remember that `usage_limits.py` remains process-local (1 Uvicorn worker, 1 Render instance). Moving learner memory to Postgres makes *study history* persistent across restarts, even while rate-limit counters reset on restart.

### Architecture Diagram: CI Eval Pipeline & Compound Memory Loop

```mermaid
flowchart TD
    subgraph Runtime["Live Study Assistant (Render)"]
        API["FastAPI Backend"] --> Trace["Structured Trace Logger"]
        API --> GraphMem["Concept & Misconception Graph (Postgres)"]
        API --> VecMem["Episodic & Course-Note Vector Index"]
        Trace --> Consolidate["Memory Consolidation Job (Transcript -> Compact Mastery + Skills)"]
        Consolidate --> GraphMem
        Consolidate --> VecMem
    end

    subgraph EvalPipeline["CI & Offline Eval Pipeline"]
        Trace -->|"Sample & open-code failures"| Golden["Golden + Held-Out Eval Datasets"]
        Golden --> Tier1["Tier 1: Deterministic Pytest Assertions (PR Gate, $0)"]
        Golden --> Tier2["Tier 2: Calibrated LLM-as-a-Judge (Human-Validated Rubric)"]
        Golden --> Tier3["Tier 3: Multi-Turn Session 1 -> Session 2 Trajectory Eval"]
        Tier1 --> Gate{"Release Gate"}
        Tier2 --> Gate
        Tier3 --> Gate
    end
```

---

## 3. Repo Evolution Blueprint

1. **`evals/datasets/`:** Store `golden_dev.jsonl` (for iteration) and `held_out_test.jsonl` (touched only for final scoring), covering all 3 core concepts + out-of-corpus negative controls.
2. **`tests/test_criterion_5_state_change.py`:** Deterministic CI test asserting:
   - Before recording a failed assessment on `rag-vs-model-training-and-structured-state`, `recommend_next_exercise(learner_id)` returns Concept 1 (`ex-1-diagnostic`).
   - After persisting a failed assessment with `misconception="rag_equals_model_training"`, `recommend_next_exercise(learner_id)` deterministically returns `ex-2-transfer` with explicit reasoning referencing the saved misconception.
3. **Restart Survival Check:** Integration verification that instantiating a fresh `ProgressStore` client against the configured DB (simulating a Render container restart) still retrieves the saved misconception and returns `ex-2-transfer`.

---

## 4. Practical Examples & Common Misconception Traps

### Practical Example: Separating Code Assertions From Judge Checks

For a single graded response to *"Why did my RAG pipeline hallucinate a Week 2 citation?"*:
- **Deterministic Code Assertions (Fast, 100% reproducible):**
  - Response validates against `AssessmentResult` Pydantic schema.
  - `all(c in retrieved_chunk_ids for c in response.citations)`.
  - `usage.cost >= 0` and `tokens_used <= budget`.
  - Saving the result mutates the learner's persisted concept score and updates `next_exercise_id`.
- **Calibrated LLM-as-a-Judge (Rubric-graded on held-out set):**
  - `correctly_identifies_misconception` (`pass`/`fail`): Does the feedback address why the learner confused retrieval with weight updates?
  - `pedagogical_clarity` (`pass`/`fail`): Is the counter-example concrete, accurate, and distinct from Session 1's scenario?

### Common Misconception Traps

1. **`uncalibrated_judge_as_truth` — "Our LLM judge gave us 94% on CI, so quality is proven."**
   - *Reality:* Without measuring judge agreement against human-labeled ground truth, the judge may systematically miss subtle hallucinations or reward verbose filler. Always calibrate judges on human labels first.
2. **`ephemeral_disk_persistence` — "I saved `progress.db` in the repo directory on Render, so sessions persist."**
   - *Reality:* Standard Render Web Service disks are ephemeral—every deploy or spin-down wipes local files. Use managed Postgres (or an explicitly mounted persistent disk) and test restart survival.
3. **"Optimizing prompts until our 15 eval cases hit 100%."**
   - *Reality:* Tuning against your entire small dataset overfits the prompt to those 15 phrasings. Always keep a held-out split and continuously harvest fresh failure traces from real usage.
4. **"Storing every raw conversation transcript forever in the prompt is compound memory."**
   - *Reality:* Raw transcript accumulation causes context rot and runaway input costs. Compound memory relies on **consolidation**—distilling episodic history into compact structured mastery, prerequisite edges, and targeted summaries.

---

## 5. Self-Assessment Quiz & Answer Rubrics

Answer closed-book before checking the rubrics.

### Questions

1. **Error Analysis First:** Why should you manually inspect and open-code 20–30 execution traces *before* writing LLM-as-a-judge rubrics?
2. **Judge Calibration:** Your LLM judge flags 2 of 20 outputs as failing, while your own manual review finds 7 of 20 actually hallucinated a misconception diagnosis. What metric just exposed the broken judge, and how do you fix it?
3. **CI Cost & Determinism:** How do you structure CI on GitHub Actions so every pull request verifies Demo Day Criterion #5, schema safety, and citation membership at **\$0 API cost** while still running model-quality evals before shipping?
4. **Compound Memory vs. Raw History:** Explain what each layer of a hybrid Graph + Vector compound memory stores for the Bootcamp Study Assistant, and what role **consolidation** plays.
5. **Render Persistence Audit:** Your Streamlit app works locally with SQLite (`study_progress.db`), passes every test, and deploys cleanly to Render. The next morning, after Render spins down the idle free service, all your saved assessments are gone. Why did that happen, and what is the minimal architecture change to fix it?

### Answer Rubrics

- **Q1 Rubric (Tests `LO-4.1`):**
  - *Proficient:* Explains that pre-written generic metrics (*"helpfulness 1–5"*) miss application-specific failure modes (e.g., repeating Session 1's scenario, citing non-retrieved chunks, failing to clear resolved misconceptions). Open-coding real traces grounds rubrics in actual observed defects.
- **Q2 Rubric (Tests `LO-4.2`, trap: `uncalibrated_judge_as_truth`):**
  - *Proficient:* Low **recall on failures** (high false-negative rate / poor human-judge agreement). Fix: replace broad scoring with narrow binary rubric checks anchored by concrete pass/fail examples, supply the retrieved source chunks to the judge, and re-measure agreement on a calibration set before trusting CI.
- **Q3 Rubric (Tests `LO-4.2`):**
  - *Proficient:* Put all structural, grounding-ID, abstention, usage-limit, and state-transition checks (including Criterion #5) in mocked `pytest` tests that run on every PR at \$0 cost. Gate live-model + calibrated-judge + trajectory evals on manual/nightly or prompt-change workflows with explicit spend caps.
- **Q4 Rubric (Tests `LO-4.3`):**
  - *Proficient:* Graph stores structured entities & typed relations (concepts, prerequisites, learner mastery scores, recurring misconception counts). Vector memory stores semantic summaries of prior episodes/explanations and course notes. Consolidation compresses verbose multi-turn logs into compact structured updates + summaries so context windows stay high-signal.
- **Q5 Rubric (Tests `LO-4.4`, trap: `ephemeral_disk_persistence`):**
  - *Proficient:* Render free Web Services run on ephemeral filesystems that reset on spin-down or redeploy. Fix: back `ProgressStore` with a managed external Postgres database configured via `DATABASE_URL` environment variable while keeping the storage adapter decoupled from both FastAPI routes and the LLM provider.

---

## 6. Week 4 Definition of Done

- [ ] Structured trace logging captures retrieval, model usage/cost, and before/after progress state without leaking secrets.
- [ ] Error analysis documented from at least 15–20 traces, with discovered failure modes converted into regression cases.
- [ ] Tier 1 deterministic `pytest` suite runs at \$0 cost and explicitly proves Demo Day Criterion #5 (saved assessment changes next recommended exercise).
- [ ] Calibrated LLM-as-a-judge rubric validated against human labels on a calibration split, plus a separate held-out evaluation split.
- [ ] Multi-turn trajectory eval verifies Session 1 -> Persistence -> Session 2 transfer improvement end-to-end.
- [ ] Persistent storage survives Render restart/redeploy, verified cleanly without exposing private URLs or credentials.

---

## 7. Frontier Lab Resources

### Documentation & Articles
- **OpenAI — Evaluation Best Practices Guide:** https://developers.openai.com/api/docs/guides/evaluation-best-practices
- **Anthropic — Demystifying Evals for AI Agents:** https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
- **Anthropic — Effective Context Engineering for AI Agents (Compaction & Memory):** https://www.anthropic.com/research/effective-context-engineering-for-ai-agents

### Video Walkthroughs
- **Hamel Husain — Error Analysis: The Highest ROI Technique In AI Engineering (YouTube):** https://www.youtube.com/watch?v=e2i6JbU2R-s
