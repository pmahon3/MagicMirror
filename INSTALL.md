# Magic Mirror - Installation Guide

Complete step-by-step installation instructions for setting up your Magic Mirror from scratch.

## Prerequisites

Before you begin, have ready:
- Raspberry Pi Zero W (or any Pi model) with Raspbian/Raspberry Pi OS installed
- Waveshare 7.5" e-Paper display (red/black V2)
- microSD card with at least 8GB
- Power supply
- WiFi connection
- Google account
- Computer for initial setup

## Part 1: Google Services Setup (30 minutes)

### Step 1: Create Google Sheet

1. Go to https://sheets.google.com
2. Click "+ Blank" to create a new spreadsheet
3. Name it "Magic Mirror Chores"
4. Copy the Sheet ID from the URL:
   ```
   https://docs.google.com/spreadsheets/d/YOUR_SHEET_ID_HERE/edit
   ```
5. Create two tabs:
   - Rename "Sheet1" to "Chores"
   - Click "+" to add a new tab, name it "Today"

### Step 2: Set Up Chores Tab

In the "Chores" tab, add these headers in row 1:
```
id | name | interval_days | last_done | enabled | min_gap_days | snooze_until | notes
```

Add some example chores (rows 2+):
```
vacuum_living | Vacuum living room | 7 | 2025-02-20 | TRUE | 2 | |
clean_bathroom | Clean bathroom | 7 | 2025-02-18 | TRUE | 3 | |
water_plants | Water plants | 3 | 2025-02-23 | TRUE | 0 | |
```

### Step 3: Set Up Today Tab

In the "Today" tab, add these headers in row 1:
```
date | slot | chore_id | status | dismiss_count | last_action_ts
```

Leave the data rows empty (the system will populate them).

### Step 4: Set Up Google Cloud Project

1. Go to https://console.cloud.google.com/
2. Click "Select a project" → "New Project"
3. Name it "Magic Mirror"
4. Click "Create"
5. Wait for project creation

6. Enable APIs:
   - Click "Enable APIs and Services"
   - Search for "Google Calendar API"
   - Click "Enable"
   - Go back and search for "Google Sheets API"
   - Click "Enable"

7. Create OAuth credentials:
   - Go to "Credentials" (left sidebar)
   - Click "Configure Consent Screen"
   - Choose "External"
   - Fill in:
     - App name: Magic Mirror
     - User support email: your email
     - Developer email: your email
   - Click "Save and Continue" through all steps

8. Create credentials:
   - Click "Create Credentials" → "OAuth client ID"
   - Application type: "Desktop app"
   - Name: "Magic Mirror Desktop"
   - Click "Create"
   - Click "Download JSON"
   - Save as `credentials.json`

### Step 5: Set Up Apps Script

1. Go back to your Google Sheet
2. Click "Extensions" → "Apps Script"
3. Delete the default code
4. Open `mirror/docs/apps-script.js` from this repository
5. Copy all the code and paste it into the Apps Script editor
6. Update line 15 with your Sheet ID:
   ```javascript
   const SHEET_ID = 'YOUR_SHEET_ID_HERE';
   ```
7. Create the HTML file:
   - Click the "+" next to "Files"
   - Choose "HTML"
   - Name it "Index"
   - Open `mirror/docs/apps-script-index.html` from this repository
   - Copy all the code and paste it
8. Save (Ctrl+S or Cmd+S)
9. Deploy:
   - Click "Deploy" → "New deployment"
   - Click gear icon → "Web app"
   - Description: "Magic Mirror Web App"
   - Execute as: "Me"
   - Who has access: "Anyone with the link"
   - Click "Deploy"
   - Click "Authorize access"
   - Choose your Google account
   - Click "Advanced" → "Go to Magic Mirror (unsafe)" (this is safe, it's your own app)
   - Click "Allow"
   - Copy the Web App URL

## Part 2: Raspberry Pi Setup (45 minutes)

### Step 1: Initial Setup

SSH into your Raspberry Pi or use a keyboard/monitor:

```bash
# Update system
sudo apt-get update
sudo apt-get upgrade -y

# Install system dependencies
sudo apt-get install -y python3-pip python3-pil python3-numpy git

# Enable SPI (required for e-ink display)
sudo raspi-config
# Navigate to: Interface Options → SPI → Enable
# Exit and reboot
sudo reboot
```

### Step 2: Install Python Dependencies

```bash
# Install Google API libraries
pip3 install --upgrade google-api-python-client google-auth-httplib2 google-auth-oauthlib

# Install other dependencies
pip3 install Pillow PyYAML qrcode[pil]
```

### Step 3: Install Application

```bash
# Clone repository (or download and extract)
cd ~
git clone <your-repo-url> MagicMirror
# OR if you don't have a git repo yet:
# mkdir MagicMirror
# cd MagicMirror
# (copy files manually via SCP or USB)

cd MagicMirror

# Install Waveshare e-Paper library
cd ~
git clone https://github.com/waveshare/e-Paper.git
cp -r e-Paper/RaspberryPi_JetsonNano/python/lib/waveshare_epd ~/MagicMirror/
cd ~/MagicMirror
```

### Step 4: Configure Application

```bash
# Copy example config
cp mirror/config.yaml.example config.yaml

# Edit configuration
nano config.yaml
```

Update these values:
- `timezone`: Your timezone (e.g., "America/New_York")
- `calendar_id`: Your Google Calendar ID (usually your email)
- `sheet_id`: Your Google Sheet ID from Step 1
- `apps_script_url`: Your Apps Script URL from Step 5

Save and exit (Ctrl+X, Y, Enter)

### Step 5: Copy Credentials

```bash
# Copy credentials.json from your computer to the Pi
# On your computer:
# scp credentials.json pi@raspberrypi.local:~/MagicMirror/

# OR use a USB drive or manually create the file
# nano credentials.json
# (paste the contents)
```

### Step 6: First Run and Authentication

```bash
cd ~/MagicMirror

# Test in simulation mode first
python3 -m mirror.main --simulate --preview test.png

# This will:
# 1. Open a browser for Google authentication
# 2. Authenticate for Calendar access
# 3. Authenticate for Sheets access
# 4. Generate a preview image

# If running headless (no browser), you'll see a URL
# Copy the URL to a browser on another device
# Complete the auth flow
# Copy the authorization code back to the Pi
```

### Step 7: Test with Hardware

```bash
# Clear the display first
python3 -m mirror.main --clear

# Update the display
python3 -m mirror.main

# Check if it worked
ls -la preview.png  # Should exist if successful
```

### Step 8: Set Up Automatic Updates

```bash
# Copy systemd files
sudo cp mirror/systemd/magic-mirror.service /etc/systemd/system/
sudo cp mirror/systemd/magic-mirror.timer /etc/systemd/system/

# Edit service file to match your setup
sudo nano /etc/systemd/system/magic-mirror.service
# Update paths if your installation is not in /home/pi/MagicMirror

# Reload systemd
sudo systemctl daemon-reload

# Enable timer (starts on boot)
sudo systemctl enable magic-mirror.timer

# Start timer now
sudo systemctl start magic-mirror.timer

# Check status
sudo systemctl status magic-mirror.timer
sudo systemctl list-timers
```

## Part 3: Testing (15 minutes)

### Test the Web App

1. On the e-ink display, you should see a QR code
2. Scan it with your phone
3. You should see the web interface
4. Try marking a chore complete
5. Try dismissing a chore
6. Refresh to see updates

### Test Automatic Updates

```bash
# Watch the logs
sudo journalctl -u magic-mirror.service -f

# Wait for the next automatic update (default: every 30 minutes)
# Or trigger manually:
sudo systemctl start magic-mirror.service
```

### Test Offline Mode

```bash
# Disconnect WiFi
sudo ifconfig wlan0 down

# Manually trigger update
python3 -m mirror.main

# Should show [OFFLINE MODE] but still display cached data

# Reconnect WiFi
sudo ifconfig wlan0 up
```

## Part 4: Customization

### Adjust Update Frequency

```bash
sudo nano /etc/systemd/system/magic-mirror.timer

# Change this line:
OnUnitActiveSec=30min
# To something else like:
OnUnitActiveSec=15min  # Every 15 minutes

# Reload
sudo systemctl daemon-reload
sudo systemctl restart magic-mirror.timer
```

### Adjust Chore Behavior

Edit `config.yaml`:
```yaml
chores:
  chores_per_day: 2  # Show 2 chores instead of 1
  urgency_exponent: 3.0  # More weight to overdue items
  reroll_limit: 5  # Allow more dismissals
```

Restart the service:
```bash
sudo systemctl restart magic-mirror.service
```

## Troubleshooting

### Display Shows Nothing

```bash
# Check connections
ls /dev/spidev*  # Should show spidev0.0 and spidev0.1

# Check logs
sudo journalctl -u magic-mirror.service -n 50

# Test display
python3 -m mirror.main --clear
```

### Authentication Errors

```bash
# Remove old token
rm ~/MagicMirror/token.json

# Re-authenticate
python3 -m mirror.main --simulate
```

### Google API Errors

- Check quotas in Google Cloud Console
- Verify APIs are enabled
- Check credentials.json is valid
- Ensure OAuth consent screen is configured

### Chores Not Updating

- Check Sheet ID in config.yaml
- Verify tab names are exactly "Chores" and "Today"
- Check at least one chore has `enabled = TRUE`
- Verify Apps Script is deployed correctly

### Web App Not Working

- Check Apps Script URL in config.yaml
- Verify deployment is "Anyone with the link"
- Check Sheet ID in Apps Script matches your sheet
- Try redeploying the Apps Script

## Maintenance

### View Logs

```bash
# Real-time
sudo journalctl -u magic-mirror.service -f

# Last 100 lines
sudo journalctl -u magic-mirror.service -n 100

# App log file
tail -f ~/MagicMirror/mirror.log
```

### Update Application

```bash
cd ~/MagicMirror
git pull
sudo systemctl restart magic-mirror.service
```

### Clean Up Old Data

Periodically clean the Today tab in Google Sheets:
1. Sort by date
2. Delete rows older than 30 days

### Backup

```bash
cd ~/MagicMirror
tar czf ~/magic-mirror-backup-$(date +%Y%m%d).tar.gz \
    config.yaml credentials.json token.json cache.json mirror.log
```

## Next Steps

1. Add more chores to your Google Sheet
2. Share the sheet with family members
3. Customize the chore intervals
4. Test the mobile web app
5. Adjust the urgency settings to match your preferences

## Getting Help

If you encounter issues:
1. Check the logs
2. Review the troubleshooting section
3. Verify your Google Sheet structure
4. Test in simulation mode
5. Check the README.md for additional documentation

## Summary

You now have:
- A working Magic Mirror displaying calendar and chores
- Automatic updates every 30 minutes
- Mobile web interface for managing chores
- Offline resilience with caching
- Intelligent chore selection

Enjoy your ADHD-friendly dashboard!
