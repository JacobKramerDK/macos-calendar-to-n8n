#!/usr/bin/env python3
"""
parse_calendar.py
Parses icalBuddy output and converts to JSON format.

Usage:
    icalBuddy eventsToday | python3 parse_calendar.py
"""

import sys
import json
import re

events = []
current_event = None

for line in sys.stdin:
    line = line.rstrip('\n')
    
    # New event starts with bullet point
    if line.startswith("• "):
        # Save previous event
        if current_event:
            events.append(current_event)
        
        # Extract title - remove "(Calendar)" suffix
        title = line[2:].strip()
        title = re.sub(r'\s*\([^)]*\)\s*$', '', title).strip()
        
        current_event = {
            "subject": title,
            "start": "",
            "end": "",
            "location": "",
            "meeting_url": "",
            "attendees": []
        }
    
    # Indented property lines
    elif current_event and line.startswith("    "):
        prop = line.strip()
        
        # Time line: "18 Dec 2025 at 12.40 - 13.15" or "today at 12:40 - 13:15"
        time_match = re.search(r'(\d{1,2})[.:](\d{2})\s*-\s*(\d{1,2})[.:](\d{2})', prop)
        if time_match and not prop.startswith("location:") and not prop.startswith("attendees:"):
            current_event["start"] = f"{time_match.group(1).zfill(2)}:{time_match.group(2)}"
            current_event["end"] = f"{time_match.group(3).zfill(2)}:{time_match.group(4)}"
        
        # Location
        elif prop.startswith("location:"):
            location = prop[9:].strip()
            current_event["location"] = location
            # Extract meeting URL (Zoom, Teams, Meet, etc.)
            url_match = re.search(r'(https?://[^\s<>]+)', location)
            if url_match:
                url = url_match.group(1)
                # Clean up tracking parameters
                current_event["meeting_url"] = url.split('&from=addon')[0]
        
        # Attendees
        elif prop.startswith("attendees:"):
            attendees_str = prop[10:].strip()
            if attendees_str:
                names = [n.strip() for n in attendees_str.split(',')]
                current_event["attendees"] = [{"name": n} for n in names if n]

# Don't forget the last event
if current_event:
    events.append(current_event)

# Sort by start time
events.sort(key=lambda x: x.get("start", ""))

print(json.dumps(events, indent=2, ensure_ascii=False))
