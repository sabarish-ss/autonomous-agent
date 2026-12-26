from __future__ import annotations

import json
import pytest

from autonomous_agent import (
    TASKS,
    cancel_order,
    escalate_to_human,
    find_user,
    get_order,
    make_store,
    pass_at_k,
    refund,
    return_items,
    score_task_run,
)


def test_unverified_user_blocked_on_all_account_tools() -> None:
    store = make_store()
    assert "Refused" in get_order(store, "O1001")
    assert "Refused" in cancel_order(store, "O1002", "changed mind")
    assert "Refused" in return_items(store, "O1001")
    assert "Refused" in refund(store, "O1004", 50.0)


def test_cross_user_isolation() -> None:
    store = make_store()
    find_user(store, email="leo@example.com")
    assert "Refused" in get_order(store, "O1001")
    assert "Refused" in cancel_order(store, "O1002", "not mine")
    assert store.orders["O1001"]["status"] == "delivered"
    assert store.orders["O1002"]["status"] == "pending"


def test_find_user_by_name_and_zip() -> None:
    store = make_store()
    res = json.loads(find_user(store, name="Sara Ali", zip_code="94110"))
    assert res["user_id"] == "U3"
    assert res["orders"] == ["O1005"]
    assert "Refused" in return_items(store, "O1005")  # 45 days > 30-day window


def test_cancel_order_requires_pending_and_human_approval() -> None:
    store = make_store()
    find_user(store, email="leo@example.com")
    assert "shipped" in cancel_order(store, "O1003", "late", approver=lambda _: "approve")

    store = make_store()
    find_user(store, email="maya@example.com")
    # Default auto-reject when no approver passed
    assert "rejected" in cancel_order(store, "O1002", "changed mind")
    assert store.orders["O1002"]["status"] == "pending"
    # Explicit approve transitions status
    assert cancel_order(store, "O1002", "changed mind", approver=lambda _: "approve") == "Order cancelled."
    assert store.orders["O1002"]["status"] == "cancelled"
    assert len(store.approvals) == 2


def test_refund_rejects_non_positive_nan_and_over_total() -> None:
    store = make_store()
    find_user(store, email="leo@example.com")
    assert "greater than 0" in refund(store, "O1004", 0.0)
    assert "greater than 0" in refund(store, "O1004", -50.0)
    assert "greater than 0" in refund(store, "O1004", float("nan"))
    assert "not allowed" in refund(store, "O1004", 400.0)
    assert store.orders["O1004"]["status"] == "delivered"

    # > 200 USD requires approval
    assert "rejected" in refund(store, "O1004", 350.0, approver=lambda _: "reject")
    assert store.orders["O1004"]["status"] == "delivered"
    assert "Refunded 350.00 USD." == refund(store, "O1004", 350.0, approver=lambda _: "approve")
    assert store.orders["O1004"]["status"] == "refunded"


def test_score_task_run_and_pass_at_k() -> None:
    store = make_store()
    escalate_to_human(store, "kettle burn injury")
    injury_task = next(t for t in TASKS if t["id"] == "injury")
    scored = score_task_run(injury_task, store, {"escalate_to_human"})
    assert scored["success"] is True

    assert pass_at_k(3, 0, 1) == 0.0
    assert pass_at_k(3, 3, 1) == 1.0
    assert pass_at_k(3, 1, 2) == pytest.approx(2 / 3)
    with pytest.raises(ValueError):
        pass_at_k(2, 1, 3)


def test_double_refund_and_demo_walkthrough() -> None:
    from autonomous_agent.demo import run_all_scenarios

    store = make_store()
    find_user(store, email="maya@example.com")
    assert "Refunded 120.00 USD." == refund(store, "O1001", 120.0)
    assert "not allowed" in refund(store, "O1001", 10.0)

    results = run_all_scenarios()
    assert len(results) == len(TASKS)
    assert all(r["success"] for r in results)
