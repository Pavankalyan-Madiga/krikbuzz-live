# Krikbuzz

**Krikbuzz** is a live cricket match centre with AI-powered match commentary, match Q&A, fan chat, predictions, and a leaderboard.

Follow live matches with real-time score updates and ball-by-ball commentary.  
Get AI-generated insights and ask questions about ongoing matches.  
Connect with fellow cricket fans through interactive live chat.  
Make match predictions, compete with other fans, and climb the leaderboard.

## 🚀 Live Application

[https://frontend-chi-two-2sx9zfvhlp.vercel.app](https://frontend-chi-two-2sx9zfvhlp.vercel.app)

## Features

- JWT-based registration, login, and role-based authorization.
- Match, innings, delivery, and scoreboard APIs.
- Live match updates over WebSockets, with event replay for reconnecting clients.
- Demo match simulator for ball-by-ball activity.
- Groq-powered AI commentary persisted in the database.
- Ask the Match AI conversations with persisted messages and match context.
- Fan chat with AI-assisted moderation.
- Match predictions, settlement, and leaderboard results.

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | React 19, Vite 8, Tailwind CSS 4 |
| Routing and HTTP | React Router, Axios |
| Charts and Markdown | Recharts, react-markdown, remark-gfm |
| Backend | Python, FastAPI, Uvicorn |
| Persistence | PostgreSQL, SQLAlchemy async |
| Migrations | Alembic |
| PostgreSQL driver | asyncpg |
| Realtime | Native WebSockets |
| AI | Groq API |
| Authentication | JWT (`python-jose`) and password hashing |
| Testing | pytest, pytest-asyncio, pytest-cov |

The frontend package currently lists `socket.io-client`, while the backend realtime endpoint uses native WebSockets. Confirm whether the Socket.IO dependency is used before removing it.

## Repository structure

```text
krikbuzz-live/
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── services/
│   ├── migrations/
│   ├── scripts/diagnostics/
│   ├── tests/
│   ├── alembic.ini
│   ├── pytest.ini
│   └── requirements.txt
├── database/
├── docs/
├── frontend/
│   ├── public/
│   └── src/
├── README.md
└── ARCHITECTURE.md
```

## Prerequisites

- Python 3.12 (the recorded test run used Python 3.12.3).
- Node.js and npm compatible with the installed Vite version.
- PostgreSQL (the project has been tested with Neon PostgreSQL).
- Groq API key for live AI features.

## Environment configuration

Create `backend/.env` and provide values for these variables. Never commit this file or publish secrets.

```env
APP_NAME=Krikbuzz
DATABASE_URL=postgresql+asyncpg://USER:PASSWORD@HOST:PORT/DATABASE
SECRET_KEY=replace_with_a_long_random_secret
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
ACCESS_TOKEN_EXPIRE_MINUTES=30
DB_POOL_SIZE=5
DB_MAX_OVERFLOW=10
DB_POOL_TIMEOUT=30
DB_POOL_RECYCLE=1800
```

Use the database URL format expected by the project's async SQLAlchemy driver. Store production secrets in your hosting platform's environment or secret manager.

## Run locally

### Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install pytest-asyncio pytest-cov
python -m alembic upgrade head
uvicorn app.main:app --reload
```

The API is normally available at `http://127.0.0.1:8000`; FastAPI's interactive documentation is normally at `/docs`.

### Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Vite prints the local URL after startup (normally `http://localhost:5173`). Configure frontend API and WebSocket base URLs using the environment variable names actually read by the modules in `frontend/src/services/`; those names are not inferred here.

## Database migrations

From `backend/` with the virtual environment activated:

```bash
python -m alembic current
python -m alembic heads
python -m alembic check
```

Apply reviewed migrations when intentionally updating a database:

```bash
python -m alembic upgrade head
```

## Tests

From `backend/`:

```bash
python -m pytest
python -m pytest --cov=app --cov-report=term-missing
```

Latest recorded verification: 321 tests passed, 96% total statement coverage (2,159 statements; 81 missed), current revision `b72c6c3f8d62` matched head, and `alembic check` reported no new upgrade operations. Rerun after code or dependency changes.

## API overview

The backend registers 14 routers under `/api/v1`: `admin`, `ai_chat`, `ai_commentary`, `auth`, `chat`, `deliveries`, `innings`, `matches`, `players`, `predictions`, `scoreboard`, `simulator`, `teams`, and `websocket`.

Use `/docs` for the live endpoint definitions and request/response schemas.

## Security and deployment notes

- Never commit `.env`, database credentials, JWT secrets, or Groq API keys.
- Configure production CORS for the deployed frontend origin; localhost-only origins are insufficient.
- Use HTTPS and secure WebSockets (`wss://`) in production.
- Redact tokens and secrets from logs.
- Verify database connectivity and migrations in the deployed environment.
- Run a real multi-client WebSocket load test before claiming the 50-client/one-second target is met.
- The current `/health` endpoint is a basic application health response; do not assume it checks database or Groq availability.

See [ARCHITECTURE.md](ARCHITECTURE.md) for system design and workflows.
