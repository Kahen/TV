#!/usr/bin/env bash
set -euo pipefail
if [[ $# -ne 1 || ! -x $1 ]]; then
    echo 'Usage: bash ci/check-ui-apks.sh /path/to/apksigner' >&2
    exit 2
fi
cd "$(dirname "${BASH_SOURCE[0]}")/.."
for flavor in leanback mobile; do
    for abi in arm64-v8a armeabi-v7a; do
        apk="app/build/outputs/apk/$flavor/debug/app-$flavor-$abi-debug.apk"
        if [[ ! -s "$apk" ]]; then
            printf 'Missing or empty APK: %s\n' "$apk" >&2
            exit 1
        fi
        "$1" verify "$apk"
        printf 'Verified signature: %s\n' "$apk"
    done
done
