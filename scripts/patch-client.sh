#!/usr/bin/env bash
# Applique les correctifs et mods client activés dans mods/client/mods.env.
# Repart TOUJOURS des SWF d'origine (build/client-orig/) : idempotent, rejouable à volonté.
# Ne lance jamais le client. Variables : CLIENT_DIR, CLIENT_BACKUP_DIR, FFDEC_JAR, HD_TOOL, HD_CACHE, flags de mods.env.
set -euo pipefail
source "$(dirname "$0")/env.sh"
source "$ROOT/scripts/client-files.sh"

# Surcharges de la flavor active (flavors/<nom>/client.env, format KEY=valeur de mods.env) : exportées,
# elles priment sur mods/client/mods.env ; une variable déjà définie dans l'environnement reste prioritaire.
if [[ -f "$FLAVOR_DIR/client.env" ]]; then
    while IFS='=' read -r key value; do
        [[ -n "${!key+x}" ]] || export "$key=$value"
    done < <(sed -E 's/#.*//; s/[[:space:]]+$//' "$FLAVOR_DIR/client.env" | grep -E '^[A-Z][A-Z0-9_]*=')
fi
echo "Jeu $FLAVOR : client $CLIENT_DIR"
# Titre d'étape lisible (certaines étapes durent plusieurs minutes) ; SECONDS = durée depuis le début.
step() { echo; echo "==> [${SECONDS}s] $*"; }

step "Remise des fichiers d'origine"
ensure_backup
restore_originals

step "Correctifs du client"
if flag FIX_LANG_VERSIONS; then python3 -I "$ROOT/scripts/patch-client-lang-versions.py" --client "$CLIENT_DIR"; fi
if flag FIX_CHAT_SCROLL;   then python3 -I "$ROOT/scripts/patch-client-chat-scroll.py"   --client "$CLIENT_DIR"; fi
# Avant le 60 FPS, qui régénère les sprites (une seule fois de plus quand ce correctif vient d'être appliqué).
if flag FIX_SPRITE_GHOSTS; then python3 -I "$ROOT/scripts/patch-client-sprite-ghosts.py" --client "$CLIENT_DIR"
else python3 -I "$ROOT/scripts/patch-client-sprite-ghosts.py" --client "$CLIENT_DIR" --restore; fi
# Avant le 60 FPS aussi : les sprites sont re-timés à partir de la copie Full HD. Sans -I (numpy, Pillow).
if flag MOD_FULL_HD; then
    step "Images en Full HD (environ 10 minutes la 1re fois, puis reprises du cache)"
    python3 "$ROOT/scripts/patch-client-hd.py" --client "$CLIENT_DIR" --tool "$HD_TOOL" --cache "$HD_CACHE"
else python3 "$ROOT/scripts/patch-client-hd.py" --client "$CLIENT_DIR" --restore; fi
if flag MOD_FPS60; then
    step "Animations à 60 images/s (environ 10 minutes la 1re fois, puis sautée tant que rien n'a changé)"
    python3 -I "$ROOT/scripts/patch-client-framerate.py" --client "$CLIENT_DIR" --fps 60 --retime --interpolate "$(value SPRITE_INTERPOLATE)" \
        --points --points-slowdown 1.5 --points-size 22 --spell-speed "$(value SPELL_ANIM_SPEED)"
else python3 -I "$ROOT/scripts/patch-client-framerate.py" --client "$CLIENT_DIR" --restore; fi
if flag MOD_FIGHT_SLOW_MOVE; then
    python3 -I "$ROOT/scripts/patch-client-fight-move-speed.py" --client "$CLIENT_DIR" --factor "$(value FIGHT_MOVE_FACTOR)"
fi
if flag MOD_DEBUG_CONSOLE; then python3 -I "$ROOT/scripts/patch-client-debug-console.py" --client "$CLIENT_DIR"; fi
if flag MOD_WIDESCREEN; then
    python3 -I "$ROOT/scripts/patch-client-stage.py" --client "$CLIENT_DIR" --left "$(value WIDESCREEN_LEFT)"
fi
# Calque client de la flavor (flavors/<jeu>/client/as2, ex. textes générés par scripts/build_flavor.py).
step "Mods du client (compilation, environ 30 s)"
python3 -I "$ROOT/scripts/patch-client-mods.py" --client "$CLIENT_DIR" --env "$MODS_ENV" --as2-extra "$FLAVOR_DIR/client/as2"
# Lanceur jeu.swf : sans lui, le clic droit ouvre le menu du lecteur (scripts/patch-client-rightclick.py)
if flag MOD_SELF_CAST; then python3 -I "$ROOT/scripts/patch-client-rightclick.py" "$CLIENT_DIR/loader.swf" "$CLIENT_DIR/jeu.swf"
else rm -f "$CLIENT_DIR/jeu.swf"; fi
# Fichiers de la flavor, seulement dans un client qui lui est propre (jamais client/ de Dofus) :
#   - cartes transformées (miroir, décor) lues dans flavors/<jeu>/sql/100-*.sql -> data/maps/<id>_<date>.swf ;
#   - fichiers fournis tels quels (flavors/<jeu>/client/files/, ex. carte du monde clips/maps/<super-zone>.swf).
if [[ "$(cd "$CLIENT_DIR" && pwd -P)" != "$(cd "$ROOT/client" 2>/dev/null && pwd -P)" ]]; then
    step "Cartes et carte du monde du jeu $FLAVOR"
    python3 -I "$ROOT/scripts/flavor_maps.py" --flavor "$FLAVOR" --client "$CLIENT_DIR"
    if [[ -d "$FLAVOR_DIR/client/files" ]]; then
        cp -R "$FLAVOR_DIR/client/files/." "$CLIENT_DIR/"
        echo "Fichiers de la flavor copiés : $(find "$FLAVOR_DIR/client/files" -type f | wc -l | tr -d ' ')"
        # La carte du monde du jeu vient d'être remise d'origine : la repasser en Full HD (cache, quelques secondes).
        if flag MOD_FULL_HD; then python3 "$ROOT/scripts/patch-client-hd.py" --client "$CLIENT_DIR" --tool "$HD_TOOL" --cache "$HD_CACHE"; fi
    fi
    # Icônes d'objets empruntées à un objet d'un autre type (liste générée par scripts/build_flavor.py).
    if [[ -f "$FLAVOR_DIR/client/item-icons.txt" ]]; then
        icons=0
        while read -r src dst; do
            [[ -z "$src" || "$src" == \#* ]] && continue
            mkdir -p "$CLIENT_DIR/$(dirname "$dst")"
            cp "$CLIENT_DIR/$src" "$CLIENT_DIR/$dst"
            icons=$((icons + 1))
        done < "$FLAVOR_DIR/client/item-icons.txt"
        echo "Icônes d'objets copiées : $icons"
    fi
fi

step "Terminé"
echo "Client patché :"
while read -r hash rel; do
    now="$(sha256 "$CLIENT_DIR/$rel")"
    if [[ "$now" == "$hash" ]]; then state="original"; else state="patché"; fi
    printf '  %-24s %s  %s\n' "$rel" "${now:0:16}" "$state"
done < <(originals)
flash_warning
