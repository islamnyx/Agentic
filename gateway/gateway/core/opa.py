"""Open Policy Agent client for the governance gateway (Phase 2+6).

Evaluates the normalized policy input (who/what/on_what/context) against the
Rego policies loaded in the OPA sidecar and returns a structured decision.

Phase 6 adds session-aware rule evaluation for trust label propagation.
"""

from typing import Any

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from gateway.core.config import settings
from gateway.core.session_context import session_rule


class PolicyDecision:
    """Structured result of an OPA policy evaluation."""

    def __init__(
        self,
        decision: str,
        reasons: list[str],
        allow: bool,
        deny: bool,
        require_approval: bool,
        raw: dict[str, Any] | None = None,
    ):
        self.decision = decision  # "allowed" | "denied" | "require_approval"
        self.reasons = reasons
        self.allow = allow
        self.deny = deny
        self.require_approval = require_approval
        self.raw = raw or {}

    def __repr__(self) -> str:
        return f"PolicyDecision(decision={self.decision!r}, reasons={self.reasons})"


async def evaluate_policy(input_doc: dict[str, Any]) -> PolicyDecision:
    """Send `input_doc` to OPA and return the evaluated decision.

    Falls back to a safe deny decision if OPA is unreachable.
    """
    url = f"{settings.OPA_URL}{settings.OPA_POLICY_PATH}"
    payload = {"input": input_doc}

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            result = resp.json().get("result", {})
    except Exception:
        # OPA unreachable: fail closed (deny) unless dry-run is on.
        if settings.POLICY_DRY_RUN:
            return PolicyDecision(
                decision="allowed",
                reasons=["dry-run: OPA unreachable, call permitted"],
                allow=True,
                deny=False,
                require_approval=False,
            )
        return PolicyDecision(
            decision="denied",
            reasons=["OPA policy engine unreachable"],
            allow=False,
            deny=True,
            require_approval=False,
        )

    # Rego can return both allow and require_approval. Denial takes precedence.
    if not isinstance(result, dict) or any(
        type(result.get(key)) is not bool for key in ("allow", "deny", "require_approval")
    ):
        return PolicyDecision("denied", ["Invalid OPA policy result"], False, True, False)

    decision = "denied"
    if not result["deny"]:
        if result["require_approval"]:
            decision = "require_approval"
        elif result["allow"]:
            decision = "allowed"

    reasons = result.get("reasons", [])
    if isinstance(reasons, str):
        reasons = [reasons]
    if (
        result.get("decision", decision) != decision
        or not isinstance(reasons, list)
        or not all(isinstance(r, str) for r in reasons)
    ):
        return PolicyDecision("denied", ["Inconsistent OPA policy result"], False, True, False)

    return PolicyDecision(
        decision,
        reasons,
        decision == "allowed",
        decision == "denied",
        decision == "require_approval",
        result,
    )


async def enforce_session_policy(
    db: AsyncSession, doc: dict[str, Any], connector: str, base: PolicyDecision
) -> PolicyDecision:
    """Apply restrictions to an OPA decision using the same database transaction."""
    if base.deny:
        return base
    restriction = await session_rule(db, doc, connector)
    if restriction is None:
        return base
    action, reason = restriction
    reasons = base.reasons if base.require_approval else []
    return PolicyDecision(
        action, [*reasons, reason], False, action == "denied", action == "require_approval"
    )
