"""
Configuration module for Magic Mirror.
Loads and validates configuration from YAML file.
"""

import os
import yaml
from pathlib import Path
from typing import Any, Dict


class Config:
    """Configuration manager for Magic Mirror."""

    def __init__(self, config_path: str = "config.yaml"):
        """
        Initialize configuration from YAML file.

        Args:
            config_path: Path to configuration file
        """
        self.config_path = Path(config_path)
        self._config: Dict[str, Any] = {}
        self._base_dir = self.config_path.parent
        self.load()

    def load(self) -> None:
        """Load configuration from YAML file."""
        if not self.config_path.exists():
            raise FileNotFoundError(
                f"Configuration file not found: {self.config_path}\n"
                f"Please copy config.yaml.example to config.yaml and configure it."
            )

        with open(self.config_path, 'r') as f:
            self._config = yaml.safe_load(f)

        self._validate()

    def _validate(self) -> None:
        """Validate required configuration fields."""
        required_fields = [
            ('timezone',),
            ('sheets', 'sheet_id'),
            ('apps_script_url',),
        ]

        for field_path in required_fields:
            value = self._config
            for key in field_path:
                if key not in value:
                    raise ValueError(
                        f"Missing required configuration: {'.'.join(field_path)}"
                    )
                value = value[key]

        # Validate calendar configuration (supports both old and new formats)
        calendar_config = self._config.get('calendar', {})
        has_calendar_id = 'calendar_id' in calendar_config
        has_calendar_ids = 'calendar_ids' in calendar_config

        if not has_calendar_id and not has_calendar_ids:
            raise ValueError(
                "Missing required configuration: calendar.calendar_id or calendar.calendar_ids"
            )

    def get(self, *keys: str, default=None) -> Any:
        """
        Get configuration value by nested keys.

        Args:
            *keys: Nested keys to traverse
            default: Default value if key not found

        Returns:
            Configuration value or default
        """
        value = self._config
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        return value

    def get_path(self, *keys: str) -> Path:
        """
        Get a path configuration value, resolving it relative to config file.

        Args:
            *keys: Nested keys to traverse

        Returns:
            Absolute path
        """
        path_str = self.get(*keys)
        if path_str is None:
            raise ValueError(f"Path not found in config: {'.'.join(keys)}")

        path = Path(path_str)
        if not path.is_absolute():
            path = self._base_dir / path

        return path

    # Convenience properties for commonly used config values

    @property
    def timezone(self) -> str:
        """Get configured timezone."""
        return self.get('timezone', default='UTC')

    @property
    def refresh_interval_minutes(self) -> int:
        """Get refresh interval in minutes."""
        return self.get('refresh_interval_minutes', default=30)

    @property
    def calendar_ids(self):
        """
        Get Google Calendar ID(s).
        Returns a list of calendar IDs, supporting both old (calendar_id) and new (calendar_ids) format.
        """
        # Try new format first
        ids = self.get('calendar', 'calendar_ids')
        if ids is not None:
            # If it's already a list, return it
            if isinstance(ids, list):
                return ids
            # If it's a string, wrap it in a list
            return [ids]

        # Fall back to old format for backward compatibility
        old_id = self.get('calendar', 'calendar_id')
        if old_id is not None:
            return [old_id]

        # Default to empty list
        return []

    @property
    def calendar_id(self) -> str:
        """Get Google Calendar ID (backward compatibility - returns first calendar)."""
        ids = self.calendar_ids
        return ids[0] if ids else ""

    @property
    def max_events(self) -> int:
        """Get maximum number of calendar events to display."""
        return self.get('calendar', 'max_events', default=5)

    @property
    def days_ahead(self) -> int:
        """Get number of days ahead to fetch calendar events."""
        return self.get('calendar', 'days_ahead', default=7)

    @property
    def sheet_id(self) -> str:
        """Get Google Sheets ID."""
        return self.get('sheets', 'sheet_id')

    @property
    def chores_tab(self) -> str:
        """Get name of Chores tab in Google Sheets."""
        return self.get('sheets', 'chores_tab', default='Chores')

    @property
    def today_tab(self) -> str:
        """Get name of Today tab in Google Sheets."""
        return self.get('sheets', 'today_tab', default='Today')

    @property
    def chores_per_day(self) -> int:
        """Get number of chores to display per day."""
        return self.get('chores', 'chores_per_day', default=1)

    @property
    def urgency_exponent(self) -> float:
        """Get urgency calculation exponent."""
        return self.get('chores', 'urgency_exponent', default=2.0)

    @property
    def reroll_limit(self) -> int:
        """Get maximum rerolls per slot per day."""
        return self.get('chores', 'reroll_limit', default=3)

    @property
    def apps_script_url(self) -> str:
        """Get Google Apps Script web app URL."""
        return self.get('apps_script_url')

    @property
    def display_width(self) -> int:
        """Get display width in pixels."""
        return self.get('display', 'width', default=800)

    @property
    def display_height(self) -> int:
        """Get display height in pixels."""
        return self.get('display', 'height', default=480)

    @property
    def display_rotate(self) -> int:
        """Get display rotation in degrees."""
        return self.get('display', 'rotate', default=0)

    @property
    def credentials_file(self) -> Path:
        """Get path to Google API credentials file."""
        return self.get_path('paths', 'credentials_file')

    @property
    def token_file(self) -> Path:
        """Get path to Google API token file."""
        return self.get_path('paths', 'token_file')

    @property
    def cache_file(self) -> Path:
        """Get path to cache file."""
        return self.get_path('paths', 'cache_file')

    @property
    def log_file(self) -> Path:
        """Get path to log file."""
        return self.get_path('paths', 'log_file')

    @property
    def log_level(self) -> str:
        """Get logging level."""
        return self.get('logging', 'level', default='INFO')

    @property
    def log_max_bytes(self) -> int:
        """Get maximum log file size in bytes."""
        return self.get('logging', 'max_bytes', default=10485760)

    @property
    def log_backup_count(self) -> int:
        """Get number of log file backups to keep."""
        return self.get('logging', 'backup_count', default=3)
