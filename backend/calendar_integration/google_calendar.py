from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

logger = logging.getLogger("habit-helper.calendar")

SCOPES = ["https://www.googleapis.com/auth/calendar"]
CREDENTIALS_PATH = Path(__file__).resolve().parent.parent / "credentials.json"
TOKEN_PATH = Path(__file__).resolve().parent.parent / "token.json"


def _get_credentials() -> Credentials:
    """Load or refresh Google OAuth credentials."""
    creds: Credentials | None = None

    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    else:
        if not CREDENTIALS_PATH.exists():
            raise FileNotFoundError(
                f"Google Calendar credentials not found at {CREDENTIALS_PATH}. "
                "Download credentials.json from Google Cloud Console."
            )
        flow = InstalledAppFlow.from_client_secrets_file(
            str(CREDENTIALS_PATH), SCOPES
        )
        creds = flow.run_local_server(port=0)

    TOKEN_PATH.write_text(creds.to_json())
    return creds


def _get_calendar_service():
    """Build and return a Google Calendar API service."""
    creds = _get_credentials()
    return build("calendar", "v3", credentials=creds)


def _list_events_sync(
    start_date: str, end_date: str
) -> list[dict[str, Any]]:
    """Synchronous implementation of event listing."""
    service = _get_calendar_service()

    time_min = datetime.fromisoformat(start_date).isoformat() + "Z"
    time_max = datetime.fromisoformat(end_date).isoformat() + "Z"

    events_result = (
        service.events()
        .list(
            calendarId="primary",
            timeMin=time_min,
            timeMax=time_max,
            maxResults=50,
            singleEvents=True,
            orderBy="startTime",
        )
        .execute()
    )

    events = events_result.get("items", [])
    return [
        {
            "summary": event.get("summary", "No title"),
            "start": event["start"].get("dateTime", event["start"].get("date")),
            "end": event["end"].get("dateTime", event["end"].get("date")),
        }
        for event in events
    ]


def _create_events_batch_sync(
    events: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Synchronous implementation of batch event creation."""
    service = _get_calendar_service()
    created_events: list[dict[str, Any]] = []

    for event_data in events:
        event_body = {
            "summary": event_data["summary"],
            "start": {"dateTime": event_data["start"], "timeZone": "UTC"},
            "end": {"dateTime": event_data["end"], "timeZone": "UTC"},
        }
        if "description" in event_data:
            event_body["description"] = event_data["description"]

        created_event = (
            service.events()
            .insert(calendarId="primary", body=event_body)
            .execute()
        )
        created_events.append(
            {
                "id": created_event["id"],
                "summary": created_event.get("summary"),
                "start": created_event["start"].get("dateTime"),
                "link": created_event.get("htmlLink"),
            }
        )

    return created_events


async def list_events(
    start_date: str, end_date: str
) -> list[dict[str, Any]]:
    """List Google Calendar events in a date range (async wrapper)."""
    try:
        return await asyncio.to_thread(_list_events_sync, start_date, end_date)
    except FileNotFoundError as e:
        logger.warning("Calendar not configured: %s", e)
        return [{"error": str(e)}]
    except Exception as e:
        logger.error("Failed to list calendar events: %s", e)
        return [{"error": f"Calendar error: {e}"}]


async def create_events_batch(
    events: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Create multiple Google Calendar events (async wrapper)."""
    try:
        return await asyncio.to_thread(_create_events_batch_sync, events)
    except FileNotFoundError as e:
        logger.warning("Calendar not configured: %s", e)
        return [{"error": str(e)}]
    except Exception as e:
        logger.error("Failed to create calendar events: %s", e)
        return [{"error": f"Calendar error: {e}"}]
