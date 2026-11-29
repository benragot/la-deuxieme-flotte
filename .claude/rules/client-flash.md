---
paths:
  - "scripts/configure-client.sh"
  - "scripts/start-client.sh"
  - "scripts/install-flash.sh"
  - "scripts/patch-client-lang-versions.py"
  - "scripts/patch-client-chat-scroll.py"
---

# Client Dofus 1.29.1.2 et Flash Projector

- Le client (`client/`) et Flash (`tools/Flash Player.app`) sont fournis par l'humain et jamais commités.
  Ne pas chercher de miroir tiers pour le client Ankama.
- `client/config.xml` : `<connserver name="Local" ip="127.0.0.1" port="4444" />` **dans** `<conf>` ;
  `<server/>` racine ignoré ; garder `<dataserver url="data/" type="local" priority="3" />`.
  Valider avec `xmllint --noout` après modification ; garder la sauvegarde `config.xml.bak` d'origine.
- FlashPlayerTrust : `~/Library/Preferences/Macromedia/Flash Player/#Security/FlashPlayerTrust/dofus-local.cfg`
  contient le chemin absolu de `client/`.
- Noms de monstres « undefined » : d'abord `python3 -I scripts/patch-client-lang-versions.py --check` (le client
  saute le dernier fichier de la liste locale, `monsters` ; voir `CLAUDE.md`). Sinon :
- Textes « undefined » (noms de monstres, sorts…) : cache de langue Flash périmé
  (`#SharedObjects/*/localhost/ANKLANGSO.sol`, `ANKXTRASO*.sol`). `scripts/start-client.sh` le vide
  désormais à chaque lancement (client fermé ; `KEEP_FLASH_CACHE=1` pour le garder). Ce n'est **pas** un bug serveur :
  vérifier d'abord la taille des `.sol` (un `ANKXTRASO_M.sol` de ~45 octets = cache vide).
- Cartes noires en jeu : la `mapData` en base ne correspond pas au fichier client → problème de conversion
  (voir `.claude/rules/conversion-donnees.md`), pas du client.
