from datetime import datetime

from pydantic import BaseModel, Field

from app.models import SourceType


class KnowledgeDocumentCreate(BaseModel):
    title: str = Field(min_length=3, max_length=300)
    source_type: SourceType
    tags: list[str] = Field(default_factory=list)
    content: str = Field(min_length=50)


class KnowledgeDocumentRead(BaseModel):
    id: int
    title: str
    source_type: SourceType
    tags: list[str]
    content: str
    created_at: datetime


class GenerateContractRequest(BaseModel):
    contract_type: str = Field(min_length=3, max_length=200)
    requirements: str | None = None
    top_k: int = Field(default=5, ge=1, le=15)


class SourceSnippet(BaseModel):
    document_id: int
    title: str
    source_type: SourceType
    snippet: str


class GenerateContractResponse(BaseModel):
    contract_type: str
    generated_contract: str
    sources: list[SourceSnippet]
