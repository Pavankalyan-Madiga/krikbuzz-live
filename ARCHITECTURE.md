# Krikbuzz Architecture

## 1. Architecture summary

Krikbuzz is organized as a **modular monolith**. The frontend is a React single-page application. The FastAPI backend separates API endpoints, domain services, Pydantic schemas, SQLAlchemy models, and core infrastructure. PostgreSQL provides persistence; Alembic manages schema migrations.

```mermaid
flowchart TB
    U[Browser / Fan] --> FE[React + Vite frontend]
    FE -->|HTTP / JSON| API[FastAPI application]
    FE -->|WebSocket| WS[WebSocket endpoint]
    API --> EP[Versioned API endpoints]
    EP --> S[Domain services]
    WS --> WM[WebSocket manager]
    S --> DB[(PostgreSQL)]
    WM --> DB
    S --> AI[Groq API]
    S --> SIM[Match simulator]
    SIM --> S
    S --> WM
```

This is a logical overview, not a claim that every component calls every other component directly.

## 2. Frontend

The frontend uses React 19, Vite, and Tailwind CSS 4.

```text
frontend/src/
├── app/
├── components/
├── context/
├── features/
├── services/
├── styles/
├── App.jsx
└── main.jsx
```

- `app/`: application composition and routing.
- `components/`: reusable UI components.
- `context/`: shared state and providers.
- `features/`: feature-oriented screens and UI logic.
- `services/`: backend API and realtime communication.
- `styles/`: global and shared styles.

The package also includes Axios, React Router, Recharts, and Markdown rendering libraries.

## 3. Backend modular monolith

```text
backend/app/
├── api/v1/endpoints/
├── core/
├── models/
├── schemas/
├── services/
└── main.py
```

- **API endpoints** expose versioned HTTP and WebSocket interfaces.
- **Core** contains configuration, database setup, dependencies, and security utilities.
- **Schemas** validate API inputs and outputs.
- **Models** define persisted SQLAlchemy entities.
- **Services** implement authentication, match operations, delivery processing, scoreboard calculation, predictions, moderation, AI interactions, simulator execution, and WebSocket management.

The application registers 14 endpoint routers under `/api/v1`.

## 4. Data model

The application registers 15 SQLAlchemy models:

| Model | Responsibility |
|---|---|
| `User` | User identity, credentials, and role/account state |
| `Team` | Cricket team information |
| `Player` | Player information and team association |
| `Match` | Match metadata and status |
| `Innings` | Innings state, batting/bowling sides, and score |
| `Delivery` | Ball-by-ball delivery record |
| `MatchEvent` | Sequenced match events for realtime history/replay |
| `AICommentary` | AI commentary associated with match deliveries |
| `Prediction` | User predictions |
| `LeaderboardEntry` | Aggregated prediction leaderboard data |
| `ChatMessage` | Fan chat messages and moderation state |
| `ModerationLog` | Moderation decisions/audit records |
| `AIConversation` | Ask the Match AI conversation |
| `AIMessage` | Messages belonging to an AI conversation |
| `SimulatorState` | Match simulator execution state |

Conceptual relationships (confirm exact foreign keys and cardinalities against the model definitions before treating this as a formal ERD):

```mermaid
erDiagram
    TEAM ||--o{ PLAYER : contains
    MATCH ||--o{ INNINGS : has
    INNINGS ||--o{ DELIVERY : records
    MATCH ||--o{ MATCH_EVENT : emits
    USER ||--o{ PREDICTION : submits
    MATCH ||--o{ PREDICTION : receives
    USER ||--o{ CHAT_MESSAGE : sends
    MATCH ||--o{ CHAT_MESSAGE : hosts
    USER ||--o{ AI_CONVERSATION : owns
    AI_CONVERSATION ||--o{ AI_MESSAGE : contains
```

This is a conceptual guide, not a replacement for the actual migration schema.

## 5. Authentication and authorization

1. A client submits registration or login credentials.
2. The backend validates the request and account state.
3. Passwords are stored as hashes, not plaintext.
4. Successful login issues a JWT access token.
5. Protected endpoints validate the token and resolve the current user.
6. Role dependencies enforce access restrictions.

Clients must treat access tokens as secrets and must not expose them in logs or public URLs.

## 6. Match and delivery flow

A match contains innings, and an innings contains deliveries. Delivery processing is handled by the delivery service. Scoreboard APIs expose match and innings summaries and recent deliveries.

```mermaid
sequenceDiagram
    participant Client
    participant API as Delivery endpoint
    participant Service as Delivery service
    participant DB as PostgreSQL
    participant AI as Commentary service
    participant WS as WebSocket manager

    Client->>API: Submit or simulate delivery
    API->>Service: Validate and process delivery
    Service->>DB: Persist delivery and update innings
    Service->>AI: Generate commentary (when configured)
    AI->>DB: Persist commentary
    Service->>WS: Broadcast sequenced match event
    WS-->>Client: Realtime match update
```

Check the implementation for exact transaction boundaries and failure behavior before relying on this diagram as an operational guarantee.

## 7. Demo simulator

The simulator service generates deliveries for a demo match. The simulator runner manages the asynchronous task lifecycle, while simulator state is persisted using the database model. Generated deliveries feed the match data path used by scoreboard, commentary, prediction settlement, and realtime events.

The service tests cover first-innings completion, second-innings creation, chase completion, and match completion. Verify the full lifecycle against a real database before a production walkthrough.

## 8. Realtime WebSocket design

The backend exposes a WebSocket endpoint for match updates. The WebSocket manager tracks active connections by match and broadcasts sequenced events. On reconnect, the endpoint can load and replay events after the client's last event identifier, catch up, and then register the connection for ongoing broadcasts.

```mermaid
sequenceDiagram
    participant Browser
    participant Endpoint as WebSocket endpoint
    participant DB as PostgreSQL
    participant Manager as WebSocket manager

    Browser->>Endpoint: Connect with match and auth context
    Endpoint->>Endpoint: Validate token and user
    Endpoint->>DB: Load events after last event ID
    DB-->>Endpoint: Ordered event history
    Endpoint-->>Browser: Replay missed events
    Endpoint->>Manager: Register connection
    Manager-->>Browser: connection_ready
    Manager-->>Browser: New sequenced match events
```

Operational considerations:

- Event ordering and duplicate suppression depend on sequence identifiers.
- Test replay after disconnects during active match updates.
- Slow or failed clients should not block all other connections.
- An in-process connection manager does not coordinate multiple backend worker processes automatically. Multi-worker deployment needs shared pub/sub or another cross-process broadcast mechanism.
- The 50-client/one-second target requires a dedicated load test; unit tests do not establish that performance target.

## 9. AI integration

### AI ball commentary

The commentary service calls the Groq API using the configured model to generate delivery commentary. Commentary is persisted in `AICommentary` and can be delivered as part of match updates. A fallback commentary path is tested for missing provider configuration or provider failures.

### Ask the Match AI

The AI chat service manages conversations and messages. It can use match context to ground responses in available match data and persists conversations/messages for later retrieval.

### Fan chat moderation

Fan messages are processed by the chat and moderation services. AI-assisted moderation can approve or reject messages; moderation outcomes and audit information are persisted. A fallback moderation path is covered by tests.

AI output must not be treated as authoritative match data. Server-side validation and authorization remain independent of model responses.

## 10. Predictions and leaderboard

Users submit predictions through the prediction API. The submission service validates match/innings state and prevents duplicate submissions according to implemented constraints. When the relevant match state is settled, the prediction service calculates scores and updates leaderboard entries.

Document the exact scoring formula and prediction lock condition from the implementation rather than inferring them from this overview.

## 11. Database and migrations

- PostgreSQL is the relational data store.
- SQLAlchemy async is used for database access.
- `asyncpg` is the PostgreSQL async driver.
- Alembic migration scripts live in `backend/migrations/`.
- The last verified database revision was `b72c6c3f8d62`, matching the migration head at that time.
- `alembic check` reported no new upgrade operations at that time.

## 12. Testing and quality

The backend test suite is in `backend/tests/` and covers endpoints, services, security, simulator, predictions, chat, AI, and WebSockets.

Latest recorded run:

```text
321 passed
96% total statement coverage
1 deprecation warning
```

This does not by itself prove production database behavior, external Groq availability, browser compatibility, or the 50-client WebSocket performance target. Run integration and load tests against the intended deployment environment.

## 13. Deployment considerations

1. Configure production environment variables and strong secrets.
2. Restrict CORS to the deployed frontend origin.
3. Use HTTPS and WSS.
4. Configure PostgreSQL and run reviewed Alembic migrations.
5. Confirm frontend API and WebSocket base URLs.
6. Redact tokens and secrets from logs.
7. Decide how WebSocket broadcasts will work across multiple backend processes.
8. Run end-to-end tests and the required concurrent-client load test.
9. Verify health monitoring and simulator restart behavior.

## 14. Verification boundaries

This document describes the current code organization and recorded test results. It does not claim the application is deployed, all production hardening is complete, or the 50-client/one-second realtime requirement has passed. Update these statements after deployment and load testing.
