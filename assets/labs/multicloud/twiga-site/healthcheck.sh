#!/usr/bin/env bash
# Twiga Trails health check (first version, from Upepo Labs Multicloud Lab 1).
# Usage: ./healthcheck.sh PRIMARY_URL SECONDARY_URL
# Prints which copy of the site visitors should be sent to.
PRIMARY="$1"
SECONDARY="$2"

check() {
  # Returns success if the site answered.
  curl -s -o /dev/null --max-time 5 "$1"
}

if check "$PRIMARY"; then
  echo "$(date -u +%H:%M:%S) PRIMARY healthy   -> send visitors to $PRIMARY"
elif check "$SECONDARY"; then
  echo "$(date -u +%H:%M:%S) PRIMARY DOWN      -> fail over to $SECONDARY"
else
  echo "$(date -u +%H:%M:%S) BOTH DOWN         -> page the on-call person"
  exit 2
fi
