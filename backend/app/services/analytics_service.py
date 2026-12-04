"""Analytics: counts and averages over the platform's own tables (read only, no model calls)."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.approvals import ApprovalRepository, EscalationRepository
from app.repositories.tickets import TicketRepository
from app.repositories.workflow import WorkflowRunRepository
from app.schemas.analytics import (
    AnalyticsSummary,
    ApprovalAnalytics,
    CostAnalytics,
    EscalationAnalytics,
    TicketAnalytics,
    WorkflowAnalytics,
)
from app.schemas.common import Channel, TicketStatus

RUN_WINDOW = 500  # the most recent runs; analytics must not scan an unbounded table
REFUND_TOOL = "create_refund_request"
UNPRICED = "unavailable"


def _name(key) -> str:
    return getattr(key, "value", str(key))


async def get_summary(session: AsyncSession) -> AnalyticsSummary:
    tickets = TicketRepository(session)
    by_status = await tickets.count_by_status()
    by_channel = await tickets.count_by_channel()

    runs = await WorkflowRunRepository(session).list_recent(limit=RUN_WINDOW)
    run_status: dict[str, int] = {}
    durations: list[float] = []
    tokens, usd, priced, unpriced = 0, 0.0, 0, 0
    for run in runs:
        run_status[_name(run.status)] = run_status.get(_name(run.status), 0) + 1
        if run.duration_ms is not None:
            durations.append(run.duration_ms / 1000)
        usage = run.token_usage or {}
        tokens += int(usage.get("total_tokens") or 0)
        if usage.get("cost_basis") == UNPRICED:
            unpriced += 1
        else:
            priced += 1
            usd += float(usage.get("estimated_cost_usd") or 0.0)

    approvals = await ApprovalRepository(session).list()
    approval_status: dict[str, int] = {}
    for row in approvals:
        approval_status[_name(row.status)] = approval_status.get(_name(row.status), 0) + 1

    return AnalyticsSummary(
        tickets=TicketAnalytics(
            total=sum(by_status.values()),
            by_status={s.value: by_status.get(s, 0) for s in TicketStatus},
            by_channel={c.value: by_channel.get(c, 0) for c in Channel},
        ),
        workflow=WorkflowAnalytics(
            runs=len(runs),
            by_status=run_status,
            avg_duration_seconds=round(sum(durations) / len(durations), 1) if durations else 0.0,
            cost=CostAnalytics(
                total_tokens=tokens,
                usd=round(usd, 4),
                runs_with_verified_price=priced,
                runs_without_verified_price=unpriced,
            ),
        ),
        approvals=ApprovalAnalytics(
            by_status=approval_status,
            refund_requests=sum(
                1 for a in approvals if (a.action or {}).get("tool") == REFUND_TOOL
            ),
        ),
        escalations=EscalationAnalytics(
            by_team=await EscalationRepository(session).count_by_team()
        ),
    )
