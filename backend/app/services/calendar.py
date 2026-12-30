"""Google Calendar OAuth and event synchronization.

Requires GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, GOOGLE_REDIRECT_URI and TOKEN_ENCRYPTION_KEY.
Refresh tokens are encrypted at rest with Fernet.
"""
from datetime import datetime, timezone
from urllib.parse import urlencode
import httpx
from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException
from app.core.config import settings
from app.models.entities import CalendarAccount

SCOPES = "https://www.googleapis.com/auth/calendar.events"
AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
API_URL = "https://www.googleapis.com/calendar/v3/calendars/primary/events"

class GoogleCalendarService:
    def _fernet(self):
        if not settings.token_encryption_key:
            raise RuntimeError("TOKEN_ENCRYPTION_KEY is required for Google Calendar token storage")
        return Fernet(settings.token_encryption_key.encode())

    def authorization_url(self, state: str) -> str:
        if not (settings.google_client_id and settings.google_redirect_uri):
            raise RuntimeError("Google Calendar OAuth is not configured")
        params = {"client_id": settings.google_client_id, "redirect_uri": settings.google_redirect_uri,
                  "response_type": "code", "scope": SCOPES, "access_type": "offline",
                  "prompt": "consent", "include_granted_scopes": "true", "state": state}
        return AUTH_URL + "?" + urlencode(params)

    async def exchange_code(self, code: str) -> dict:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(TOKEN_URL, data={"code": code, "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret, "redirect_uri": settings.google_redirect_uri,
                "grant_type": "authorization_code"})
        if response.is_error:
            raise HTTPException(400, "Google authorization code exchange failed")
        return response.json()

    def store_account(self, db, user_id: int, token_data: dict):
        refresh = token_data.get("refresh_token")
        if not refresh:
            raise HTTPException(400, "Google did not return a refresh token. Reconnect and grant offline access.")
        encrypted = self._fernet().encrypt(refresh.encode()).decode()
        account = db.query(CalendarAccount).filter_by(user_id=user_id).first()
        if account:
            account.encrypted_refresh_token = encrypted
        else:
            account = CalendarAccount(user_id=user_id, encrypted_refresh_token=encrypted)
            db.add(account)
        db.commit()
        return account

    async def _access_token(self, account):
        try:
            refresh = self._fernet().decrypt(account.encrypted_refresh_token.encode()).decode()
        except (InvalidToken, ValueError):
            raise HTTPException(500, "Stored Google refresh token cannot be decrypted")
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(TOKEN_URL, data={"client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret, "refresh_token": refresh,
                "grant_type": "refresh_token"})
        if response.is_error:
            raise HTTPException(401, "Google Calendar authorization expired; reconnect your account")
        return response.json()["access_token"]

    async def create_deadline_event(self, account, title: str, deadline: datetime, description: str = ""):
        token = await self._access_token(account)
        if deadline.tzinfo is None:
            deadline = deadline.replace(tzinfo=timezone.utc)
        start = deadline.isoformat()
        from datetime import timedelta
        end = (deadline + timedelta(hours=1)).isoformat()
        payload = {"summary": title, "description": description,
                   "start": {"dateTime": start}, "end": {"dateTime": end}}
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(API_URL, json=payload, headers={"Authorization": f"Bearer {token}"})
        if response.is_error:
            raise HTTPException(502, "Google Calendar event creation failed")
        return response.json()
