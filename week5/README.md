# Week 5: Demo Day Runbook & Local ~30B LLM Evaluation Lab (Apple M4 Pro 48 GB)

> - **Capstone Phase:** Demo Day Verification, Architectural Trade-Off Defense & Local Inference Benchmarking
> - **Target Hardware:** Apple M4 MacBook Pro — 48 GB Unified Memory
> - **Cloud Baseline:** OpenRouter (`openai/gpt-4o-mini`) on Render (1 Uvicorn worker, FastAPI + Streamlit)

Week 5 is **Demo Time**. No speculative feature sprawl—this week focuses on rehearsing and proving all **5 Demo Day Acceptance Criteria** live, preparing a crisp senior-engineer defense of every architectural trade-off, and running a disciplined, quantified **local ~30B LLM evaluation** on your M4 MacBook Pro (48 GB) to verify provider decoupling and local privacy boundaries.

---

## 1. 10-Hour Demo Week Pacing Schedule

| Block | Hours | Focus | Concrete Deliverable |
| --- | --- | --- | --- |
| **Session A** | 2.0 h | End-to-End Dry Run & Failure Hardening | Walk the exact 5-criteria demo script twice on live Render; verify cold-start warm-up, persistence across refresh/restart, and safe HTTP 429/502 UX. |
| **Session B** | 2.5 h | Local ~30B LLM Setup & Smoke Test (M4 Pro 48 GB) | Run one quantized ~27B–32B model locally via `mlx-lm` or `llama.cpp` exposing an OpenAI-compatible `/v1` endpoint; swap `OPENAI_BASE_URL` with zero changes to RAG or progress storage. |
| **Session C** | 2.5 h | Quantified Cloud vs. Local Benchmark | Run the exact held-out eval split against both OpenRouter (`openai/gpt-4o-mini`) and your local ~30B candidate; record schema adherence, citation faithfulness, abstention accuracy, TTFT, decode tok/s, and peak RAM. |
| **Session D** | 1.5 h | Local Data-Flow Privacy Audit & Trade-Off Notes | Audit every network call (embeddings, reranker, telemetry, UI -> backend) and write an honest local-execution readiness summary. |
| **Session E** | 1.5 h | Final Demo Rehearsal & Portfolio Polish | Capture clean sanitized screenshots/recording (zero secrets, zero private URLs if restricted), run `python -m pytest -q`, and finalize README/handoff. |

---

## 2. Demo Day Acceptance Runbook (All 5 Criteria)

Use this exact sequence during Demo Day (target runtime: **5–7 minutes**):

### Pre-Flight Checklist (10 Minutes Before Demo)
- [ ] Warm up the Render backend (`GET /health` -> `200 {"status":"ok"}`) so free-tier cold start does not stall the live demo.
- [ ] Confirm a clean test learner profile (`learner_id="demo-live-01"`) so initial cold-start recommendation is deterministic.
- [ ] Confirm your OpenRouter spend cap is healthy and remember the **5 calls / rolling minute** guardrail—pace live submissions deliberately and avoid double-clicking.
- [ ] Verify no `.env` files, API keys, or private credentials are visible in terminal history or browser tabs.

### Live 5-Step Proof Script

| Step | Demo Action | Criterion Proven | What the Audience Must Clearly See |
| --- | --- | --- | --- |
| **1. Cold-Start Baseline** | Open Streamlit UI for fresh learner; show initial next-exercise recommendation (`ex-1-diagnostic`). | Baseline for **#5** | System starts with structured curriculum state, not an empty chat box. |
| **2. 3-Concept Short Assessment** | Complete concise checks across the 3 core concepts (`structured-outputs-and-context-engineering`, `rag-vs-model-training-and-structured-state`, `stateful-agent-loops-and-cross-session-memory`), intentionally introducing the **`rag_equals_model_training`** misconception on Concept #2. | **#1** & **#2** | Assistant explains the mistake with a concrete example and **verifiable course-note citations** (`week2/README.md`). |
| **3. Honest Abstention Proof** | Ask one out-of-corpus question (e.g., *"What do my notes say about Kubernetes Istio service mesh policies?"*). | **#2** (Negative control) | Assistant explicitly reports **insufficient notes** with empty citations instead of inventing a source. |
| **4. Save & State-Driven Pivot** | Save assessment results; display updated mastery ledger and the **new** recommended next exercise (`ex-2-transfer`, targeting the flagged misconception). | **#3** & **#5** | Audience visibly sees the recommendation **changed** directly because the saved assessment flagged Concept #2 as weak. |
| **5. Brand-New Session Transfer Check** | Start a **brand-new session** (new `thread_id` / hard browser reload) with the same `learner_id`. Assistant automatically recalls the weak RAG concept, presents the unseen transfer scenario (`ex-2-transfer`), grades the improved answer, and displays the **positive mastery delta**. | **#4** & **Persistence** | Cross-session recall works without manual re-entry, tests a *different* scenario, and shows measurable improvement. |

---

## 3. Architectural Trade-Off Defense (Senior-Engineer Q&A Prep)

Be ready to answer these five questions crisply during Demo Day or portfolio interviews:

1. **"Why not just paste your notes into ChatGPT?"**
   - General chat interfaces lack structured per-concept mastery tracking, deterministic prerequisite/misconception-driven exercise selection, verifiable chunk-ID citation enforcement, and automated CI proof that saved assessments alter future recommendations.
2. **"Why use structured SQL state instead of putting everything into a vector DB?"**
   - Vector search solves semantic recall over unstructured notes; relational state solves deterministic queries over exact mastery scores, misconception counters, and completed exercise IDs. Mixing mastery numbers into embeddings introduces retrieval noise where exactness is required.
3. **"Why enforce 5 requests/minute and 1 active call in memory instead of Redis?"**
   - Right-sized engineering for a single-worker portfolio/bootcamp deployment on Render Free tier: zero extra infrastructure cost, thread-safe lock + monotonic rolling window, fail-closed billing protection (`max_retries=0`), with an explicit documented scaling boundary (`usage_limits.py`) requiring a shared store before multi-worker horizontal scaling.
4. **"Why validate OpenRouter's `usage.cost` strictly and return HTTP 502 if missing?"**
   - Failing closed prevents silent telemetry corruption or hidden billing anomalies; client-side character heuristics are inaccurate across models and structured JSON syntax.
5. **"Why decouple inference from retrieval and persistence before testing a local ~30B model?"**
   - Model weights are the most rapidly commoditizing layer. Keeping chunking, retrieval, structured state, and recommendation rules in provider-agnostic Python lets you benchmark and swap between OpenRouter and local Apple Silicon inference with zero schema migration or history loss.

---

## 4. Local ~30B LLM Evaluation Protocol (Apple M4 MacBook Pro — 48 GB Unified Memory)

Per the Pre-Seed specification, local ~30B inference is an **evidence-gated engineering evaluation**, not an unverified claim. Below is the exact hardware, quantization, runtime, and data-flow verification protocol tailored to your **M4 MacBook Pro (48 GB)**.

### 4.1 Unified Memory & Quantization Budget (48 GB M4 Pro)

On macOS Apple Silicon, CPU and GPU share the same 48 GB unified memory pool. By default, macOS reserves ~25% for the OS/system (~36 GB safe GPU wired ceiling without `sysctl` tuning). You also need ~4–8 GB headroom for macOS, browser, FastAPI, Streamlit, and local embedding/vector stores—leaving roughly **30–34 GB practical budget** for model weights + KV cache + runtime overhead.

| Model Class (~30B Range) | Precision / Quant | Approx. Weight Footprint | Total RAM w/ 8k–16k KV Cache | M4 Pro 48 GB Fit & Engineering Verdict |
| --- | --- | --- | --- | --- |
| Dense ~30B–32B (e.g., Qwen3-32B, Qwen2.5-32B, Gemma-3-27B) | FP16 / BF16 | ~54–64 GB | > 65 GB | **Does not fit** (OOM / heavy swap thrashing) |
| Dense ~30B–32B | Q8_0 (8-bit) | ~30–34 GB | ~36–42 GB | **Tight / risky** — leaves minimal headroom for long context + local services |
| Dense ~30B–32B | Q6_K (6-bit) | ~24–26 GB | ~28–33 GB | **Viable** at moderate context (4k–8k); watch memory pressure |
| Dense ~30B–32B | **Q4_K_M / MLX 4-bit** | **~18–20 GB** | **~22–27 GB** | **Sweet spot for dense ~30B** — comfortable headroom for 16k–32k context + local stack |
| **Sparse MoE ~30B** (e.g., Qwen3-30B-A3B, ~3B active params) | **MLX 4-bit / Q4_K_M** | **~17–19 GB** | **~21–26 GB** | **Highest decode throughput** — memory-bandwidth bound decode reads only active experts per token! |

#### Key Apple Silicon Performance Factors
- **Memory Bandwidth Dominates Decode (TPOT):** Autoregressive token generation reads active model weights from unified memory on every token. On an M4 Pro (~273 GB/s unified memory bandwidth), a 4-bit dense 32B model (~19 GB weights) hits a theoretical ceiling near `273 / 19 ≈ 14 tok/s` (real-world ~9–12 tok/s), whereas a 30B MoE model with ~3B active parameters reads far fewer bytes per token and achieves **3x–5x faster decode** with similar RAM footprint.
- **KV Cache Growth:** Long contexts scale KV cache linearly with `sequence_length * layers * kv_heads * head_dim * bytes_per_element`. Models using **Grouped-Query Attention (GQA)** and 4-bit/8-bit KV cache quantization keep long-context RAG prompts well inside 48 GB.
- **Context Engineering Still Matters Locally:** Prefill compute (TTFT) grows sharply with prompt length on local GPUs—making Week 1's compact prompts and Week 2's top-4 reranked chunks essential for snappy local UX.

### 4.2 Local Runtime Comparison (Drop-In OpenAI-Compatible Swap)

Because `main.py` uses the standard OpenAI Python SDK with a configurable `base_url`, you can benchmark local runtimes by pointing `OPENAI_BASE_URL` at localhost—without touching `api_models.py`, `rag/`, or `progress_store.py`:

| Runtime | Repo / Source | Strengths on M4 Pro 48 GB | Watch-Outs |
| --- | --- | --- | --- |
| **`mlx-lm` (`mlx_lm.server`)** | [ml-explore/mlx-lm](https://github.com/ml-explore/mlx-lm) | Native Apple Silicon Metal + unified memory efficiency; excellent 4-bit quantization & OpenAI-compatible `/v1/chat/completions` | Verify strict JSON Schema / structured-output support per server version |
| **`llama.cpp` (`llama-server`)** | [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp) | First-class GBNF grammar / JSON Schema constrained decoding, KV cache quantization (`-ctk q8_0`), mature `/v1` server | Slightly more manual CLI flags (`-ngl 99`, `-c 16384`, `-fa`) |
| **Ollama** | [ollama/ollama](https://github.com/ollama/ollama) | Fastest 2-minute setup, model registry, OpenAI-compatible `/v1` endpoint, built-in `format` JSON Schema support | Default context window (`num_ctx`) is often truncated (e.g., 2k–4k) unless explicitly overridden! |

```mermaid
flowchart LR
    UI["Streamlit UI"] --> API["FastAPI Backend (RAG + Progress Store + Validator)"]
    API -->|"Mode A: Cloud Baseline"| OR["OpenRouter (https://openrouter.ai/api/v1)"]
    API -->|"Mode B: Local M4 Pro 48GB"| Loc["Local Server (http://127.0.0.1:11434/v1 or :8080/v1)"]
    API --- DB["Same Persistent Progress Store"]
    API --- IDX["Same Course-Note Hybrid Index"]
```

### 4.3 Quantified Benchmark Scorecard (Fill In During Session C)

Run the **exact same held-out eval split** (including structured outputs, grounding citations, and out-of-corpus abstention) on both targets before drawing conclusions:

| Metric | Cloud Baseline (`openai/gpt-4o-mini` via OpenRouter) | Local Candidate #1 (Dense ~27B–32B 4-bit) | Local Candidate #2 (MoE ~30B 4-bit) |
| --- | --- | --- | --- |
| **Runtime & Quantization** | OpenRouter API | *e.g., `llama-server` Q4_K_M* | *e.g., `mlx_lm.server` 4-bit* |
| **Strict Pydantic Parse Rate (%)** | *TBD* | *TBD* | *TBD* |
| **Citation Faithfulness (%)** | *TBD* | *TBD* | *TBD* |
| **Out-of-Corpus Abstention Accuracy (%)** | *TBD* | *TBD* | *TBD* |
| **Misconception Diagnosis Accuracy (%)** | *TBD* | *TBD* | *TBD* |
| **Median / p95 TTFT (sec)** | *TBD* | *TBD* | *TBD* |
| **Decode Speed (tokens/sec)** | *TBD* | *TBD* | *TBD* |
| **Peak Unified Memory (GB)** | N/A | *TBD* | *TBD* |
| **Cost per 100 Study Turns (USD)** | *TBD (provider-reported)* | \$0 marginal (local power) | \$0 marginal (local power) |

> **Accounting Adaptation Note:** Local servers typically omit OpenRouter's `usage.cost` field. Keep provider-specific usage extraction cleanly behind your inference adapter (returning `cost_usd=0.0` *only* for an explicitly configured local provider—never silently coercing missing cloud billing to `0.0`!).

### 4.4 End-to-End Local Privacy & Data-Flow Audit Checklist

Do **not** claim "100% local / private execution" until every single row below is verified offline (e.g., with Wi-Fi temporarily disabled during a test run):

- [ ] **LLM Inference:** Requests target `127.0.0.1` / `localhost` only; zero fallback to OpenRouter/OpenAI.
- [ ] **Embeddings:** Embedding model runs locally (e.g., local sentence-transformers / MLX embeddings / Ollama embeddings), not a cloud embeddings API.
- [ ] **Reranker:** Cross-encoder reranker runs locally (or BM25+dense without cloud rerank APIs).
- [ ] **Persistence & Traces:** Study history, misconceptions, and eval traces write to local disk/local Postgres—no external SaaS tracing endpoints enabled.
- [ ] **Frontend Telemetry:** Streamlit browser usage stats disabled (`browser.gatherUsageStats = false` in `.streamlit/config.toml`) when operating in strict local-privacy mode.
- [ ] **Airplane-Mode Proof:** Full assessment -> citation -> save -> returning-session transfer loop succeeds with network interfaces disconnected.

---

## 5. Week 5 Final Demo-Readiness Checklist

- [ ] All 5 Demo Day Acceptance Criteria rehearsed end-to-end on live Render with verified evidence.
- [ ] Automated test suite (`python -m pytest -q`) and CI gates pass cleanly.
- [ ] OpenRouter vs. Local ~30B benchmark scorecard completed on M4 MacBook Pro (48 GB) with real measurements.
- [ ] Local privacy data-flow audit completed honestly (stating clearly what is local vs. cloud).
- [ ] No secrets, API keys, or restricted private URLs committed in Git history or visible in demo artifacts.
- [ ] Root [README.md](../README.md) and [docs/handoff.md](../docs/handoff.md) accurately reflect final shipped architecture and verification results.
