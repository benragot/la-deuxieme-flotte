#!/usr/bin/env bash
# Build Araknemu (JDK 17, sans Checker Framework).
set -euo pipefail
source "$(dirname "$0")/env.sh"
cd "$SERVER"
mvn -B package -DskipTests '-P!checkerframework' "$@"
ls -1 "$SERVER"/target/araknemu-*-jar-with-dependencies.jar
