"""Central API router for version 1."""

from fastapi import APIRouter

from app.api.routes.analytics import router as analytics_router
from app.api.routes.exports import router as exports_router
from app.api.v1.health import router as health_router
from app.api.v1.scans import router as scans_router

api_router = APIRouter()

api_router.include_router(health_router)
api_router.include_router(scans_router)
api_router.include_router(analytics_router)
api_router.include_router(exports_router)
