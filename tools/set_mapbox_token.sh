#!/usr/bin/env bash
# Saves your own Mapbox token on the comma, without showing it. From your computer:
#   ssh -t comma@<address> bash /data/openpilot/tools/set_mapbox_token.sh
set -euo pipefail
umask 077
DIR=${PARAMS_ROOT:-/data/params}/d
[ -d "$DIR" ] || { echo "No settings found in $DIR. Run this on the comma."; exit 1; }

read -rsp "Paste your Mapbox public token (it stays hidden), then press Return: " TOKEN
echo
TOKEN=$(printf %s "$TOKEN" | tr -d '[:space:]')
if [[ ! $TOKEN =~ ^pk\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$ ]]; then
  echo "Not saved. A public token starts with pk. and has two dots."; exit 1
fi

# the address goes in through stdin, so the token isn't in the list of running programs
ANSWER=$(printf 'url = "https://api.mapbox.com/tokens/v2?access_token=%s"\n' "$TOKEN" | curl -s -m 15 -K - || true)
case $ANSWER in
  *'"TokenValid"'*) echo "Mapbox accepted it." ;;
  *'"code"'*) echo "Not saved. Mapbox didn't accept it."; exit 1 ;;
  *) echo "Couldn't reach Mapbox to check it, saving it anyway." ;;
esac

NEW=$(mktemp "$DIR/../.tmp_value_XXXXXX")
printf %s "$TOKEN" > "$NEW"
mv "$NEW" "$DIR/MapboxToken"
echo "Saved. To remove it: Device > Developer > Mapbox token."
