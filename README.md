# RAG Contracts API (FastAPI + PostgreSQL + pgvector)

API для генерации договоров по типу договора на базе знаний из ГОСТов и юридических документов.

## Что умеет
- Сохранять документы базы знаний (`gost`, `legal`) вместе с embedding-вектором.
- Искать релевантные фрагменты через `pgvector` (cosine similarity).
- Генерировать черновик договора по `contract_type` с учетом найденного контекста.
- Работать без OpenAI и внешних AI API: embedding и генерация детерминированные, локальные.

## Запуск

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
cp .env.example .env
uvicorn app.main:app --reload
```

## PostgreSQL

Убедитесь, что в вашей БД доступно расширение `vector` (обычно пакет `pgvector`).
При старте приложения выполняется `CREATE EXTENSION IF NOT EXISTS vector`.

## Переменные окружения
- `DATABASE_URL` — например: `postgresql+psycopg://postgres:postgres@localhost:5432/rag_contracts`
- `EMBEDDING_DIMENSIONS` — размерность локального embedding-вектора (по умолчанию `128`).

## Эндпоинты
- `POST /api/v1/knowledge-documents` — добавить документ в базу знаний.
- `GET /api/v1/knowledge-documents` — список документов.
- `POST /api/v1/contracts/generate` — сгенерировать договор по типу.

## Пример запроса на генерацию

```json
{
  "contract_type": "договор поставки",
  "requirements": "Оплата в течение 10 рабочих дней, неустойка 0.1%",
  "top_k": 5
}
```
