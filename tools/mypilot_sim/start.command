#!/bin/zsh
# Vibepilot simulator. Double-click in Finder, or see README.md for the options.
HERE=${0:A:h}; cd $HERE/../..
export SCALE=2
while (( $# )); do
  case $1 in
    --size) export SCALE=$2; shift ;;
    --shots) export SIM_SHOTS=${2:a}; shift ;;
    --mapbox)
      grep -q "^NAVIGATION_RELEASED.*True" openpilot/selfdrive/navigation/__init__.py || { echo "Navigation is off in this version, so there's nothing to use a Mapbox token for."; exit 1; }
      # a normal window, since pasting hidden text into Terminal is confusing
      MAPBOX_TOKEN=$(osascript -e 'tell me to activate' -e 'text returned of (display dialog "Paste your Mapbox public token. It starts with pk. and is not saved." default answer "" with hidden answer with title "Vibepilot simulator" buttons {"Cancel", "Start"} default button "Start")') || exit 1
      MAPBOX_TOKEN=${MAPBOX_TOKEN//[[:space:]]/}
      [[ $MAPBOX_TOKEN == pk.*.* ]] || { echo "That isn't a public token. It starts with pk. and has two dots."; exit 1; }
      export SIM_PARKED=60  # time to search
      export MAPBOX_TOKEN ;;
    --car) export SIM_CAR=$2; shift ;;
    --hidden) export SIM_HIDDEN=1 ;;
    --stop-after) export SIM_SECONDS=$2; shift ;;
    *) echo "Options: --size 1-3, --shots folder, --stop-after seconds, --hidden, --car platform, --mapbox"; exit 1 ;;
  esac
  shift
done

PY=$HERE/local/venv/bin/python
if [[ ! -x $PY ]]; then
  echo "The simulator's parts are missing from $HERE/local. See README.md."; exit 1
fi
export PYTHONPATH="$PWD:$PWD/msgq_repo:$PWD/opendbc_repo:$PWD/rednose_repo:$PWD/tinygrad_repo:$PWD/jetlink_repo:$HERE"
export PYTHONDONTWRITEBYTECODE=1 BIG=0 OPENPILOT_PREFIX=mypilotsim$$

zsh $HERE/build.sh || { echo "Couldn't prepare the simulator."; exit 1; }
# its own settings and messages, removed when it closes
finish() {
  [[ -n $CAR ]] && kill $CAR $STATS 2>/dev/null
  rm -rf "$HOME/.comma$OPENPILOT_PREFIX" "/tmp/msgq_$OPENPILOT_PREFIX"
}
trap finish EXIT; trap 'exit 130' INT TERM HUP
$PY $HERE/settings.py || exit 1
$PY $HERE/car.py > $HERE/local/car.log 2>&1 &
CAR=$!
$PY -m openpilot.system.drivestatsd > $HERE/local/stats.log 2>&1 &
STATS=$!
echo "Starting. Close the window to stop."
$PY $HERE/window.py
