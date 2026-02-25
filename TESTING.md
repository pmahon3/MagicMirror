# Magic Mirror - Testing Guide

Quick guide for automated manual testing of the Magic Mirror application.

## Quick Start

Run the automated test script:

```bash
./test.sh
```

This script will:
1. Check prerequisites (Python 3, pip)
2. Install/update dependencies
3. Verify configuration files exist
4. Clean up old test artifacts
5. Run the application in simulation mode
6. Generate and open a preview image
7. Display test results and logs

## First Time Setup

If you haven't set up the application yet, the test script will guide you through:

### 1. Configuration File

If `config.yaml` doesn't exist, the script will create it from the example. You'll need to edit:

- `timezone`: Your timezone (e.g., "America/New_York")
- `calendar.calendar_id`: Your Gmail address
- `sheets.sheet_id`: Your Google Sheet ID (from the URL)
- `apps_script_url`: Your deployed Apps Script URL

### 2. Google Credentials

You'll need `credentials.json` from Google Cloud Console:

1. Go to https://console.cloud.google.com/
2. Create a new project
3. Enable Google Calendar API
4. Enable Google Sheets API
5. Create OAuth 2.0 credentials (Desktop App type)
6. Download as `credentials.json` to the project directory

### 3. Google Sheet Setup

Create test data for your Google Sheet:

```bash
python3 create_test_sheet.py
```

This will output:
- Tab-separated data to copy/paste into Google Sheets
- Statistics about the test chores
- Instructions for setting up the sheet

## Manual Testing Scenarios

### Test 1: Basic Functionality

```bash
./test.sh
```

Check the preview image for:
- Current date/time displays correctly
- Calendar events show (if you have any)
- 1 chore is selected and displayed
- QR code appears (if apps_script_url is configured)

### Test 2: Multiple Chores

Edit `config.yaml`:
```yaml
chores:
  chores_per_day: 2
```

Run again:
```bash
./test.sh
```

Verify 2 chores appear.

### Test 3: Urgency Weighting

Run the test multiple times:
```bash
for i in {1..5}; do ./test.sh; sleep 2; done
```

Check which chores appear most frequently. Overdue chores should appear more often than chores that were recently completed.

### Test 4: Offline Mode

1. Run the test script once to cache data
2. Disconnect from internet:
   ```bash
   # macOS
   sudo ifconfig en0 down  # Ethernet
   sudo ifconfig en1 down  # WiFi
   ```
3. Run test again:
   ```bash
   ./test.sh
   ```
4. Verify "[OFFLINE MODE]" appears but cached data is still displayed
5. Reconnect:
   ```bash
   sudo ifconfig en0 up
   sudo ifconfig en1 up
   ```

### Test 5: Different Time Zones

Edit `config.yaml` with different timezones:
```yaml
timezone: "America/Los_Angeles"  # PST
timezone: "Europe/London"        # GMT
timezone: "Asia/Tokyo"           # JST
```

Run test and verify times display correctly for each timezone.

### Test 6: Calendar Integration

Add some test events to your Google Calendar:
- An all-day event today
- A timed event in 2 hours
- Events tomorrow and this week

Run test and verify all events appear correctly.

## Viewing Output

### Preview Image

The test script automatically opens the generated preview image. Each run creates a timestamped file:
- `test_manual_20260224_143022.png`

### Log File

View detailed logs:
```bash
tail -f mirror.log
```

For more verbose output, edit `config.yaml`:
```yaml
logging:
  level: "DEBUG"
```

### Cache File

Inspect cached data:
```bash
cat cache.json | python3 -m json.tool
```

## Common Issues

### "credentials.json not found"
- Download OAuth credentials from Google Cloud Console
- Make sure it's in the project root directory
- Don't use service account credentials (wrong type)

### "Failed to fetch calendar"
- Check `calendar_id` in config.yaml
- Verify Google Calendar API is enabled
- Try using your full Gmail address

### "Failed to fetch chores"
- Check `sheet_id` in config.yaml
- Verify tab names are exactly "Chores" and "Today"
- Make sure Google Sheets API is enabled
- Check column headers match the template exactly

### "No eligible chores"
- Make sure at least one chore has `enabled = TRUE`
- Check date formats are YYYY-MM-DD
- Verify `last_done` dates are in the past

### Browser doesn't open for auth
- Look for a URL in the terminal output
- Copy it to a browser manually
- Complete the OAuth flow
- Paste the authorization code back

## Test Script Options

The test script is designed to be run repeatedly without manual intervention once configured:

```bash
# Run a single test
./test.sh

# Run multiple tests in sequence
for i in {1..10}; do
  echo "Test run $i"
  ./test.sh
  sleep 5
done

# Run and compare outputs
./test.sh
mv test_manual_*.png test1.png
./test.sh
mv test_manual_*.png test2.png
# Compare test1.png and test2.png
```

## Quick Commands Reference

```bash
# Automated test (recommended)
./test.sh

# Manual commands
python3 -m mirror.main --simulate --preview test.png   # Generate preview
python3 -m mirror.main --simulate                      # Simulate only
python3 -m mirror.main                                 # Run on hardware
python3 -m mirror.main --clear                         # Clear display

# View data
tail -f mirror.log                                     # Watch logs
python3 create_test_sheet.py                           # Generate test data
cat cache.json | python3 -m json.tool                  # View cache

# Cleanup
rm -f test_*.png preview.png mirror.log cache.json token.json
```

## Automation Tips

### Cron Job Testing

Test periodic execution (simulates timer):
```bash
# Add to crontab (run every 30 minutes)
*/30 * * * * cd /path/to/MagicMirror && python3 -m mirror.main

# Or test with a short interval
* * * * * cd /path/to/MagicMirror && ./test.sh >> test_cron.log 2>&1
```

### Systemd Testing

If on a Raspberry Pi:
```bash
# Install service files
sudo cp mirror/systemd/magic-mirror.service /etc/systemd/system/
sudo cp mirror/systemd/magic-mirror.timer /etc/systemd/system/

# Test service manually
sudo systemctl start magic-mirror.service
sudo systemctl status magic-mirror.service

# Check logs
sudo journalctl -u magic-mirror.service -n 50
```

## Next Steps

Once automated testing passes:
1. Set up the Google Apps Script for mobile control
2. Test the web interface (scan QR code)
3. Connect e-ink hardware
4. Run on actual hardware: `python3 -m mirror.main`
5. Set up automatic updates with systemd timer

## Success Criteria

Your test is successful if:
- ✓ Preview image is generated
- ✓ Date/time appears correctly
- ✓ Calendar events display (if any exist)
- ✓ 1-2 chores are selected
- ✓ QR code is visible (if configured)
- ✓ Offline mode works with cached data
- ✓ Logs show no errors
- ✓ Overdue chores appear more frequently

The system is working correctly when overdue chores appear more often than recently completed ones, but there's still randomness in the selection.
