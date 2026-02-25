"""
Cache module for Magic Mirror.
Provides offline resilience by caching calendar and chore data.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .logging import get_logger


class Cache:
    """Manages cached data for offline operation."""

    def __init__(self, cache_file: Path):
        """
        Initialize cache manager.

        Args:
            cache_file: Path to cache file
        """
        self.cache_file = cache_file
        self.logger = get_logger()
        self._data: Dict[str, Any] = {}
        self.load()

    def load(self) -> None:
        """Load cache from file."""
        if not self.cache_file.exists():
            self.logger.debug(f"Cache file not found: {self.cache_file}")
            self._data = {}
            return

        try:
            with open(self.cache_file, 'r') as f:
                self._data = json.load(f)
            self.logger.debug(f"Loaded cache from {self.cache_file}")
        except Exception as e:
            self.logger.error(f"Failed to load cache: {e}")
            self._data = {}

    def save(self) -> None:
        """Save cache to file."""
        try:
            # Ensure directory exists
            self.cache_file.parent.mkdir(parents=True, exist_ok=True)

            with open(self.cache_file, 'w') as f:
                json.dump(self._data, f, indent=2)
            self.logger.debug(f"Saved cache to {self.cache_file}")
        except Exception as e:
            self.logger.error(f"Failed to save cache: {e}")

    def update_calendar(self, events: List[Dict[str, Any]]) -> None:
        """
        Update cached calendar events.

        Args:
            events: List of calendar event dictionaries
        """
        self._data['calendar'] = {
            'events': events,
            'updated_at': datetime.now().isoformat()
        }
        self.save()

    def get_calendar(self) -> Optional[List[Dict[str, Any]]]:
        """
        Get cached calendar events.

        Returns:
            List of calendar events or None if not cached
        """
        if 'calendar' in self._data:
            return self._data['calendar'].get('events')
        return None

    def update_chores(self, chores: List[Dict[str, Any]], today_chores: List[Dict[str, Any]]) -> None:
        """
        Update cached chore data.

        Args:
            chores: List of all chores
            today_chores: List of today's active chores
        """
        self._data['chores'] = {
            'all_chores': chores,
            'today_chores': today_chores,
            'updated_at': datetime.now().isoformat()
        }
        self.save()

    def get_chores(self) -> tuple[Optional[List[Dict[str, Any]]], Optional[List[Dict[str, Any]]]]:
        """
        Get cached chore data.

        Returns:
            Tuple of (all_chores, today_chores) or (None, None) if not cached
        """
        if 'chores' in self._data:
            chore_data = self._data['chores']
            return chore_data.get('all_chores'), chore_data.get('today_chores')
        return None, None

    def get_last_update(self, key: str) -> Optional[datetime]:
        """
        Get last update timestamp for a cache key.

        Args:
            key: Cache key (e.g., 'calendar', 'chores')

        Returns:
            Last update datetime or None if not available
        """
        if key in self._data and 'updated_at' in self._data[key]:
            try:
                return datetime.fromisoformat(self._data[key]['updated_at'])
            except Exception as e:
                self.logger.warning(f"Failed to parse update time: {e}")
        return None

    def has_cache(self) -> bool:
        """
        Check if any cached data exists.

        Returns:
            True if cache has data
        """
        return bool(self._data)

    def clear(self) -> None:
        """Clear all cached data."""
        self._data = {}
        self.save()
