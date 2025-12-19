# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A localhost HTTP server that exposes macOS Calendar.app events via REST API for N8N or other automation tools. Solves the problem of Docker-based N8N not having access to macOS AppleScript or local calendar files.

## Architecture

```
HTTP Request → outlook_calendar_server.py → get_outlook_events.sh → icalBuddy → parse_calendar.py → JSON Response
```

- **outlook_calendar_server.py**: Python HTTP server (port 8765) with API key authentication
- **get_outlook_events.sh**: Shell wrapper that invokes icalBuddy with proper calendar filtering
- **parse_calendar.py**: Parses icalBuddy's text output into structured JSON (stdin → stdout)
- **setup.sh**: Interactive installer that creates LaunchAgent for auto-start

## Common Commands

```bash
# Initial setup (generates API key, creates LaunchAgent)
./setup.sh

# Run server manually
python3 outlook_calendar_server.py

# Generate new API key
python3 outlook_calendar_server.py --generate-key

# Test endpoints
curl http://localhost:8765/health
curl -H "X-API-Key: YOUR_KEY" http://localhost:8765/events
curl -H "X-API-Key: YOUR_KEY" http://localhost:8765/events/2025-01-15

# Service management
launchctl list | grep calendar-server
tail -f /tmp/outlook-calendar-server.log
launchctl unload ~/Library/LaunchAgents/com.user.outlook-calendar-server.plist
launchctl load ~/Library/LaunchAgents/com.user.outlook-calendar-server.plist

# Test calendar parsing directly
icalBuddy eventsToday | python3 parse_calendar.py
```

## Key Environment Variables

- `OUTLOOK_CALENDAR_API_KEY`: Required for authentication (stored in `.api_key` after setup)
- `CALENDAR_NAME`: Which calendar to read (default: "Calendar")
- `ICALBUDDY_PATH`: Override icalBuddy location if not in standard paths

## External Dependency

Requires `icalBuddy` CLI tool: `brew install ical-buddy`

The tool reads from macOS Calendar.app, which syncs with Microsoft 365/Outlook accounts via System Settings → Internet Accounts.
