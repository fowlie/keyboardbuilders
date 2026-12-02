#!/usr/bin/env bash
# The server's own view of traffic: a GoAccess HTML report from Caddy's access logs.
#
# GoatCounter counts only visitors whose browser runs its script. This counts every
# request Caddy passed on, scripts or not: crawlers, feed readers, scrapers that got
# through, and the people GoatCounter misses. Run it here; it reads the logs over ssh,
# so nothing on the server has to stay running.
#
# access.log holds what reached the site; blocked.log holds what the Caddyfile turned
# away (the crawler 429s and the filtered-list cookie check). Each keeps 20 MiB plus
# three rolled, gzipped files, so how far back a report reaches depends on traffic.
#
# Usage: deploy/traffic-report.sh [--blocked] [out.html]
#   --blocked  report on the turned-away requests instead
#   out.html   default: traffic-report.html (or blocked-report.html) in the current dir
#   KB_SSH     override the ssh target (default: -p 2222 204.168.179.22)
set -euo pipefail

log=access name=traffic
case "${1:-}" in
  --blocked) log=blocked name=blocked; shift ;;
esac
out="${1:-$name-report.html}"
ssh_target=${KB_SSH:--p 2222 204.168.179.22}

# Oldest first, so GoAccess sees the requests in order: the rolled files carry their
# roll time in the name, and the live file is the newest.
# shellcheck disable=SC2086
ssh $ssh_target "sudo -n sh -c '
  cd /var/lib/docker/volumes/caddy_caddy_config/_data &&
  { for f in \$(ls $log-*.log.gz 2>/dev/null | sort); do zcat \"\$f\"; done; cat $log.log; } |
  goaccess - --log-format=CADDY --output=html --no-progress
'" > "$out"

echo "wrote $out"
