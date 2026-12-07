from collections.abc import AsyncGenerator
from pathlib import Path
from uuid import UUID

import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.config import Settings
from app.main import create_app
from app.models import Target


@pytest_asyncio.fixture
async def e2e_app(tmp_path: Path) -> AsyncGenerator[FastAPI, None]:
    settings = Settings(
        app_name="M.A.U.R.Y.A. E2E Test",
        environment="test",
        debug=False,
        database_url=f"sqlite+aiosqlite:///{tmp_path / 'maurya_e2e.db'}",
        shodan_api_key=None,
    )
    application = create_app(settings)

    async with application.router.lifespan_context(application):
        yield application


@pytest_asyncio.fixture
async def e2e_client(e2e_app: FastAPI) -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=e2e_app)
    async with AsyncClient(
        transport=transport,
        base_url="http://testserver",
    ) as client:
        yield client


@pytest_asyncio.fixture
async def e2e_target_id(e2e_app: FastAPI) -> UUID:
    async with e2e_app.state.db_session_factory() as session:
        target = Target(domain="example.com")
        session.add(target)
        await session.commit()
        return target.id
