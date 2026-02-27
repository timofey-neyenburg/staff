# RAG Contracts API (FastAPI + PostgreSQL)

API для генерации договоров по типу договора на базе знаний из ГОСТов и юридических документов.

## Что умеет
- Сохранять документы базы знаний (`gost`, `legal`).
- Искать релевантные фрагменты в PostgreSQL (full-text search).
- Генерировать черновик договора по `contract_type` с учетом найденного контекста.

## Запуск

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
cp .env.example .env
uvicorn app.main:app --reload
```

## Переменные окружения
- `DATABASE_URL` — например: `postgresql+psycopg://postgres:postgres@localhost:5432/rag_contracts`
- `OPENAI_API_KEY` — опционально, если хотите использовать OpenAI для генерации текста.
- `OPENAI_MODEL` — опционально, по умолчанию `gpt-4o-mini`.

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
