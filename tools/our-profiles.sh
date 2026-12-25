#!/bin/sh
# The Windows profiles choutes-wine installs: every one in
# release/windows/profiles except those release/windows/REPLACES names,
# whose path another package already owns (pacman refuses two packages
# over one file).
#
#   our-profiles.sh             the profiles to install, one path a line
#   our-profiles.sh --replaced  the names REPLACES holds back
set -eu
here=$(cd "$(dirname "$0")/.." && pwd)
replaced=$(sed -n 's|^profiles/\([^[:space:]]*\).*|\1|p' "$here/release/windows/REPLACES" 2>/dev/null || true)
if [ "${1:-}" = --replaced ]; then
    [ -z "$replaced" ] || printf '%s\n' $replaced
    exit 0
fi
for f in "$here"/release/windows/profiles/*.profile; do
    [ -f "$f" ] || continue
    case " $(echo $replaced) " in *" ${f##*/} "*) continue ;; esac
    echo "$f"
done
