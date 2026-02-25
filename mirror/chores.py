"""
Chore selection logic for Magic Mirror.
Implements probabilistic, urgency-based chore selection.
"""

import random
from datetime import date, datetime
from typing import Any, Dict, List, Optional

from .logging import get_logger


class ChoreSelector:
    """Selects chores based on urgency and availability."""

    def __init__(
        self,
        urgency_exponent: float = 2.0,
        reroll_limit: int = 3
    ):
        """
        Initialize chore selector.

        Args:
            urgency_exponent: Exponent for urgency weighting (higher = more weight to overdue)
            reroll_limit: Maximum number of dismissals per slot per day
        """
        self.urgency_exponent = urgency_exponent
        self.reroll_limit = reroll_limit
        self.logger = get_logger()

    def select_chores(
        self,
        all_chores: List[Dict[str, Any]],
        today_chores: List[Dict[str, Any]],
        num_chores: int = 1
    ) -> List[Dict[str, Any]]:
        """
        Select chores for today if not already selected.

        Args:
            all_chores: List of all available chores
            today_chores: List of chores already selected for today
            num_chores: Number of chores to select (1 or 2)

        Returns:
            List of selected chores with details
        """
        today_str = date.today().isoformat()

        # Get IDs of chores already shown today (any status)
        shown_today = set()
        active_chores = []

        for tc in today_chores:
            if tc.get('date') == today_str:
                shown_today.add(tc['chore_id'])
                if tc.get('status') == 'active':
                    active_chores.append(tc)

        # If we already have active chores for today, return them with details
        if active_chores:
            result = []
            chore_lookup = {c['id']: c for c in all_chores}

            for tc in active_chores:
                chore = chore_lookup.get(tc['chore_id'])
                if chore:
                    result.append({
                        **chore,
                        'slot': tc.get('slot', 1),
                        'status': tc.get('status', 'active'),
                        'dismiss_count': tc.get('dismiss_count', 0)
                    })

            self.logger.info(f"Using {len(result)} existing chores for today")
            return result

        # Need to select new chores
        eligible = self._filter_eligible_chores(all_chores, shown_today)

        if not eligible:
            self.logger.warning("No eligible chores available")
            return []

        # Calculate weights and select
        selected = self._weighted_selection(eligible, num_chores)

        self.logger.info(f"Selected {len(selected)} new chores for today")
        return [{'slot': i + 1, 'status': 'active', 'dismiss_count': 0, **c} for i, c in enumerate(selected)]

    def _filter_eligible_chores(
        self,
        all_chores: List[Dict[str, Any]],
        shown_today: set
    ) -> List[Dict[str, Any]]:
        """
        Filter chores that are eligible to be shown.

        Args:
            all_chores: List of all chores
            shown_today: Set of chore IDs already shown today

        Returns:
            List of eligible chores
        """
        today = date.today()
        eligible = []

        for chore in all_chores:
            # Skip if not enabled
            if not chore.get('enabled', True):
                continue

            # Skip if already shown today
            if chore['id'] in shown_today:
                continue

            # Check snooze
            snooze_until = chore.get('snooze_until')
            if snooze_until:
                try:
                    snooze_date = date.fromisoformat(snooze_until)
                    if today <= snooze_date:
                        continue
                except Exception:
                    pass

            # Check minimum gap
            last_done = chore.get('last_done')
            min_gap = chore.get('min_gap_days', 0)

            if last_done and min_gap > 0:
                try:
                    last_done_date = date.fromisoformat(last_done)
                    days_since = (today - last_done_date).days

                    if days_since < min_gap:
                        continue
                except Exception:
                    pass

            eligible.append(chore)

        return eligible

    def _calculate_urgency(self, chore: Dict[str, Any]) -> float:
        """
        Calculate urgency score for a chore.

        Args:
            chore: Chore dictionary

        Returns:
            Urgency score (higher = more urgent)
        """
        today = date.today()
        last_done = chore.get('last_done')
        interval = chore.get('interval_days', 7)

        if not last_done:
            # Never done - treat as overdue by one interval
            days_since = interval
        else:
            try:
                last_done_date = date.fromisoformat(last_done)
                days_since = (today - last_done_date).days
            except Exception:
                days_since = interval

        # Calculate urgency ratio
        urgency_ratio = days_since / interval if interval > 0 else 1.0

        # Clamp to [0, 2]
        urgency_ratio = max(0.0, min(2.0, urgency_ratio))

        return urgency_ratio

    def _calculate_weight(self, urgency: float) -> float:
        """
        Calculate selection weight from urgency.

        Args:
            urgency: Urgency ratio (0-2)

        Returns:
            Selection weight
        """
        return urgency ** self.urgency_exponent

    def _weighted_selection(
        self,
        chores: List[Dict[str, Any]],
        count: int
    ) -> List[Dict[str, Any]]:
        """
        Select chores using weighted random sampling.

        Args:
            chores: List of eligible chores
            count: Number of chores to select

        Returns:
            Selected chores
        """
        if not chores:
            return []

        if len(chores) <= count:
            return chores

        # Calculate urgency and weights
        weighted_chores = []
        for chore in chores:
            urgency = self._calculate_urgency(chore)
            weight = self._calculate_weight(urgency)
            weighted_chores.append((chore, weight))

        # Sort by weight (for debugging/logging)
        weighted_chores.sort(key=lambda x: x[1], reverse=True)

        # Log top candidates
        if self.logger.level <= 10:  # DEBUG level
            for i, (chore, weight) in enumerate(weighted_chores[:5]):
                urgency = self._calculate_urgency(chore)
                self.logger.debug(
                    f"  {i+1}. {chore['name']}: urgency={urgency:.2f}, weight={weight:.2f}"
                )

        # Weighted random selection without replacement
        selected = []
        remaining = weighted_chores.copy()

        for _ in range(count):
            if not remaining:
                break

            # Extract weights
            weights = [w for _, w in remaining]
            total_weight = sum(weights)

            if total_weight == 0:
                # All weights are zero, select randomly
                idx = random.randint(0, len(remaining) - 1)
            else:
                # Weighted random selection
                r = random.random() * total_weight
                cumulative = 0
                idx = 0

                for i, weight in enumerate(weights):
                    cumulative += weight
                    if r <= cumulative:
                        idx = i
                        break

            selected.append(remaining[idx][0])
            remaining.pop(idx)

        return selected


def get_chore_display_data(
    chore: Dict[str, Any],
    today_chore: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Prepare chore data for display.

    Args:
        chore: Chore dictionary from Chores tab
        today_chore: Optional today chore entry with status

    Returns:
        Display-ready dictionary with:
            - name: Chore name
            - status: active, done, or dismissed
            - days_overdue: Days overdue (negative if not due yet)
    """
    today = date.today()
    last_done = chore.get('last_done')
    interval = chore.get('interval_days', 7)

    days_overdue = 0
    if last_done:
        try:
            last_done_date = date.fromisoformat(last_done)
            days_since = (today - last_done_date).days
            days_overdue = days_since - interval
        except Exception:
            pass
    else:
        # Never done - consider it overdue
        days_overdue = interval

    status = 'active'
    if today_chore:
        status = today_chore.get('status', 'active')

    return {
        'name': chore.get('name', 'Unknown'),
        'status': status,
        'days_overdue': days_overdue,
        'id': chore.get('id', '')
    }
