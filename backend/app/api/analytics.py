"""Analytics route (docs/design/06_API_CONTRACT.md, Analytics). HTTP only."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.security import get_current_user
from app.schemas.analytics import AnalyticsSummary
from app.services import analytics_service

router = APIRouter(
    prefix="/analytics", tags=["analytics"], dependencies=[Depends(get_current_user)]
)


@router.get("/summary", response_model=AnalyticsSummary)
async def summary(session: Annotated[AsyncSession, Depends(get_session)]) -> AnalyticsSummary:
    return await analytics_service.get_summary(session)
