#!/usr/bin/env bash
# AlperX kurulum betiği · Termux, Kali Linux, Debian/Ubuntu, Arch, macOS
# Geliştirici: Eren Yılmaz
set -e
Y="\033[92m"; K="\033[91m"; S="\033[0m"
echo -e "${Y}[*] AlperX kuruluyor...${S}"

DIZIN="$(cd "$(dirname "$0")" && pwd)"

if [ -n "$PREFIX" ] && [ -d "/data/data/com.termux" ]; then
    echo -e "${Y}[*] Termux algılandı${S}"
    pkg update -y >/dev/null 2>&1 || true
    pkg install -y python git >/dev/null
    BIN="$PREFIX/bin"
elif command -v apt >/dev/null 2>&1; then
    echo -e "${Y}[*] Kali / Debian tabanlı sistem algılandı${S}"
    command -v python3 >/dev/null || sudo apt install -y python3
    BIN="/usr/local/bin"
elif command -v pacman >/dev/null 2>&1; then
    command -v python3 >/dev/null || sudo pacman -S --noconfirm python
    BIN="/usr/local/bin"
else
    BIN="$HOME/.local/bin"; mkdir -p "$BIN"
fi

command -v python3 >/dev/null || { echo -e "${K}[!] Python 3 bulunamadı.${S}"; exit 1; }

BASLATICI="#!/usr/bin/env bash
PYTHONPATH=\"$DIZIN\" exec python3 -m alperx \"\$@\""

if [ -w "$BIN" ]; then
    echo "$BASLATICI" > "$BIN/alperx"; chmod +x "$BIN/alperx"
else
    echo "$BASLATICI" | sudo tee "$BIN/alperx" >/dev/null; sudo chmod +x "$BIN/alperx"
fi

echo -e "${Y}[✔] Kurulum tamam! Başlatmak için: ${S}alperx"
echo -e "    Hızlı tarama : alperx tara ornek.com --onay"
