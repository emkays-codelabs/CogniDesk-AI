"""The policy table as a person can read it: every tool, its risk, and whether it can ever run."""

from app.core.config import get_settings
from app.schemas.policy import PolicyLimits, PolicyRow, PolicyView
from app.tools.context import build_context
from app.tools.factory import build_default_registry
from app.tools.policy import DEFAULT_POLICY, ToolPolicy


def get_policy_view() -> PolicyView:
    settings = get_settings()
    policy = ToolPolicy(settings)
    registry = build_default_registry(build_context())
    registered = {t["name"]: t["description"] for t in registry.list_tools()}
    rows = [
        PolicyRow(
            name=name,
            description=registered.get(name, "Refused: this action is never taken by the system."),
            risk=entry.risk,
            requires_approval=policy.requires_approval(name),
            prohibited=policy.is_prohibited(name),
            registered=name in registered,
        )
        for name, entry in DEFAULT_POLICY.items()
    ]
    return PolicyView(
        tools=rows,
        limits=PolicyLimits(
            refunds_require_approval=settings.approval_required_for_refunds,
            max_refund_without_approval=settings.max_refund_without_approval,
            approval_timeout_minutes=settings.approval_timeout_minutes,
            tool_timeout_seconds=settings.tool_timeout_seconds,
        ),
    )
