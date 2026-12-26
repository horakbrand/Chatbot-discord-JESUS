#!/bin/bash
# Ježíš Discord Bot – Automatická instalace na Raspberry Pi
# Spuštění: bash install.sh
#
# Volitelné proměnné prostředí (přepíšou výchozí hodnoty):
#   BOTDIR=/opt/discordbot      – kam se bot nainstaluje
#   REPO_URL=https://…/repo.git – odkud se klonuje (jinak se vezme z git origin)
#   SERVICE_NAME=discordbot     – název systemd služby
#
# Tento skript nainstaluje všechno co je potřeba:
#   ✅ Systémové balíčky (Python, FFmpeg, Opus)
#   ✅ Node.js 22 pro yt-dlp (scripts/install-node.sh – Node 18 z apt nestačí)
#   ✅ Virtual environment
#   ✅ Python závislosti
#   ✅ Discord bot (git clone)
#   ✅ .env konfigurace
#   ✅ systemd služba (autostart)

set -e  # Vypni na první chybu

echo "=========================================="
echo "🙏 Ježíš Discord Bot – Instalace"
echo "=========================================="
echo ""

# Barvy pro výstup
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Funkce pro hlášky
info() {
    echo -e "${GREEN}✅ $1${NC}"
}

warn() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

error() {
    echo -e "${RED}❌ $1${NC}"
    exit 1
}

# ── Konfigurace (jde přepsat přes proměnné prostředí) ────────────────────────
BOTDIR="${BOTDIR:-/opt/discordbot}"
SERVICE_NAME="${SERVICE_NAME:-discordbot}"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"

# REPO_URL: když skript běží uvnitř už naklonovaného repa, vezmi origin; jinak default.
if [ -z "${REPO_URL:-}" ]; then
    REPO_URL="$(git -C "$(dirname "$0")/.." config --get remote.origin.url 2>/dev/null || true)"
    REPO_URL="${REPO_URL:-https://github.com/horakbrand/Chatbot-discord-JESUS.git}"
fi

# Funkce: zapiš systemd unit (jeden zdroj pravdy, ať se to neopakuje 2×)
write_service() {
    sudo tee "$SERVICE_FILE" > /dev/null <<EOF
[Unit]
Description=Ježíš Discord Bot (Raspberry Pi)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$BOTDIR
Environment="PYTHONUNBUFFERED=1"
Environment="PATH=$BOTDIR/.venv/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
ExecStart=$BOTDIR/.venv/bin/python3 $BOTDIR/bot.py
Restart=on-failure
RestartSec=10
# 2 = špatný token/intenty, 3 = rozbitý obsah, 4 = selhal převod dat z v2 → restart nepomůže
RestartPreventExitStatus=2 3 4
StandardOutput=journal
StandardError=journal
SyslogIdentifier=$SERVICE_NAME

[Install]
WantedBy=multi-user.target
EOF
}

# 1. Zkontroluj, jestli jsi na RPi
echo "1️⃣  Kontroluji systém…"
MACHINE=$(uname -m)
case "$MACHINE" in
    aarch64|armv8*|armv7l|armv6l) : ;;  # ARM varianty – OK
    *)
        warn "Skript je optimalizován pro Raspberry Pi (ARM), ale detekuji: $MACHINE"
        warn "Pokud to není RPi, některé věci nemusí fungovat!"
        read -p "Pokračovat? (y/n) " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            error "Instalace zrušena"
        fi
        ;;
esac
info "Systém: $MACHINE"

# 2. Zkontroluj, jestli jsi root pro sudo
echo ""
echo "2️⃣  Kontrola sudo..."
if ! sudo -v &> /dev/null; then
    error "Sudo není dostupné. Spusť: sudo bash install.sh"
fi
info "Sudo OK"

# 3. Aktualizuj systém
echo ""
echo "3️⃣  Aktualizace systému..."
warn "Může to trvat 2–5 minut…"
sudo apt-get update > /dev/null 2>&1 || error "apt update selhalo"
sudo apt-get upgrade -y > /dev/null 2>&1 || error "apt upgrade selhalo"
info "Systém aktualizován"

# 4. Instaluj potřebné balíčky
echo ""
echo "4️⃣  Instalace systémových balíčků..."
# Node.js se neinstaluje z apt (Bookworm má 18, yt-dlp chce 22+) – viz krok 7b.
PACKAGES="python3-pip python3-venv ffmpeg libopus0 git curl ca-certificates"
for pkg in $PACKAGES; do
    if dpkg -l | grep -q "^ii  $pkg"; then
        info "$pkg již nainstalován"
    else
        warn "Instaluji $pkg..."
        sudo apt-get install -y "$pkg" > /dev/null 2>&1 || error "Instalace $pkg selhala"
        info "$pkg nainstalován"
    fi
done

# 5. Ověř verze
echo ""
echo "5️⃣  Ověřování verzí..."
PYTHON_VER=$(python3 --version | awk '{print $2}')
FFMPEG_VER=$(ffmpeg -version 2>/dev/null | head -1 | awk '{print $3}')
info "Python: $PYTHON_VER"
info "FFmpeg: $FFMPEG_VER"

# 6. Vytvoř složku pro bota
echo ""
echo "6️⃣  Příprava adresáře..."
if [ -d "$BOTDIR" ]; then
    warn "Složka $BOTDIR již existuje"
    read -p "Přepsat? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        sudo rm -rf "$BOTDIR"
        info "Složka smazána"
    else
        warn "Používám existující složku"
    fi
fi

if [ ! -d "$BOTDIR" ]; then
    sudo mkdir -p "$BOTDIR" || error "Nelze vytvořit $BOTDIR"
    sudo chown $USER:$USER "$BOTDIR"
    info "Složka $BOTDIR vytvořena"
fi

# 7. Klonuj nebo stáhni repo
echo ""
echo "7️⃣  Stažení bota ($REPO_URL)..."
cd "$BOTDIR"

if [ -d ".git" ]; then
    warn "Repozitář už existuje, stahuji aktualizace…"
    git pull origin main > /dev/null 2>&1 || warn "Aktualizace repozitáře se nezdařila, pokračuji"
else
    warn "Klonuji repozitář z GitHubu…"
    if git clone "$REPO_URL" . 2>/dev/null; then
        info "Repozitář byl naklonován"
    else
        warn "Repozitář se nepodařilo naklonovat. Zkontroluj připojení k internetu."
        warn "Ručně vytvářím strukturu..."
        mkdir -p docs config
        touch bot.py README.md .env .gitignore
        warn "Zkopíruj prosím bot.py a ostatní soubory ručně."
    fi
fi

info "Soubory jsou připravené"

# 7b. Node.js 22 (yt-dlp ho potřebuje na YouTube)
echo ""
echo "7️⃣b Node.js 22 pro yt-dlp..."
NODE_NOW="$(/opt/nodejs/bin/node --version 2>/dev/null || node --version 2>/dev/null || echo v0)"
NODE_MAJOR_NOW="$(echo "$NODE_NOW" | sed -E 's/^v([0-9]+).*/\1/')"
if [ "${NODE_MAJOR_NOW:-0}" -ge 22 ] 2>/dev/null; then
    info "Node.js $NODE_NOW – OK"
elif [ -f "$BOTDIR/scripts/install-node.sh" ]; then
    sudo bash "$BOTDIR/scripts/install-node.sh" || warn "Node.js 22 se nepodařilo nainstalovat – hudba z YouTube nemusí jít (docs/TROUBLESHOOTING.md)"
else
    warn "Chybí scripts/install-node.sh – Node.js 22 doinstaluj ručně (docs/INSTALL.md)"
fi

# 8. Vytvoř venv
echo ""
echo "8️⃣  Virtuální prostředí..."
if [ -d ".venv" ]; then
    info "venv již existuje"
else
    warn "Vytvářím venv..."
    python3 -m venv .venv > /dev/null 2>&1 || error "Nepodařilo se vytvořit virtuální prostředí"
    info "Virtuální prostředí bylo vytvořeno"
fi

# Aktivuj venv
source .venv/bin/activate || error "Aktivace venv selhala"
info "Virtuální prostředí je aktivní"

# 9. Instaluj Python balíčky
echo ""
echo "9️⃣  Instalace Python balíčků..."
warn "Může to trvat 3–10 minut (kompilace na Raspberry Pi)…"
pip install --upgrade pip > /dev/null 2>&1
if [ -f "config/requirements.txt" ]; then
    pip install -r config/requirements.txt > /dev/null 2>&1 || error "Instalace balíčků selhala"
    info "Balíčky byly nainstalovány"
else
    error "config/requirements.txt nenalezen!"
fi

# 10. Vytvoř .env
echo ""
echo "🔟 Konfigurace .env..."
if [ -f ".env" ]; then
    warn ".env již existuje"
else
    if [ -f ".env.example" ]; then
        cp .env.example .env
        info ".env vytvořen"
    else
        error ".env.example nenalezen!"
    fi
fi

# Ověř token
if grep -q "your_bot_token_here" .env; then
    error ""
    error "❌ POZOR: Musíš vyplnit DISCORD_TOKEN v .env!"
    error ""
    error "Spusť:"
    error "  nano $BOTDIR/.env"
    error ""
    error "A změň:"
    error "  DISCORD_TOKEN=your_bot_token_here_not_example"
    error "na:"
    error "  DISCORD_TOKEN=tvuj_skutecny_token"
    error ""
    error "Token najdeš na: https://discord.com/developers/applications"
    error ""
    exit 1
fi
info ".env je vyplněn"

# 11. Testuj bota
echo ""
echo "1️⃣1️⃣  Test bota..."
warn "Spouštím bota na 10 sekund..."
timeout 10 python3 bot.py > /tmp/bot_test.log 2>&1 || true

if grep -q "Bot je přihlášen jako" /tmp/bot_test.log; then
    info "Bot se úspěšně přihlásil! ✅"
elif grep -q "ModuleNotFoundError\|ImportError" /tmp/bot_test.log; then
    error "Chybí Python modul! Zkontroluj logy: cat /tmp/bot_test.log"
else
    warn "Vypršel čas testu. Bot se možná ještě spouští."
fi

# 12. Systemd service
echo ""
echo "1️⃣2️⃣  Nastavení systemd služby ($SERVICE_NAME)..."
if [ -f "$SERVICE_FILE" ]; then
    warn "Systemd služba již existuje"
    read -p "Přepsat? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        info "Služba nebyla změněna"
    else
        write_service
        info "Systemd služba aktualizována"
    fi
else
    write_service
    info "Systemd služba vytvořena"
fi

# 13. Aktivuj službu
echo ""
echo "1️⃣3️⃣  Aktivace služby..."
sudo systemctl daemon-reload > /dev/null 2>&1 || warn "daemon-reload selhalo"
sudo systemctl enable "$SERVICE_NAME" > /dev/null 2>&1 || warn "enable selhalo"
info "Služba je povolena (autostart)"

# 14. Spusť službu
echo ""
echo "1️⃣4️⃣  Spuštění bota..."
sudo systemctl start "$SERVICE_NAME" > /dev/null 2>&1 || warn "start selhalo"
sleep 2

# Zkontroluj status
if sudo systemctl is-active --quiet "$SERVICE_NAME"; then
    info "Bot běží! ✅"
else
    warn "Bot se nespustil. Zkontroluj:"
    warn "  sudo systemctl status $SERVICE_NAME"
    warn "  sudo journalctl -u $SERVICE_NAME -f"
fi

# HOTOVO! 🎉
echo ""
echo "=========================================="
echo "🎉 INSTALACE DOKONČENA! 🎉"
echo "=========================================="
echo ""
echo "📊 Příkazy:"
echo "  Status:        sudo systemctl status $SERVICE_NAME"
echo "  Logy:          sudo journalctl -u $SERVICE_NAME -f"
echo "  Zastavit:      sudo systemctl stop $SERVICE_NAME"
echo "  Restartovat:   sudo systemctl restart $SERVICE_NAME"
echo ""
echo "📝 Testuj v Discordu:"
echo "  /help          # Seznam příkazů"
echo "  /diag          # Diagnostika (vč. yt-dlp + JS runtime)"
echo "  /minihra vers  # Biblická minihra"
echo ""
echo "📚 Dokumentace:"
echo "  docs/INSTALL.md         – Instalace a nastavení"
echo "  docs/TROUBLESHOOTING.md – Řešení problémů"
echo ""
echo "Instalace je hotová. Ať se daří! ✝️"
echo ""
