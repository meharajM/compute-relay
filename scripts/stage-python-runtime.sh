#!/bin/sh
set -eu

REPO_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
APP_DIR="$REPO_ROOT/desktop-app"
RUNTIME_VERSION=$(tr -d '\r\n' < "$APP_DIR/python-runtime-version")
UV_VERSION=$(tr -d '\r\n' < "$APP_DIR/uv-build-version")
RUNTIME_STAGE="$APP_DIR/build/python-runtime"
TARGET_PLATFORM=${COMPUTE_RELAY_TARGET:-mac}

case "$RUNTIME_VERSION" in
  3.[0-9]*.[0-9]*) ;;
  *) printf 'Invalid pinned Python runtime version: %s\n' "$RUNTIME_VERSION" >&2; exit 2 ;;
esac
case "$TARGET_PLATFORM:$(uname -s):$(uname -m)" in
  mac:Darwin:arm64|mac:Darwin:x86_64|linux:Linux:x86_64) ;;
  *) printf 'Build the %s runtime on its matching supported host; current host is %s %s.\n' "$TARGET_PLATFORM" "$(uname -s)" "$(uname -m)" >&2; exit 2 ;;
esac
USE_UVX=0
if command -v uv >/dev/null 2>&1 && [ "$(uv --version | awk '{print $2}')" = "$UV_VERSION" ]; then
  :
elif command -v uvx >/dev/null 2>&1; then
  USE_UVX=1
else
  printf 'Install uv %s or uvx to stage the pinned CPython %s runtime.\n' "$UV_VERSION" "$RUNTIME_VERSION" >&2
  exit 2
fi

uv_cmd() {
  if [ "$USE_UVX" -eq 1 ]; then
    uvx --from "uv==$UV_VERSION" uv "$@"
  else
    uv "$@"
  fi
}

WORK=$(mktemp -d "${TMPDIR:-/tmp}/compute-relay-python.XXXXXX")
STAGE_TEMP=""
cleanup() {
  rm -rf "$WORK"
  if [ -n "$STAGE_TEMP" ]; then rm -rf "$STAGE_TEMP"; fi
}
trap cleanup EXIT HUP INT TERM
MANAGED="$WORK/managed"
mkdir -p "$MANAGED" "$WORK/runtime"
UV_PYTHON_INSTALL_DIR="$MANAGED" uv_cmd python install "$RUNTIME_VERSION"
INTERPRETER=$(UV_PYTHON_INSTALL_DIR="$MANAGED" uv_cmd python find --managed-python --no-project "$RUNTIME_VERSION")
PYTHON_HOME=$("$INTERPRETER" -c 'import sys; print(sys.prefix)')
cp -R "$PYTHON_HOME"/. "$WORK/runtime"/

if [ ! -x "$WORK/runtime/bin/python3" ]; then
  VERSIONED=$(find "$WORK/runtime/bin" -maxdepth 1 -type f -name 'python3.*' -print | sort | tail -n 1)
  [ -n "$VERSIONED" ] || { printf 'The pinned Python runtime has no executable.\n' >&2; exit 1; }
  ln -s "$(basename "$VERSIONED")" "$WORK/runtime/bin/python3"
fi
"$WORK/runtime/bin/python3" -c 'import ssl, tomllib, sys; assert sys.version_info >= (3, 11); print(sys.version)'
cp -R "$WORK/runtime" "$WORK/relocated-runtime"
"$WORK/relocated-runtime/bin/python3" -c 'import ssl, tomllib, sys; assert sys.version_info >= (3, 11); print("Relocation check passed:", sys.prefix)'

mkdir -p "$APP_DIR/build"
STAGE_TEMP=$(mktemp -d "$APP_DIR/build/.compute-relay-runtime.XXXXXX")
cp -R "$WORK/runtime"/. "$STAGE_TEMP"/
touch "$STAGE_TEMP/.compute-relay-staged-runtime"

if [ -L "$RUNTIME_STAGE" ]; then
  printf 'Refusing symlinked runtime staging path: %s\n' "$RUNTIME_STAGE" >&2
  exit 1
fi
OLD_STAGE=""
if [ -e "$RUNTIME_STAGE" ]; then
  if [ ! -f "$RUNTIME_STAGE/.compute-relay-staged-runtime" ]; then
    printf 'Refusing to replace unmarked runtime staging directory: %s\n' "$RUNTIME_STAGE" >&2
    exit 1
  fi
  OLD_STAGE="$APP_DIR/build/.compute-relay-runtime-old-$$"
  if [ -e "$OLD_STAGE" ] || [ -L "$OLD_STAGE" ]; then
    printf 'Refusing to replace an existing runtime backup: %s\n' "$OLD_STAGE" >&2
    exit 1
  fi
  mv "$RUNTIME_STAGE" "$OLD_STAGE"
fi
if ! mv "$STAGE_TEMP" "$RUNTIME_STAGE"; then
  if [ -n "$OLD_STAGE" ]; then mv "$OLD_STAGE" "$RUNTIME_STAGE"; fi
  exit 1
fi
STAGE_TEMP=""
if [ -n "$OLD_STAGE" ]; then rm -rf "$OLD_STAGE"; fi
