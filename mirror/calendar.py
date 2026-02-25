"""
Google Calendar integration for Magic Mirror.
Fetches upcoming calendar events.
"""

import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from .logging import get_logger

# Google Calendar API scopes
SCOPES = ['https://www.googleapis.com/auth/calendar.readonly']


class CalendarClient:
    """Client for fetching Google Calendar events."""

    def __init__(
        self,
        credentials_file: Path,
        token_file: Path,
        calendar_ids: List[str],
        timezone: str
    ):
        """
        Initialize calendar client.

        Args:
            credentials_file: Path to OAuth2 credentials JSON
            token_file: Path to store authentication token
            calendar_ids: List of Google Calendar IDs (or single ID string for backward compatibility)
            timezone: Timezone string (e.g., 'America/New_York')
        """
        self.credentials_file = credentials_file
        self.token_file = token_file

        # Support both single calendar ID (string) and multiple (list)
        if isinstance(calendar_ids, str):
            self.calendar_ids = [calendar_ids]
        else:
            self.calendar_ids = calendar_ids

        self.timezone = ZoneInfo(timezone)
        self.logger = get_logger()
        self.service = None

    def authenticate(self) -> None:
        """Authenticate with Google Calendar API."""
        creds = None

        # Load existing token if available
        if self.token_file.exists():
            try:
                creds = Credentials.from_authorized_user_file(str(self.token_file), SCOPES)
            except Exception as e:
                self.logger.warning(f"Failed to load credentials: {e}")

        # Refresh or create new credentials
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                    self.logger.info("Refreshed authentication token")
                except Exception as e:
                    self.logger.error(f"Failed to refresh token: {e}")
                    creds = None

            if not creds:
                if not self.credentials_file.exists():
                    raise FileNotFoundError(
                        f"Credentials file not found: {self.credentials_file}\n"
                        f"Please download OAuth2 credentials from Google Cloud Console"
                    )

                flow = InstalledAppFlow.from_client_secrets_file(
                    str(self.credentials_file), SCOPES
                )
                creds = flow.run_local_server(port=0)
                self.logger.info("Created new authentication token")

            # Save credentials
            self.token_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.token_file, 'w') as token:
                token.write(creds.to_json())

        self.service = build('calendar', 'v3', credentials=creds)

    def fetch_events(
        self,
        max_results: int = 10,
        days_ahead: int = 7,
        timeout: int = 30
    ) -> List[Dict[str, Any]]:
        """
        Fetch upcoming calendar events from all configured calendars.

        Args:
            max_results: Maximum number of events to fetch per calendar
            days_ahead: Number of days ahead to look for events
            timeout: Request timeout in seconds

        Returns:
            List of event dictionaries with keys:
                - summary: Event title
                - start: Start datetime string
                - end: End datetime string
                - all_day: Boolean indicating if event is all-day
                - location: Optional location string
                - calendar_id: Source calendar ID

        Raises:
            Exception: If API call fails
        """
        if self.service is None:
            self.authenticate()

        now = datetime.now(self.timezone)
        time_min = now.isoformat()
        time_max = (now + timedelta(days=days_ahead)).isoformat()

        all_events = []

        # Fetch events from each calendar
        for calendar_id in self.calendar_ids:
            try:
                events_result = self.service.events().list(
                    calendarId=calendar_id,
                    timeMin=time_min,
                    timeMax=time_max,
                    maxResults=max_results,
                    singleEvents=True,
                    orderBy='startTime'
                ).execute()

                events = events_result.get('items', [])
                self.logger.info(f"Fetched {len(events)} events from calendar: {calendar_id}")

                # Transform events to simplified format
                for event in events:
                    start = event['start'].get('dateTime', event['start'].get('date'))
                    end = event['end'].get('dateTime', event['end'].get('date'))

                    # Determine if all-day event
                    all_day = 'date' in event['start']

                    all_events.append({
                        'summary': event.get('summary', 'No Title'),
                        'start': start,
                        'end': end,
                        'all_day': all_day,
                        'location': event.get('location', ''),
                        'calendar_id': calendar_id
                    })

            except HttpError as e:
                self.logger.error(f"Calendar API error for {calendar_id}: {e}")
                # Continue with other calendars instead of failing completely
                continue
            except Exception as e:
                self.logger.error(f"Failed to fetch events from {calendar_id}: {e}")
                continue

        # Sort all events by start time
        all_events.sort(key=lambda e: e['start'])

        # Limit total events if needed
        if len(all_events) > max_results:
            all_events = all_events[:max_results]

        self.logger.info(f"Total events fetched from {len(self.calendar_ids)} calendar(s): {len(all_events)}")
        return all_events


def parse_event_time(event_time: str, timezone: ZoneInfo) -> datetime:
    """
    Parse event time string to datetime.

    Args:
        event_time: ISO format datetime string or date string
        timezone: Timezone for localization

    Returns:
        Datetime object
    """
    try:
        # Try parsing as datetime with timezone
        if 'T' in event_time:
            dt = datetime.fromisoformat(event_time.replace('Z', '+00:00'))
            return dt.astimezone(timezone)
        else:
            # Parse as date (all-day event)
            dt = datetime.fromisoformat(event_time)
            return dt.replace(tzinfo=timezone)
    except Exception:
        # Fallback
        return datetime.now(timezone)
