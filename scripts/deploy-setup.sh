#!/usr/bin/env bash
# Jednorázové propojení tohoto počítače s Raspberry Pi pro nasazování přes git.
# Jde spustit znovu, třeba po změně skriptů v scripts/pi-hooks/ (nahraje je znovu).
#
#  - na Pi připraví bare repo a nahraje do něj hooky (pre-receive = kontrola, post-receive = nasazení)
#  - tady přidá remote `pi` a alias `git deploy`
#  - vypne starý post-commit hook z v2 (po každém commitu posílal na Pi jen bot.py)
#
# Proměnné: PI_USER, PI_HOST, PI_REPO, SSH_KEY (výchozí hodnoty níž).
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

PI_USER=${PI_USER:-discordbot}
PI_HOST=${PI_HOST:-raspberrypi.local}
PI_REPO=${PI_REPO:-/opt/discordbot/repo.git}
SSH_KEY=${SSH_KEY:-$HOME/.ssh/id_ed25519_raspberrypi}

target="$PI_USER@$PI_HOST"
ssh_cmd=(ssh -o BatchMode=yes)
[ -f "$SSH_KEY" ] && ssh_cmd+=(-i "$SSH_KEY")

echo "📡 Připravuji $target:$PI_REPO …"
"${ssh_cmd[@]}" "$target" "set -e
  [ -d '$PI_REPO' ] || git init --bare -q '$PI_REPO'
  git -C '$PI_REPO' symbolic-ref HEAD refs/heads/live
  git -C '$PI_REPO' config core.logAllRefUpdates true
  # původní hook (z doby před v3) si nech jednou stranou
  if [ -f '$PI_REPO/hooks/post-receive' ] && [ ! -f '$PI_REPO/hooks/post-receive.puvodni' ]; then
    cp '$PI_REPO/hooks/post-receive' '$PI_REPO/hooks/post-receive.puvodni'
  fi"
for f in pre-receive post-receive selftest.py; do
  # bez CR – na Windows může být soubor v pracovní složce s CRLF
  tr -d '\r' < "scripts/pi-hooks/$f" | "${ssh_cmd[@]}" "$target" "cat > '$PI_REPO/hooks/$f' && chmod +x '$PI_REPO/hooks/$f'"
  echo "   ✅ hooks/$f"
done

url="$target:$PI_REPO"
if git remote get-url pi >/dev/null 2>&1; then
  git remote set-url pi "$url"
else
  git remote add pi "$url"
fi
# klíč jen pro ssh remoty tohohle repa (origin přes https to neovlivní)
[ -f "$SSH_KEY" ] && git config core.sshCommand "ssh -i '$SSH_KEY'"
git config alias.deploy '!bash scripts/deploy.sh'
echo "✅ Remote pi = $url, alias: git deploy"

old_hook=$(git rev-parse --git-path hooks/post-commit)
if [ -f "$old_hook" ] && grep -q "bot.py" "$old_hook"; then
  mv "$old_hook" "$old_hook.v2-vypnuto"
  echo "✅ Starý post-commit hook vypnutý ($old_hook.v2-vypnuto) – commit už nic nenasazuje."
fi

echo
echo "Nasazení: scripts/deploy.sh (nebo git deploy)"
