#!/data/data/com.termux/files/usr/bin/bash
set -eu

[ -n "${PREFIX:-}" ] && [ -n "${TERMUX_VERSION:-}" ] || { echo "Run this script inside Termux on Android." >&2; exit 1; }
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
command -v sshd >/dev/null && command -v termux-wake-lock >/dev/null || {
    echo "Run ./setup.sh termux-worker first." >&2
    exit 1
}
sshd -t || exit 1
termux-wake-lock
sshd -D -e &
SSHD_PID=$!
cleanup() {
    kill "$SSHD_PID" 2>/dev/null || true
    wait "$SSHD_PID" 2>/dev/null || true
    rm -f "$HOME/.cache/compute-relay/sshd.pid"
    termux-wake-unlock || true
}
trap cleanup EXIT HUP INT TERM
mkdir -p "$HOME/.cache/compute-relay"
chmod 700 "$HOME/.cache/compute-relay"
printf '%s\n' "$SSHD_PID" > "$HOME/.cache/compute-relay/sshd.pid"
sleep 1
kill -0 "$SSHD_PID" || { echo "Termux sshd did not start." >&2; exit 1; }
"$PREFIX/bin/python" "$ROOT/app/relay_app.py" --mode worker --host 127.0.0.1 &
APP_PID=$!
while kill -0 "$SSHD_PID" 2>/dev/null && kill -0 "$APP_PID" 2>/dev/null; do sleep 2; done
if ! kill -0 "$SSHD_PID" 2>/dev/null; then
    echo "Termux sshd stopped; stopping worker discovery." >&2
    kill "$APP_PID" 2>/dev/null || true
    wait "$APP_PID" 2>/dev/null || true
    exit 1
fi
wait "$APP_PID"
