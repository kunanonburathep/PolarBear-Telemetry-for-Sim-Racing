#!/bin/bash
cd "$(dirname "$0")" || exit 1
if ! command -v python3 >/dev/null; then
  echo "Install Python 3 from https://www.python.org/downloads/macos/ then open Start.command again."
  read -r -p "Press Return to close."
  exit 1
fi
echo "Starting Apex Telemetry. Keep this window open."
(curl --retry 12 --retry-delay 1 --retry-connrefused -fs http://127.0.0.1:8765/api/status >/dev/null 2>&1 && open http://127.0.0.1:8765) &
caffeinate -i python3 server.py
read -r -p "Server stopped. Press Return to close."
