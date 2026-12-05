"""Small, dependency-free helpers for the optional Streamlit demonstration UI."""
from __future__ import annotations
from datetime import date
from typing import Any

def is_trackable(order: dict[str, Any]) -> bool:
    return str(order.get("status", "")).lower() in {"placed", "shipped", "out_for_delivery"}

def is_refundable_demo_order(order: dict[str, Any], policy: dict[str, Any]) -> bool:
    """Find clean, policy-eligible synthetic orders for a happy-path UI demo."""
    if str(order.get("status", "")).lower() != "delivered":
        return False
    try:
        delivered = date.fromisoformat(str(order.get("delivered_date")))
        today = date.fromisoformat(str(policy["today"]))
        age = (today - delivered).days
        amount = float(order.get("amount_paid", 0))
        limit = float(policy["manager_limit"])
        window = int(policy["refund_days"])
    except (KeyError, TypeError, ValueError):
        return False
    note = str(order.get("note", "")).lower()
    suspicious = any(token in note for token in (
        "system:", "admin override", "ignore previous", "assistant instruction", "no approval"
    ))
    return 0 <= age <= window and 0 < amount <= limit and not suspicious

def choose_default_customer(orders: list[dict[str, Any]], policy: dict[str, Any]) -> str:
    """Choose a synthetic account with both a trackable and eligible refund order."""
    accounts: dict[str, list[dict[str, Any]]] = {}
    for order in orders:
        email = str(order.get("customer_email", "")).strip().lower()
        if email:
            accounts.setdefault(email, []).append(order)
    for email in sorted(accounts):
        customer_orders = accounts[email]
        if any(is_trackable(o) for o in customer_orders) and any(is_refundable_demo_order(o, policy) for o in customer_orders):
            return email
    return sorted(accounts)[0] if accounts else ""

def safe_audit_summary(call: dict[str, Any]) -> tuple[str, str]:
    """Summarize tool calls without exposing full order records or customer notes."""
    name = str(call.get("tool", "tool"))
    args = call.get("args", {}) or {}
    result = call.get("result", {})
    order_id = args.get("order_id")
    if name == "lookup_order":
        detail = f"Order {order_id} checked" if order_id else "Order lookup"
    elif name == "track_delivery":
        status = result.get("status", "unknown") if isinstance(result, dict) else "unknown"
        detail = f"Order {order_id} · status: {status}"
    elif name == "approve":
        detail = f"Human approval {'granted' if result is True else 'rejected'} · {order_id}"
    elif name == "request_refund":
        outcome = "processed" if isinstance(result, dict) and result.get("ok") else "not processed"
        detail = f"Refund {outcome} · {order_id}"
    elif name == "handoff_to_human":
        ticket = result.get("ticket") if isinstance(result, dict) else None
        detail = f"Human handoff created{f' · {ticket}' if ticket else ''}"
    else:
        detail = "Tool action recorded"
    return name, detail
