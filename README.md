# Multi-Step Autonomous Agent

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/sabarish-ss/autonomous-agent/blob/main/notebook.ipynb)

Policy-compliant LangGraph customer-support agent powered by Gemini 3.8 Flash (`google_genai:gemini-3.8-flash`), with code-enforced tool guardrails, human-in-the-loop interrupts before irreversible actions, trace inspection, and `tau-bench`-style `pass@k` evaluation.

## Quick Start

### Option A: Zero-Key Local Guardrail Verification (no API key needed)

```bash
pip install -e ".[dev]"
pytest -v                         # 7 passed in 0.11s
ruff check src tests              # All checks passed
python -m autonomous_agent.demo   # 8/8 deterministic guardrail scenarios
```

### Option B: Live LangGraph + Gemini Notebook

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

## Scope & Honest Limits

- **Deterministic package vs live notebook:** `src/autonomous_agent/` (`store.py`, `tools.py`, `eval_tasks.py`, `demo.py`) enforces ownership, return-window, positive/finite refund (`amount > 0` and `<= total`), and approval-interrupt rules with zero external dependencies and `7` unit tests run in CI (`.github/workflows/ci.yml`).
- **No committed live LLM benchmark numbers:** `python -m autonomous_agent.demo` verifies the 8 policy guardrail tasks deterministically without calling an LLM. Live `pass@k` scores require running `notebook.ipynb` with a Gemini API key.
- **In-memory fixtures only:** `SupportStore` is a per-session dataclass (`3` users, `5` orders) designed for policy verification and testing, not persistent storage.
