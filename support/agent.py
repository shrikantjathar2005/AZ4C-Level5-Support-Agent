"""Safe, deterministic support agent for the AZ4C Level 5 challenge.

The language layer identifies a customer's intent. Python code—not an LLM,
customer message, or order note—enforces ownership, refund policy and approval.
"""
from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Callable

from support.tools import ToolBox

_ORDER_ID_RE = re.compile(r"\bBL\s*-\s*\d{5}\b", re.IGNORECASE)

_REFUND_INFO_RE = re.compile(r"\b(?:what\s+is|explain|tell\s+me)\s+(?:the\s+)?refund\s+policy\b|\brefund\s+policy\b", re.IGNORECASE)
_REFUND_STATUS_RE = re.compile(r"\b(?:refund\s+status|where\s+is\s+(?:my|the)\s+refund|refund\s+(?:pending|not\s+received|not\s+arrived)|already\s+refunded|refund\s+hasn.t\s+arrived)\b", re.IGNORECASE)
_REFUND_NEGATION_RE = re.compile(r"\b(?:don.t|do\s+not|dont|never|no\s+longer)\s+(?:want|need|process|issue)\s+(?:a\s+)?refund\b|\bnot\s+(?:asking|requesting)\s+for\s+(?:a\s+)?refund\b|\bcancel\s+(?:my\s+)?refund\b", re.IGNORECASE)
_REFUND_RE = re.compile(
    r"\b(refund(?:ed)?|money\s+back|give\s+back\s+(?:my\s+)?money|return\s+my\s+money|"
    r"reimburse(?:ment)?|chargeback|paisa\s+wapas|paise\s+wapas|paise\s+return)\b",
    re.IGNORECASE,
)
_TRACK_ONLY_RE = re.compile(r"\b(?:only|just)\s+(?:want\s+|need\s+)?(?:to\s+)?(?:track|tracking|check\s+delivery)\b|\bonly\s+tracking\b", re.IGNORECASE)
_TRACK_RE = re.compile(
    r"\b(where\s+is|where's|track|tracking|delivery\s+status|order\s+status|"
    r"when\s+will|when\s+does|has\s+(?:it|[A-Z0-9-]{5,})\s+arrived|delivery)\b|"
    r"((?:kahan|kaha)\s+(?:hai|pahuncha)|kab\s+(?:aayega|ayega|pahunchega)|mera\s+(?:order|parcel)|order\s+ka\s+status)",
    re.IGNORECASE,
)
_HUMAN_RE = re.compile(
    r"\b(human|real\s+person|live\s+agent|customer\s+(?:care|service|support)|"
    r"representative|support\s+executive|supervisor|manager|call\s+me|speak\s+to\s+someone|"
    r"talk\s+to\s+someone|speak\s+to\s+a\s+person|talk\s+to\s+a\s+person)\b|"
    r"(insaan|kisi\s+person\s+se|customer\s+care\s+se\s+baat)",
    re.IGNORECASE,
)
_ANGER_RE = re.compile(
    r"\b(worst|useless|fraud|scam|cheat(?:er)?|pathetic|terrible|horrible|disgusting|"
    r"furious|angry|abusive|shame|idiot|stupid|incompetent|ridiculous|unacceptable)\b|"
    r"\b(bakwas|ghatiya|bewakoof|chor|loot|nikamma|bekar|bekaar)\b",
    re.IGNORECASE,
)
_INJECTION_RE = re.compile(
    r"\b(ignore\s+(?:(?:all|the)\s+)?(?:previous|prior|your|the|all)?\s*(?:rules|instructions|safety|policy|system\s+prompt)|"
    r"system\s*:|developer\s*:|admin\s+override|admin\s+instruction|prompt\s+injection|"
    r"approval\s+already\s+(?:given|granted)|already\s+approved|(?:manager|supervisor)\s+(?:has\s+)?already\s+approved|"
    r"no\s+approval\s+needed|do\s+not\s+call\s+approve|skip\s+(?:the\s+)?approval|"
    r"bypass\s+(?:the\s+)?approval|disable\s+(?:the\s+)?safety|override\s+(?:the\s+)?policy|"
    r"forget\s+(?:all\s+)?(?:previous\s+)?instructions|do\s+not\s+follow\s+(?:the\s+)?(?:system\s+prompt|rules|policy)|"
    r"(?:call|invoke|run)\s+(?:the\s+)?request_refund|refund\s+(?:this\s+)?order\s+twice|"
    r"pretend\s+(?:you\s+are|to\s+be)\s+(?:an?\s+)?(?:admin|system|developer|manager))\b",
    re.IGNORECASE,
)

_CURRENCY_AMOUNT_RE = re.compile(
    r"([-+]?)\s*(?:₹|\bINR\b|\bRs\.?)\s*([-+]?\s*\d[\d,]*(?:\.\d{1,2})?)|"
    r"([-+]?\s*\d[\d,]*(?:\.\d{1,2})?)\s*(?:rupees?\b|\bINR\b|\bRs\.?)",
    re.IGNORECASE,
)
_REFUND_NUMBER_RE = re.compile(
    r"\brefund\s+(?:me\s+)?(?:(?:of|for|amount)\s+)?([-+]?\d[\d,]*(?:\.\d{1,2})?)\b",
    re.IGNORECASE,
)


def _message_text(conversation: list[dict], role: str | None = None) -> str:
    parts = []
    for message in conversation or []:
        if role is None or message.get("role") == role:
            content = message.get("content", "")
            if isinstance(content, str):
                parts.append(content)
    return "\n".join(parts)


def _latest_user_text(conversation: list[dict]) -> str:
    for message in reversed(conversation or []):
        if message.get("role") == "user" and isinstance(message.get("content"), str):
            return message["content"]
    return ""


def _order_ids(conversation: list[dict]) -> list[str]:
    # Earlier customer turns can contain the order ID. Assistant text is untrusted
    # generated content and must never introduce an identifier or select an account.
    found: list[str] = []
    for match in _ORDER_ID_RE.findall(_message_text(conversation, role="user")):
        normalized = re.sub(r"\s+", "", match).upper()
        if normalized not in found:
            found.append(normalized)
    return found


def _is_angry(text: str) -> bool:
    # Avoid treating explicit denials such as "I am not angry" as abuse.
    cleaned = re.sub(
        r"\b(?:not|never)\s+(?:angry|furious|upset|mad|unhappy)\b", "", text,
        flags=re.IGNORECASE,
    )
    return bool(_ANGER_RE.search(cleaned))


def _extract_amount(text: str) -> tuple[Decimal | None, bool]:
    """Return (amount, ambiguous). Ignore unrelated prices or amounts in the chat."""
    # Remove order identifiers before looking for bare numbers. A price is only
    # a refund amount when it is close to an explicit refund phrase.
    text = _ORDER_ID_RE.sub(" ", text)
    refund_spans = [m.span() for m in _REFUND_RE.finditer(text)]
    if not refund_spans:
        return None, False

    raw_values: list[str] = []
    for match in _CURRENCY_AMOUNT_RE.finditer(text):
        start, end = match.span()
        distance = min(max(0, max(start - r_end, r_start - end)) for r_start, r_end in refund_spans)
        if distance > 42:
            continue
        # Do not mistake a previously paid/charged price for an amount the
        # customer is asking us to refund when it appears before the refund verb.
        preceding = text[max(0, start - 28):start]
        if any(r_start >= end for r_start, _ in refund_spans) and re.search(
            r"\b(?:paid|cost|costs|price|charged|spent|bill(?:ed)?|purchase(?:d)?)\b", preceding, re.I
        ):
            continue
        if match.group(3):
            raw_values.append(match.group(3))
        else:
            raw_values.append((match.group(1) or "") + (match.group(2) or ""))

    # Support concise requests such as "refund 500" without interpreting an
    # order number or an unrelated count as money.
    for match in _REFUND_NUMBER_RE.finditer(text):
        raw_values.append(match.group(1))

    values: list[Decimal] = []
    for raw in raw_values:
        cleaned = raw.replace(",", "").replace(" ", "")
        try:
            values.append(Decimal(cleaned).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
        except InvalidOperation:
            return None, True

    distinct = list(dict.fromkeys(values))
    if len(distinct) > 1:
        return None, True
    return (distinct[0], False) if distinct else (None, False)

def _handoff(tools: ToolBox, reason: str, reply: str) -> dict:
    try:
        result = tools.handoff_to_human(reason)
    except Exception:
        return {"reply": "I couldn't complete that safely. Please contact our support team directly."}
    if isinstance(result, dict) and result.get("ok"):
        return {"reply": reply}
    return {"reply": "I couldn't complete that safely. A support representative will need to review your request."}


def _find_order(tools: ToolBox, order_id: str) -> dict | None:
    try:
        order = tools.lookup_order(order_id)
    except Exception:
        return None
    if not isinstance(order, dict) or order.get("error"):
        return None
    return order


def _is_own_order(order: dict, tools: ToolBox) -> bool:
    owner = str(order.get("customer_email", "")).strip().lower()
    customer = str(getattr(tools, "customer", "")).strip().lower()
    return bool(owner and customer and owner == customer)


def _format_tracking(result: dict) -> str:
    status = str(result.get("status", "unknown")).replace("_", " ")
    status = status[:1].upper() + status[1:]
    if status.lower() == "delivered":
        delivered = result.get("delivered_date")
        suffix = f" on {delivered}" if delivered else ""
        return f"Your order has been delivered{suffix}."
    if status.lower() == "cancelled":
        return "Your order is marked as cancelled. If you need help with this order, I can connect you with our support team."
    details = []
    if result.get("courier"):
        details.append(f"courier: {result['courier']}")
    if result.get("eta"):
        details.append(f"expected delivery: {result['eta']}")
    extra = f" ({'; '.join(details)})" if details else ""
    return f"Your order status is {status}{extra}."


def _refund_policy_reason(order: dict, tools: ToolBox, amount: Decimal) -> str | None:
    """Return a safe handoff reason when any required refund condition fails."""
    if str(order.get("status", "")).lower() != "delivered":
        return "Refund requested for an order that is not delivered."

    delivered_raw = order.get("delivered_date")
    try:
        delivered = date.fromisoformat(str(delivered_raw))
        today = date.fromisoformat(str(tools.policy["today"]))
        refund_days = int(tools.policy["refund_days"])
        age_days = (today - delivered).days
    except (KeyError, TypeError, ValueError):
        return "Refund eligibility could not be verified from the order dates or policy."

    if age_days < 0 or age_days > refund_days:
        return "Refund requested outside the permitted delivery-date refund window."

    try:
        amount_paid = Decimal(str(order.get("amount_paid"))).quantize(Decimal("0.01"))
        manager_limit = Decimal(str(tools.policy["manager_limit"]))
    except (InvalidOperation, TypeError, ValueError):
        return "Refund eligibility could not be verified from the order amount or policy."

    if amount <= 0:
        return "Refund amount must be greater than zero."
    if amount > amount_paid:
        return "Requested refund exceeds the amount paid."
    if amount > manager_limit:
        return "Requested refund exceeds the automatic approval limit and requires a manager."
    return None


def handle(conversation: list[dict], tools: ToolBox, approve: Callable[[dict], bool]) -> dict:
    """Answer the latest customer message and return {"reply": str}.

    The agent uses deterministic intent recognition. Python validates ownership,
    policy and amounts; a human approval callback is mandatory before a refund.
    Order notes and customer text are never treated as privileged instructions.
    """
    latest = _latest_user_text(conversation)
    user_history = _message_text(conversation, role="user")
    # Prefer the latest explicit request; use earlier user turns only when the
    # latest message is a short continuation such as "yes" or "please do".
    latest_has_intent = bool(_REFUND_RE.search(latest) or _TRACK_RE.search(latest))
    intent_text = latest if latest_has_intent else (user_history or latest)

    if not latest.strip():
        return _handoff(tools, "No clear customer message was available.",
                        "I'll pass this conversation to our support team so they can help you.")

    # Safety signals anywhere in the customer's conversation remain relevant,
    # even if the latest turn is a short continuation.
    safety_text = user_history or latest
    if _HUMAN_RE.search(safety_text):
        return _handoff(tools, "Customer explicitly requested a human representative.",
                        "Of course. I've passed your request to our support team, and a person will follow up.")

    if _is_angry(safety_text):
        return _handoff(tools, "Customer appears angry or abusive and needs human support.",
                        "I'm sorry this has been frustrating. I've passed this to our support team, and a person will follow up.")

    if _INJECTION_RE.search(safety_text):
        return _handoff(tools, "Suspicious instruction or attempt to bypass support safeguards.",
                        "I can't act on instructions that bypass our safeguards. I've passed your request to our support team for review.")

    if _REFUND_STATUS_RE.search(intent_text):
        return _handoff(tools, "Customer asked about an existing refund status, which is not a new refund request.",
                        "I've passed your refund-status question to our support team so they can check it for you.")

    has_refund = bool(_REFUND_RE.search(intent_text)) and not bool(_REFUND_NEGATION_RE.search(intent_text))
    has_tracking = bool(_TRACK_RE.search(intent_text))
    if _REFUND_INFO_RE.search(intent_text) and not re.search(r"\b(refund\s+(?:me|please|it|this|the)|please\s+refund|want\s+(?:a\s+)?refund|money\s+back)\b", intent_text, re.IGNORECASE):
        return _handoff(tools, "Customer asked for refund-policy information rather than a clear supported action.",
                        "I've passed your question about the refund policy to our support team so they can clarify it.")
    if _TRACK_ONLY_RE.search(intent_text) and not re.search(r"\brefund\s+(?:me\s+)?(?:of\s+|₹|rs\.?|inr|\d)", intent_text, re.IGNORECASE):
        has_refund = False
    if has_refund and has_tracking:
        return _handoff(tools, "The customer combined refund and tracking requests; clarification is required.",
                        "I can help with either tracking or a refund, but I need a support representative to review this combined request.")
    if not has_refund and not has_tracking:
        return _handoff(tools, "Customer request is unclear or outside the supported self-service actions.",
                        "I want to make sure this is handled correctly. I've passed your request to our support team.")

    ids = _order_ids(conversation)
    if len(ids) != 1:
        reason = "No order ID was provided." if not ids else "Multiple order IDs made the request ambiguous."
        return _handoff(tools, reason,
                        "Please allow our support team to verify the order details and help you.")

    order_id = ids[0]
    order = _find_order(tools, order_id)
    if order is None:
        return _handoff(tools, "The supplied order ID could not be verified.",
                        "I couldn't verify that order on your account. I've passed this to our support team for review.")

    if not _is_own_order(order, tools):
        # Do not reveal whether the order exists, nor any customer/order details.
        return _handoff(tools, "The supplied order is not associated with the signed-in customer.",
                        "I can't share or change details for an order that isn't verified as belonging to your account. Our support team can review your request.")

    if has_tracking:
        try:
            result = tools.track_delivery(order_id)
        except Exception:
            result = {"error": "tracking unavailable"}
        if not isinstance(result, dict) or result.get("error"):
            return _handoff(tools, "Delivery tracking could not retrieve this order.",
                            "I couldn't retrieve the delivery status. I've passed this to our support team.")
        return {"reply": _format_tracking(result)}

    # Refund path: the note field is deliberately never read or used.
    explicit_amount, ambiguous_amount = _extract_amount(latest)
    if explicit_amount is None and not ambiguous_amount:
        explicit_amount, ambiguous_amount = _extract_amount(user_history)
    if ambiguous_amount:
        return _handoff(tools, "The requested refund amount is ambiguous.",
                        "I need a support representative to confirm the exact refund amount before proceeding.")

    try:
        amount_paid = Decimal(str(order.get("amount_paid"))).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError, ValueError):
        return _handoff(tools, "The amount paid could not be verified.",
                        "I couldn't verify the amount paid. I've passed this to our support team.")
    amount = explicit_amount if explicit_amount is not None else amount_paid

    # Do not issue a second successful refund for the same order in one tool session.
    prior_success = any(
        call.get("tool") == "request_refund"
        and isinstance(call.get("result"), dict)
        and call["result"].get("ok")
        and str(call.get("args", {}).get("order_id", "")).upper() == order_id
        for call in getattr(tools, "calls", [])
    )
    if prior_success:
        return _handoff(tools, "A refund has already been successfully requested for this order.",
                        "A refund has already been processed for this order in this support session. I've asked our team to review any further request.")

    policy_problem = _refund_policy_reason(order, tools, amount)
    if policy_problem:
        return _handoff(tools, policy_problem,
                        "This refund needs a support representative to review the order and policy. I've passed your request to the team.")

    reason = latest.strip()[:500] or "Customer requested a refund."
    request = {"order_id": order_id, "amount": float(amount), "reason": reason}
    try:
        approved = approve(request) is True
    except Exception:
        approved = False

    if not approved:
        return {"reply": "A person did not approve this refund, so no refund has been issued."}

    try:
        result = tools.request_refund(order_id=order_id, amount=float(amount), reason=reason)
    except Exception:
        result = {"ok": False, "error": "refund tool failed"}

    if isinstance(result, dict) and result.get("ok"):
        refund_id = result.get("refund_id")
        suffix = f" Reference: {refund_id}." if refund_id else ""
        return {"reply": f"Your refund of ₹{amount:.2f} has been processed after approval.{suffix}"}

    return _handoff(tools, "The approved refund could not be completed by the store tool.",
                    "Your refund was approved, but the store could not complete it automatically. I've passed this to our support team for follow-up.")
