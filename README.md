# Finance Bot

An async Python Telegram application for recording income and expenses from text
and voice messages. SQLAlchemy stores transactions by user, category and
currency. The application supports SQLite for development and PostgreSQL for
production, with Alembic migrations.

## Backend practice exercise

Start with the [multi-currency reporting exercise](examples/reporting-exercise/README.md)
for a small, runnable view of the database layer. The exercise includes a task,
eight synthetic records, the actual reporting query, captured results and
regression tests. It was added on 3 December 2026.

- [Task, expected behavior and captured output](examples/reporting-exercise/README.md)
- [Runnable example](examples/reporting_exercise.py)
- [SQLAlchemy aggregation](bot/services/database.py#L614-L669)
- [Regression tests](tests/test_user_statistics.py)
- [CI runs](https://github.com/RibasomR/finance-bot/actions/workflows/test-database.yml)

Run the reporting exercise from a fresh clone:

```bash
git clone https://github.com/RibasomR/finance-bot.git
cd finance-bot
uv run --python 3.12 --with-requirements requirements-test.txt python -m examples.reporting_exercise
```

![Captured reporting exercise output showing separate totals by user, currency and date range](examples/reporting-exercise/output.png)

With [uv](https://docs.astral.sh/uv/), run the tests from a fresh clone:

```bash
uv run --python 3.12 --with-requirements requirements-test.txt python -m unittest discover -s tests -v
```

The tests use real models and SQL queries against a fresh in-memory SQLite
connection. They check separation of users, currencies and transaction types,
inclusive date boundaries and empty results. They need no Telegram token,
Redis, AI account or existing database. PostgreSQL-specific behavior and the
end-to-end Telegram flow are outside this test suite.

## How It Works

```
🎤 You: [voice message] "Got paid 3000 dollars for freelance"

🤖 Bot:
   ✅ Transaction saved!
   💰 Type: Income
   💵 Amount: $3,000
   🏷️ Category: Freelance

📊 You: /stats
🤖 Bot: This month — Income: $3,000 | Expenses: $1,240 | Balance: +$1,760
```

Send a voice message or type it out — the bot understands both. It figures out the type (income or expense), amount, currency, and category automatically.

## Features

- **Voice input** — send a voice message, Whisper transcribes it, LLM parses the transaction
- **Text input** — prefer typing? Works the same way
- **Smart categories** — AI assigns categories automatically, or you pick your own
- **Multi-currency** — RUB and USD out of the box
- **Statistics** — daily, weekly, monthly breakdowns with category splits
- **Excel export** — download your transactions as `.xlsx`
- **Custom categories** — create, rename, delete your own categories
- **Rate limiting** — Redis-based protection against spam
- **Any AI provider** — Groq, OpenAI, Ollama, or any OpenAI-compatible API

## Quick Start

### With Docker (recommended)

```bash
git clone https://github.com/RibasomR/finance-bot.git
cd finance-bot
cp .env.example .env
nano .env  # Fill in BOT_TOKEN and AI_API_KEY
docker compose up -d
```

> **Upgrading?** If you're updating from a previous version, run migrations:
> ```bash
> docker compose exec bot alembic upgrade head
> ```

### Without Docker

```bash
git clone https://github.com/RibasomR/finance-bot.git
cd finance-bot
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
nano .env  # Fill in BOT_TOKEN and AI_API_KEY
alembic upgrade head  # Run database migrations
python main.py
```

> SQLite is used by default for development. Switch `DATABASE_URL` to PostgreSQL for production.

## Commands

| Command | Description |
|---------|-------------|
| `/start` | Launch the bot |
| `/menu` | Main menu |
| `/add` | Add a transaction |
| `/transactions` | View all transactions |
| `/stats` | Statistics |
| `/help` | Help |

## Configuration

All settings are in `.env`. The bot uses **any OpenAI-compatible API** — just point it to the right URL.

| Variable | Required | Description |
|----------|----------|-------------|
| `BOT_TOKEN` | Yes | Telegram bot token from @BotFather |
| `AI_BASE_URL` | No | API endpoint (default: Groq) |
| `AI_API_KEY` | Yes | API key for your AI provider |
| `AI_CHAT_MODEL` | No | Model for text parsing (default: `llama-3.3-70b-versatile`) |
| `AI_WHISPER_MODEL` | No | Model for transcription (default: `whisper-large-v3-turbo`) |
| `AI_PROXY` | No | HTTP proxy for AI API requests |
| `DATABASE_URL` | Yes | Database connection string |
| `REDIS_URL` | No | Redis for rate limiting (falls back to in-memory) |

**Provider examples:**

```bash
# Groq (free tier available)
AI_BASE_URL=https://api.groq.com/openai/v1
AI_API_KEY=gsk_...

# OpenAI
AI_BASE_URL=https://api.openai.com/v1
AI_API_KEY=sk-...
AI_CHAT_MODEL=gpt-4o-mini
AI_WHISPER_MODEL=whisper-1

# Ollama (local)
AI_BASE_URL=http://localhost:11434/v1
AI_API_KEY=ollama
AI_CHAT_MODEL=llama3
```

## Project Structure

```
finance-bot/
├── bot/
│   ├── handlers/       # Command handlers (voice, transactions, stats...)
│   ├── keyboards/      # Inline & reply keyboards
│   ├── models/         # SQLAlchemy models (User, Transaction, Category)
│   ├── services/       # Business logic (AI, database, export)
│   ├── middlewares/     # Rate limiting, error handling
│   ├── states/         # FSM states for multi-step flows
│   └── utils/          # Logging, validation, sanitization
├── alembic/            # Database migrations
├── config/             # Pydantic Settings configuration
├── docker-compose.yml  # PostgreSQL + Redis + Bot
├── Dockerfile
├── main.py             # Entry point
└── requirements.txt
```

## Tech Stack

- **aiogram 3.x** — async Telegram Bot framework
- **SQLAlchemy 2.0** + **Alembic** — async ORM + migrations
- **Pydantic Settings** — configuration management
- **httpx** — async HTTP client for AI API
- **Redis** — rate limiting (optional, falls back to in-memory)
- **Docker Compose** — one-command deployment

## License

[MIT](LICENSE) — do whatever you want.
