#!/bin/bash
cd "$(dirname "$0")" || exit 1
export PATH="/usr/local/bin:/opt/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
if command -v python3 >/dev/null 2>&1 && python3 -c 'import sys; sys.exit(sys.version_info < (3,6))'; then
    python3 run_klon.py '@MANIFEST_SHA@'
    status=$?
else
    echo 'Python 3.6+ is needed. Use the same High Sierra Python 3 as the earlier Seed3 runner.'
    status=1
fi
if [ "$status" -ne 0 ]; then
    printf '\nPress Return to close. Existing logs are preserved. '
    read -r reply
fi
exit "$status"
