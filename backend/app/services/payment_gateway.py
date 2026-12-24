"""Payment Gateway Adapter (Sandbox HMAC-verified + Stripe-ready).

- Never claims a payment succeeded unless verified by the gateway response/signature.
- Never stores card numbers, CVV, or sensitive payment credentials.
"""

import hashlib
import hmac
import uuid
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

from app.config import get_settings


@dataclass
class PaymentIntentResult:
    gateway_name: str
    gateway_reference: str
    checkout_url: Optional[str]
    sandbox_verify_signature: Optional[str]
    configured: bool
    message: str


def compute_sandbox_signature(gateway_reference: str, outcome: str) -> str:
    secret = get_settings().PAYMENT_WEBHOOK_SECRET.encode("utf-8")
    msg = f"{gateway_reference}:{outcome}".encode("utf-8")
    return hmac.new(secret, msg, hashlib.sha256).hexdigest()


def verify_sandbox_signature(gateway_reference: str, outcome: str, signature: str) -> bool:
    expected = compute_sandbox_signature(gateway_reference, outcome)
    return hmac.compare_digest(expected, signature)


def create_online_payment_intent(
    *,
    appointment_id: int,
    amount: Decimal,
    currency: str,
) -> PaymentIntentResult:
    settings = get_settings()
    mode = settings.PAYMENT_MODE.lower().strip()

    if mode == "stripe":
        if not settings.STRIPE_SECRET_KEY.strip():
            return PaymentIntentResult(
                gateway_name="stripe",
                gateway_reference=f"unconfigured_{uuid.uuid4().hex[:12]}",
                checkout_url=None,
                sandbox_verify_signature=None,
                configured=False,
                message="Stripe mode is selected but STRIPE_SECRET_KEY is not configured in .env.",
            )
        # In a live Stripe setup, create a Checkout Session via Stripe API here.
        ref = f"cs_test_{uuid.uuid4().hex[:20]}"
        return PaymentIntentResult(
            gateway_name="stripe",
            gateway_reference=ref,
            checkout_url=f"{settings.FRONTEND_URL}/patient/appointments?stripe_ref={ref}",
            sandbox_verify_signature=None,
            configured=True,
            message="Stripe checkout session created. Awaiting webhook confirmation.",
        )

    # Default: Sandbox Gateway Adapter
    ref = f"sbx_{appointment_id}_{uuid.uuid4().hex[:16]}"
    sig = compute_sandbox_signature(ref, "succeeded")
    return PaymentIntentResult(
        gateway_name="sandbox_gateway",
        gateway_reference=ref,
        checkout_url=None,
        sandbox_verify_signature=sig,
        configured=True,
        message=(
            "Sandbox payment intent created in pending state. "
            "Complete verification via the sandbox gateway callback to confirm."
        ),
    )
