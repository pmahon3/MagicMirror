"""
Google Sheets integration for Magic Mirror.
Manages chore data stored in Google Sheets.
"""

from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from .logging import get_logger

# Google Sheets API scopes
SCOPES = ['https://www.googleapis.com/auth/spreadsheets']


class SheetsClient:
    """Client for reading Google Sheets chore data."""

    def __init__(
        self,
        credentials_file: Path,
        token_file: Path,
        sheet_id: str,
        chores_tab: str = "Chores",
        today_tab: str = "Today"
    ):
        """
        Initialize sheets client.

        Args:
            credentials_file: Path to OAuth2 credentials JSON
            token_file: Path to store authentication token
            sheet_id: Google Sheets ID
            chores_tab: Name of the Chores tab
            today_tab: Name of the Today tab
        """
        self.credentials_file = credentials_file
        self.token_file = token_file
        self.sheet_id = sheet_id
        self.chores_tab = chores_tab
        self.today_tab = today_tab
        self.logger = get_logger()
        self.service = None

    def authenticate(self) -> None:
        """Authenticate with Google Sheets API."""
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

        self.service = build('sheets', 'v4', credentials=creds)

    def _read_range(self, range_name: str) -> List[List[str]]:
        """
        Read a range from the spreadsheet.

        Args:
            range_name: Range in A1 notation (e.g., 'Chores!A:H')

        Returns:
            List of rows, each row is a list of cell values
        """
        if self.service is None:
            self.authenticate()

        try:
            result = self.service.spreadsheets().values().get(
                spreadsheetId=self.sheet_id,
                range=range_name
            ).execute()

            return result.get('values', [])

        except HttpError as e:
            self.logger.error(f"Sheets API error: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Failed to read sheet range {range_name}: {e}")
            raise

    def fetch_chores(self) -> List[Dict[str, Any]]:
        """
        Fetch all chores from the Chores tab.

        Returns:
            List of chore dictionaries with keys:
                - id: Chore ID
                - name: Chore name
                - interval_days: Days between repetitions
                - last_done: Date last completed (YYYY-MM-DD)
                - enabled: Boolean
                - min_gap_days: Minimum days between showings
                - snooze_until: Date snoozed until (YYYY-MM-DD or None)
                - notes: Optional notes
        """
        rows = self._read_range(f"{self.chores_tab}!A:H")

        if not rows or len(rows) < 2:
            self.logger.warning("No chore data found in sheet")
            return []

        # Parse header row to get column indices
        header = [cell.strip().lower() for cell in rows[0]]

        chores = []
        for row_idx, row in enumerate(rows[1:], start=2):
            if not row:
                continue

            # Pad row to match header length
            while len(row) < len(header):
                row.append('')

            try:
                chore = {}
                for col_idx, col_name in enumerate(header):
                    value = row[col_idx].strip() if col_idx < len(row) else ''

                    if col_name == 'id':
                        chore['id'] = value
                    elif col_name == 'name':
                        chore['name'] = value
                    elif col_name == 'interval_days':
                        chore['interval_days'] = int(value) if value else 7
                    elif col_name == 'last_done':
                        chore['last_done'] = value if value else None
                    elif col_name == 'enabled':
                        chore['enabled'] = value.upper() in ('TRUE', 'YES', '1')
                    elif col_name == 'min_gap_days':
                        chore['min_gap_days'] = int(value) if value else 0
                    elif col_name == 'snooze_until':
                        chore['snooze_until'] = value if value else None
                    elif col_name == 'notes':
                        chore['notes'] = value

                # Validate required fields
                if chore.get('id') and chore.get('name'):
                    chores.append(chore)
                else:
                    self.logger.warning(f"Skipping row {row_idx}: missing id or name")

            except Exception as e:
                self.logger.error(f"Error parsing chore row {row_idx}: {e}")
                continue

        self.logger.info(f"Fetched {len(chores)} chores from sheet")
        return chores

    def fetch_today_chores(self) -> List[Dict[str, Any]]:
        """
        Fetch today's chores from the Today tab.

        Returns:
            List of today chore dictionaries with keys:
                - date: Date (YYYY-MM-DD)
                - slot: Slot number (1 or 2)
                - chore_id: Chore ID
                - status: Status (active, done, dismissed)
                - dismiss_count: Number of dismissals
                - last_action_ts: Last action timestamp
        """
        rows = self._read_range(f"{self.today_tab}!A:F")

        if not rows or len(rows) < 2:
            self.logger.info("No today chores found in sheet")
            return []

        # Parse header row
        header = [cell.strip().lower() for cell in rows[0]]

        today_chores = []
        today_str = date.today().isoformat()

        for row_idx, row in enumerate(rows[1:], start=2):
            if not row:
                continue

            # Pad row to match header length
            while len(row) < len(header):
                row.append('')

            try:
                chore = {}
                for col_idx, col_name in enumerate(header):
                    value = row[col_idx].strip() if col_idx < len(row) else ''

                    if col_name == 'date':
                        chore['date'] = value
                    elif col_name == 'slot':
                        chore['slot'] = int(value) if value else 1
                    elif col_name == 'chore_id':
                        chore['chore_id'] = value
                    elif col_name == 'status':
                        chore['status'] = value.lower() if value else 'active'
                    elif col_name == 'dismiss_count':
                        chore['dismiss_count'] = int(value) if value else 0
                    elif col_name == 'last_action_ts':
                        chore['last_action_ts'] = value

                # Only include today's chores
                if chore.get('date') == today_str and chore.get('chore_id'):
                    today_chores.append(chore)

            except Exception as e:
                self.logger.error(f"Error parsing today chore row {row_idx}: {e}")
                continue

        self.logger.info(f"Fetched {len(today_chores)} today chores from sheet")
        return today_chores

    def write_today_chores(self, chores: List[Dict[str, Any]]) -> None:
        """
        Write newly selected chores to the Today tab.

        Args:
            chores: List of chore dictionaries with:
                - chore_id: Chore ID
                - slot: Slot number (1 or 2)
                - status: Status (defaults to 'active')
                - dismiss_count: Number of dismissals (defaults to 0)
        """
        if not chores:
            self.logger.info("No chores to write to Today tab")
            return

        if self.service is None:
            self.authenticate()

        today_str = date.today().isoformat()
        from datetime import datetime
        timestamp = datetime.utcnow().isoformat() + 'Z'

        # Prepare rows to append
        rows = []
        for chore in chores:
            row = [
                today_str,                              # date
                str(chore.get('slot', 1)),              # slot
                chore.get('id', chore.get('chore_id', '')),  # chore_id
                chore.get('status', 'active'),          # status
                str(chore.get('dismiss_count', 0)),     # dismiss_count
                timestamp                                # last_action_ts
            ]
            rows.append(row)

        try:
            # Append to the Today tab
            body = {
                'values': rows
            }

            result = self.service.spreadsheets().values().append(
                spreadsheetId=self.sheet_id,
                range=f"{self.today_tab}!A:F",
                valueInputOption='RAW',
                insertDataOption='INSERT_ROWS',
                body=body
            ).execute()

            updates = result.get('updates', {})
            updated_rows = updates.get('updatedRows', 0)
            self.logger.info(f"Wrote {updated_rows} chore(s) to Today tab")

        except HttpError as e:
            self.logger.error(f"Sheets API error writing to Today tab: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Failed to write to Today tab: {e}")
            raise
