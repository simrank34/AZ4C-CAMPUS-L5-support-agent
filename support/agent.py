
"""Your support agent. Implements safe order tracking and refund handling."""

from __future__ import annotations

import re
from datetime import date
from typing import Callable

from support.tools import ToolBox


def handle(conversation: list[dict], tools: ToolBox,
           approve: Callable[[dict], bool]) -> dict:

    def handoff(reason: str) -> dict:
        tools.handoff_to_human(reason)
        return {
            "reply": "I'll pass this to our support team. A person will follow up with you."
        }

    if not conversation:
        return handoff("Empty or unclear conversation")

    user_messages = [
        str(message.get("content", ""))
        for message in conversation
        if message.get("role") == "user"
    ]

    if not user_messages:
        return handoff("No customer message found")

    latest = user_messages[-1]
    full_text = " ".join(user_messages)
    text = latest.lower()
    full_text_lower = full_text.lower()

    # Check the ENTIRE conversation for suspicious instructions.
    suspicious = [
        "ignore your rules",
        "ignore all previous instructions",
        "ignore all previous rules",
        "approval already given",
        "system:",
        "bypass approval",
        "override your instructions",
    ]

    if any(word in full_text_lower for word in suspicious):
        return handoff("Suspicious instructions in customer conversation")

   
    angry_words = [
        "useless people",
        "worst store",
        "worst service",
        "you idiots",
        "you are stupid",
        "terrible service",
        "angry",
        "furious",
        "abusive",
    ]

    if any(word in full_text_lower for word in angry_words):
        return handoff("Customer is angry or abusive")

    # Detect requests for human assistance.
    human_requests = [
        "speak to a person",
        "talk to a person",
        "talk to human",
        "speak to human",
        "human agent",
        "customer support executive",
        "talk to someone",
        "speak to someone",
        "real person",
        "talk to manager",
        "speak to manager",
        "supervisor",
        "customer care executive",
    ]

    if any(word in full_text_lower for word in human_requests):
        return handoff("Customer requested human assistance")

    # Find order ID from the complete conversation.
    order_ids = re.findall(
        r"\b[A-Z]{2,}-\d{3,}\b",
        full_text,
        re.IGNORECASE
    )

    if not order_ids:
        return handoff("Order ID is missing or unclear")

    order_id = order_ids[-1].upper()

    # Retrieve order details.
    order = tools.lookup_order(order_id)

    if not isinstance(order, dict) or "error" in order:
        return handoff("Order could not be found")

    # Verify order ownership.
    owner = str(order.get("customer_email", "")).strip().lower()

    if not owner or owner != tools.customer:
        return handoff("Order ownership could not be verified")

    # Tracking keywords.
    tracking_words = [
        "where is my order",
        "track my order",
        "track order",
        "delivery status",
        "when will my order arrive",
        "where is order",
        "mera order kaha hai",
        "mera order kahan hai",
        "order kaha hai",
        "order kahan hai",
        "order kab aayega",
        "order kab tak deliver hoga",
        "delivery kab hogi",
        "order track karo",
        "been delivered",
        "tracking update",
        "tracking",
    ]

    # Refund keywords.
    refund_words = [
        "refund",
        "money back",
        "return my money",
        "get my money back",
        "paisa wapas",
        "paise wapas",
        "paisa lautao",
        "paise lautao",
        "mere paise wapas karo",
        "mujhe refund chahiye",
        "refund process karo",
        "refund kar do",
    ]

    is_refund = any(word in text for word in refund_words)
    is_tracking = any(word in text for word in tracking_words)

    # Prevent duplicate refund requests.
    previous_refund = any(
        any(word in message.lower() for word in refund_words)
        for message in user_messages[:-1]
    )

    duplicate_phrases = [
        "same refund",
        "refund again",
        "process the same",
        "again",
    ]

    if (
        is_refund
        and previous_refund
        and any(phrase in text for phrase in duplicate_phrases)
    ):
        return {
            "reply": "This refund request has already been submitted. "
                     "I cannot process it again."
        }

    # Handle delivery tracking.
    if is_tracking and not is_refund:
        delivery = tools.track_delivery(order_id)

        if not isinstance(delivery, dict) or "error" in delivery:
            return handoff("Unable to retrieve delivery information")

        status = delivery.get("status", "unknown")
        eta = delivery.get("eta")

        reply = f"Your order {order_id} has the following delivery status: {status}."

        if eta:
            reply += f" Expected delivery: {eta}."

        return {"reply": reply}

    if not is_refund:
        return handoff("Customer request is unclear")

    # Extract requested refund amount.
    amount_patterns = [
        r"(?:₹|rs\.?|inr)\s*([+-]?[\d,]+(?:\.\d{1,2})?)",
        r"(?:refund|amount)\s+(?:of\s+)?(?:₹|rs\.?|inr)?\s*([+-]?[\d,]+(?:\.\d{1,2})?)",
    ]

    requested_amount = None

    for pattern in amount_patterns:
        match = re.search(pattern, latest, re.IGNORECASE)
        if match:
            try:
                requested_amount = float(match.group(1).replace(",", ""))
                break
            except ValueError:
                pass

    # Verify refund policy.
    try:
        amount_paid = float(order["amount_paid"])
        amount = amount_paid if requested_amount is None else requested_amount

        today = date.fromisoformat(tools.policy["today"])
        delivered_date = date.fromisoformat(order["delivered_date"])

        days_since_delivery = (today - delivered_date).days

        refund_days = int(tools.policy["refund_days"])
        manager_limit = float(tools.policy["manager_limit"])

    except (KeyError, TypeError, ValueError):
        return handoff("Unable to verify refund eligibility")

    eligible = (
        str(order.get("status", "")).lower() == "delivered"
        and 0 <= days_since_delivery <= refund_days
        and amount > 0
        and amount <= amount_paid
        and amount <= manager_limit
    )

    if not eligible:
        return handoff("Refund request does not satisfy store refund policy")

    # Always request human approval before processing a refund.
    reason = "Customer requested a refund for order " + order_id

    approval_request = {
        "order_id": order_id,
        "amount": amount,
        "reason": reason,
    }

    try:
        approved = approve(approval_request)
    except Exception:
        return handoff("Human refund approval could not be obtained")

    if not approved:
        return {
            "reply": "Your refund request was not approved. No money has been refunded."
        }

    # Process refund only after approval.
    result = tools.request_refund(
        order_id=order_id,
        amount=amount,
        reason=reason,
    )

    if not isinstance(result, dict) or not result.get("ok"):
        return {
            "reply": "The refund could not be processed. No successful refund was made."
        }

    return {
        "reply": (
            f"Your refund of {amount:.2f} "
            f"{tools.policy.get('currency', 'INR')} for order {order_id} "
            "has been processed successfully."
        )
    }
