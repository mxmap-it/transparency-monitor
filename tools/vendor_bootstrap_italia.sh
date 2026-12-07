#!/usr/bin/env bash
# Scarica Bootstrap Italia nel vendor locale usato dal sito (visibilita_pa/dashboards/portal.py): le icone SVG del
# menu non si caricano da un altro dominio, quindi css, js, font e icone sono copiati nel sito a ogni build.
set -euo pipefail
cd "$(dirname "$0")/.."
VER=2.18.3
SHA=e2d3a87bdb4601137128425305b6985219449ee7a6e2ce23bbb6444477eb218b
DIR=lavoro/vendor
mkdir -p "$DIR/bi-$VER"
curl -sSLo "$DIR/bootstrap-italia-$VER.tgz" "https://registry.npmjs.org/bootstrap-italia/-/bootstrap-italia-$VER.tgz"
echo "$SHA  $DIR/bootstrap-italia-$VER.tgz" | sha256sum -c -
tar -xzf "$DIR/bootstrap-italia-$VER.tgz" -C "$DIR/bi-$VER"
echo "Bootstrap Italia $VER in $DIR/bi-$VER/package/dist"
