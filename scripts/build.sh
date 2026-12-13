#!/usr/bin/env bash
# Build Araknemu (JDK 17, sans Checker Framework).
set -euo pipefail
source "$(dirname "$0")/env.sh"
cd "$SERVER"
# JAR supprimé, pas écrasé : un serveur lancé garde son fichier ouvert. Écrasé, il perdait ses classes et les combats se figeaient (13/12).
rm -f target/araknemu-*-jar-with-dependencies.jar
mvn -B package -DskipTests '-P!checkerframework' "$@"
ls -1 "$SERVER"/target/araknemu-*-jar-with-dependencies.jar
