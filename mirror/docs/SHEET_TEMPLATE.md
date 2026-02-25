# Google Sheets Template Setup

This document provides detailed instructions for setting up your Google Sheet for the Magic Mirror chore system.

## Creating the Sheet

1. Go to [Google Sheets](https://sheets.google.com)
2. Create a new blank spreadsheet
3. Name it "Magic Mirror Chores" (or whatever you prefer)
4. Note the Sheet ID from the URL: `https://docs.google.com/spreadsheets/d/SHEET_ID_HERE/edit`

## Tab 1: Chores

This tab contains your master list of all possible chores.

### Column Headers (Row 1)

Create the following columns in row 1 (exact names required):

| Column | Description |
|--------|-------------|
| `id` | Unique identifier for the chore |
| `name` | Display name for the chore |
| `interval_days` | How often the chore should ideally be done |
| `last_done` | Date the chore was last completed (YYYY-MM-DD format) |
| `enabled` | TRUE to include in selection, FALSE to disable |
| `min_gap_days` | Minimum days before the chore can be shown again |
| `snooze_until` | Date until which the chore is snoozed (managed by app) |
| `notes` | Optional notes for your reference |

### Column Details

#### id (Required)
- Unique identifier for each chore
- Use lowercase with underscores
- Examples: `vacuum_living`, `clean_bathroom`, `water_plants`
- Once set, don't change (the system uses this to track chores)

#### name (Required)
- The text displayed on the mirror and in the app
- Can be changed anytime
- Keep it short and clear (under 40 characters)
- Examples: "Vacuum living room", "Clean bathroom", "Water plants"

#### interval_days (Required)
- How many days between repetitions (ideal frequency)
- Numbers only
- Examples:
  - 1 = daily chores
  - 3 = every 3 days
  - 7 = weekly chores
  - 14 = biweekly chores

#### last_done (Optional)
- Date the chore was last completed
- Format: YYYY-MM-DD (e.g., 2025-02-24)
- Leave blank for chores never done
- Automatically updated by the web app when marked complete

#### enabled (Required)
- TRUE to include this chore in selection
- FALSE to temporarily disable
- Case insensitive (TRUE, true, True all work)

#### min_gap_days (Required)
- Minimum days that must pass before showing this chore again
- Usually 0 or a small number
- Use this to prevent a chore from appearing too frequently
- Examples:
  - 0 = can be shown any day
  - 2 = wait at least 2 days before showing again
  - 4 = wait at least 4 days (useful for weekly tasks with specific timing)

#### snooze_until (Optional)
- Leave blank initially
- Automatically managed by the web app when chores are dismissed
- Format: YYYY-MM-DD
- The chore won't be selected until after this date

#### notes (Optional)
- Any notes for your reference
- Not displayed to users
- Examples: "Thursday trash pickup", "Check filters monthly"

### Example Data

```
id              | name                    | interval_days | last_done  | enabled | min_gap_days | snooze_until | notes
----------------|-------------------------|---------------|------------|---------|--------------|--------------|------------------
vacuum_living   | Vacuum living room      | 7             | 2025-02-20 | TRUE    | 2            |              |
vacuum_bedroom  | Vacuum bedroom          | 7             | 2025-02-19 | TRUE    | 2            |              |
clean_bathroom  | Clean bathroom          | 7             | 2025-02-18 | TRUE    | 3            |              | Weekly deep clean
clean_kitchen   | Clean kitchen           | 3             | 2025-02-23 | TRUE    | 0            |              |
water_plants    | Water plants            | 3             | 2025-02-23 | TRUE    | 0            |              |
take_out_trash  | Take out trash          | 7             | 2025-02-21 | TRUE    | 4            |              | Thursday pickup
change_sheets   | Change bed sheets       | 14            | 2025-02-10 | TRUE    | 7            |              |
clean_fridge    | Clean out fridge        | 14            | 2025-02-15 | TRUE    | 5            |              |
dust_shelves    | Dust bookshelves        | 14            |            | TRUE    | 0            |              | Never done yet
mop_floors      | Mop floors              | 14            | 2025-02-17 | FALSE   | 0            |              | Disabled for now
```

## Tab 2: Today

This tab tracks which chores are assigned for today. It's primarily managed by the web app, but the Pi reads from it.

### Column Headers (Row 1)

| Column | Description |
|--------|-------------|
| `date` | Date for this assignment (YYYY-MM-DD) |
| `slot` | Slot number (1 or 2) |
| `chore_id` | ID of the assigned chore |
| `status` | Status: active, done, or dismissed |
| `dismiss_count` | Number of times dismissed today |
| `last_action_ts` | ISO timestamp of last action |

### How It Works

1. **Pi reads this tab** each time it updates the display
2. **Web app writes to this tab** when users interact with chores
3. **Each day gets new rows** as chores are selected or dismissed
4. **Old rows are kept** for history (you can delete them periodically)

### Example Data

```
date       | slot | chore_id        | status    | dismiss_count | last_action_ts
-----------|------|-----------------|-----------|---------------|---------------------------
2025-02-24 | 1    | vacuum_living   | active    | 0             | 2025-02-24T08:00:00Z
2025-02-24 | 2    | water_plants    | done      | 0             | 2025-02-24T10:30:00Z
2025-02-23 | 1    | clean_bathroom  | dismissed | 1             | 2025-02-23T09:15:00Z
2025-02-23 | 1    | vacuum_bedroom  | done      | 1             | 2025-02-23T15:45:00Z
```

### Status Values

- **active**: Currently assigned and not yet completed
- **done**: Completed by user via web app
- **dismissed**: User clicked "Not Today" and got a replacement

### Reading the Today Tab

The Pi:
1. Filters for rows where `date` matches today
2. Looks for rows with `status = active`
3. Displays those chores on the screen

## Sheet Formatting Tips

### Make It Readable

1. Freeze the header row (View → Freeze → 1 row)
2. Bold the header row
3. Apply alternating row colors (Format → Alternating colors)
4. Set column widths to fit content
5. Use Data Validation for boolean columns:
   - Select `enabled` column
   - Data → Data validation
   - Criteria: List of items: `TRUE, FALSE`

### Conditional Formatting (Optional)

Highlight overdue chores in the Chores tab:

1. Select the `last_done` column
2. Format → Conditional formatting
3. Format cells if: Custom formula is
4. Formula: `=AND(A2<>"", DAYS(TODAY(), C2) > D2, E2=TRUE)`
5. Choose red background

## Maintenance

### Cleaning Up Old Today Entries

Periodically (monthly), you can delete old rows from the Today tab:

1. Sort by date (Data → Sort sheet by column A)
2. Select rows older than 30 days
3. Right-click → Delete rows

Keep at least the last few days for reference.

### Adding New Chores

1. Add a new row to the Chores tab
2. Fill in all required columns
3. Set `enabled = TRUE`
4. Leave `last_done` blank (or set a past date)
5. Set appropriate `interval_days` and `min_gap_days`

### Disabling Chores Temporarily

Instead of deleting, set `enabled = FALSE`. This preserves the history.

### Adjusting Frequency

Change `interval_days` to adjust how often a chore appears:
- Decrease to make it appear more often
- Increase to make it appear less often

## Common Patterns

### Daily Chores
```
interval_days: 1
min_gap_days: 0
```

### Weekly Chores (Flexible)
```
interval_days: 7
min_gap_days: 2  # Don't show again for 2 days if dismissed
```

### Weekly Chores (Specific Day)
```
interval_days: 7
min_gap_days: 6  # Forces it to wait nearly a full week
```

### Biweekly Chores
```
interval_days: 14
min_gap_days: 5  # Gives some flexibility
```

### Seasonal/Rare Chores
```
interval_days: 90
min_gap_days: 30
```

## Sharing the Sheet

1. Click "Share" button
2. Add family members' email addresses
3. Give them "Editor" access
4. Anyone with access can update chore status via the web app

## Troubleshooting

### Chores Not Appearing

- Check `enabled = TRUE`
- Verify date formats are YYYY-MM-DD
- Check `snooze_until` is blank or in the past
- Ensure `min_gap_days` isn't preventing selection

### Wrong Chore Displayed

- Check the Today tab for date = today
- Verify chore IDs match between tabs
- Check for typos in the `id` column

### Can't Mark Chore Complete

- Verify Sheet ID in config.yaml matches your sheet
- Check Apps Script has permission to write
- Ensure sheet tabs are named exactly "Chores" and "Today"

## Advanced: Formulas

You can add helper columns (beyond column H) for your own tracking:

### Days Since Last Done
In column I: `=IF(D2="", "", TODAY()-D2)`

### Days Overdue
In column J: `=IF(D2="", "", I2-C2)`

### Urgency Ratio
In column K: `=IF(D2="", 1, J2/C2)`

These won't affect the system but can help you understand what the algorithm sees.
