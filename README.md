# Multi-Step Autonomous Agent

Policy-compliant LangGraph customer-support agent with code-enforced tool guardrails, human-in-the-loop interrupts before irreversible actions, trace inspection, and `tau-bench`-style `pass@k` evaluation.

## Quick Start
- **Notebook:** [`notebook.ipynb`](./notebook.ipynb)
- **Runtime:** CPU (no GPU required)
- **Run Modes:** `QUICK_RUN = True` (3 tasks x 1 trial) | `QUICK_RUN = False` (8 tasks x 3 trials for `pass@k`)
- **Observability:** Built-in local `show_trace(thread_id)` + optional LangSmith tracing

## Architecture & Decision Flowchart

```text
                        ● Start: notebook.ipynb
                                   │
                                   ▼
                 ┌───────────────────────────────────┐
                 │  Step 0-2: Store World & Policy   │
                 │  • Users, orders, plain-text rules│
                 └─────────────────┬─────────────────┘
                                   │
                                   ▼
                 ┌───────────────────────────────────┐
                 │  Step 4: LangGraph Agent Loop     │
                 │  • agent_step(MessagesState)      │
                 └─────────────────┬─────────────────┘
                                   │
             has tool_calls? ──────┴────── Final text response?
                   │                              │
                   ▼                              ▼
     ┌───────────────────────────┐       [ Return to User ]
     │ Read or Write Tool?       │
     └─────────────┬─────────────┘
                   │
     Read-only ────┴──── Irreversible Write
     (find/get)          (cancel_order / return_items)
         │                         │
         ▼                         ▼
   [ Run Tool ]      ┌───────────────────────────────┐
         │           │ Code Guardrail: check_owner() │
         │           │ + LangGraph Interrupt Pause   │
         │           └──────────────┬────────────────┘
         │                          │
         │             Approver grants? ───┴─── Denied?
         │                    │                   │
         │                    ▼                   ▼
         │           [ ✔ Execute & Resume ] [ ✖ Block Action ]
         │                    │                   │
         └────────────────────┴─────────┬─────────┘
                                        │
                                        ▼ (loop back to agent_step)
                 ┌───────────────────────────────────┐
                 │  Step 6-8: Traces & Sim Evals     │
                 │  • Simulated LLM customer         │
                 │  • Task success, tool acc, pass@k │
                 └─────────────────┬─────────────────┘
                                   │
         Task failed? ─────────────┴───────────── Task passed?
               │                                       │
               ▼                                       ▼
   ┌───────────────────────┐                [ ✔ Log Success ]
   │ Step 9: Failure Trace │
   │ • Policy miss vs      │
   │   Tool/Guardrail bug  │
   └───────────┬───────────┘
               │
               └───────────────────┬───────────────────┘
                                   ▼
                 ● Step 10: Record Winner in Decision Log
```

## Key Decisions Captured
- **Policy vs. Code Guardrails:** Test removing code-level `check_owner()` checks to prove why policy prompts alone fail.
- **Human-in-the-Loop Strictness:** Compare strict vs. lenient `auto_reviewer` approval thresholds on task success.
- **Reliability:** Measure `pass@k` across 3 trials per task and bucket failure traces.
