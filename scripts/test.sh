#!/usr/bin/env bash
# Tests JUnit ciblés : ./scripts/test.sh NomDuTest[,AutreTest]
set -euo pipefail
source "$(dirname "$0")/env.sh"
[[ $# -ge 1 ]] || { echo "usage: $0 NomDuTest" >&2; exit 2; }
cd "$SERVER"
mvn -B test '-P!checkerframework' -Dtest="$1" -Dsurefire.failIfNoSpecifiedTests=false "${@:2}"
