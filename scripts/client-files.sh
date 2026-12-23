# Fonctions communes à patch-client.sh / unpatch-client.sh (sourcé, ne s'exécute pas seul).
# Les SWF d'origine sont décrits par mods/client/originals.sha256 (SHA-256 du paquet Dofus 1.29.1.2).
# Sauvegarde intacte : $CLIENT_BACKUP_DIR (défaut build/client-orig/), remplie une seule fois, jamais écrasée.

CLIENT_DIR="${CLIENT_DIR:-$ROOT/client}"
CLIENT_BACKUP_DIR="${CLIENT_BACKUP_DIR:-$ROOT/build/client-orig}"
HD_TOOL="${HD_TOOL:-$ROOT/tools/realesrgan/realesrgan-ncnn-vulkan}"
HD_CACHE="${HD_CACHE:-$ROOT/build/hd-cache}"
ORIGINALS="$ROOT/mods/client/originals.sha256"
MODS_ENV="$ROOT/mods/client/mods.env"

sha256() { shasum -a 256 "$1" | awk '{print $1}'; }

# Liste "hash chemin" des originaux.
originals() { grep -E '^[0-9a-f]{64}  ' "$ORIGINALS"; }

# Valeur d'un réglage : variable d'environnement, sinon mods.env.
value() {
    if [[ -n "${!1+x}" ]]; then echo "${!1}"
    else sed -n -E "s/^$1=([^#[:space:]]*).*/\1/p" "$MODS_ENV" | tail -1; fi
}

flag() {
    local value; value="$(value "$1")"
    [[ -n "$value" && "$value" != "0" && "$value" != "false" && "$value" != "no" && "$value" != "off" ]]
}

# Vérifie (et crée au besoin) la sauvegarde des originaux. Échoue sans rien modifier si aucun
# candidat ne correspond au SHA-256 attendu (client inconnu ou déjà patché sans .orig).
ensure_backup() {
    [[ -d "$CLIENT_DIR" ]] || { echo "ERREUR : client introuvable : $CLIENT_DIR" >&2; return 1; }
    local hash rel dst cand found
    while read -r hash rel; do
        dst="$CLIENT_BACKUP_DIR/$rel"
        if [[ -f "$dst" ]]; then
            [[ "$(sha256 "$dst")" == "$hash" ]] || { echo "ERREUR : sauvegarde altérée : $dst" >&2; return 1; }
            continue
        fi
        found=""
        for cand in "$CLIENT_DIR/$rel.orig" "$CLIENT_DIR/$rel"; do
            if [[ -f "$cand" && "$(sha256 "$cand")" == "$hash" ]]; then found="$cand"; break; fi
        done
        if [[ -z "$found" ]]; then
            echo "ERREUR : aucun original intact pour $rel (ni $rel.orig ni $rel ne correspond à $ORIGINALS)" >&2
            return 1
        fi
        mkdir -p "$(dirname "$dst")"
        cp -p "$found" "$dst"
        echo "Sauvegarde : $rel <- ${found#"$CLIENT_DIR/"}"
    done < <(originals)
}

# Remet les originaux en place dans le client.
restore_originals() {
    local hash rel
    while read -r hash rel; do
        cp -p "$CLIENT_BACKUP_DIR/$rel" "$CLIENT_DIR/$rel"
    done < <(originals)
}

flash_warning() {
    if pgrep -x "Flash Player" >/dev/null 2>&1; then
        echo "Note : Flash Player est ouvert ; les changements seront pris en compte au prochain lancement du client."
    fi
}
