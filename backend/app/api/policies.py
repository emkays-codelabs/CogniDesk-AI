"""Policy view route (docs/design/06_API_CONTRACT.md, Policies). HTTP only; read only."""

from fastapi import APIRouter, Depends

from app.core.security import get_current_user
from app.schemas.policy import PolicyView
from app.services import policy_service

router = APIRouter(prefix="/policies", tags=["policies"], dependencies=[Depends(get_current_user)])


@router.get("", response_model=PolicyView)
async def get_policies() -> PolicyView:
    return policy_service.get_policy_view()
