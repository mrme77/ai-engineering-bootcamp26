# 4-Week AI Engineering Study Roadmap & Demo Day Guide

- **Product Anchor:** Bootcamp Study Assistant (Pre-Seed Spec)
- **Baseline Stack:** FastAPI + Pydantic + Streamlit + OpenRouter (`openai/gpt-4o-mini`) on Render
- **Target Cadence:** 10 hours/week across Weeks 1–4 + Week 5 Demo Day & Local ~30B LLM Lab
- **Audience:** Senior-engineer reference & portfolio-grade curriculum

---

## 1. Study Architecture & Product Alignment

This repository doubles as a **live engineering codebase** and a **RAG-ready technical curriculum**. Every week maps directly from frontier-lab AI engineering primitives onto an incremental capability of the **Bootcamp Study Assistant**, terminating in five verifiable Demo Day acceptance criteria.

### Core Product Loop

```mermaid
flowchart LR
    A["Learner Session (Streamlit UI)"] --> B["FastAPI Backend (/ask, /assess)"]
    B --> C["Course-Note Retriever (RAG over week1-4 notes)"]
    B --> D["Progress & Misconception Store (Structured State)"]
    C --> E["Grounded Assessment & Feedback Engine"]
    D --> E
    E --> F["Updated Mastery & Misconception Ledger"]
    F --> G["Next-Exercise Selector (Deterministic + Reasoned)"]
    G --> A
```

### Architectural Invariants

1. **Inference-Provider Decoupling:** Course-note retrieval, progress storage, misconception tracking, and exercise selection live in application code behind explicit Python interfaces. OpenRouter (`openai/gpt-4o-mini`) powers the cloud baseline today; a local ~30B model on Apple Silicon (M4 MacBook Pro, 48 GB unified memory) can be benchmarked and swapped in Week 5 without migrating or losing study history.
2. **Structured State Over Vector Search for Learner Mastery:** Vector retrieval answers *"What do the course notes say about X?"* Relational/structured state answers *"What should I practice next, based on what I currently understand?"* Never conflate the two.
3. **Calibrated Abstention Over Hallucinated Citations:** The assistant must cite actual retrieved sections from indexed course notes—or explicitly report insufficient notes rather than inventing a source.
4. **Fail-Fast Cost & Concurrency Guardrails:** The v0 single-process limiter in `usage_limits.py` (5 accepted calls/minute, 1 active call, 2,000 input chars, 500 output tokens, zero SDK retries) remains an explicit architectural boundary until multi-worker shared state is intentionally introduced.

---

## 2. System Evolution Across the 5 Weeks

```mermaid
flowchart TD
    W0["v0 Baseline (Live on Render): FastAPI /health + /ask, OpenRouter usage accounting, process-local limiter, Streamlit UI"]
    W1["Week 1: Structured Outputs, Context Engineering & Session 1 Stepping Stone"]
    W2["Week 2: Measurable Hybrid RAG over Repo Notes + Structured Progress State"]
    W3["Week 3: Hand-Written Agent Loop -> LangGraph State/Routing + MCP/A2A"]
    W4["Week 4: Trace Capture, CI Evals (Code + Validated Judge), Compound Memory & Persistent DB"]
    W5["Week 5: Demo Day Runbook (5 Criteria) + M4 Pro 48GB Local ~30B LLM Benchmark"]

    W0 --> W1 --> W2 --> W3 --> W4 --> W5
```

---

## 3. Proposed Tight Set of 3 Core Milestone Concepts

The Pre-Seed specification (`pre-session-check-in/pre-seed-questions.md`) defines the first major product milestone around **three bootcamp concepts**: assess understanding, persist results by concept, detect recurring misconceptions, and prove that saved results change the next recommended exercise.

These three concepts form a minimal, vertically integrated spine across the entire stack—and live in machine-readable form in [`curriculum/concepts.json`](../curriculum/concepts.json):

| # | `concept_id` | Title | Primary Week | Core Engineering Trade-Off | Signature Misconception Trap |
| --- | --- | --- | --- | --- | --- |
| **1** | `structured-outputs-and-context-engineering` | Structured Outputs, Schema Validation & Context Engineering | Week 1 | Constrained JSON schemas + Pydantic invariants + tight token budgets vs. brittle prompt-only parsing | *"Schema-valid JSON guarantees semantically accurate and grounded answers"* |
| **2** | `rag-vs-model-training-and-structured-state` | Measurable RAG, Grounding & RAG vs. Model Training vs. Structured State | Week 2 | Non-parametric retrieval vs. parametric fine-tuning vs. deterministic SQL/state queries | *"Indexing notes into RAG updates the LLM's weights / teaches the model permanently"* |
| **3** | `stateful-agent-loops-and-cross-session-memory` | Hand-Written Agent Loops, Explicit State Routing & Cross-Session Memory | Week 3 | Explicit code-driven control flow + durable cross-session stores vs. stateless chat or checkpointer-only threads | *"A LangGraph checkpointer automatically provides cross-session long-term learner memory"* |

> **Capstone Extension (Week 4):** `production-evals-and-compound-memory` extends the concept bank in [`curriculum/concepts.json`](../curriculum/concepts.json) to cover trace-driven error analysis, calibrated CI evals, and graph+vector compound memory once the 3-concept loop is proven end-to-end.

---

## 4. RAG-Ready Document Convention

Every weekly guide in `week1/` through `week4/` is intentionally authored so that **Week 2's RAG pipeline can chunk, index, and cite these files directly** without manual cleanup:

- **Stable Concept Headers:** Each core module carries a structured metadata table (`concept_id`, `week`, `milestone_group`, `learning_objectives`, `misconception_tags`).
- **Predictable Semantic Sections:** Consistent `##` and `###` headings (`Learning Objectives`, `Core Mechanics`, `Practical Examples`, `Common Misconception Traps`, `Self-Assessment Quiz & Rubrics`) align directly with Markdown-header-aware chunkers.
- **Self-Contained Chunks:** Technical sections restate key terms explicitly (avoiding ambiguous pronouns like *"it does this"*) to maximize standalone embedding quality even before applying Contextual Retrieval.
- **Built-In Negative Control:** Topics intentionally absent from `week1/`–`week4/` (e.g., *reinforcement learning from human feedback PPO derivations* or *Kubernetes multi-region service meshes*) serve as out-of-corpus abstention tests for Demo Day Criterion #2.

---

## 5. Master 5-Week Curriculum & 10-Hour/Week Pacing Map

| Week | Guide | Core Syllabus Focus | Starting Point -> Exit State | Demo Day Criteria Advanced | Hours |
| --- | --- | --- | --- | --- | --- |
| **Week 1** | [`week1/README.md`](../week1/README.md) | Model APIs, Structured Outputs, Token Economics & Context Engineering | Live v0 Render app -> Week 1 submission closed + `/ask` upgraded to Session 1 stepping stone + Pydantic assessment schemas | #1, #2 (honest abstention baseline), #3 (schema) | 10 h |
| **Week 2** | [`week2/README.md`](../week2/README.md) | Chunking, Embeddings, Hybrid Search, Reranking, Retrieval Evals & Structured State | Unindexed notes -> Measurable RAG over repo notes + calibrated "insufficient notes" gate + structured progress table | #2, #3, #5 (state foundation) | 10 h |
| **Week 3** | [`week3/README.md`](../week3/README.md) | Hand-Written Agent Loops, LangGraph State/Routing, Checkpointers vs. Stores, MCP & A2A | Single-shot endpoints -> Explicit assessment -> misconception -> next-exercise loop + cross-session transfer scenarios | #1, #3, #4, #5 | 10 h |
| **Week 4** | [`week4/README.md`](../week4/README.md) | Trace Capture, Error Analysis, Code Assertions + Validated LLM-as-Judge CI, Compound Memory & Render Persistence | Ephemeral state + unit mocks -> CI eval suite, graph+vector memory consolidation, restart-safe Render persistence | #1–#5 (production hardened) | 10 h |
| **Week 5** | [`week5/README.md`](../week5/README.md) | Demo Day Execution, Trade-Off Defense & Local ~30B LLM Lab (Apple M4 Pro 48 GB) | Working capstone -> Rehearsed 5-criteria demo proof + quantified OpenRouter vs. Local ~30B evaluation report | All 5 Criteria + Local LLM Guardrails | 10 h |

---

## 6. Demo Day Acceptance Criteria Traceability Matrix

| Criterion | Requirement (from `pre-seed-questions.md`) | Primary Verification Mechanism | Target Week |
| --- | --- | --- | --- |
| **#1** | Complete a short assessment across 3 bootcamp concepts | Structured multi-concept assessment endpoint + UI flow covering the 3 core `concept_id` entries | Week 1 -> Week 3 |
| **#2** | Explain mistakes using examples and course-note references, or honestly report insufficient notes | Hybrid RAG citation verification + deterministic abstention test on out-of-corpus prompts | Week 1 -> Week 2 |
| **#3** | Save results by concept and recommend a specific next exercise with clear reasoning | Persistent relational progress ledger + deterministic recommendation engine returning rationale | Week 2 -> Week 4 |
| **#4** | In a new session, recall a weak concept, test it with a different scenario, and show whether understanding improved | Cross-session store lookup + alternate transfer scenario from `curriculum/concepts.json` + delta score | Week 3 -> Week 4 |
| **#5** | Prove that a saved assessment changes the next recommended exercise | Automated integration test & live demo comparing recommendation before vs. after recording a misconception | Week 3 -> Week 5 |

---

## 7. Curated Frontier-Lab & Primary Specification Index

All primary links below are drawn from frontier labs (OpenAI, Anthropic, Google) plus the canonical specifications for MCP, A2A, LangGraph, and Apple Silicon local inference:

### OpenAI
- [Text Generation Guide](https://developers.openai.com/api/docs/guides/text) — Responses/chat mechanics, system instructions, and model parameters.
- [Prompt Engineering Guide](https://developers.openai.com/api/docs/guides/prompt-engineering) — Role boundaries, specificity, and failure-mode handling.
- [Structured Outputs Guide](https://developers.openai.com/api/docs/guides/structured-outputs) & [Introducing Structured Outputs](https://openai.com/index/introducing-structured-outputs-in-the-api/) — Constrained JSON Schema decoding, Pydantic parsing, and refusal fields.
- [Evaluation Best Practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices) — Eval-driven development, held-out sets, and multi-layered graders.

### Anthropic
- [Effective Context Engineering for AI Agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) — Finite attention budget, context rot, compaction, and structured note-taking.
- [Tool Use Overview](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) & [Advanced Tool Use](https://www.anthropic.com/research/advanced-tool-use) — Tool definitions, avoiding tool context pollution, and explicit control flow.
- [Contextual Retrieval](https://www.anthropic.com/research/contextual-retrieval) — Contextual embeddings + contextual BM25 + reranking (up to 67% retrieval failure reduction).
- [Building Effective Agents](https://www.anthropic.com/engineering/building-effective-agents) — Workflows vs. agents taxonomy and composable patterns.
- [Model Context Protocol (MCP) Announcement](https://www.anthropic.com/news/model-context-protocol) & [MCP Specification](https://modelcontextprotocol.io) — Standardized Host/Client/Server JSON-RPC interface for Resources, Tools, and Prompts.
- [Demystifying Evals for AI Agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) — Multi-turn agent harnesses, trace grading, and regression prevention.

### Google & Gemini / Cloud
- [RAG Engine: Fine-Tune RAG Transformations](https://docs.cloud.google.com/gemini-enterprise-agent-platform/build/rag-engine/fine-tune-rag-transformations) — `chunk_size`, `chunk_overlap`, and ingestion pipeline tuning.
- [RAG Engine: Use Embedding Models](https://docs.cloud.google.com/gemini-enterprise-agent-platform/build/rag-engine/use-embedding-models) — Embedding model selection and vector compatibility.
- [Gemini API: Embeddings](https://ai.google.dev/gemini-api/docs/embeddings) & [Gemini API: Structured Outputs](https://ai.google.dev/gemini-api/docs/structured-outputs) — Production vector + schema-grounded generation patterns.
- [Hands-On Mini RAG with Gemini (Colab)](https://colab.research.google.com/github/Labellerr/Hands-On-Learning-in-Computer-Vision/blob/main/Build%20your%20AI%20Agents/RAG_with_gemini.ipynb) — End-to-end chunking, similarity scoring, and grounded synthesis walkthrough.
- [Announcing the Agent2Agent (A2A) Protocol](https://developers.google.com/blog/announcing-the-agent2agent-protocol-a2a) & [A2A Specification](https://www.a2aprotocol.org/) — Cross-agent discovery, Agent Cards, and task interoperability.

### Video Walkthroughs & Workshops
- **Week 1 — Anthropic: AI Prompt Engineering Deep Dive:** https://www.youtube.com/watch?v=T9aRN5JkmL8
- **Week 2 — Redis: What Is RAG? Explained Simply:** https://www.youtube.com/watch?v=xPMQ2cVbUTI
- **Week 3 — Anthropic (Barry Zhang): How We Build Effective Agents:** https://www.youtube.com/watch?v=D7_ipDqhtwk
- **Week 3 — Anthropic (Mahesh Murag): Building Agents with MCP (Full Workshop):** https://www.youtube.com/watch?v=kQmXtrmQ5Zg
- **Week 3 — LangGraph: Memory & State Management Tutorial:** https://www.youtube.com/watch?v=59GB3tW2Kns
- **Week 4 — Hamel Husain: Error Analysis — The Highest ROI Technique In AI Engineering:** https://www.youtube.com/watch?v=e2i6JbU2R-s

### Orchestration & Local Inference Primitives
- [LangGraph Persistence & Memory Docs](https://docs.langchain.com) & [LangGraph Memory & State Management Tutorial (YouTube)](https://www.youtube.com/watch?v=59GB3tW2Kns) — Thread-scoped checkpointers vs. cross-session stores.
- [Apple MLX (`mlx-lm`)](https://github.com/ml-explore/mlx-lm), [`llama.cpp`](https://github.com/ggml-org/llama.cpp), and [Ollama](https://github.com/ollama/ollama) — Apple Silicon local ~30B LLM runtimes exposing OpenAI-compatible HTTP endpoints.
