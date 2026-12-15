#!/bin/sh
# Installe (la première fois) et lance le jeu, sur Mac et Linux. Dans un terminal, depuis ce dossier :   sh jouer.sh
# sh jouer.sh --installer : installe sans lancer.
set -eu
cd "$(dirname "$0")"; DIR="$(pwd -P)"
[ -f client/loader.swf ] || { echo "Dossier incomplet : décompresse tout le fichier zip d'abord." >&2; exit 1; }
BASE=https://fpdownload.macromedia.com/pub/flashplayer/updaters/32   # lecteur officiel, chez Adobe
TMP=lecteur/tmp
clean() { [ ! -d "$TMP/dmg" ] || hdiutil detach -quiet "$TMP/dmg" || true; rm -rf "$TMP"; }
trap clean EXIT

case "$(uname -s)" in
Darwin)
    CONF="$HOME/Library/Preferences/Macromedia/Flash Player"; TRUST="$CONF/#Security/FlashPlayerTrust"
    APP="lecteur/Flash Player.app"
    if [ ! -d "$APP" ]; then
        echo "Téléchargement du lecteur (10 Mo)…"; mkdir -p "$TMP/dmg"
        curl -fL --proto '=https' -o "$TMP/lecteur.dmg" "$BASE/flashplayer_32_sa.dmg"
        hdiutil attach "$TMP/lecteur.dmg" -quiet -nobrowse -readonly -mountpoint "$TMP/dmg"
        cp -R "$TMP/dmg/Flash Player.app" "$TMP/app"
        codesign --verify --deep -R='anchor apple generic and certificate leaf[subject.OU] = "JQ525L2MZD"' "$TMP/app" \
            || { echo "Lecteur refusé : signature d'Adobe absente." >&2; exit 1; }
        mv "$TMP/app" "$APP"
    fi ;;
Linux)
    CONF="$HOME/.macromedia/Flash_Player"; TRUST="$CONF/#Security/FlashPlayerTrust"
    APP=lecteur/flashplayer
    [ "$(uname -m)" = x86_64 ] || { echo "Le lecteur n'existe que pour les PC 64 bits (x86_64)." >&2; exit 1; }
    if [ ! -x "$APP" ]; then
        echo "Téléchargement du lecteur (9 Mo)…"; mkdir -p "$TMP"
        url="$BASE/flash_player_sa_linux.x86_64.tar.gz"
        if command -v curl >/dev/null; then curl -fL --proto '=https' -o "$TMP/lecteur.tgz" "$url"; else wget -O "$TMP/lecteur.tgz" "$url"; fi
        echo "883f7aa23301fc80de879501157533a4acdbfee0721ed7c57676dc032fdf96c3  $TMP/lecteur.tgz" | sha256sum -c --quiet \
            || { echo "Lecteur refusé : fichier différent de celui d'Adobe." >&2; exit 1; }
        tar xzf "$TMP/lecteur.tgz" -C "$TMP" flashplayer; mv "$TMP/flashplayer" "$APP"
    fi
    missing="$(ldd "$APP" | awk '/not found/ {print $1}' | tr '\n' ' ')"
    if [ -n "$missing" ]; then
        echo "Il manque des bibliothèques : $missing" >&2
        echo "Debian, Ubuntu, Mint : sudo apt install libgtk2.0-0 libnss3 libcurl4   |   Fedora : sudo dnf install gtk2 nss   |   Arch : sudo pacman -S gtk2 nss" >&2
        exit 1
    fi ;;
*) echo "Système non géré : sous Windows, double-clique sur Jouer.bat" >&2; exit 1 ;;
esac

# Autorise ce dossier, et lui seul, à se connecter au serveur (avec BOM : sinon un chemin accentué, « Téléchargements », est mal lu)
mkdir -p "$TRUST"; printf '\357\273\277%s/client/\n' "$DIR" > "$TRUST/dofus-amis.cfg"
# Sur Mac, le lecteur compare les accents sous forme décomposée
[ "$(uname -s)" != Darwin ] || printf '%s/client/\n' "$DIR" | iconv -f UTF-8 -t UTF-8-MAC >> "$TRUST/dofus-amis.cfg"
[ "${1:-}" != --installer ] || { echo "Prêt. Pour jouer : sh jouer.sh"; exit 0; }
# Copie des textes du jeu, refaite au lancement : périmée, elle affiche « undefined »
if ! pgrep -i "flash.?player" >/dev/null; then
    find "$CONF/#SharedObjects" -path '*/localhost/*' \( -name ANKLANGSO.sol -o -name 'ANKXTRASO*.sol' \) -type f -delete 2>/dev/null || true
fi
# jeu.swf ouvre loader.swf sans le menu du clic droit
GAME="$DIR/client/jeu.swf"; [ -f "$GAME" ] || GAME="$DIR/client/loader.swf"
case "$APP" in
*.app) open -n -a "$DIR/$APP" "$GAME" ;;
*) clean; nohup "$DIR/$APP" "$GAME" >/dev/null 2>&1 & ;;
esac
