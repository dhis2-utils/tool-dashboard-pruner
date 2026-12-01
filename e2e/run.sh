#!/usr/bin/env bash
# End-to-end suite for tool-dashboard-pruner (contract version 1, TESTING.md in
# dhis2-utils/reference-tool-conventions).
#
# WARNING: the suite creates and deletes dashboards, users and user roles, and
# installs and uninstalls the app. Run it against a throwaway instance only.
#
#   DHIS2_URL=http://localhost:8080 DHIS2_USER=admin DHIS2_PASS=district \
#   RESULTS_DIR=/tmp/out APP_ZIP=$PWD/build/bundle/tool-dashboard-pruner-1.1.0.zip \
#     e2e/run.sh
set -u

missing=()
for var in DHIS2_URL DHIS2_USER DHIS2_PASS APP_ZIP RESULTS_DIR; do
    [ -n "${!var:-}" ] || missing+=("$var")
done
if [ ${#missing[@]} -gt 0 ]; then
    echo "Missing required variables: ${missing[*]} (see e2e/README.md)" >&2
    exit 2
fi
if [ ! -f "$APP_ZIP" ] || [ ! -d "$RESULTS_DIR" ]; then
    echo "APP_ZIP must be a file and RESULTS_DIR an existing directory" >&2
    exit 2
fi
export DHIS2_URL="${DHIS2_URL%/}"

exec python3 "$(dirname "$0")/run.py"
