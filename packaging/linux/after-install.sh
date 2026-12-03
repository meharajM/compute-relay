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

helper="$app_dir/resources/relay/linux_worker_helper.py"
if [ -L "$helper" ] || [ ! -f "$helper" ]; then
    echo "Compute Relay's protected Worker helper is missing or unsafe: $helper" >&2
    exit 1
fi
chown root:root -- "$helper"
chmod 0644 -- "$helper"
