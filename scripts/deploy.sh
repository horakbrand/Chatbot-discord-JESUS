#!/usr/bin/env bash
# Nasazení bota na Raspberry Pi přes git: pošle commit do větve `live` v repu na Pi.
# Pi nejdřív spustí kontrolu nad kopií dat (scripts/pi-hooks/pre-receive). Když neprojde,
# nic se nezmění. Pak rozbalí kód, restartuje službu a vypíše log startu.
#
#   scripts/deploy.sh            nasadí aktuální commit (HEAD)   – nebo: git deploy
#   scripts/deploy.sh v2.8.3     nasadí větev / tag / commit (i starší = návrat zpět)
#
# Nasazují se jen commitnuté změny. První propojení s Pi: scripts/deploy-setup.sh
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

ref="${1:-HEAD}"
git remote get-url pi >/dev/null 2>&1 || {
  echo "❌ Chybí remote 'pi' – spusť nejdřív scripts/deploy-setup.sh"
  exit 1
}
sha=$(git rev-parse --verify --quiet "$ref^{commit}") || {
  echo "❌ Neznámý commit: $ref"
  exit 1
}
if [ "$ref" = HEAD ] && [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "⚠️ Máš necommitnuté změny – na Pi půjde jen commit $(git rev-parse --short HEAD)."
fi

echo "🚀 Nasazuji $(git log -1 --format='%h %s' "$sha")"
# --force: live je jen ukazatel na to, co běží – smí jít i dozadu (návrat na starší verzi)
git push --force pi "$sha:refs/heads/live"
