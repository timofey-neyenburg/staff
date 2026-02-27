from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.models import KnowledgeDocument
from app.schemas import (
    GenerateContractRequest,
    GenerateContractResponse,
    KnowledgeDocumentCreate,
    KnowledgeDocumentRead,
)
from app.services.embeddings import generate_embedding
from app.services.rag import generate_contract

router = APIRouter(prefix="/api/v1", tags=["rag-contracts"])


def _serialize_tags(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [item for item in raw.split(",") if item]


@router.post("/knowledge-documents", response_model=KnowledgeDocumentRead, status_code=201)
async def create_knowledge_document(
    payload: KnowledgeDocumentCreate,
    session: AsyncSession = Depends(get_db_session),
) -> KnowledgeDocumentRead:
    document = KnowledgeDocument(
        title=payload.title,
        source_type=payload.source_type,
        tags=",".join(payload.tags),
        content=payload.content,
        embedding=generate_embedding(payload.content),
    )
    session.add(document)
    await session.commit()
    await session.refresh(document)

    return KnowledgeDocumentRead(
        id=document.id,
        title=document.title,
        source_type=document.source_type,
        tags=_serialize_tags(document.tags),
        content=document.content,
        created_at=document.created_at,
    )


@router.get("/knowledge-documents", response_model=list[KnowledgeDocumentRead])
async def list_knowledge_documents(
    session: AsyncSession = Depends(get_db_session),
) -> list[KnowledgeDocumentRead]:
    result = await session.execute(select(KnowledgeDocument).order_by(KnowledgeDocument.created_at.desc()))
    documents = result.scalars().all()
    return [
        KnowledgeDocumentRead(
            id=item.id,
            title=item.title,
            source_type=item.source_type,
            tags=_serialize_tags(item.tags),
            content=item.content,
            created_at=item.created_at,
        )
        for item in documents
    ]


@router.post("/contracts/generate", response_model=GenerateContractResponse)
async def generate_contract_endpoint(
    payload: GenerateContractRequest,
    session: AsyncSession = Depends(get_db_session),
) -> GenerateContractResponse:
    contract_text, sources = await generate_contract(session, payload)
    return GenerateContractResponse(
        contract_type=payload.contract_type,
        generated_contract=contract_text,
        sources=sources,
    )
