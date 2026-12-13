#!/bin/sh
# Installs macmon on this Mac and runs its HTTP server in the background (launchd),
# so Home Assistant can read http://<this-mac>:9090/json.
#
#   ./install.sh            -> starts at login (LaunchAgent, no sudo)
#   ./install.sh --boot     -> starts at boot, even with nobody logged in (LaunchDaemon, sudo)
#   ./install.sh --uninstall
#
# Env: MACMON_PORT (default 9090), MACMON_INTERVAL ms (default 5000)
set -e
PORT="${MACMON_PORT:-9090}"
INTERVAL="${MACMON_INTERVAL:-5000}"

if [ "$(uname -s)" != "Darwin" ] || [ "$(uname -m)" != "arm64" ]; then
  echo "macmon needs an Apple Silicon Mac." >&2; exit 1
fi

if ! command -v macmon >/dev/null 2>&1; then
  if command -v brew >/dev/null 2>&1; then
    brew install macmon
  else
    echo "Install Homebrew (https://brew.sh) or macmon first." >&2; exit 1
  fi
fi

case "$1" in
  --uninstall)
    macmon serve --uninstall 2>/dev/null || sudo macmon serve --uninstall
    echo "macmon service removed."; exit 0 ;;
  --boot)
    sudo macmon serve --port "$PORT" -i "$INTERVAL" --install ;;
  *)
    macmon serve --port "$PORT" -i "$INTERVAL" --install --agent ;;
esac

sleep 2
if curl -fsS "http://127.0.0.1:$PORT/json" >/dev/null; then
  IP=$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || echo "<mac-ip>")
  echo
  echo "macmon is running. In Home Assistant add the 'macmon' integration with:"
  echo "  Host: $IP   Port: $PORT"
  echo "If the Mac firewall asks, allow incoming connections for macmon."
else
  echo "macmon service installed but http://127.0.0.1:$PORT/json did not answer yet." >&2
fi
