#!/usr/bin/env bash
# Filter known stock srsUE key formats to standard output. Keep the source intact.
set -euo pipefail
usage='Usage: scrub_secrets.sh INPUT
Writes a redacted copy to standard output. Use a new output path.
This filter covers known srsUE key formats only.'
case "${1:-}" in
  -h|--help) printf '%s\n' "$usage"; exit 0 ;;
esac
if [[ $# != 1 || ! -f "$1" || ! -r "$1" ]]; then
  printf '%s\n' "$usage" >&2
  exit 2
fi
awk '
  {
    gsub(/k_asme[[:space:]]*[:=][[:space:]]*[0-9a-fA-F]{16,}/, "k_asme=<redacted>")
    if (dump && /^[[:space:]]*[0-9a-fA-F]{4}:/) {
      print "    <redacted key bytes>"
      next
    }
    dump = /Generated k_asme[:=]|NAS (encryption|integrity) key - k_nas_(enc|int)/
    print
  }
' < "$1"
