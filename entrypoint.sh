#!/bin/sh
set -e

# Write runtime flag (defaults to build-time ENV value) for the platform to read
FLAG_VALUE="${FLAG:-flag{test}}"
printf "%s" "$FLAG_VALUE" > /flag.txt
chmod 644 /flag.txt

exec "$@"
