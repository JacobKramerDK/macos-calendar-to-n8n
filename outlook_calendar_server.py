#!/usr/bin/env python3
"""
outlook_calendar_server.py
A secure HTTP server that exposes Outlook calendar events for N8N integration.

Security features:
  - Binds to localhost by default (not exposed to network)
  - Optional API key authentication
  - Request logging

Setup:
  1. Generate an API key: python3 outlook_calendar_server.py --generate-key
  2. Set it: export OUTLOOK_CALENDAR_API_KEY="your-generated-key"
  3. Run: python3 outlook_calendar_server.py

Endpoints:
  GET /events              - Get today's events
  GET /events/2025-01-15   - Get events for specific date
  GET /health              - Health check (no auth required)

Usage:
  python3 outlook_calendar_server.py
  python3 outlook_calendar_server.py --port 9000
  python3 outlook_calendar_server.py --no-auth  # Disable API key (not recommended)
"""

import subprocess
import json
import os
import sys
import secrets
import logging
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime
import argparse
from urllib.parse import urlparse

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
EVENTS_SCRIPT = os.path.join(SCRIPT_DIR, "get_outlook_events.sh")

# API Key from environment variable
API_KEY = os.environ.get("OUTLOOK_CALENDAR_API_KEY")


class CalendarHandler(BaseHTTPRequestHandler):
    require_auth = True  # Class variable, can be overridden
    
    def _send_json_response(self, data, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "X-API-Key, Content-Type")
        self.end_headers()
        self.wfile.write(json.dumps(data, indent=2).encode())

    def _check_auth(self):
        """Verify API key if authentication is enabled."""
        if not self.require_auth:
            return True
        
        if not API_KEY:
            logger.warning("No API key configured - requests will be rejected")
            return False
        
        provided_key = self.headers.get("X-API-Key", "")
        if secrets.compare_digest(provided_key, API_KEY):
            return True
        
        logger.warning(f"Invalid API key attempt from {self.client_address[0]}")
        return False

    def _get_events(self, date_str=None):
        if date_str is None:
            date_str = datetime.now().strftime("%Y-%m-%d")

        logger.info(f"Fetching events for {date_str}")
        
        try:
            result = subprocess.run(
                [EVENTS_SCRIPT, date_str],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0 and result.stdout.strip():
                events = json.loads(result.stdout.strip())
                logger.info(f"Found {len(events)} events")
            else:
                events = []
                if result.stderr:
                    logger.warning(f"Script stderr: {result.stderr}")

            return {
                "success": True,
                "generated_at": datetime.utcnow().isoformat() + "Z",
                "target_date": date_str,
                "event_count": len(events),
                "events": events
            }
        except subprocess.TimeoutExpired:
            logger.error("Script timed out")
            return {"success": False, "error": "Request timed out", "events": []}
        except json.JSONDecodeError as e:
            logger.error(f"JSON parsing error: {e}")
            return {"success": False, "error": f"JSON parsing error: {str(e)}", "events": []}
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            return {"success": False, "error": str(e), "events": []}

    def do_OPTIONS(self):
        """Handle CORS preflight requests."""
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "X-API-Key, Content-Type")
        self.end_headers()

    def do_GET(self):
        parsed_path = urlparse(self.path)
        path_parts = parsed_path.path.strip("/").split("/")
        
        client_ip = self.client_address[0]

        # Health check - no auth required
        if path_parts[0] == "health":
            logger.info(f"Health check from {client_ip}")
            self._send_json_response({
                "status": "ok",
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "auth_enabled": self.require_auth,
                "api_key_configured": bool(API_KEY)
            })
            return

        # All other endpoints require authentication
        if not self._check_auth():
            self._send_json_response({"error": "Unauthorized. Provide valid X-API-Key header."}, 401)
            return

        if path_parts[0] == "events":
            logger.info(f"Events request from {client_ip}")
            
            # Check if a date was provided
            date_str = None
            if len(path_parts) > 1 and path_parts[1]:
                date_str = path_parts[1]
                # Validate date format
                try:
                    datetime.strptime(date_str, "%Y-%m-%d")
                except ValueError:
                    self._send_json_response({"error": "Invalid date format. Use YYYY-MM-DD"}, 400)
                    return

            events = self._get_events(date_str)
            self._send_json_response(events)
        
        else:
            self._send_json_response({
                "error": "Not found",
                "available_endpoints": ["/events", "/events/YYYY-MM-DD", "/health"]
            }, 404)

    def log_message(self, format, *args):
        # Suppress default HTTP server logging (we use our own logger)
        pass


def generate_api_key():
    """Generate a secure random API key."""
    return secrets.token_urlsafe(32)


def main():
    parser = argparse.ArgumentParser(description="Outlook Calendar HTTP Server for N8N")
    parser.add_argument("--port", type=int, default=8765, help="Port to listen on (default: 8765)")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind to (default: 127.0.0.1 for security)")
    parser.add_argument("--no-auth", action="store_true", help="Disable API key authentication (not recommended)")
    parser.add_argument("--generate-key", action="store_true", help="Generate a new API key and exit")
    args = parser.parse_args()

    if args.generate_key:
        key = generate_api_key()
        print(f"\nGenerated API Key:\n")
        print(f"  {key}\n")
        print(f"To use it, set the environment variable:")
        print(f"  export OUTLOOK_CALENDAR_API_KEY=\"{key}\"\n")
        print(f"In N8N HTTP Request node, add header:")
        print(f"  X-API-Key: {key}\n")
        return

    # Configure authentication
    if args.no_auth:
        CalendarHandler.require_auth = False
        logger.warning("⚠️  Authentication DISABLED - server is open to all requests")
    elif not API_KEY:
        logger.error("❌ No API key configured!")
        logger.error("   Set OUTLOOK_CALENDAR_API_KEY environment variable, or use --no-auth")
        logger.error("   Generate a key with: python3 outlook_calendar_server.py --generate-key")
        sys.exit(1)
    else:
        logger.info("✅ API key authentication enabled")

    # Security warning if binding to all interfaces
    if args.host == "0.0.0.0":
        logger.warning("⚠️  Binding to all interfaces - server accessible from network!")
        if args.no_auth:
            logger.warning("⚠️  This is INSECURE without authentication!")

    server = HTTPServer((args.host, args.port), CalendarHandler)
    
    logger.info(f"Starting Outlook Calendar Server")
    logger.info(f"  Listening on: http://{args.host}:{args.port}")
    logger.info(f"  For Docker N8N use: http://host.docker.internal:{args.port}/events")
    logger.info(f"")
    logger.info(f"Endpoints:")
    logger.info(f"  GET /events              - Get today's events")
    logger.info(f"  GET /events/YYYY-MM-DD   - Get events for specific date")
    logger.info(f"  GET /health              - Health check (no auth)")
    logger.info(f"")
    logger.info(f"Press Ctrl+C to stop")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        server.shutdown()


if __name__ == "__main__":
    main()
