#!/bin/bash
# setup.sh
# Interactive setup script for macOS Calendar to N8N integration
#
# This script will:
# 1. Make scripts executable
# 2. Generate a secure API key
# 3. Test calendar access
# 4. Create and start a LaunchAgent for persistent service

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLIST_NAME="com.user.outlook-calendar-server"
PLIST_PATH="$HOME/Library/LaunchAgents/$PLIST_NAME.plist"
API_KEY_FILE="$SCRIPT_DIR/.api_key"
LOG_FILE="/tmp/outlook-calendar-server.log"
ERROR_LOG="/tmp/outlook-calendar-server.error.log"
PORT=8765

echo "========================================"
echo "  macOS Calendar to N8N - Setup"
echo "========================================"
echo ""

# Check for icalBuddy
echo "Checking for icalBuddy..."
if command -v icalBuddy &> /dev/null; then
    ICALBUDDY_PATH=$(which icalBuddy)
    echo "✅ Found icalBuddy at: $ICALBUDDY_PATH"
else
    echo "❌ icalBuddy not found!"
    echo ""
    echo "Install it with Homebrew:"
    echo "  brew install ical-buddy"
    echo ""
    exit 1
fi

# Make scripts executable
echo ""
echo "Making scripts executable..."
chmod +x "$SCRIPT_DIR/get_outlook_events.sh"
chmod +x "$SCRIPT_DIR/outlook_calendar_server.py"
chmod +x "$SCRIPT_DIR/parse_calendar.py"
echo "✅ Scripts are executable"

# Generate API key
echo ""
echo "Generating secure API key..."
API_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")
echo "$API_KEY" > "$API_KEY_FILE"
chmod 600 "$API_KEY_FILE"
echo "✅ API key saved to $API_KEY_FILE"
echo ""
echo "Your API key is:"
echo "  $API_KEY"
echo ""
echo "⚠️  Save this key - you'll need it for N8N!"

# Test calendar access
echo ""
echo "Testing calendar access..."
echo "(This may trigger a permission prompt - please allow it)"
echo ""

CALENDARS=$("$ICALBUDDY_PATH" calendars 2>&1 || true)
if [ -n "$CALENDARS" ]; then
    echo "✅ Calendar access granted"
    echo ""
    echo "Available calendars:"
    echo "$CALENDARS" | head -10
else
    echo "⚠️  Could not access calendars"
    echo ""
    echo "If you see a permissions prompt, click 'Allow'"
    echo "If not, go to System Settings → Privacy & Security → Calendars"
    echo "and add icalBuddy or your terminal app"
fi

# Test the events script
echo ""
echo "Testing event extraction..."
EVENTS=$("$SCRIPT_DIR/get_outlook_events.sh" 2>&1 || true)
EVENT_COUNT=$(echo "$EVENTS" | python3 -c "import sys,json; print(len(json.load(sys.stdin)))" 2>/dev/null || echo "0")
echo "✅ Found $EVENT_COUNT events for today"

# Create LaunchAgent
echo ""
echo "Creating LaunchAgent for auto-start..."

# Ensure LaunchAgents directory exists
mkdir -p "$HOME/Library/LaunchAgents"

# Stop existing service if running
launchctl unload "$PLIST_PATH" 2>/dev/null || true

# Clear old log files (might be owned by root from previous sudo usage)
rm -f "$LOG_FILE" "$ERROR_LOG" 2>/dev/null || sudo rm -f "$LOG_FILE" "$ERROR_LOG" 2>/dev/null || true

cat > "$PLIST_PATH" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>$PLIST_NAME</string>
    
    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/python3</string>
        <string>$SCRIPT_DIR/outlook_calendar_server.py</string>
        <string>--port</string>
        <string>$PORT</string>
    </array>
    
    <key>EnvironmentVariables</key>
    <dict>
        <key>PATH</key>
        <string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin</string>
        <key>OUTLOOK_CALENDAR_API_KEY</key>
        <string>$API_KEY</string>
    </dict>
    
    <key>RunAtLoad</key>
    <true/>
    
    <key>KeepAlive</key>
    <true/>
    
    <key>StandardOutPath</key>
    <string>$LOG_FILE</string>
    
    <key>StandardErrorPath</key>
    <string>$ERROR_LOG</string>
    
    <key>WorkingDirectory</key>
    <string>$SCRIPT_DIR</string>
</dict>
</plist>
EOF

echo "✅ LaunchAgent created at $PLIST_PATH"

# Load the service
echo ""
echo "Starting service..."
launchctl load "$PLIST_PATH"
sleep 2

# Check if it's running
if launchctl list | grep -q "$PLIST_NAME"; then
    echo "✅ Service started successfully"
else
    echo "⚠️  Service may not have started - check logs"
fi

# Test the server
echo ""
echo "Testing HTTP server..."
sleep 1
HEALTH=$(curl -s http://localhost:$PORT/health 2>/dev/null || echo '{"status":"error"}')
if echo "$HEALTH" | grep -q '"status":"ok"'; then
    echo "✅ Server is running and healthy"
else
    echo "⚠️  Server may not be responding yet"
    echo "   Check logs: tail -f $LOG_FILE"
fi

# Final instructions
echo ""
echo "========================================"
echo "  Setup Complete!"
echo "========================================"
echo ""
echo "Server is running at: http://localhost:$PORT"
echo ""
echo "For N8N (Docker), use:"
echo "  URL:    http://host.docker.internal:$PORT/events"
echo "  Header: X-API-Key: $API_KEY"
echo ""
echo "Test with:"
echo "  curl -H \"X-API-Key: $API_KEY\" http://localhost:$PORT/events"
echo ""
echo "Logs: tail -f $LOG_FILE"
echo ""
