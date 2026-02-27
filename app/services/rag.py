from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import KnowledgeDocument
from app.schemas import GenerateContractRequest, SourceSnippet

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover
    OpenAI = None


def _build_search_query(payload: GenerateContractRequest) -> str:
    if payload.requirements:
        return f"{payload.contract_type} {payload.requirements}"
    return payload.contract_type


async def retrieve_sources(session: AsyncSession, payload: GenerateContractRequest) -> list[SourceSnippet]:
    query_text = _build_search_query(payload)

    rank = func.ts_rank_cd(
        func.to_tsvector("russian", KnowledgeDocument.content),
        func.plainto_tsquery("russian", query_text),
    ).label("rank")

    stmt = (
        select(KnowledgeDocument, rank)
        .order_by(rank.desc(), KnowledgeDocument.created_at.desc())
        .limit(payload.top_k)
    )

    result = await session.execute(stmt)
    rows = result.all()

    snippets: list[SourceSnippet] = []
    for doc, _ in rows:
        snippet = doc.content[:500]
        snippets.append(
            SourceSnippet(
                document_id=doc.id,
                title=doc.title,
                source_type=doc.source_type,
                snippet=snippet,
            )
        )
    return snippets


def _fallback_generation(payload: GenerateContractRequest, sources: list[SourceSnippet]) -> str:
    base = [
        f"ДОГОВОР: {payload.contract_type.upper()}",
        "",
        "1. Предмет договора",
        "2. Права и обязанности сторон",
        "3. Порядок расчетов",
        "4. Ответственность сторон",
        "5. Срок действия и расторжение",
        "6. Реквизиты и подписи",
    ]

    if payload.requirements:
        base.append("")
        base.append(f"Дополнительные требования заказчика: {payload.requirements}")

    if sources:
        base.append("")
        base.append("Основано на источниках:")
        for src in sources:
            base.append(f"- [{src.source_type.value}] {src.title}: {src.snippet[:160]}...")

    return "\n".join(base)


def _build_prompt(payload: GenerateContractRequest, sources: list[SourceSnippet]) -> str:
    context = "\n\n".join(
        f"Источник #{s.document_id} ({s.source_type.value}) {s.title}:\n{s.snippet}" for s in sources
    )
    return (
        "Сгенерируй юридически грамотный черновик договора на русском языке. "
        "Используй структуру договора с разделами и формулировки из контекста.\n\n"
        f"Тип договора: {payload.contract_type}\n"
        f"Дополнительные требования: {payload.requirements or 'нет'}\n\n"
        f"Контекст базы знаний:\n{context}"
    )


def _generate_with_openai(payload: GenerateContractRequest, sources: list[SourceSnippet]) -> str | None:
    if not settings.openai_api_key or OpenAI is None:
        return None

    client = OpenAI(api_key=settings.openai_api_key)
    prompt = _build_prompt(payload, sources)
    response = client.responses.create(
        model=settings.openai_model,
        input=prompt,
        temperature=0.2,
    )
    return response.output_text


async def generate_contract(session: AsyncSession, payload: GenerateContractRequest) -> tuple[str, list[SourceSnippet]]:
    sources = await retrieve_sources(session, payload)
    generated = _generate_with_openai(payload, sources)
    if generated:
        return generated, sources
    return _fallback_generation(payload, sources), sources
