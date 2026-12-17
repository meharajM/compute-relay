#!/bin/sh
set -eu

app_dir='/opt/Compute Relay'
for directory in "$app_dir" "$app_dir/resources" "$app_dir/resources/relay"; do
    if [ -L "$directory" ] || [ ! -d "$directory" ]; then
        echo "Compute Relay app directory is missing or unsafe: $directory" >&2
        exit 1
    fi
    chown root:root -- "$directory"
    chmod 0755 -- "$directory"
done

relay_dir="$app_dir/resources/relay"
# dpkg can preserve the modes of directories from an earlier installation.
/usr/bin/python3 -I -B - "$relay_dir" <<'PY'
import os
import stat
import sys


directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC


def protect_directories(descriptor, device):
    info = os.fstat(descriptor)
    if info.st_uid != 0 or info.st_dev != device:
        raise RuntimeError("Compute Relay resources contain an untrusted directory.")
    os.fchmod(descriptor, stat.S_IMODE(info.st_mode) & 0o755)
    for name in os.listdir(descriptor):
        info = os.stat(name, dir_fd=descriptor, follow_symlinks=False)
        if not stat.S_ISDIR(info.st_mode):
            continue
        child = os.open(name, directory_flags, dir_fd=descriptor)
        try:
            protect_directories(child, device)
        finally:
            os.close(child)


root = os.open(sys.argv[1], directory_flags)
try:
    protect_directories(root, os.fstat(root).st_dev)
finally:
    os.close(root)
PY

helper="$app_dir/resources/relay/linux_worker_helper.py"
if [ -L "$helper" ] || [ ! -f "$helper" ]; then
    echo "Compute Relay's protected Worker helper is missing or unsafe: $helper" >&2
    exit 1
fi
chown root:root -- "$helper"
chmod 0644 -- "$helper"

# Package upgrades must move an already-running managed Worker onto the new
# runtime. The helper does nothing on a fresh install, for an unmarked unit, or
# when the owner has explicitly stopped the Worker.
"$relay_dir/runtime/bin/python3" -I -B "$helper" refresh-active-worker
