# Multi-Step Autonomous Agent

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/sabarish-ss/autonomous-agent/blob/main/notebook.ipynb)

Policy-compliant LangGraph customer-support agent powered by Gemini 3.8 Flash (`google_genai:gemini-3.8-flash`), with code-enforced tool guardrails, human-in-the-loop interrupts before irreversible actions, trace inspection, and `tau-bench`-style `pass@k` evaluation.

## Quick Start
- **Notebook:** [`notebook.ipynb`](./notebook.ipynb) | [Open directly in Google Colab](https://colab.research.google.com/github/sabarish-ss/autonomous-agent/blob/main/notebook.ipynb)
- **Runtime:** CPU (no GPU required)
- **LLM & Stack:** `google_genai:gemini-3.8-flash` (`langchain-google-genai`, `langgraph`, `InMemorySaver`)
- **Colab Auth:** Reads `GEMINI_API_KEY` or `GOOGLE_API_KEY` automatically from Colab Secrets (optional `LANGSMITH_API_KEY`)
- **Run Modes:** `QUICK_RUN = True` (3 tasks x 1 trial) | `QUICK_RUN = False` (8 tasks x 3 trials for `pass@k`)

## Architecture & Decision Flowchart

```text
                        ● Start: notebook.ipynb
                                   │
                                   ▼
                 ┌───────────────────────────────────┐
                 │  Step 0-2: Auth, Store & Policy   │
                 │  • load_gemini_key() via Secrets  │
                 │  • Users, orders, written policy  │
                 └─────────────────┬─────────────────┘
                                   │
                                   ▼
                 ┌───────────────────────────────────┐
                 │  Step 4: LangGraph Agent Loop     │
                 │  • StateGraph(MessagesState)      │
                 │  • gemini-3.8-flash.bind_tools()  │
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
