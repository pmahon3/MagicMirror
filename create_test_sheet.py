#!/usr/bin/env python3
"""
Create test data in Google Sheets for Magic Mirror.
Run this after you've created the sheet structure.
"""

import sys
from datetime import date, timedelta

# Test chore data
TEST_CHORES = [
    {
        'id': 'vacuum_living',
        'name': 'Vacuum living room',
        'interval_days': 7,
        'last_done': (date.today() - timedelta(days=7)).isoformat(),
        'enabled': 'TRUE',
        'min_gap_days': 2,
        'snooze_until': '',
        'notes': ''
    },
    {
        'id': 'clean_bathroom',
        'name': 'Clean bathroom',
        'interval_days': 7,
        'last_done': (date.today() - timedelta(days=9)).isoformat(),
        'enabled': 'TRUE',
        'min_gap_days': 3,
        'snooze_until': '',
        'notes': 'Deep clean weekly'
    },
    {
        'id': 'water_plants',
        'name': 'Water plants',
        'interval_days': 3,
        'last_done': (date.today() - timedelta(days=2)).isoformat(),
        'enabled': 'TRUE',
        'min_gap_days': 0,
        'snooze_until': '',
        'notes': ''
    },
    {
        'id': 'take_out_trash',
        'name': 'Take out trash',
        'interval_days': 7,
        'last_done': (date.today() - timedelta(days=5)).isoformat(),
        'enabled': 'TRUE',
        'min_gap_days': 4,
        'snooze_until': '',
        'notes': 'Thursday pickup'
    },
    {
        'id': 'dishes',
        'name': 'Do dishes',
        'interval_days': 1,
        'last_done': (date.today() - timedelta(days=1)).isoformat(),
        'enabled': 'TRUE',
        'min_gap_days': 0,
        'snooze_until': '',
        'notes': 'Daily chore'
    },
    {
        'id': 'laundry',
        'name': 'Do laundry',
        'interval_days': 7,
        'last_done': (date.today() - timedelta(days=8)).isoformat(),
        'enabled': 'TRUE',
        'min_gap_days': 3,
        'snooze_until': '',
        'notes': ''
    },
    {
        'id': 'dust_shelves',
        'name': 'Dust shelves',
        'interval_days': 14,
        'last_done': (date.today() - timedelta(days=14)).isoformat(),
        'enabled': 'TRUE',
        'min_gap_days': 5,
        'snooze_until': '',
        'notes': ''
    },
    {
        'id': 'mop_floors',
        'name': 'Mop floors',
        'interval_days': 14,
        'last_done': (date.today() - timedelta(days=12)).isoformat(),
        'enabled': 'TRUE',
        'min_gap_days': 5,
        'snooze_until': '',
        'notes': ''
    },
    {
        'id': 'change_sheets',
        'name': 'Change bed sheets',
        'interval_days': 14,
        'last_done': (date.today() - timedelta(days=14)).isoformat(),
        'enabled': 'TRUE',
        'min_gap_days': 7,
        'snooze_until': '',
        'notes': ''
    },
    {
        'id': 'clean_fridge',
        'name': 'Clean out fridge',
        'interval_days': 14,
        'last_done': (date.today() - timedelta(days=9)).isoformat(),
        'enabled': 'TRUE',
        'min_gap_days': 5,
        'snooze_until': '',
        'notes': ''
    },
]

def print_tsv_data():
    """Print test data in tab-separated format for easy copy/paste."""
    print("=" * 80)
    print("COPY THE DATA BELOW INTO YOUR GOOGLE SHEET")
    print("=" * 80)
    print()
    print("CHORES TAB - Header Row:")
    print("id\tname\tinterval_days\tlast_done\tenabled\tmin_gap_days\tsnooze_until\tnotes")
    print()
    print("CHORES TAB - Data Rows (copy all lines):")
    for chore in TEST_CHORES:
        print(f"{chore['id']}\t{chore['name']}\t{chore['interval_days']}\t"
              f"{chore['last_done']}\t{chore['enabled']}\t{chore['min_gap_days']}\t"
              f"{chore['snooze_until']}\t{chore['notes']}")

    print()
    print("=" * 80)
    print("TODAY TAB - Header Row:")
    print("date\tslot\tchore_id\tstatus\tdismiss_count\tlast_action_ts")
    print()
    print("TODAY TAB - Leave data rows empty (will be auto-populated)")
    print("=" * 80)
    print()
    print("INSTRUCTIONS:")
    print("1. Create a Google Sheet with two tabs: 'Chores' and 'Today'")
    print("2. Copy the header row into the Chores tab")
    print("3. Copy all the data rows into the Chores tab")
    print("4. Copy the header row into the Today tab")
    print("5. Leave Today tab data rows empty")
    print("6. Copy the Sheet ID from the URL")
    print("7. Update config.yaml with your Sheet ID")
    print()

def print_statistics():
    """Print statistics about the test data."""
    print("=" * 80)
    print("TEST DATA STATISTICS")
    print("=" * 80)
    print()
    print(f"Total chores: {len(TEST_CHORES)}")
    print(f"Enabled chores: {sum(1 for c in TEST_CHORES if c['enabled'] == 'TRUE')}")
    print()
    print("Urgency breakdown (days overdue):")

    today = date.today()
    urgencies = []

    for chore in TEST_CHORES:
        last_done = date.fromisoformat(chore['last_done'])
        days_since = (today - last_done).days
        days_overdue = days_since - chore['interval_days']
        urgencies.append({
            'name': chore['name'],
            'days_since': days_since,
            'interval': chore['interval_days'],
            'overdue': days_overdue,
            'urgency': days_since / chore['interval_days']
        })

    urgencies.sort(key=lambda x: x['urgency'], reverse=True)

    print()
    print("Chore                    | Days Since | Interval | Overdue | Urgency")
    print("-" * 70)
    for u in urgencies:
        print(f"{u['name']:24} | {u['days_since']:10} | {u['interval']:8} | "
              f"{u['overdue']:7} | {u['urgency']:6.2f}")

    print()
    print("Expected behavior:")
    print("- Chores with urgency > 1.0 are overdue and should appear more often")
    print("- Chores with urgency < 1.0 are not due yet, but can still appear")
    print("- Selection is weighted random, so results vary each time")
    print("=" * 80)
    print()

if __name__ == '__main__':
    print()
    print_statistics()
    print()
    print_tsv_data()
