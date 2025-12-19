# macOS Calendar to N8N

A secure HTTP server that exposes macOS Calendar events to N8N (or any automation tool), even when running in Docker.

## Problem It Solves

N8N running in Docker cannot access:
- macOS AppleScript/Automator
- Microsoft Outlook directly (especially with corporate restrictions)
- Local calendar files

This tool bridges that gap by running a lightweight HTTP server on your Mac that reads events from macOS Calendar.app and exposes them via a simple REST API.

## Features

- 🔒 **Secure by default** - Binds to localhost with API key authentication
- 🐳 **Docker compatible** - Works with `host.docker.internal`
- 📅 **Microsoft 365 support** - Works with Outlook via Calendar.app sync
- 🚀 **Auto-start** - LaunchAgent for persistent background service
- 📊 **JSON output** - Clean structured data for automation

## Prerequisites

- macOS (tested on Sonoma/Ventura)
- [Homebrew](https://brew.sh)
- Python 3 (included with macOS)
- Calendar.app synced with your calendar accounts

### Microsoft 365 / Outlook Users

The new Outlook for Mac doesn't support AppleScript. Instead, this tool reads from macOS Calendar.app, which syncs with Microsoft 365:

1. Open **System Settings → Internet Accounts**
2. Ensure your Microsoft 365 account has **Calendars** enabled
3. Events will sync automatically to Calendar.app

## Installation

### 1. Install icalBuddy

```bash
brew install ical-buddy
```

### 2. Clone and Run Setup

```bash
git clone https://github.com/yourusername/macos-calendar-to-n8n.git
cd macos-calendar-to-n8n
chmod +x setup.sh
./setup.sh
```

The setup script will:
- Make scripts executable
- Generate a secure API key
- Test calendar access (triggers permission prompt)
- Create and start the LaunchAgent

### 3. Grant Calendar Permissions

When prompted, allow access to Calendar. If the service doesn't work:

1. Go to **System Settings → Privacy & Security → Calendars**
2. Add `/opt/homebrew/bin/icalBuddy` (use Go → Go to Folder in Finder)

Alternatively, add icalBuddy to **Full Disk Access**.

## Usage

### Test the Server

```bash
# Health check (no auth required)
curl http://localhost:8765/health

# Get today's events
curl -H "X-API-Key: YOUR_API_KEY" http://localhost:8765/events

# Get events for specific date
curl -H "X-API-Key: YOUR_API_KEY" http://localhost:8765/events/2025-01-15
```

### N8N Configuration

In your N8N HTTP Request node:

- **Method:** GET
- **URL:** `http://host.docker.internal:8765/events`
- **Headers:** `X-API-Key: YOUR_API_KEY`

### Response Format

```json
{
  "success": true,
  "generated_at": "2025-12-18T12:00:00Z",
  "target_date": "2025-12-18",
  "event_count": 3,
  "events": [
    {
      "subject": "Team Meeting",
      "start": "09:00",
      "end": "10:00",
      "location": "https://zoom.us/j/123456",
      "meeting_url": "https://zoom.us/j/123456",
      "attendees": [
        {"name": "John Doe"},
        {"name": "Jane Smith"}
      ]
    }
  ]
}
```

## Service Management

```bash
# Check if service is running
launchctl list | grep calendar-server

# View logs
tail -f /tmp/outlook-calendar-server.log

# Restart service
launchctl unload ~/Library/LaunchAgents/com.user.outlook-calendar-server.plist
launchctl load ~/Library/LaunchAgents/com.user.outlook-calendar-server.plist

# Stop service
launchctl unload ~/Library/LaunchAgents/com.user.outlook-calendar-server.plist

# Start service
launchctl load ~/Library/LaunchAgents/com.user.outlook-calendar-server.plist
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `OUTLOOK_CALENDAR_API_KEY` | API key for authentication | Required |
| `CALENDAR_NAME` | Calendar to read from | `Calendar` |
| `ICALBUDDY_PATH` | Path to icalBuddy | `/opt/homebrew/bin/icalBuddy` |

### Multiple Calendars

To read from a specific calendar, set the `CALENDAR_NAME` environment variable:

```bash
export CALENDAR_NAME="Work"
```

Or modify the LaunchAgent plist to include it in `EnvironmentVariables`.

## Files

| File | Description |
|------|-------------|
| `setup.sh` | Interactive setup script |
| `outlook_calendar_server.py` | HTTP server with API key auth |
| `get_outlook_events.sh` | Shell script that calls icalBuddy |
| `parse_calendar.py` | Parses icalBuddy output to JSON |

## Troubleshooting

### "Found 0 events" but events exist

1. Check calendar permissions in System Settings
2. Verify the calendar name: `icalBuddy calendars`
3. Test icalBuddy directly: `icalBuddy eventsToday`

### Service crashes (exit code 78)

1. Check log file ownership: `ls -la /tmp/outlook-calendar-server.log`
2. Fix if owned by root: `sudo chown $USER:staff /tmp/outlook-calendar-server.*`
3. Reload the service

### "Permission denied" on .api_key

```bash
sudo chown $USER:staff .api_key
chmod 600 .api_key
```

### Docker can't connect

Ensure you're using `host.docker.internal` not `localhost`:
```
http://host.docker.internal:8765/events
```

## Security Notes

- Server binds to `127.0.0.1` by default (localhost only)
- API key uses constant-time comparison to prevent timing attacks
- API key file has restricted permissions (600)
- Never commit your `.api_key` file to git

## Use Cases

- **Meeting prep automation** - Get attendee info before meetings
- **Daily briefing** - Morning summary of your schedule
- **Calendar analytics** - Track time spent in meetings
- **Integrations** - Connect calendar to Slack, email, etc.

## License

MIT License - see [LICENSE](LICENSE)

## Contributing

Contributions welcome! Please open an issue or PR.

## Acknowledgments

- [icalBuddy](https://hasseg.org/icalBuddy/) - CLI calendar tool for macOS
- [N8N](https://n8n.io/) - Workflow automation
