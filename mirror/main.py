#!/usr/bin/env python3
"""
Magic Mirror - Main Application
Family-friendly e-ink dashboard for calendar and chores.
"""

import argparse
import sys
from pathlib import Path

from .config import Config
from .logging import setup_logging, get_logger
from .cache import Cache
from .calendar import CalendarClient
from .sheets import SheetsClient
from .chores import ChoreSelector, get_chore_display_data
from .render import DisplayRenderer
from .display import DisplayDriver


def main():
    """Main application entry point."""
    # Parse command-line arguments
    parser = argparse.ArgumentParser(description='Magic Mirror Dashboard')
    parser.add_argument(
        '--config',
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )
    parser.add_argument(
        '--simulate',
        action='store_true',
        help='Simulate display without hardware'
    )
    parser.add_argument(
        '--preview',
        help='Save preview image to file instead of displaying'
    )
    parser.add_argument(
        '--clear',
        action='store_true',
        help='Clear the display and exit'
    )

    args = parser.parse_args()

    # Load configuration
    try:
        config = Config(args.config)
    except Exception as e:
        print(f"Error loading configuration: {e}", file=sys.stderr)
        return 1

    # Setup logging
    logger = setup_logging(
        config.log_file,
        config.log_level,
        config.log_max_bytes,
        config.log_backup_count
    )

    logger.info("="*60)
    logger.info("Magic Mirror starting...")
    logger.info("="*60)

    # Initialize cache
    cache = Cache(config.cache_file)

    # Handle clear command
    if args.clear:
        logger.info("Clearing display...")
        display = DisplayDriver(
            rotate=config.display_rotate,
            simulate=args.simulate
        )
        display.init()
        display.clear()
        display.sleep()
        logger.info("Display cleared")
        return 0

    # Fetch data
    events = []
    chores_list = []
    today_chores = []
    offline_mode = False

    try:
        # Fetch calendar events
        logger.info("Fetching calendar events...")
        logger.info(f"Configured calendars: {len(config.calendar_ids)}")
        calendar_client = CalendarClient(
            config.credentials_file,
            config.token_file,
            config.calendar_ids,
            config.timezone
        )
        events = calendar_client.fetch_events(
            max_results=config.max_events,
            days_ahead=config.days_ahead
        )
        cache.update_calendar(events)

    except Exception as e:
        logger.error(f"Failed to fetch calendar: {e}")
        logger.info("Falling back to cached calendar data")
        cached_events = cache.get_calendar()
        if cached_events:
            events = cached_events
            offline_mode = True
        else:
            logger.warning("No cached calendar data available")

    try:
        # Fetch chore data
        logger.info("Fetching chore data...")
        sheets_client = SheetsClient(
            config.credentials_file,
            config.token_file,
            config.sheet_id,
            config.chores_tab,
            config.today_tab
        )
        chores_list = sheets_client.fetch_chores()
        today_chores = sheets_client.fetch_today_chores()

        cache.update_chores(chores_list, today_chores)

    except Exception as e:
        logger.error(f"Failed to fetch chores: {e}")
        logger.info("Falling back to cached chore data")
        cached_all, cached_today = cache.get_chores()
        if cached_all:
            chores_list = cached_all
            today_chores = cached_today or []
            offline_mode = True
        else:
            logger.warning("No cached chore data available")

    # Select chores for today
    logger.info("Selecting chores for today...")
    chore_selector = ChoreSelector(
        urgency_exponent=config.urgency_exponent,
        reroll_limit=config.reroll_limit
    )
    selected_chores = chore_selector.select_chores(
        chores_list,
        today_chores,
        num_chores=config.chores_per_day
    )

    # Write newly selected chores to Today tab (if any were selected fresh)
    # Check if these are new selections (not already in today_chores)
    existing_chore_ids = {tc['chore_id'] for tc in today_chores if tc.get('status') == 'active'}
    new_selections = [c for c in selected_chores if c.get('id') not in existing_chore_ids]

    if new_selections and not offline_mode:
        try:
            logger.info(f"Writing {len(new_selections)} new chore selection(s) to Today tab...")
            sheets_client.write_today_chores(new_selections)
        except Exception as e:
            logger.error(f"Failed to write chores to Today tab: {e}")
            logger.info("Continuing with display update (chores will still be shown)")

    # Prepare chore display data
    display_chores = []
    for chore in selected_chores:
        display_data = get_chore_display_data(chore)
        display_chores.append(display_data)

    logger.info(f"Displaying {len(display_chores)} chores")

    # Render dashboard
    logger.info("Rendering dashboard...")
    renderer = DisplayRenderer(
        width=config.display_width,
        height=config.display_height,
        timezone=config.timezone
    )

    black_img, red_img = renderer.render_dashboard(
        events=events,
        chores=display_chores,
        webapp_url=config.apps_script_url,
        offline_mode=offline_mode
    )

    # Handle preview mode
    if args.preview:
        logger.info(f"Saving preview to {args.preview}")
        renderer.save_preview(black_img, red_img, args.preview)
        logger.info("Preview saved")
        return 0

    # Update display
    logger.info("Updating display...")
    display = DisplayDriver(
        rotate=config.display_rotate,
        simulate=args.simulate
    )
    display.init()
    display.display(black_img, red_img)
    display.sleep()

    logger.info("Display updated successfully")
    logger.info("Magic Mirror complete")

    return 0


if __name__ == '__main__':
    sys.exit(main())
