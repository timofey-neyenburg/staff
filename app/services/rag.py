from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import KnowledgeDocument
from app.schemas import GenerateContractRequest, SourceSnippet
from app.services.embeddings import generate_embedding


def _build_search_query(payload: GenerateContractRequest) -> str:
    if payload.requirements:
        return f"{payload.contract_type} {payload.requirements}"
    return payload.contract_type


async def retrieve_sources(session: AsyncSession, payload: GenerateContractRequest) -> list[SourceSnippet]:
    query_text = _build_search_query(payload)
    query_embedding = generate_embedding(query_text)
    dialect_name = session.bind.dialect.name if session.bind else "unknown"

    if dialect_name == "postgresql":
        stmt = (
            select(KnowledgeDocument)
            .order_by(KnowledgeDocument.embedding.cosine_distance(query_embedding), KnowledgeDocument.created_at.desc())
            .limit(payload.top_k)
        )
        result = await session.execute(stmt)
        rows = result.scalars().all()
    else:
        result = await session.execute(
            select(KnowledgeDocument).order_by(KnowledgeDocument.created_at.desc()).limit(200)
        )
        candidates = result.scalars().all()
        rows = candidates[: payload.top_k]

    return [
        SourceSnippet(
            document_id=doc.id,
            title=doc.title,
            source_type=doc.source_type,
            snippet=doc.content[:500],
        )
        for doc in rows
    ]


def generate_contract_text(payload: GenerateContractRequest, sources: list[SourceSnippet]) -> str:
    lines = [
        f"ДОГОВОР: {payload.contract_type.upper()}",
        "",
        "1. Термины и определения",
        "2. Предмет договора",
        "3. Права и обязанности сторон",
        "4. Порядок расчетов",
        "5. Ответственность сторон",
        "6. Форс-мажор",
        "7. Срок действия, изменение и расторжение",
        "8. Заключительные положения",
    ]

    if payload.requirements:
        lines.extend(["", f"Требования заказчика: {payload.requirements}"])

    if sources:
        lines.extend(["", "Релевантные источники базы знаний:"])
        for source in sources:
            lines.append(f"- [{source.source_type.value}] {source.title}: {source.snippet[:200]}...")

    return "\n".join(lines)


async def generate_contract(session: AsyncSession, payload: GenerateContractRequest) -> tuple[str, list[SourceSnippet]]:
    sources = await retrieve_sources(session, payload)
    return generate_contract_text(payload, sources), sources
