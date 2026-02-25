# Google API Credentials Setup Guide

This guide explains how to create the `credentials.json` file needed for Magic Mirror to access Google Calendar and Google Sheets APIs.

## Overview

Magic Mirror uses OAuth 2.0 credentials to access your Google data securely. **There is no template file** - you must create OAuth credentials through Google Cloud Console and download them as `credentials.json`.

## Step-by-Step Setup

### 1. Create a Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click "Select a project" → "New Project"
3. Enter project name: `Magic Mirror` (or your preferred name)
4. Click "Create"
5. Wait for the project to be created (you'll see a notification)
6. Make sure your new project is selected

### 2. Enable Required APIs

You need to enable two APIs:

#### Enable Google Calendar API

1. In the search bar at the top, type: **Google Calendar API**
2. Click on "Google Calendar API"
3. Click the blue "Enable" button
4. Wait for it to enable (takes a few seconds)

#### Enable Google Sheets API

1. Click the back arrow or search again
2. In the search bar, type: **Google Sheets API**
3. Click on "Google Sheets API"
4. Click the blue "Enable" button
5. Wait for it to enable

### 3. Configure OAuth Consent Screen

Before creating credentials, you must configure the consent screen:

1. Go to "APIs & Services" → "OAuth consent screen" (left sidebar)
2. Select **External** user type
3. Click "Create"

4. Fill in the App Information:
   - **App name**: `Magic Mirror` (or your choice)
   - **User support email**: Your email address
   - **Developer contact email**: Your email address
   - Leave other fields empty/default

5. Click "Save and Continue"

6. On the "Scopes" page:
   - Click "Save and Continue" (no need to add scopes manually)

7. On the "Test users" page:
   - Click "Add Users"
   - Add your Gmail address (the one you'll use for calendar/sheets)
   - Click "Save and Continue"

8. Review and click "Back to Dashboard"

### 4. Create OAuth 2.0 Credentials

1. Go to "APIs & Services" → "Credentials" (left sidebar)
2. Click "+ Create Credentials" at the top
3. Select "OAuth client ID"

4. Configure the OAuth client:
   - **Application type**: Select "Desktop app"
   - **Name**: `Magic Mirror Desktop` (or your choice)
   - Click "Create"

5. A dialog appears with your Client ID and Client Secret
   - Click "Download JSON"
   - **This is your credentials.json file!**

6. Save the downloaded file as `credentials.json` in your MagicMirror project directory

### 5. Verify the File

Your `credentials.json` should look similar to this:

```json
{
  "installed": {
    "client_id": "1234567890-abcdefghijklmnop.apps.googleusercontent.com",
    "project_id": "magic-mirror-123456",
    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
    "token_uri": "https://oauth2.googleapis.com/token",
    "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
    "client_secret": "GOCSPX-abc123def456ghi789jkl",
    "redirect_uris": ["http://localhost"]
  }
}
```

**Important**: Keep this file private! It contains secrets.

## First Run Authentication

When you run Magic Mirror for the first time:

1. The application will automatically open your web browser
2. Google will ask you to sign in (if not already signed in)
3. You'll see a warning: "Google hasn't verified this app"
   - Click "Advanced"
   - Click "Go to Magic Mirror (unsafe)" - this is safe because it's your own app
4. Review the permissions:
   - "See, edit, share, and permanently delete all calendars you can access"
   - "See, edit, create, and delete all your Google Sheets spreadsheets"
5. Click "Allow"
6. You may see "The authentication flow has completed"
7. Close the browser tab
8. The application will save a `token.json` file for future use

After this first authentication, Magic Mirror will automatically refresh tokens as needed.

## Multiple Calendar Support

Magic Mirror now supports pulling from multiple Google Calendars! Perfect for family members who each have their own calendar.

### Configuration

In your `config.yaml`:

```yaml
calendar:
  # Multiple calendars (recommended for families)
  calendar_ids:
    - "parent1@gmail.com"
    - "parent2@gmail.com"
    - "family@gmail.com"
    - "kids@gmail.com"

  # Or use a single calendar
  # calendar_ids: "your-email@gmail.com"
```

### Finding Calendar IDs

For your own Gmail calendar:
- Calendar ID is usually your Gmail address

For shared/secondary calendars:
1. Go to [Google Calendar](https://calendar.google.com)
2. Click the three dots next to the calendar name
3. Select "Settings and sharing"
4. Scroll down to "Integrate calendar"
5. Copy the "Calendar ID" (looks like: `abc123xyz@group.calendar.google.com`)

### Permissions

When using multiple calendars:
- You must have at least "See all event details" permission for each calendar
- The person who authenticates (runs the first setup) must have access to all calendars
- For family calendars, make sure they're shared with the Google account you'll authenticate with

## Troubleshooting

### "credentials.json not found"

**Problem**: The file doesn't exist in your project directory.

**Solution**:
- Follow steps 1-4 above to create and download it
- Make sure it's named exactly `credentials.json` (not `credentials (1).json` or `client_secret_*.json`)
- Place it in the root of your MagicMirror directory

### "The OAuth client was not found"

**Problem**: Wrong type of credentials downloaded.

**Solution**:
- You need "OAuth 2.0 Client ID" credentials (Desktop app type)
- NOT "Service Account" credentials
- NOT "API Key"
- Start over at step 4

### "Access blocked: This app's request is invalid"

**Problem**: OAuth consent screen not configured properly.

**Solution**:
- Go back to OAuth consent screen setup
- Make sure your email is added as a test user
- Make sure app status shows as "Testing"

### "Google hasn't verified this app" warning

**Problem**: This is normal for personal projects.

**Solution**:
- This warning is expected
- Click "Advanced" → "Go to [app name] (unsafe)"
- It's safe because it's your own application
- Only grant access if you trust your own app

### "Failed to refresh token"

**Problem**: The saved `token.json` is expired or corrupted.

**Solution**:
```bash
rm token.json
./test.sh  # Re-authenticate
```

### Can't access certain calendars

**Problem**: Calendar not showing events from one of the configured calendars.

**Solution**:
- Verify the calendar ID is correct
- Check that the authenticated Google account has permission to view that calendar
- Try opening the calendar in Google Calendar web interface with the same account
- Check the logs: `tail -f mirror.log`

## Security Best Practices

1. **Never commit credentials to git**
   - The `.gitignore` already excludes `credentials.json` and `token.json`
   - Double-check before pushing to any repository

2. **Restrict OAuth scopes**
   - Magic Mirror only requests read-only access to calendars
   - It requests read/write access to sheets (needed for chore management)

3. **Keep credentials local**
   - Don't share `credentials.json` or `token.json` with anyone
   - If compromised, delete the OAuth client in Google Cloud Console and create a new one

4. **Use a dedicated Google account** (optional but recommended)
   - Consider creating a family Google account just for Magic Mirror
   - Share calendars with this account
   - Reduces security risk if credentials are compromised

## Reference Links

- [Google Cloud Console](https://console.cloud.google.com/)
- [Google Calendar API Documentation](https://developers.google.com/calendar/api/guides/overview)
- [Google Sheets API Documentation](https://developers.google.com/sheets/api/guides/concepts)
- [OAuth 2.0 Documentation](https://developers.google.com/identity/protocols/oauth2)

## Quick Commands

```bash
# Test if credentials work
./test.sh

# Remove old authentication and start fresh
rm token.json && ./test.sh

# View authentication logs
tail -f mirror.log | grep -i "auth\|token\|credential"
```
