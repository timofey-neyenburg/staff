import os
from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test.db"

from app.db.base import Base
from app.main import app
from app.db.session import get_db_session


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    engine = create_async_engine("sqlite+aiosqlite:///./test.db", future=True)
    session_local = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async def override_get_db_session() -> AsyncGenerator[AsyncSession, None]:
        async with session_local() as session:
            yield session

    app.dependency_overrides[get_db_session] = override_get_db_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()
    await engine.dispose()


@pytest.mark.asyncio
async def test_health(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_create_list_and_generate_contract(client: AsyncClient) -> None:
    payload = {
        "title": "ГОСТ по поставке",
        "source_type": "gost",
        "tags": ["поставка", "сроки"],
        "content": """ГОСТ: условия поставки и приемки товара. Срок оплаты 10 рабочих дней.
Неустойка 0.1% за каждый день просрочки. Допустим электронный документооборот.""",
    }
    created = await client.post("/api/v1/knowledge-documents", json=payload)
    assert created.status_code == 201

    listed = await client.get("/api/v1/knowledge-documents")
    assert listed.status_code == 200
    docs = listed.json()
    assert len(docs) == 1
    assert docs[0]["source_type"] == "gost"

    generated = await client.post(
        "/api/v1/contracts/generate",
        json={
            "contract_type": "договор поставки",
            "requirements": "Оплата в течение 10 рабочих дней, неустойка 0.1%",
            "top_k": 3,
        },
    )

    assert generated.status_code == 200
    body = generated.json()
    assert body["contract_type"] == "договор поставки"
    assert "ДОГОВОР" in body["generated_contract"]
    assert len(body["sources"]) == 1
