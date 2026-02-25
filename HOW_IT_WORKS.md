# How Magic Mirror Works

A comprehensive guide to understanding the data flow and synchronization between the Raspberry Pi and Google Sheets.

## System Overview

Magic Mirror consists of three main components:

1. **Raspberry Pi** - Displays chores and calendar events on e-ink screen
2. **Google Sheets** - Stores chore data and tracks completion status
3. **Web App (Google Apps Script)** - Mobile interface for marking chores complete/dismissed

## Data Flow

### The Complete Cycle

```
Morning (8 AM):
├─ Pi wakes up and fetches data
├─ Checks Today tab in Google Sheets
├─ No active chores for today? → Select new ones
├─ Writes new selections to Today tab
└─ Displays on e-ink screen

During the day:
├─ Family member scans QR code
├─ Opens mobile web app
├─ Clicks "Complete" or "Not Today"
├─ Web app updates Google Sheets:
│  ├─ Today tab: status=done/dismissed
│  └─ Chores tab: last_done updated (if complete)
└─ Changes saved

Next refresh (8:30 AM):
├─ Pi fetches data again
├─ Reads Today tab
├─ Sees status=done → Shows ✓ checkmark
└─ Displays updated status
```

## Component Responsibilities

### Raspberry Pi (Read & Write)

**What it READS:**
- Calendar events from Google Calendar
- Chores master list from "Chores" tab
- Today's assignments from "Today" tab

**What it WRITES:**
- New chore selections to "Today" tab (when none exist for today)
- Nothing else - doesn't modify Chores tab

**When it runs:**
- On demand: `./test.sh` or `python3 -m mirror.main`
- Scheduled: Every 30 minutes (configurable via systemd timer)

**Selection Logic:**
```python
if today_chores exist with status='active':
    display_existing_chores()
else:
    selected = algorithm.select_chores(urgency_weighted=True)
    write_to_today_tab(selected)
    display_selected_chores()
```

### Web App (Read & Write)

**What it READS:**
- Today's chores from "Today" tab (to show on mobile interface)

**What it WRITES:**
- Updates "Today" tab when user clicks Complete/Dismiss:
  - `status` → "done" or "dismissed"
  - `dismiss_count` → incremented
  - `last_action_ts` → current timestamp
- Updates "Chores" tab when complete:
  - `last_done` → today's date
  - `snooze_until` → cleared
- Adds new rows to "Today" tab when dismissed (replacement chores)

**When it runs:**
- Real-time, whenever family member opens the web app
- Triggered by button clicks (Complete, Not Today)

## Google Sheets Structure

### Chores Tab (Master List)

**Purpose**: Defines all possible chores and their settings

**Updated by**:
- Web App: Updates `last_done` when marked complete
- Web App: Updates `snooze_until` when dismissed
- You (manually): Add/edit chores, change settings

**Never updated by Pi**

### Today Tab (Daily Assignments)

**Purpose**: Tracks which chores are assigned for each day and their status

**Updated by**:
- Pi: Writes new chore selections (first run of the day)
- Web App: Updates status, dismiss count, timestamps
- Web App: Adds replacement chores when dismissed

**Read by Pi** to determine what to display

## Chore Selection Algorithm

The Pi uses a probabilistic, urgency-based algorithm:

### Step 1: Filter Eligible Chores

A chore is eligible if:
- ✅ `enabled = TRUE`
- ✅ `snooze_until` is blank or in the past
- ✅ Days since `last_done` ≥ `min_gap_days`
- ✅ Not already shown today (not in Today tab for today's date)

### Step 2: Calculate Urgency

```
days_since = today - last_done
urgency_ratio = days_since / interval_days
urgency_ratio = clamp(urgency_ratio, 0, 2)  # Cap at 2x overdue

weight = urgency_ratio ^ urgency_exponent
```

**Examples:**
- Chore due every 7 days, last done 7 days ago: urgency=1.0, weight=1.0
- Chore due every 7 days, last done 14 days ago: urgency=2.0, weight=4.0 (2²)
- Chore due every 7 days, last done 3 days ago: urgency=0.43, weight=0.18

### Step 3: Weighted Random Selection

- Higher weight = higher probability of selection
- Selection without replacement (each chore selected at most once)
- Randomness ensures variety, but overdue items strongly favored

### Step 4: Write to Sheet

- Selected chores written to Today tab
- This "locks in" the selection for the day
- Web app can now track completion status

## Synchronization Behavior

### Scenario 1: Fresh Day (No entries in Today tab)

```
Pi → Selects "vacuum_living" and "water_plants"
Pi → Writes to Today tab:
      2025-02-24 | 1 | vacuum_living | active | 0 | ...
      2025-02-24 | 2 | water_plants  | active | 0 | ...
Pi → Displays both chores
```

### Scenario 2: Chores Already Selected

```
Pi → Reads Today tab, finds active chores for today
Pi → Displays existing chores (no write)
Pi → Display stays consistent throughout the day
```

### Scenario 3: User Completes a Chore

```
User → Opens web app, clicks "Complete" on "vacuum_living"
Web App → Updates Today tab:
          status: active → done
          last_action_ts: 2025-02-24T14:30:00Z
Web App → Updates Chores tab:
          last_done: 2025-02-24
Pi (next run) → Reads Today tab, sees status=done
Pi → Displays checkmark ✓ next to "vacuum_living"
```

### Scenario 4: User Dismisses a Chore

```
User → Clicks "Not Today" on "water_plants"
Web App → Updates Today tab:
          status: active → dismissed
          dismiss_count: 0 → 1
Web App → Updates Chores tab:
          snooze_until: 2025-02-25 (1 day snooze for first dismiss)
Web App → Selects replacement chore: "clean_bathroom"
Web App → Adds to Today tab:
          2025-02-24 | 2 | clean_bathroom | active | 1 | ...
Pi (next run) → Reads Today tab
Pi → Displays "clean_bathroom" in slot 2
```

### Scenario 5: Offline Mode

```
Pi → Tries to fetch from Google Sheets
Pi → Network error or API timeout
Pi → Falls back to local cache (cache.json)
Pi → Displays cached data with "[OFFLINE MODE]" banner
Pi → Does NOT write to Today tab (avoid sync conflicts)
```

## Conflict Prevention

### Time-based Locking

- Pi only writes NEW selections (when Today tab is empty for today)
- Once written, Pi reads existing entries
- Web app owns updates to existing entries
- No simultaneous writes to same cells

### Idempotency

- If Pi runs multiple times in same morning, checks for existing entries first
- Only writes if no active chores found for today
- Prevents duplicate selections

### Error Handling

- Write failures don't prevent display updates
- Logs errors but continues with cached/selected data
- Display always shows something, even if sync fails

## Token Management

### Authentication Flow

1. **First run**: Opens browser for OAuth consent
2. **Token saved**: `token.json` stored locally on Pi
3. **Subsequent runs**: Uses saved token
4. **Token expires**: Automatically refreshes (up to 7 days)
5. **Refresh fails**: Re-prompts for authentication

### Scope Changes

⚠️ **Important**: If you run the app and get a permissions error after upgrading, you may need to re-authenticate:

```bash
rm token.json
./test.sh
```

This happens because we changed from:
- Old: `spreadsheets.readonly` (read-only)
- New: `spreadsheets` (read/write)

Google requires re-consent when permissions expand.

## Configuration Options

### Chore Selection Behavior

```yaml
chores:
  chores_per_day: 2           # Show 1 or 2 chores
  urgency_exponent: 2.0       # Higher = more weight to overdue
  reroll_limit: 3             # Max dismissals per slot per day
```

**urgency_exponent examples:**
- `1.0` = Linear (days overdue = weight)
- `2.0` = Quadratic (strongly favors overdue)
- `3.0` = Cubic (extremely favors overdue)

### Refresh Interval

```yaml
refresh_interval_minutes: 30  # How often Pi updates
```

**Trade-offs:**
- Shorter (15 min): More responsive to web app changes, more API calls
- Longer (60 min): Fewer API calls, slower to show completions

## API Quota Considerations

### Google Calendar API
- **Quota**: 1,000,000 requests/day (very generous)
- **Per refresh**: 1 request per calendar
- **Daily usage**: ~48 requests (if 30min refresh)

### Google Sheets API
- **Quota**: 500 requests/100 seconds per user
- **Per refresh**: 2-3 requests (read Chores, read Today, maybe write Today)
- **Daily usage**: ~96-144 requests (if 30min refresh)

Both are well within free tier limits for personal use.

## Troubleshooting

### "Sheet not in sync with display"

**Symptom**: Display shows different chores than Today tab

**Causes**:
1. Pi ran while offline (using cached data)
2. Web app and Pi updated simultaneously
3. Manual edits to Today tab while Pi was running

**Solution**:
```bash
# Check the logs
tail -f mirror.log

# Force a fresh sync
./test.sh
```

### "Chore selection keeps changing"

**Symptom**: Every Pi run shows different chores

**Cause**: Today tab is empty or Pi can't write to it

**Check**:
1. Verify Today tab exists and has correct headers
2. Check Pi has write permissions (scope includes write access)
3. Look for write errors in logs: `grep -i "write" mirror.log`

### "Completed chores not showing checkmark"

**Symptom**: Web app shows complete, but Pi still shows active

**Cause**: Pi ran before web app updated, then cached old data

**Solution**:
- Wait for next refresh cycle
- Or run manually: `./test.sh`

### "Permission denied writing to sheet"

**Symptom**: Pi can read but not write

**Solution**:
```bash
# Re-authenticate with new permissions
rm token.json
./test.sh
# Click "Allow" when browser opens
```

## Best Practices

### For Reliability

1. **Run Pi on a schedule** (systemd timer every 30 min)
2. **Keep Today tab clean** (delete old entries monthly)
3. **Monitor logs** (`tail -f mirror.log`)
4. **Test offline mode** (verify cache works)

### For Family Harmony

1. **Set realistic intervals** (don't make daily chores weekly)
2. **Use min_gap_days** (prevent chore appearing too soon after dismiss)
3. **Show 1-2 chores max** (avoid overwhelming)
4. **Allow dismissals** (flexibility reduces resistance)

### For Maintainability

1. **Back up your sheet** (File → Make a copy monthly)
2. **Document custom chores** (use notes column)
3. **Test before deploying** (`./test.sh` after config changes)
4. **Version control config** (git commit config.yaml changes)

## Future Enhancements

Possible improvements to the sync system:

- **Webhook notifications**: Web app pings Pi on chore completion (instant updates)
- **Conflict resolution**: Detect and resolve sync conflicts automatically
- **History tracking**: Archive old Today entries automatically
- **Statistics**: Track completion rates, streaks, patterns
- **Smart scheduling**: Learn optimal times to show certain chores

## Summary

The sync system is designed to be **reliable, conflict-free, and family-friendly**:

✅ Pi writes initial selections (morning)
✅ Web app handles all status updates (during day)
✅ Pi reads and displays current status (every refresh)
✅ Offline mode ensures display always works
✅ Smart algorithm ensures fair, urgent chores appear

The key insight: **Pi owns selection, Web app owns completion tracking**. This clean separation prevents conflicts and keeps the system simple.
