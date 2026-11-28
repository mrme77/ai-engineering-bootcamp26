# Week 3: Build AI Agents From the Loop Up

> **RAG Metadata**
> | Field | Value |
> | --- | --- |
> | `concept_id` | `stateful-agent-loops-and-cross-session-memory` |
> | `week` | `3` |
> | `milestone_group` | `milestone_1_core` |
> | `repo_baseline` | `main.py`, `api_models.py`, `usage_limits.py`, `curriculum/concepts.json`, Week 2 `rag/` + `progress_store.py` |
> | `demo_day_criteria` | `#1` (3-concept assessment), `#3` (Save & recommend), `#4` (New-session recall & transfer test), `#5` (Saved result changes next exercise) |

Week 3 builds the **stateful orchestration core** of the Bootcamp Study Assistant. Following Anthropic's engineering principle—*understand the raw loop before adopting a framework*—you will first write a bounded tool-calling agent loop in plain Python, then graduate to explicit state routing in **LangGraph** with separate short-term checkpointers and long-term cross-session stores, and evaluate **MCP** and **A2A** for modular capability boundaries.

---

## 1. 10-Hour Weekly Pacing Schedule

| Block | Hours | Focus | Concrete Deliverable |
| --- | --- | --- | --- |
| **Session A** | 2.0 h | Frontier Lab Study | Read Anthropic *Building Effective Agents*, *Tool Use / Advanced Tool Use*, MCP spec overview, Google A2A announcement, and watch the LangGraph Memory tutorial. |
| **Session B** | 2.5 h | Hand-Written Bounded Agent Loop | Implement a pure-Python tool-calling loop (`while step < MAX_STEPS`) with strict Pydantic tool-arg validation, explicit budget/step caps, and deterministic termination—no frameworks yet. |
| **Session C** | 3.0 h | LangGraph State Machine + Cross-Session Store | Refactor the assessment workflow into an explicit LangGraph graph (`load_history -> select_scenario -> grade_answer -> diagnose_misconception -> save_progress -> recommend_next`), separating thread checkpointers from cross-session learner storage. |
| **Session D** | 1.5 h | Returning-Session Transfer Test + MCP Boundary | Prove Demo Day Criteria #4 & #5 in automated tests (Session 1 flags `rag_equals_model_training` -> Session 2 with fresh `thread_id` serves `ex-2-transfer` and measures improvement); wrap notes/progress tools behind a clean MCP-compatible interface. |
| **Session E** | 1.0 h | Self-Assessment & PR Review | Complete Section 6 quiz closed-book, grade against rubrics, update `docs/handoff.md`, open feature branch PR. |

---

## 2. Core Concept Guide: Hand-Written Agent Loops, Explicit State Routing & Cross-Session Memory

### Learning Objectives

- **LO-3.1:** Distinguish deterministic workflows from autonomous agent loops and implement a bounded hand-written tool loop before adopting a framework.
- **LO-3.2:** Model multi-step study workflows in LangGraph with explicit typed state, conditional edges, and step/cost termination guards.
- **LO-3.3:** Differentiate thread-scoped checkpointers (short-term execution state) from cross-session long-term memory stores (durable learner mastery).
- **LO-3.4:** Evaluate when to expose capabilities via MCP (model-to-tool/resource protocol) vs. A2A (agent-to-agent protocol) vs. direct Python modules.

### Core Mechanics & Mental Models

#### 1. Workflows vs. Agents (Start Simple, Earn Complexity)

Anthropic's taxonomy draws a bright engineering line:
- **Workflows:** Systems where LLMs and tools are orchestrated through **predefined code paths** (chaining, routing, parallelization, evaluator-optimizer). Predictable latency, bounded cost, trivially debuggable.
- **Agents:** Systems where an LLM **dynamically decides** which tools to invoke and when to stop based on environmental observations. Flexible on open-ended tasks, but higher variance, cost, and failure surface.

**Critical Insight for the Bootcamp Study Assistant:** Most of our core loop (`load_history -> retrieve_notes -> grade_answer -> persist_result -> select_next_exercise`) is a **deterministic state graph with narrow LLM nodes**, *not* an unconstrained multi-agent swarm. Only invoke dynamic tool loops where the next lookup genuinely depends on the learner's response (e.g., pulling an extra clarifying note chunk when an unexpected misconception surfaces).

#### 2. Anatomy of a Hand-Written Agent Loop

Before importing any orchestration library, every senior AI engineer should be able to write a safe, bounded loop in ~40 lines of Python:

```python
MAX_STEPS = 4

for step in range(MAX_STEPS):
    response = llm_client.call(messages=messages, tools=scoped_tool_schemas)
    if not response.tool_calls:
        return parse_final_output(response)  # Explicit terminal state

    for call in response.tool_calls:
        args = validate_tool_args(call.name, call.arguments)  # Pydantic guard
        observation = execute_tool(call.name, args)           # Deterministic code
        messages.append(format_tool_result(call.id, observation))

raise RuntimeError("Agent exceeded MAX_STEPS without reaching a terminal state.")
```

Why build this by hand first?
1. You see every token entering `messages`—preventing silent context bloat.
2. You explicitly bound `MAX_STEPS`, total token spend, and interaction with your single-worker `usage_limits.py` quota (remember: a 4-step tool loop consumes 4 of your 5 calls/minute!).
3. You understand exactly what LangGraph abstracts away when you adopt it next.

#### 3. LangGraph Explicit State, Checkpointers vs. Long-Term Stores

LangGraph models execution as a directed graph operating on a shared, typed `State` object. Its most misunderstood architectural boundary is **persistence**:

| Layer | LangGraph Primitive | Scoped Key | Purpose | Survives Brand-New Session (`new thread_id`)? |
| --- | --- | --- | --- | --- |
| **Short-Term Memory** | **Checkpointer** (`InMemorySaver`, `SqliteSaver`, `PostgresSaver`) | `thread_id` | Saves graph state after every node ("super-step") for multi-turn continuity, human-in-the-loop interrupts, fault recovery, and replay | **No** — a new session gets a new `thread_id` and starts with empty thread state |
| **Long-Term Memory** | **Store** (`BaseStore` / `PostgresStore` or application SQL DB) | `(learner_id, namespace, key)` | Persists cross-session learner mastery, recurring misconception counters, and completed `exercise_id` history | **Yes** — explicitly queried at session start regardless of `thread_id` |

**Why This Directly Powers Demo Day Criterion #4:**
1. **Session 1 (`thread_id="sess-001"`):** Learner fails `ex-2-diagnostic` by claiming RAG updates model weights. Graph writes `mastery_level="novice"`, `misconception="rag_equals_model_training"`, and `seen_exercises=["ex-2-diagnostic"]` into the **cross-session Store / DB** (keyed by `learner_id`, not `thread_id`).
2. **Session 2 (`thread_id="sess-002"`):** Brand-new thread, empty chat history. Entry node `load_learner_profile` queries the **cross-session Store**, sees the open `rag_equals_model_training` misconception, and deterministically selects the unseen transfer exercise `ex-2-transfer` from `curriculum/concepts.json`. After grading, it computes `score_delta = new_score - prior_score` to prove whether understanding improved.

#### 4. Tool & Agent Interoperability: MCP vs. A2A vs. Local Modules

- **Direct Python Modules (Default inside one repo):** Lowest latency, zero serialization overhead, simplest testing. Use for internal backend components that aren't shared across applications.
- **Model Context Protocol (MCP):** Open JSON-RPC 2.0 standard connecting an AI host/client to external **MCP Servers** exposing three primitives:
  - **Resources** (read-only context, e.g., `notes://week2/README.md`)
  - **Tools** (executable actions, e.g., `record_assessment`, `search_course_notes`)
  - **Prompts** (reusable templated workflows)
  - *Watch-out (Anthropic Advanced Tool Use):* Connecting dozens of MCP tools injects thousands of schema tokens into every prompt, causing context rot and latency spikes. Scope tools per graph node or use progressive tool discovery.
  - *Crucial Boundary:* MCP is **stateless with respect to agent workflow orchestration**; your LangGraph/FastAPI host still owns loop control and learner persistence.
- **Agent2Agent Protocol (A2A):** Google-initiated open protocol for **opaque, cross-organization / cross-service agent collaboration** using **Agent Cards** (capability discovery), asynchronous **Tasks**, and typed **Artifacts**. Use A2A when delegating work to an independent remote agent service—not to replace internal function calls inside a single FastAPI app.

### Architecture Diagram: Stateful Assessment & Cross-Session Transfer Graph

```mermaid
stateDiagram-v2
    [*] --> LoadLearnerHistory: New or returning session (learner_id)
    LoadLearnerHistory --> SelectScenario: Query Cross-Session Store (NOT checkpointer)
    SelectScenario --> RetrieveNotes: Pick unseen diagnostic or transfer scenario
    RetrieveNotes --> PresentOrGrade: Hybrid RAG over concept_id chunks
    PresentOrGrade --> DiagnoseMisconception: Structured LLM grading + citation check
    DiagnoseMisconception --> PersistProgress: Write mastery delta + misconception tags
    PersistProgress --> SelectNextExercise: Deterministic priority rule over updated state
    SelectNextExercise --> [*]: Return feedback, citations, delta & next exercise
```

---

## 3. Repo Evolution Blueprint

1. **Respect `usage_limits.py` Quota Math:** With `MAX_REQUESTS_PER_MINUTE = 5` and 1 active call on Render, an endpoint that triggers 3–4 internal LLM hops per HTTP request will exhaust quota after a single click! Keep each assessment turn to **1–2 bounded LLM calls** (grading + grounded feedback in one structured call), with all state loading, retrieval, persistence, and next-exercise selection executed in deterministic Python.
2. **Graph State Contract:** Define a strict Pydantic/TypedDict state carrying `learner_id`, `concept_id`, `exercise_id`, `retrieved_chunks`, `assessment_result`, `prior_score`, `score_delta`, and `next_recommendation`.
3. **Transfer-Scenario Guarantee:** Filter candidate exercises in `curriculum/concepts.json` by `exercise_id not in completed_exercises` so returning sessions always test weak concepts with a *different* scenario (`initial_diagnostic` -> `returning_session_transfer`).

---

## 4. Practical Examples & Common Misconception Traps

### Practical Example: Proving Criterion #4 & #5 Across Two Sessions

1. **Initial State (Cold Start):** Learner has no saved assessments. Next recommended exercise defaults to `ex-1-diagnostic` (`structured-outputs-and-context-engineering`).
2. **Session 1 (`thread_id="t1"`):** Learner completes short checks across the 3 concepts:
   - `structured-outputs-and-context-engineering`: `0.90` (`proficient`)
   - `rag-vs-model-training-and-structured-state`: `0.35` (`novice`, tag: `rag_equals_model_training`)
   - `stateful-agent-loops-and-cross-session-memory`: `0.80` (`proficient`)
   - Saved state immediately flips `next_recommendation` to `ex-2-transfer` (proving **Criterion #5**).
3. **Session 2 (`thread_id="t2"`, brand-new session):** App loads persisted ledger, sees open misconception `rag_equals_model_training` on concept #2, skips already-seen `ex-2-diagnostic`, administers `ex-2-transfer` (the Q2 compliance policy scenario), grades `0.85` (`proficient`), clears the misconception, and displays `+0.50 improvement` (proving **Criterion #4**).

### Common Misconception Traps

1. **`checkpointer_equals_long_term_memory` — "Turning on LangGraph `PostgresSaver` gives me cross-session learner memory."**
   - *Reality:* Checkpointers are keyed by `thread_id`. A returning learner opening a fresh session gets a fresh `thread_id` and sees zero prior mastery unless you explicitly read/write a cross-thread `Store` or relational DB keyed by `learner_id`.
2. **`framework_or_multiagent_by_default` — "I need a 4-agent crew (Tutor, Grader, Retriever, Planner) talking to each other."**
   - *Reality:* Unconstrained multi-agent chatter multiplies latency, token spend, and debugging opacity. A single explicit state graph with narrow structured LLM nodes beats a multi-agent swarm on reliability, cost, and Demo Day verifiability.
3. **`mcp_manages_agent_state` — "MCP replaces LangGraph and handles session memory."**
   - *Reality:* MCP standardizes how an agent *discovers and calls* external tools/resources over JSON-RPC. It does not manage agent control flow, retries, or learner progress orchestration.
4. **"Exposing all 40 tools to the model makes the agent smarter."**
   - *Reality:* Tool-schema bloat burns thousands of input tokens per turn and degrades tool-selection accuracy. Scope tools strictly to what the active node needs.

---

## 5. Self-Assessment Quiz & Answer Rubrics

Answer closed-book before checking the rubrics.

### Questions

1. **Workflow vs. Agent Decision:** Your Study Assistant needs to load history, grade an answer, update Postgres, and pick the next exercise. Should this be a free-form autonomous ReAct loop or a deterministic LangGraph state graph? Justify using latency, cost, and your repo's `usage_limits.py` constraints.
2. **Checkpointer vs. Store Debugging:** Your LangGraph app uses `SqliteSaver`, passes every single-thread test, and yet fails Demo Day Criterion #4 whenever the browser refreshes and starts a new session. Pinpoint the exact architectural bug and fix.
3. **Hand-Written Loop Safety:** List four mandatory guardrails you must put into a hand-written Python tool-calling loop before ever running it against a paid API like OpenRouter.
4. **MCP vs. A2A Boundary:** You want (a) Claude Desktop and your Streamlit app to both query your indexed bootcamp notes, and (b) your study assistant to delegate code execution grading to an external university grading service owned by another team. Which protocol (MCP or A2A) fits (a) and which fits (b)? Why?
5. **Preventing Scenario Memorization:** Why must your progress store track `completed_exercise_ids` in addition to `(concept_id, mastery_score)` to satisfy Demo Day Criterion #4?

### Answer Rubrics

- **Q1 Rubric (Tests `LO-3.1`, `LO-3.2`, trap: `framework_or_multiagent_by_default`):**
  - *Proficient:* Chooses a **deterministic state graph** with 1–2 narrow structured LLM nodes. Notes that `usage_limits.py` permits only 5 calls/min and 1 active call; an unpredictable multi-step ReAct loop risks quota exhaustion, slow tail latency, and non-deterministic skipped writes, whereas explicit Python edges guarantee history loads, DB writes, and recommendation rules execute every time.
- **Q2 Rubric (Tests `LO-3.3`, trap: `checkpointer_equals_long_term_memory`):**
  - *Proficient:* Identifies that `SqliteSaver` is a **thread-scoped checkpointer** keyed by `thread_id`; refreshing/starting a new session assigns a new `thread_id`, isolating it from prior state. Fix: persist mastery, misconceptions, and completed exercises in a **cross-session Store or relational table** keyed by `(learner_id, concept_id)` and load it in the entry node.
- **Q3 Rubric (Tests `LO-3.1`):**
  - *Proficient:* Names (1) hard `MAX_STEPS` iteration ceiling, (2) Pydantic schema validation on tool arguments before execution (never trusting raw model JSON), (3) per-call timeout + zero hidden retries / token budget cap, and (4) explicit error handling returning safe tool-error observations or clean terminal failure rather than infinite retry loops.
- **Q4 Rubric (Tests `LO-3.4`, trap: `mcp_manages_agent_state`):**
  - *Proficient:* (a) **MCP** — standardizes exposing course notes as Resources and search as Tools to multiple host applications (Claude Desktop + FastAPI). (b) **A2A** — designed for cross-team, opaque agent-to-agent task delegation via Agent Cards and asynchronous artifacts where internal tools/state are not shared.
- **Q5 Rubric (Tests `LO-3.3`):**
  - *Proficient:* Re-asking the exact same question only measures rote recall of the previous answer. Tracking `completed_exercise_ids` lets the selector pick an unseen **transfer scenario** (e.g., `ex-2-transfer`) for the same weak `concept_id` to genuinely prove improved conceptual understanding.

---

## 6. Week 3 Definition of Done

- [ ] Hand-written bounded tool-calling loop implemented and unit-tested with mocked provider responses (verifying `MAX_STEPS`, invalid tool args, and terminal output).
- [ ] LangGraph state graph orchestrates `load_history -> retrieve_notes -> grade -> diagnose_misconception -> save_progress -> select_next_exercise`.
- [ ] Cross-session learner store is cleanly separated from thread-level checkpointers and keyed by `(learner_id, concept_id)`.
- [ ] Automated test proves **Criterion #4** (fresh session recalls weak concept, selects an unseen transfer scenario, reports score delta) and **Criterion #5** (saving a misconception deterministically changes the next recommended exercise).
- [ ] MCP/A2A architectural trade-offs documented; optional MCP tool wrapper scoped without prompt bloat.

---

## 7. Frontier Lab & Primary Resources

### Documentation & Specifications
- **Anthropic — Building Effective Agents:** https://www.anthropic.com/engineering/building-effective-agents
- **Anthropic — Tool Use Overview:** https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview
- **Anthropic — Advanced Tool Use:** https://www.anthropic.com/research/advanced-tool-use
- **Anthropic — Model Context Protocol (MCP) Announcement:** https://www.anthropic.com/news/model-context-protocol
- **Model Context Protocol (MCP) Official Specification:** https://modelcontextprotocol.io
- **Google — Announcing the Agent2Agent (A2A) Protocol:** https://developers.google.com/blog/announcing-the-agent2agent-protocol-a2a
- **Agent2Agent (A2A) Official Specification:** https://www.a2aprotocol.org/
- **LangGraph Documentation — Persistence & Memory:** https://docs.langchain.com

### Video Walkthroughs & Workshops
- **Anthropic (Barry Zhang) — How We Build Effective Agents (YouTube):** https://www.youtube.com/watch?v=D7_ipDqhtwk
- **Anthropic (Mahesh Murag) — Building Agents with Model Context Protocol (MCP) Full Workshop (YouTube):** https://www.youtube.com/watch?v=kQmXtrmQ5Zg
- **LangGraph — Memory & State Management Tutorial (YouTube):** https://www.youtube.com/watch?v=59GB3tW2Kns
