set -eu

PROJECT_ROOT="${1:?missing project root}"
PORT=8793
URL="http://127.0.0.1:${PORT}/api/last-refresh"
LOG_FILE="${PROJECT_ROOT}/macos-launcher.log"

export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:${HOME}/.local/bin"

if /usr/bin/curl -fsS --max-time 1 "$URL" >/dev/null 2>&1; then
  exit 0
fi

PYTHON_BIN="$(command -v python3 || true)"
if [ -z "$PYTHON_BIN" ]; then
  echo "Python 3 is required to run Investment-Ann-List." >&2
  exit 127
fi

cd "$PROJECT_ROOT"
/usr/bin/nohup "$PYTHON_BIN" server.py "$PORT" >> "$LOG_FILE" 2>&1 &

for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do
  if /usr/bin/curl -fsS --max-time 1 "$URL" >/dev/null 2>&1; then
    exit 0
  fi
  /bin/sleep 0.25
done

echo "Investment-Ann-List server did not start. See macos-launcher.log for details." >&2
exit 1
