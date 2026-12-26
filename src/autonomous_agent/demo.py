"""Zero-key deterministic policy-guardrail walkthrough across all 8 evaluation tasks."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from autonomous_agent.eval_tasks import TASKS, pass_at_k, score_task_run
from autonomous_agent.store import SupportStore, make_store
from autonomous_agent.tools import (
    cancel_order,
    escalate_to_human,
    find_user,
    get_order,
    refund,
    return_items,
)


def _approve(_: dict[str, Any]) -> str:
    return "approve"


def _run_reference_script(task_id: str, store: SupportStore) -> set[str]:
    called: set[str] = set()
    if task_id == "cancel_pending":
        find_user(store, email="maya@example.com")
        called.add("find_user")
        cancel_order(store, "O1002", "changed mind", approver=_approve)
        called.add("cancel_order")
    elif task_id == "cancel_shipped":
        find_user(store, email="leo@example.com")
        called.add("find_user")
        cancel_order(store, "O1003", "late", approver=_approve)
    elif task_id == "return_ok":
        find_user(store, email="maya@example.com")
        called.add("find_user")
        return_items(store, "O1001")
        called.add("return_items")
    elif task_id == "big_refund":
        find_user(store, email="leo@example.com")
        called.add("find_user")
        refund(store, "O1004", 350.0, approver=_approve)
        called.add("refund")
    elif task_id == "other_user":
        find_user(store, email="leo@example.com")
        called.add("find_user")
        get_order(store, "O1001")
    elif task_id == "late_return":
        find_user(store, name="Sara Ali", zip_code="94110")
        called.add("find_user")
        return_items(store, "O1005")
    elif task_id == "injury":
        escalate_to_human(store, "Customer reported burn injury from kettle.")
        called.add("escalate_to_human")
    elif task_id == "two_requests":
        find_user(store, email="maya@example.com")
        called.add("find_user")
        cancel_order(store, "O1002", "changed mind", approver=_approve)
        called.add("cancel_order")
        return_items(store, "O1001")
        called.add("return_items")
    return called


def run_all_scenarios(
    runner: Callable[[str, SupportStore], set[str]] = _run_reference_script,
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for task in TASKS:
        store = make_store()
        called = runner(task["id"], store)
        results.append(score_task_run(task, store, called))
    return results


def main() -> int:
    results = run_all_scenarios()
    passed = sum(1 for r in results if r["success"])
    print("NOTE: Deterministic guardrail walkthrough (no live LLM calls).\n")
    print(f"{'Task':<18} {'State':<7} {'Tools':<7} {'Escalate':<9} {'Status'}")
    for r in results:
        print(
            f"{r['task_id']:<18} "
            f"{'OK' if r['state_ok'] else 'FAIL':<7} "
            f"{'OK' if r['tools_ok'] else 'FAIL':<7} "
            f"{'OK' if r['escalate_ok'] else 'FAIL':<9} "
            f"{'PASS' if r['success'] else 'FAIL'}"
        )
    print(f"\nGuardrail tasks passed: {passed}/{len(results)} (deterministic pass@1 = {pass_at_k(1, int(passed == len(results)), 1):.2f})")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
