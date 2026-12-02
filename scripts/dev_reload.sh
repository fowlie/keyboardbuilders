#!/usr/bin/env bash
# Show a seed edit on the running `./gradlew bootRun` without restarting it.
#
# Rebuilds designs.json and the silhouettes from seed/*.toml, then copies the resources
# onto bootRun's classpath (`processResources`). Devtools sees build/resources/main change
# and restarts the app in place in about a second, and the dev profile's
# import-on-startup reloads the database from the new seed. A kill and a fresh bootRun
# does the same in tens of seconds.
#
# Template (.kte) edits need none of this: the dev profile compiles them on request.
# Kotlin edits do not reach a running bootRun this way; restart it.
#
# Usage: scripts/dev_reload.sh [--no-build]
#   --no-build  skip the two builds; for a hand edit to src/main/resources/seed/*.json
#   QMK_DIR and ZMK_DIR override the firmware checkouts, as in refresh_corpus.sh.
set -euo pipefail

cd "$(dirname "$0")/.."

build=true
case "${1:-}" in
  --no-build) build=false ;;
  "") ;;
  *) echo "usage: $0 [--no-build]" >&2; exit 2 ;;
esac

port=8080
up() { curl -s -o /dev/null --max-time 1 "localhost:$port/designs"; }

if ! up; then
  echo "nothing answers on :$port -- start the dev server with ./gradlew bootRun" >&2
  exit 1
fi

if $build; then
  qmk="${QMK_DIR:-$HOME/code/qmk_firmware}"
  zmk="${ZMK_DIR:-$HOME/code/zmk}"
  # Their reports (dropped firmware and the like) are printed on every build; shown only
  # when a build fails, since this run is about the page, not the corpus.
  log=$(mktemp)
  trap 'rm -f "$log"' EXIT
  for script in build_seed.py build_silhouettes.py; do
    if ! python3 "scripts/$script" --qmk "$qmk" --zmk "$zmk" >"$log" 2>&1; then
      cat "$log" >&2
      exit 1
    fi
  done
fi

marker=$(mktemp)
trap 'rm -f "$marker" "${log:-}"' EXIT
./gradlew -q processResources
if [ -z "$(find build/resources/main -newer "$marker" -type f -print -quit)" ]; then
  echo "no resource changed, so no restart"
  exit 0
fi

# Wait for devtools to take the app down, then for the import to fill the database:
# a /designs page with silhouettes on it is the same proof deploy.yml's Verify uses.
for _ in $(seq 1 50); do up || break; sleep 0.2; done
# The page goes into a variable first: piped straight into `grep -q`, curl dies of the
# closed pipe on a match and pipefail reads that as a miss.
for _ in $(seq 1 60); do
  page=$(curl -s --max-time 2 "localhost:$port/designs" || true)
  if [[ $page == *silhouette* ]]; then
    echo "reloaded"
    exit 0
  fi
  sleep 0.5
done
echo "the app did not come back within 30s -- read the bootRun log" >&2
exit 1
