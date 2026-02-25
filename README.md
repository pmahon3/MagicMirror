# Magic Mirror - ADHD-Friendly E-Ink Dashboard

A family-friendly "magic mirror" e-ink dashboard that displays calendar events and manages chores intelligently. Designed to support executive functioning, reduce decision fatigue, and be easy to maintain.

## Features

- Displays upcoming Google Calendar events
- Intelligent, probabilistic chore selection based on urgency
- Mobile-friendly web interface for managing chores
- Red/black e-ink display for low power consumption
- Offline resilience with automatic caching
- ADHD-friendly design: shows only 1-2 chores at a time
- Anti-annoyance system with smart snoozing
- Zero subscription costs (uses free Google services)

## Hardware Requirements

- Raspberry Pi Zero W (or any Pi model)
- Waveshare 7.5 inch red/black e-Paper display (7.5" V2)
- microSD card (8GB minimum)
- Power supply

## Quick Start

### 1. Set Up Google Services

#### Google Calendar
1. Make sure you have a Google Calendar you want to display
2. Note the Calendar ID (found in Calendar Settings)

#### Google Sheets
1. Create a new Google Sheet
2. Create two tabs: `Chores` and `Today`
3. Set up the sheet structure (see [Sheet Template](#google-sheet-template) below)
4. Note the Sheet ID (from the URL)

#### Google Cloud Console
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project
3. Enable the following APIs:
   - Google Calendar API
   - Google Sheets API
4. Create OAuth 2.0 credentials:
   - Type: Desktop App
   - Download the credentials as `credentials.json`

#### Google Apps Script
1. Open your Google Sheet
2. Go to Extensions → Apps Script
3. Delete the default code
4. Copy contents from `mirror/docs/apps-script.js`
5. Create a new HTML file called `Index`
6. Copy contents from `mirror/docs/apps-script-index.html`
7. Update `SHEET_ID` in the script
8. Deploy as Web App:
   - Execute as: Me
   - Who has access: Anyone with the link
9. Copy the web app URL

### 2. Set Up Raspberry Pi

```bash
# Update system
sudo apt-get update && sudo apt-get upgrade -y

# Install dependencies
sudo apt-get install -y python3-pip python3-pil python3-numpy git

# Install Python packages
pip3 install --upgrade google-api-python-client google-auth-httplib2 google-auth-oauthlib
pip3 install Pillow PyYAML qrcode[pil]

# Clone the repository
cd ~
git clone <your-repo-url> MagicMirror
cd MagicMirror

# Install Waveshare e-Paper library
git clone https://github.com/waveshare/e-Paper.git
cp -r e-Paper/RaspberryPi_JetsonNano/python/lib/waveshare_epd ./

# Copy your credentials
cp /path/to/credentials.json ./

# Copy and configure
cp mirror/config.yaml.example config.yaml
nano config.yaml  # Edit with your settings
```

### 3. Configure the Application

Edit `config.yaml` with your settings:

```yaml
timezone: "America/New_York"
refresh_interval_minutes: 30

calendar:
  calendar_id: "your-email@gmail.com"
  max_events: 5
  days_ahead: 7

sheets:
  sheet_id: "your-sheet-id-here"

chores:
  chores_per_day: 1
  urgency_exponent: 2.0
  reroll_limit: 3

apps_script_url: "https://script.google.com/macros/s/YOUR-SCRIPT-ID/exec"
```

### 4. First Run

```bash
# Test in simulation mode (no hardware required)
python3 -m mirror.main --simulate --preview preview.png

# Authenticate with Google (will open browser)
# Follow the OAuth flow for Calendar and Sheets

# Test with hardware
python3 -m mirror.main

# Clear the display
python3 -m mirror.main --clear
```

### 5. Set Up Automatic Updates

```bash
# Copy systemd files
sudo cp mirror/systemd/magic-mirror.service /etc/systemd/system/
sudo cp mirror/systemd/magic-mirror.timer /etc/systemd/system/

# Edit service file paths if needed
sudo nano /etc/systemd/system/magic-mirror.service

# Enable and start
sudo systemctl daemon-reload
sudo systemctl enable magic-mirror.timer
sudo systemctl start magic-mirror.timer

# Check status
sudo systemctl status magic-mirror.timer
sudo journalctl -u magic-mirror.service -f
```

## Google Sheet Template

### Chores Tab

| id | name | interval_days | last_done | enabled | min_gap_days | snooze_until | notes |
|----|------|--------------|-----------|---------|--------------|--------------|-------|
| vacuum_living | Vacuum living room | 7 | 2025-02-20 | TRUE | 2 | | |
| clean_bathroom | Clean bathroom | 7 | 2025-02-18 | TRUE | 3 | | Weekly deep clean |
| water_plants | Water plants | 3 | 2025-02-23 | TRUE | 0 | | |
| take_out_trash | Take out trash | 7 | 2025-02-21 | TRUE | 4 | | Thursday pickup |

### Today Tab

| date | slot | chore_id | status | dismiss_count | last_action_ts |
|------|------|----------|--------|--------------|----------------|
| 2025-02-24 | 1 | vacuum_living | active | 0 | 2025-02-24T08:00:00Z |
| 2025-02-24 | 2 | water_plants | done | 0 | 2025-02-24T10:30:00Z |

The Today tab is automatically managed by the web app. The Pi reads from it to display current chores.

## How It Works

### Chore Selection Algorithm

The system uses a probabilistic, urgency-based selection:

1. **Eligibility Filtering**:
   - Must be `enabled = TRUE`
   - Not snoozed (`snooze_until` is in the past)
   - Respects `min_gap_days` since last completion
   - Not already shown today

2. **Urgency Calculation**:
   - `days_since = today - last_done`
   - `urgency = clamp(days_since / interval_days, 0, 2)`
   - `weight = urgency ^ urgency_exponent`

3. **Weighted Random Selection**:
   - Chores are selected without replacement
   - Higher urgency = higher probability of selection
   - Stays stable for the entire day

### Dismiss and Snooze Behavior

When a chore is dismissed:
1. Current instance marked `dismissed`
2. Chore is snoozed:
   - 1st dismiss → 1 day
   - 2nd dismiss → 2 days
   - 3rd+ dismiss → 3 days
3. New eligible chore selected as replacement
4. Maximum 3 dismissals per slot per day

### Mobile Control

The web app provides:
- View today's chores
- Mark chores complete
  - Updates `last_done` in Chores tab
  - Clears snooze
- Dismiss chores ("Not Today")
  - Snoozes the chore
  - Selects replacement

Scan the QR code on the display to access the web app from your phone.

## Troubleshooting

### Display Not Updating
```bash
# Check logs
sudo journalctl -u magic-mirror.service -n 50

# Test manually
python3 -m mirror.main

# Check display connection
ls /dev/spidev*
```

### Authentication Issues
```bash
# Remove old tokens
rm token.json

# Re-authenticate
python3 -m mirror.main
```

### Google API Errors
- Check API quotas in Google Cloud Console
- Verify APIs are enabled
- Check credentials.json is valid
- Ensure OAuth consent screen is configured

### Chores Not Showing
- Verify Sheet ID in config.yaml
- Check tab names match configuration
- Ensure at least one chore has `enabled = TRUE`
- Check date formats are YYYY-MM-DD

## Advanced Configuration

### Custom Refresh Interval

Edit `magic-mirror.timer`:
```ini
[Timer]
OnBootSec=1min
OnUnitActiveSec=15min  # Change to desired interval
```

### Preview Mode (Testing)

```bash
# Generate preview image without updating display
python3 -m mirror.main --preview test.png

# View the preview
feh test.png  # or copy to another machine
```

### Adjust Chore Selection Behavior

In `config.yaml`:
```yaml
chores:
  chores_per_day: 2  # Show 1 or 2 chores
  urgency_exponent: 3.0  # Higher = more weight to overdue items
  reroll_limit: 5  # Allow more dismissals
```

## Maintenance

### View Logs
```bash
# Real-time logs
sudo journalctl -u magic-mirror.service -f

# Last 100 lines
sudo journalctl -u magic-mirror.service -n 100

# Application log file
tail -f mirror.log
```

### Update Application
```bash
cd ~/MagicMirror
git pull
sudo systemctl restart magic-mirror.service
```

### Backup Configuration
```bash
# Backup important files
tar czf magic-mirror-backup.tar.gz config.yaml credentials.json token.json cache.json
```

## Project Structure

```
MagicMirror/
├── mirror/
│   ├── __init__.py
│   ├── main.py            # Main application
│   ├── config.py          # Configuration loader
│   ├── logging.py         # Logging setup
│   ├── cache.py           # Offline cache
│   ├── calendar.py        # Google Calendar integration
│   ├── sheets.py          # Google Sheets integration
│   ├── chores.py          # Chore selection logic
│   ├── render.py          # Display rendering
│   ├── display.py         # E-ink driver wrapper
│   ├── docs/
│   │   ├── apps-script.js        # Google Apps Script backend
│   │   └── apps-script-index.html # Mobile web interface
│   └── systemd/
│       ├── magic-mirror.service
│       └── magic-mirror.timer
├── config.yaml.example
├── requirements.txt
├── README.md
└── .gitignore
```

## License

MIT License - feel free to modify and adapt for your needs.

## Acknowledgments

- Waveshare for the excellent e-Paper displays
- Google for free APIs
- The ADHD community for inspiration on executive function support tools

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review logs for error messages
3. Verify Google Sheet structure matches template
4. Ensure all APIs are enabled in Google Cloud Console
