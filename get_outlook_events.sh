#!/bin/bash
# get_outlook_events.sh
# Extracts calendar events using icalBuddy and outputs JSON
#
# Usage: 
#   ./get_outlook_events.sh              # Get today's events
#   ./get_outlook_events.sh 2025-01-15   # Get events for specific date
#
# Environment variables:
#   CALENDAR_NAME  - Calendar to read from (default: "Calendar")
#   ICALBUDDY_PATH - Path to icalBuddy (default: auto-detect)

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET_DATE="${1:-$(date +%Y-%m-%d)}"
CALENDAR_NAME="${CALENDAR_NAME:-Calendar}"

# Find icalBuddy
if [ -n "$ICALBUDDY_PATH" ] && [ -x "$ICALBUDDY_PATH" ]; then
    ICALBUDDY="$ICALBUDDY_PATH"
elif [ -x "/opt/homebrew/bin/icalBuddy" ]; then
    ICALBUDDY="/opt/homebrew/bin/icalBuddy"
elif [ -x "/usr/local/bin/icalBuddy" ]; then
    ICALBUDDY="/usr/local/bin/icalBuddy"
else
    # Try PATH
    ICALBUDDY=$(which icalBuddy 2>/dev/null)
    if [ -z "$ICALBUDDY" ]; then
        echo '[]'
        exit 0
    fi
fi

# Get events and parse with Python script
"$ICALBUDDY" \
    -ic "$CALENDAR_NAME" \
    -eep "notes" \
    -nrd \
    eventsFrom:"$TARGET_DATE" to:"$TARGET_DATE" 2>/dev/null | \
    python3 "$SCRIPT_DIR/parse_calendar.py"
