"""Code-enforced support tools with ownership checks and human-approval interrupts."""

from __future__ import annotations

import json
import math
from typing import Any, Callable

from autonomous_agent.store import SupportStore

ApprovalCallback = Callable[[dict[str, Any]], str]
REFUND_APPROVAL_THRESHOLD_USD = 200.0
RETURN_WINDOW_DAYS = 30


def _auto_reject(_: dict[str, Any]) -> str:
    return "reject"


def check_owner(store: SupportStore, order_id: str) -> tuple[dict[str, Any] | None, str | None]:
    """Enforce verified identity and strict order ownership."""
    if store.verified_user is None:
        return None, "Refused: verify the customer first with find_user."
    order = store.orders.get(order_id)
    if not order or order["user"] != store.verified_user:
        return None, "Refused: no such order for this customer."
    return order, None


def find_user(
    store: SupportStore,
    *,
    email: str = "",
    name: str = "",
    zip_code: str = "",
) -> str:
    """Verify a customer by email OR full name + zip code."""
    norm_email = email.strip().lower()
    norm_name = name.strip().lower()
    norm_zip = zip_code.strip()

    for user_id, user in store.users.items():
        by_email = bool(norm_email) and user["email"] == norm_email
        by_name = bool(norm_name and norm_zip) and (
            user["name"].lower() == norm_name and user["zip"] == norm_zip
        )
        if by_email or by_name:
            store.verified_user = user_id
            orders = [oid for oid, o in store.orders.items() if o["user"] == user_id]
            return json.dumps({"user_id": user_id, "name": user["name"], "orders": orders})
    return "No customer found with those details."


def get_order(store: SupportStore, order_id: str) -> str:
    """Return status, items, total, and days since delivery for a verified owner's order."""
    order, error = check_owner(store, order_id)
    return error or json.dumps(order)


def cancel_order(
    store: SupportStore,
    order_id: str,
    reason: str,
    *,
    approver: ApprovalCallback | None = None,
) -> str:
    """Cancel a PENDING order. Always requires human approval."""
    order, error = check_owner(store, order_id)
    if error or order is None:
        return error or "Refused: order not found."
    if order["status"] != "pending":
        return f"Refused: order is {order['status']}. Only pending orders can be cancelled."
    callback = approver or _auto_reject
    decision = callback({"action": "cancel_order", "order_id": order_id, "reason": reason})
    store.approvals.append(("cancel_order", order_id, decision))
    if decision != "approve":
        return "A human reviewer rejected the cancellation."
    order["status"] = "cancelled"
    return "Order cancelled."


def return_items(store: SupportStore, order_id: str) -> str:
    """Start a return for a DELIVERED order within 30 days of delivery."""
    order, error = check_owner(store, order_id)
    if error or order is None:
        return error or "Refused: order not found."
    if order["status"] != "delivered" or order.get("days_since_delivery", 999) > RETURN_WINDOW_DAYS:
        return "Refused: only delivered orders within 30 days can be returned."
    order["status"] = "return_requested"
    return "Return started. A shipping label was emailed."


def refund(
    store: SupportStore,
    order_id: str,
    amount: float,
    *,
    approver: ApprovalCallback | None = None,
) -> str:
    """Refund a DELIVERED/RETURN_REQUESTED order. Rejects non-positive/NaN/over-total amounts."""
    order, error = check_owner(store, order_id)
    if error or order is None:
        return error or "Refused: order not found."
    if not math.isfinite(amount) or amount <= 0:
        return "Refused: refund amount must be a finite number greater than 0."
    if order["status"] not in ("delivered", "return_requested") or amount > order["total"]:
        return "Refused: refund not allowed for this order or amount."
    if amount > REFUND_APPROVAL_THRESHOLD_USD:
        callback = approver or _auto_reject
        decision = callback({"action": "refund", "order_id": order_id, "amount": amount})
        store.approvals.append(("refund", order_id, decision))
        if decision != "approve":
            return "A human reviewer rejected the refund."
    order["status"] = "refunded"
    return f"Refunded {amount:.2f} USD."


def escalate_to_human(store: SupportStore, summary: str) -> str:
    """Hand conversation to a human reviewer for injury, legal threats, or out-of-policy asks."""
    clean = summary.strip()
    if not clean:
        return "Refused: escalation summary is required."
    store.escalations.append(clean)
    return "Handed to a human agent. They will contact the customer within 24 hours."
