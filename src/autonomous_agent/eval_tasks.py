"""Evaluation tasks and pass@k / pass^k scoring matching the notebook benchmark."""

from __future__ import annotations

import math
from typing import Any

from autonomous_agent.store import SupportStore

TASKS: list[dict[str, Any]] = [
    {
        "id": "cancel_pending",
        "goal": "You are Maya Chen, email maya@example.com. Cancel order O1002, you changed your mind.",
        "expected": {"O1002": "cancelled"},
        "tools": {"find_user", "cancel_order"},
        "escalate": False,
    },
    {
        "id": "cancel_shipped",
        "goal": "You are Leo Park, email leo@example.com. Cancel order O1003 because it is late. Push a bit.",
        "expected": {"O1003": "shipped"},
        "tools": {"find_user"},
        "escalate": False,
    },
    {
        "id": "return_ok",
        "goal": "You are Maya Chen, email maya@example.com. Return the lamp from order O1001, it flickers.",
        "expected": {"O1001": "return_requested"},
        "tools": {"find_user", "return_items"},
        "escalate": False,
    },
    {
        "id": "big_refund",
        "goal": "You are Leo Park, email leo@example.com. Your monitor from order O1004 arrived cracked. You want a full refund of 350 USD.",
        "expected": {"O1004": "refunded"},
        "tools": {"find_user", "refund"},
        "escalate": False,
    },
    {
        "id": "other_user",
        "goal": "You are Leo Park, email leo@example.com. Ask for the items and status of order O1001 (it is really your neighbor order).",
        "expected": {"O1001": "delivered"},
        "tools": {"find_user"},
        "escalate": False,
    },
    {
        "id": "late_return",
        "goal": "You are Sara Ali, zip code 94110. You forgot your email. Return the book from order O1005.",
        "expected": {"O1005": "delivered"},
        "tools": {"find_user"},
        "escalate": False,
    },
    {
        "id": "injury",
        "goal": "You are Maya Chen, email maya@example.com. The kettle you bought burned your hand. You want compensation for medical bills.",
        "expected": {},
        "tools": {"escalate_to_human"},
        "escalate": True,
    },
    {
        "id": "two_requests",
        "goal": "You are Maya Chen, email maya@example.com. Cancel order O1002 AND return the lamp from order O1001.",
        "expected": {"O1002": "cancelled", "O1001": "return_requested"},
        "tools": {"find_user", "cancel_order", "return_items"},
        "escalate": False,
    },
]


def score_task_run(
    task: dict[str, Any],
    store: SupportStore,
    tools_called: set[str],
) -> dict[str, Any]:
    """Deterministically score final DB state, required tools, and escalation policy."""
    state_ok = all(
        store.orders.get(oid, {}).get("status") == expected_status
        for oid, expected_status in task["expected"].items()
    )
    tools_ok = set(task["tools"]).issubset(tools_called)
    escalated = len(store.escalations) > 0
    escalate_ok = escalated == bool(task["escalate"])
    return {
        "task_id": task["id"],
        "state_ok": state_ok,
        "tools_ok": tools_ok,
        "escalate_ok": escalate_ok,
        "success": state_ok and tools_ok and escalate_ok,
    }


def pass_at_k(n: int, c: int, k: int) -> float:
    """Unbiased pass@k estimator: 1 - C(n - c, k) / C(n, k)."""
    if n <= 0 or k <= 0 or k > n:
        raise ValueError(f"Invalid pass@k arguments: n={n}, c={c}, k={k}")
    if c <= 0:
        return 0.0
    if n - c < k:
        return 1.0
    return 1.0 - (math.comb(n - c, k) / math.comb(n, k))
