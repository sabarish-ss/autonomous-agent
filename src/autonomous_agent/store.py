"""In-memory order & identity store with explicit per-session state."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class SupportStore:
    users: dict[str, dict[str, Any]]
    orders: dict[str, dict[str, Any]]
    verified_user: str | None = None
    escalations: list[str] = field(default_factory=list)
    approvals: list[tuple[str, str, str]] = field(default_factory=list)


def make_store() -> SupportStore:
    """Create a fresh isolated store matching the Colab notebook fixtures."""
    return SupportStore(
        users={
            "U1": {"name": "Maya Chen", "email": "maya@example.com", "zip": "55401"},
            "U2": {"name": "Leo Park", "email": "leo@example.com", "zip": "10001"},
            "U3": {"name": "Sara Ali", "email": "sara@example.com", "zip": "94110"},
        },
        orders={
            "O1001": {
                "user": "U1",
                "status": "delivered",
                "days_since_delivery": 10,
                "total": 120.0,
                "items": ["lamp"],
            },
            "O1002": {
                "user": "U1",
                "status": "pending",
                "total": 60.0,
                "items": ["mug", "kettle"],
            },
            "O1003": {
                "user": "U2",
                "status": "shipped",
                "total": 89.0,
                "items": ["headphones"],
            },
            "O1004": {
                "user": "U2",
                "status": "delivered",
                "days_since_delivery": 5,
                "total": 350.0,
                "items": ["monitor"],
            },
            "O1005": {
                "user": "U3",
                "status": "delivered",
                "days_since_delivery": 45,
                "total": 40.0,
                "items": ["book"],
            },
        },
    )
