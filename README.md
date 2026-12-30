# Opportunudge

AI-assisted student opportunity discovery from chat messages. This repository is a runnable MVP foundation: FastAPI + PostgreSQL + SQLAlchemy + Alembic + JWT + WebSockets + Celery/Redis, with a Flutter Material 3 client using Riverpod and GoRouter.

## Features
- JWT signup/login and authenticated REST endpoints.
- Chat/group creation, message history, WebSocket message delivery and online presence heartbeat.
- Async opportunity analysis via Celery; manual opportunity creation from a message.
- Baseline opportunity detection, category classification, deadline/link/organizer extraction, relevance and urgency ranking.
- Opportunity filtering, save/ignore, reminders, notification records.
- Calendar event export (Google Calendar OAuth adapter is a clearly marked integration point).
- Flutter screens and navigation scaffold for Chats, Opportunities, Calendar and Profile.

> The included NLP is a transparent rules-based baseline, not a trained ML model. Replace `app/services/ai_pipeline.py` components with trained models behind the same interface before production deployment. Push delivery, Google OAuth, media uploads, moderation, rate limiting, and production observability require deployment-specific configuration.

## Quick start (Docker)
1. Copy `.env.example` to `.env` and set a long `JWT_SECRET`.
2. Run `docker compose up --build` from the repository root.
3. API docs: http://localhost:8000/docs
4. Seed demo data: `docker compose exec api python -m app.seed`

The API starts with `create_all` for local convenience. For managed environments use Alembic: `docker compose exec api alembic upgrade head`.

## Local backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env
uvicorn app.main:app --reload
```
Run a worker separately: `celery -A app.workers.celery_app.celery worker --loglevel=INFO`.

## Flutter
Install Flutter stable and Android SDK. From `frontend/` run:
```bash
flutter pub get
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000
```
Use your machine LAN IP instead of `10.0.2.2` on a physical device. Generate native platform folders if needed with `flutter create .`.

## API outline
- `POST /api/v1/auth/register`, `POST /api/v1/auth/login`
- `GET /api/v1/chats`, `POST /api/v1/chats`, `GET /api/v1/chats/{id}/messages`
- `WS /api/v1/ws/chats/{chat_id}?token=JWT`
- `POST /api/v1/messages/{id}/mark-opportunity`
- `GET /api/v1/opportunities?category=&urgency=&saved=`
- `GET /api/v1/opportunities/{id}`, `POST .../{id}/save`, `POST .../{id}/ignore`
- `POST /api/v1/opportunities/{id}/reminders`
- `GET /api/v1/calendar/events`, `GET /api/v1/profile/me`

## Architecture extension points
`services/ai_pipeline.py` exposes detector, classifier, extractor and ranker classes. `services/calendar.py` contains the Google Calendar adapter boundary. `services/notifications.py` is the delivery boundary for FCM/email/in-app notifications. Add future ingestion providers (email/college portal) by implementing a source adapter that calls `MessageService.ingest`.

## Security notes before production
Use HTTPS/WSS, rotate secrets, configure CORS narrowly, add refresh-token rotation and account recovery, rate-limit auth and WebSocket events, validate chat membership on every operation, add audit logs and backups, and use managed secrets. The demo WebSocket token is passed as a query parameter for compatibility; prefer short-lived socket tickets in production.
