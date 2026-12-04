from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session
from app.schemas.analytics import AnalyticsOverviewResponse, AssetAnalyticsResponse
from app.services.dashboard.analytics import get_analytics_overview, get_asset_analytics

router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"],
)


@router.get(
    "/overview",
    response_model=AnalyticsOverviewResponse,
)
async def analytics_overview(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AnalyticsOverviewResponse:
    data = await get_analytics_overview(session)
    return AnalyticsOverviewResponse(**data)


@router.get(
    "/assets",
    response_model=AssetAnalyticsResponse,
)
async def asset_analytics(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AssetAnalyticsResponse:
    return await get_asset_analytics(session)
