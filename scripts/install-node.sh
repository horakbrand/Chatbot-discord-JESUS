#!/usr/bin/env bash
# Node.js 22 pro yt-dlp (řeší YouTube „JS challenge“). Node 18 z apt na Bookwormu nestačí.
#
# Stáhne oficiální build z nodejs.org, ověří SHA-256 a rozbalí ho do /opt/nodejs.
# Bot si /opt/nodejs/bin/node najde sám (services/ytdlp.py: find_js_runtime) – PATH ani .env netřeba.
#
# Použití:   sudo bash scripts/install-node.sh
# Znovu spuštění = aktualizace na nejnovější 22.x. Proměnné: NODE_MAJOR (22), NODE_PREFIX (/opt/nodejs).
set -euo pipefail

MAJOR="${NODE_MAJOR:-22}"
PREFIX="${NODE_PREFIX:-/opt/nodejs}"

die() { echo "❌ $*" >&2; exit 1; }

# sudo jen když do cílové složky nejde zapisovat (/opt patří rootovi). Bez sudo jde jinam:
#   NODE_PREFIX=/opt/discordbot/nodejs bash scripts/install-node.sh
# a pak do .env: YTDLP_JS_RUNTIME=/opt/discordbot/nodejs/bin/node
PARENT="$(dirname "$PREFIX")"
[ -w "$PARENT" ] || [ "$(id -u)" -eq 0 ] \
    || die "Do $PARENT nejde zapisovat – spusť přes sudo, nebo zvol jinou složku (NODE_PREFIX=…)"
command -v curl >/dev/null || die "Chybí curl (sudo apt install curl)"
command -v sha256sum >/dev/null || die "Chybí sha256sum (balíček coreutils)"

BASE="https://nodejs.org/dist"
case "$(uname -m)" in
    armv7l)        ARCH="armv7l" ;;   # Raspberry Pi s 32bit systémem (armhf) – u Node 22 „experimental“
    aarch64|arm64) ARCH="arm64" ;;
    x86_64|amd64)  ARCH="x64" ;;
    armv6l)        ARCH="armv6l"; BASE="https://unofficial-builds.nodejs.org/download/release" ;;  # Pi Zero / 1
    *)             die "Nepodporovaná architektura $(uname -m) – zkus 'sudo apt install quickjs'" ;;
esac
# Raspberry Pi OS 32bit běží na Pi 3/4/5 s 64bit jádrem: uname -m hlásí aarch64, ale systém
# (armhf) 64bit programy nespustí → rozhoduje bitová šířka systému, ne jádra.
if [ "$ARCH" = "arm64" ] && [ "$(getconf LONG_BIT)" = "32" ]; then
    ARCH="armv7l"
fi

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

if [ "$ARCH" = "armv6l" ]; then
    # neoficiální buildy nemají latest-v22.x → nejnovější 22.x z index.json
    VERSION="$(curl -fsSL "$BASE/index.json" | grep -oE "\"version\":\"v$MAJOR\.[0-9]+\.[0-9]+\"" | head -n1 | cut -d'"' -f4)"
    [ -n "$VERSION" ] || die "Nenašel jsem Node $MAJOR pro armv6l"
    DIR="$BASE/$VERSION"
else
    DIR="$BASE/latest-v$MAJOR.x"
fi

echo "⬇️  Stahuji seznam verzí ($DIR)…"
curl -fsSL "$DIR/SHASUMS256.txt" -o "$TMP/SHASUMS256.txt" || die "Nejde stáhnout $DIR/SHASUMS256.txt"
FILE="$(grep -oE "node-v$MAJOR\.[0-9]+\.[0-9]+-linux-$ARCH\.tar\.gz" "$TMP/SHASUMS256.txt" | head -n1 || true)"
[ -n "$FILE" ] || die "V $DIR není build pro linux-$ARCH"

CURRENT="$("$PREFIX/bin/node" --version 2>/dev/null || true)"
WANTED="$(echo "$FILE" | sed -E 's/^node-(v[0-9.]+)-.*/\1/')"
if [ "$CURRENT" = "$WANTED" ]; then
    echo "✅ Node.js $CURRENT už je nainstalovaný v $PREFIX"
    exit 0
fi

echo "⬇️  Stahuji $FILE…"
curl -fSL --progress-bar "$DIR/$FILE" -o "$TMP/$FILE" || die "Stažení selhalo"
(cd "$TMP" && grep " $FILE\$" SHASUMS256.txt | sha256sum -c --status -) || die "Kontrolní součet nesedí – soubor je poškozený"
echo "✅ Kontrolní součet sedí"

mkdir -p "$TMP/node"
tar -xzf "$TMP/$FILE" -C "$TMP/node" --strip-components=1
"$TMP/node/bin/node" --version >/dev/null || die "Stažený Node na tomhle systému nejde spustit"

# výměna naráz – bot mezitím pořád najde funkční node
rm -rf "$PREFIX.old"
[ -d "$PREFIX" ] && mv "$PREFIX" "$PREFIX.old"
mv "$TMP/node" "$PREFIX"
rm -rf "$PREFIX.old"
chmod -R a+rX "$PREFIX"

echo "✅ Node.js $("$PREFIX/bin/node" --version) v $PREFIX (${CURRENT:-dřív žádný})"
if [ "$PREFIX" != "/opt/nodejs" ]; then
    echo "   Bot tuhle složku sám nehledá – do .env přidej: YTDLP_JS_RUNTIME=$PREFIX/bin/node"
fi
echo "   Restartuj bota (sudo systemctl restart discordbot) a v /diag zkontroluj „JS runtime: node 22…“."
