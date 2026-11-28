# Week 2: Build RAG You Can Measure and Actually Trust

> **RAG Metadata**
> | Field | Value |
> | --- | --- |
> | `concept_id` | `rag-vs-model-training-and-structured-state` |
> | `week` | `2` |
> | `milestone_group` | `milestone_1_core` |
> | `repo_baseline` | `week1/`–`week4/` Markdown notes, `docs/swe_notes.md`, `curriculum/concepts.json` |
> | `demo_day_criteria` | `#2` (Course-note citations & honest "insufficient notes"), `#3` (Structured progress foundation), `#5` (Deterministic state foundation) |

Week 2 transforms the Bootcamp Study Assistant from a general LLM wrapper into a **grounded, measurable knowledge and state system**. You will index your own bootcamp notes (including these very Markdown files), measure retrieval before touching generation prompts, enforce calibrated abstention when notes are insufficient, and separate unstructured document retrieval from structured learner-progress state.

---

## 1. 10-Hour Weekly Pacing Schedule

| Block | Hours | Focus | Concrete Deliverable |
| --- | --- | --- | --- |
| **Session A** | 2.0 h | Frontier Lab Study & Colab Lab | Read Google Cloud RAG Engine chunking/embedding docs, Anthropic Contextual Retrieval, and run the Gemini Mini RAG Colab end-to-end. |
| **Session B** | 2.5 h | Markdown-Aware Chunker + Hybrid Index | Build a decoupled `rag/` ingestion module that chunks `week1/`–`week4/` + `docs/` by Markdown headings, attaches metadata (`source_file`, `concept_id`, `heading`), and indexes dense vectors + BM25. |
| **Session C** | 2.0 h | Offline Retrieval Eval Harness | Create a 20–30 query golden dataset (`query -> expected_chunk_ids`, including 5+ unanswerable out-of-corpus queries); compute Recall@k, MRR, and abstention precision. |
| **Session D** | 2.5 h | Reranking, Grounded Citations & Structured State Split | Add reranking + calibrated abstention gate to `/ask` (returning exact citations or `"insufficient notes"`); add a separate structured progress ledger (SQLite locally, DB-ready interface) for *"What should I practice next?"* |
| **Session E** | 1.0 h | Self-Assessment & PR Review | Complete Section 6 quiz closed-book, grade against rubrics, update `docs/handoff.md`, open feature branch PR. |

---

## 2. Core Concept Guide: Measurable RAG, Grounding & RAG vs. Model Training vs. Structured State

### Learning Objectives

- **LO-2.1:** Differentiate RAG (non-parametric runtime context), fine-tuning (parametric weight updates), long-context stuffing, and structured database queries.
- **LO-2.2:** Design Markdown-aware chunking with metadata preservation and evaluate `chunk_size`, `chunk_overlap`, and contextual prefixes.
- **LO-2.3:** Combine dense vector search with lexical BM25 (hybrid retrieval) and cross-encoder reranking to reduce retrieval failure rates.
- **LO-2.4:** Measure retrieval quality offline using Recall@k, MRR, and NDCG@k on a golden query-to-chunk dataset rather than eyeballing answers.
- **LO-2.5:** Implement a calibrated abstention gate that returns an honest insufficient-notes response when retrieved evidence does not cover the query.

### Core Mechanics & Mental Models

#### 1. The Architectural Decision Matrix: RAG vs. Model Training vs. Long Context vs. Structured State

One of the highest-frequency misconceptions in AI engineering (and an explicit Demo Day scenario) is **confusing RAG with model training / fine-tuning** or reaching for vector search when a relational query is required.

| Mechanism | What Changes? | Update Latency | Source Citations | Best Used For | Wrong Tool For |
| --- | --- | --- | --- | --- | --- |
| **RAG (Retrieval-Augmented Generation)** | **Non-parametric runtime context** only; model weights stay completely frozen | Seconds (re-index changed chunks) | Exact chunk/file/section citations verifiable in code | Frequently updated domain docs, private course notes, auditability | Tracking exact numeric user state, teaching new output syntax at scale |
| **Fine-Tuning / Model Training** | **Parametric model weights** via gradient updates on training data | Hours to days (training + eval + deploy) | None natively (knowledge compressed into weights, prone to confabulation) | Consistent tone/style, domain jargon fluency, distilling a smaller model's latency | Volatile facts (e.g., today's lecture notes), strict citation requirements |
| **Long-Context Stuffing** | Raw document injected verbatim into prompt | Instant | Possible, but degrades under context rot | Small, static corpora (< 10–15k tokens) with prompt caching | Growing multi-week note libraries under tight latency/cost budgets |
| **Structured State / SQL Queries** | Deterministic rows/tables (`learner_progress`, `misconceptions`) | Milliseconds (ACID transactions) | Deterministic row-level provenance | *"What should I practice next based on my mastery scores and recurring errors?"* | Free-form semantic search over unstructured prose |

**Rule of Thumb for the Bootcamp Study Assistant:**
- *"What do my notes say about RAG vs. fine-tuning?"* -> **Hybrid RAG** over indexed course notes.
- *"What should I practice next, based on what I currently understand?"* -> **Structured state query** over persisted concept mastery and misconception records—*never* vector search over chat logs.

#### 2. Chunking, Overlap & Contextual Retrieval

Retrieval fails before the LLM ever runs if chunk boundaries sever an explanation from its subject:

- **Fixed-size vs. Structure-aware Chunking:** Splitting blindly every 500 characters cuts mid-table and strips Markdown headings. Split on Markdown headings (`##`, `###`) first, then subdivide oversized sections with bounded `chunk_size` (typically 300–600 tokens) and `chunk_overlap` (10–20%) while **inheriting parent heading breadcrumbs** (e.g., `week2/README.md > Core Mechanics > Chunking`).
- **Contextual Retrieval (Anthropic):** Isolated chunks often read like *"This approach reduces failures by 67%."* Prepending a concise 1–2 sentence situational header before embedding *and* before BM25 indexing preserves document/concept identity. Anthropic's benchmarks showed Contextual Embeddings + Contextual BM25 + Reranking reduced top-20 retrieval failures by up to **67%** compared to vanilla vector search.
- **Metadata Filtering:** Attaching `concept_id`, `week`, and `section_type` to every chunk enables pre-filtering (e.g., narrowing search to a specific concept when diagnosing a quiz answer) without corrupting embedding semantics.

#### 3. Hybrid Search (Dense + BM25) & Cross-Encoder Reranking

- **Dense Embeddings (Bi-Encoders):** Encode query and chunk independently into vectors for fast approximate nearest-neighbor (ANN) lookup. Great for paraphrases (*"updating model weights"* matching *"parametric fine-tuning"*); weak on exact identifiers (`HTTP 502`, `LO-2.4`, `max_completion_tokens`).
- **Sparse Lexical Search (BM25):** Exact term-frequency / inverse-document-frequency scoring. Catches exact error codes, function names, and acronyms that dense vectors blur.
- **Reciprocal Rank Fusion (RRF):** Combines ranked lists from dense and BM25 without fragile score-scale normalization:
  $$\text{RRF}(d) = \sum_{r \in \{\text{dense}, \text{bm25}\}} \frac{1}{k + \text{rank}_r(d)} \quad (\text{typically } k = 60)$$
- **Two-Stage Retrieval with Reranking:** Pull top 15–25 candidates cheaply via hybrid search (bi-encoder + BM25), then score `(query, chunk)` jointly with a **cross-encoder reranker** to select the final top 3–5 chunks. Joint attention across query and passage catches nuanced relevance that independent embeddings miss.

#### 4. Measuring Retrieval & Calibrated Abstention

Never debug a RAG pipeline by staring at generated answers. Decouple **retrieval evaluation** from **generation evaluation**:

- **Recall@k:** Fraction of queries where *at least one* (or all) gold chunks appear in the top $k$ retrieved results. If Recall@5 is 0.60, prompt tuning the LLM cannot fix the missing 40%.
- **MRR (Mean Reciprocal Rank):** Average of $1 / \text{rank}_{\text{first\_relevant}}$; measures whether the best evidence lands at rank 1 vs. rank 8.
- **NDCG@k:** Graded relevance metric rewarding higher placement of primary explanations over tangential mentions.
- **Calibrated Abstention ("Insufficient Notes"):** Include an explicit **unanswerable / out-of-corpus split** in your eval set (e.g., *"What do the notes say about Kubernetes Istio sidecars?"*). Establish a calibrated reranker score threshold *and* require the generation schema to emit `insufficient_notes: true` with `citations: []` when evidence does not directly answer the question. Validate in Python that every cited `chunk_id` was actually present in the retrieved top-$k$ set.

### Architecture Diagram: Dual-Path RAG & Structured State Pipeline

```mermaid
flowchart TD
    Q["Incoming Request (question or next-step query)"] --> Router["Intent / Endpoint Router (FastAPI)"]

    Router -->|"Course knowledge query"| Ret["Hybrid Retriever (Dense Vector + BM25 + RRF)"]
    Router -->|"What should I practice next?"| State["Structured Progress Query (SQL / Mastery Ledger)"]

    Notes["Indexed Repo Notes (week1-4, docs/swe_notes.md)"] --> Chunk["Markdown-Aware Chunker + Metadata"]
    Chunk --> Ret

    Ret --> Rerank["Cross-Encoder Reranker (Top-20 -> Top-4)"]
    Rerank --> Gate{"Abstention Gate (score >= threshold?)"}

    Gate -->|"No (Out-of-Corpus)"| Abstain["Deterministic Insufficient-Notes Response (citations = [])"]
    Gate -->|"Yes (Grounded)"| Gen["Structured LLM Synthesis (Citation IDs Verified in Code)"]

    State --> Rec["Deterministic Next-Exercise Selector + Rationale"]
```

---

## 3. Repo Evolution Blueprint

Keep retrieval and structured state completely decoupled from OpenRouter so swapping to a local ~30B model in Week 5 requires changing only the inference adapter:

1. **`rag/chunker.py`:** Parses Markdown files (`week1/README.md`–`week4/README.md`, `docs/swe_notes.md`) into typed `NoteChunk(chunk_id, source_file, heading_path, concept_id, text)` records.
2. **`rag/retriever.py`:** Defines a `Retriever` protocol (`retrieve(query: str, top_k: int, concept_id: str | None = None) -> list[RetrievedChunk]`), implementing hybrid dense + BM25 search with RRF and optional reranking.
3. **`rag/eval_retrieval.py`:** Offline benchmark script running against `evals/retrieval_golden.json` (in-corpus + out-of-corpus negative controls) and reporting `Recall@5`, `MRR`, and `Abstention Precision`.
4. **`progress_store.py`:** Defines a `ProgressStore` protocol (`save_assessment(...)`, `get_mastery_summary(...)`, `recommend_next_exercise(...)`) backed by structured relational tables—never vector similarity.

---

## 4. Practical Examples & Common Misconception Traps

### Practical Example: Grounded Answer vs. Honest Abstention

- **In-Corpus Query:** *"Why shouldn't I use vector search to decide what concept to study next?"*
  - **Retrieved Chunk:** `week2/README.md#core-mechanics-decision-matrix` (rerank score `0.89`).
  - **Output:** Explains that mastery scores and recurring misconceptions are exact relational facts requiring deterministic queries, cites `week2/README.md > Architectural Decision Matrix`, and sets `insufficient_notes=false`.
- **Out-of-Corpus Query:** *"What do my bootcamp notes recommend for configuring Kafka consumer group rebalancing?"*
  - **Top Rerank Score:** `0.12` (below calibrated threshold `0.45`).
  - **Output:** *"Your indexed bootcamp notes do not contain sufficient information about Kafka consumer group rebalancing. I will not invent a course-note citation."* (`insufficient_notes=true`, `citations=[]`).

### Common Misconception Traps

1. **`rag_equals_model_training` — "Indexing my notes into RAG trains the model on my curriculum."**
   - *Reality:* RAG never runs backpropagation or alters model weights. The model remains stateless and frozen; retrieved passages are simply pasted into the prompt at inference time. That is *why* deleting or updating a note takes effect immediately and why citations can be traced to exact source chunks.
2. **`vector_search_for_structured_state` — "Embed all past quiz conversations and use vector search to pick the next exercise."**
   - *Reality:* Semantic similarity cannot reliably compute *"lowest mastery score with unresolved misconception `rag_equals_model_training` not tested in the last session."* Use structured SQL/relational state for learner progress.
3. **`cosine_threshold_as_faithfulness` — "If cosine similarity > 0.75, the chunk answers the user's question."**
   - *Reality:* Two passages about the same topic (e.g., *RAG chunking* vs. *RAG cost billing*) often share high cosine similarity even when the chunk cannot answer the specific question. Cross-encoder reranking + explicit abstention evaluation are mandatory.
4. **"Eyeballing 3 good answers proves RAG works."**
   - *Reality:* Without an offline golden dataset tracking Recall@k and MRR before generation, you cannot tell whether a bad answer came from chunking, embedding mismatch, reranking, or prompt drift.

---

## 5. Self-Assessment Quiz & Answer Rubrics

Answer closed-book before checking the rubrics.

### Questions

1. **RAG vs. Fine-Tuning (Core Demo Day Scenario):** A colleague argues: *"Let's fine-tune `gpt-4o-mini` on our bootcamp notes every Friday night instead of building RAG so we save prompt tokens."* Give three concrete technical reasons why RAG is superior for the Bootcamp Study Assistant.
2. **Structured State vs. RAG:** Why is vector retrieval the wrong architecture for answering *"What should I practice next, based on what I currently understand?"* What exact schema/query replaces it?
3. **Hybrid Retrieval Mechanics:** Your dense embedding retriever gets `Recall@5 = 0.62` on technical queries like *"Why did `ProviderUsage` return HTTP 502?"* Explain why dense embeddings fail on such queries and how hybrid search + RRF fixes it.
4. **Diagnosis — Retrieval vs. Generation Failure:** On a 25-query eval set, your end-to-end grounded answer accuracy is 52%. How do you determine in 5 minutes whether to tune your chunker/embeddings or your synthesis prompt?
5. **Calibrated Abstention & Citation Verification:** Even with a reranker threshold, an LLM occasionally cites `week2/README.md#chunk-99` when only chunks `12`, `14`, and `19` were retrieved. What deterministic code guardrail eliminates fabricated citation IDs completely?

### Answer Rubrics

- **Q1 Rubric (Tests `LO-2.1`, trap: `rag_equals_model_training`):**
  - *Proficient:* Clearly states RAG keeps weights frozen and injects context at runtime, delivering (1) **immediate updates** when notes change without retraining cycles, (2) **verifiable source citations** tied to exact chunks (impossible to guarantee from compressed weights), and (3) **deterministic abstention** when a topic is absent from the index.
- **Q2 Rubric (Tests `LO-2.1`, trap: `vector_search_for_structured_state`):**
  - *Proficient:* Explains that exercise selection depends on exact numerical mastery, timestamps, misconception counts, and unseen transfer scenarios—properties vector similarity blurs. Recommends a relational query over `concept_progress(learner_id, concept_id, mastery_score, open_misconceptions, last_exercise_id, updated_at)` ordered by weakest mastery / unresolved misconception.
- **Q3 Rubric (Tests `LO-2.3`):**
  - *Proficient:* Bi-encoder dense embeddings compress prose into semantic vectors and often under-weight exact identifiers (`ProviderUsage`, `502`). Adding sparse BM25 captures exact lexical matches; combining both rankings with Reciprocal Rank Fusion (`1 / (k + rank)`) and a cross-encoder reranker dramatically improves Recall@k without fragile score calibration.
- **Q4 Rubric (Tests `LO-2.4`):**
  - *Proficient:* Inspect offline retrieval metrics (`Recall@k`, `MRR`) on the golden dataset first. If the required chunk is missing from top-$k$, it is a **retrieval/chunking defect** (fix chunk boundaries, contextual prefixes, hybrid search, or reranking). If `Recall@k` is high (e.g., > 0.90) yet answers are wrong, it is a **generation/prompt/context defect**.
- **Q5 Rubric (Tests `LO-2.5`, trap: `cosine_threshold_as_faithfulness`):**
  - *Proficient:* Maintain the set of retrieved `chunk_id`s in Python (`allowed_ids = {c.chunk_id for c in top_chunks}`). Post-validate the structured LLM response so any citation not in `allowed_ids` is rejected (fail closed or trigger abstention) before reaching the user.

---

## 6. Week 2 Definition of Done

- [ ] Repo course notes (`week1/`–`week4/`, `docs/swe_notes.md`) chunked with Markdown-heading awareness and structured metadata (`source_file`, `concept_id`, `heading_path`).
- [ ] Hybrid retrieval (dense + BM25 + RRF) implemented behind a provider-agnostic Python `Retriever` interface.
- [ ] Offline retrieval eval harness runs on a golden query set (in-corpus + out-of-corpus negative controls) and logs `Recall@5`, `MRR`, and abstention accuracy.
- [ ] `/ask` (or `/study/explain`) returns verified course-note citations when grounded and an explicit `"insufficient notes"` response when out-of-corpus (Demo Day Criterion #2).
- [ ] Structured progress store answers *"What should I practice next?"* deterministically without vector search (Demo Day Criteria #3 & #5 foundation).
- [ ] All unit/integration tests pass via `python -m pytest -q` without paid API calls.

---

## 7. Frontier Lab Resources

### Documentation, Articles & Interactive Notebook
- **Google Cloud Docs — Fine-Tune RAG Transformations:** https://docs.cloud.google.com/gemini-enterprise-agent-platform/build/rag-engine/fine-tune-rag-transformations
- **Google Cloud Docs — Use Embedding Models:** https://docs.cloud.google.com/gemini-enterprise-agent-platform/build/rag-engine/use-embedding-models
- **Google Gemini API — Embeddings Guide:** https://ai.google.dev/gemini-api/docs/embeddings
- **Google Gemini API — Structured Outputs Guide:** https://ai.google.dev/gemini-api/docs/structured-outputs
- **Google Colab — Hands-On Mini RAG with Gemini:** https://colab.research.google.com/github/Labellerr/Hands-On-Learning-in-Computer-Vision/blob/main/Build%20your%20AI%20Agents/RAG_with_gemini.ipynb *(Free browser-based Python notebook hosted by Google—open the link and run cells step-by-step with no local installation required.)*
- **Anthropic — Contextual Retrieval:** https://www.anthropic.com/research/contextual-retrieval

### Video Walkthroughs
- **Redis — What Is RAG? Retrieval-Augmented Generation Explained Simply (YouTube):** https://www.youtube.com/watch?v=xPMQ2cVbUTI
