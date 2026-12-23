#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
${CC:-gcc} -std=c11 -Wall -Wextra -Werror -fsanitize=address,undefined -g -no-pie -Ivalidation/host -ICore/Inc Core/Src/app.c Core/Src/sps_devices.c validation/host/test.c -o "$tmp/test"
"$tmp/test" | tee validation/rc1_host_results.txt
"$tmp/test" missing | tee validation/rc1_missing_sensor_results.txt
