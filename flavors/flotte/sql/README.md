# SQL de la flavor « flotte »

Appliqués par `scripts/reset-db.sh` **après** le seed StarLoco et `mods/sql/*.sql`, en ordre lexical,
uniquement quand la flavor active est `flotte` (`make use F=flotte`).
Mêmes règles que `mods/sql/` : idempotents, jamais `ACCOUNT` ni `PLAYER*`.

`100-<île>.sql` (`100-ile-de-la-ferraille.sql`, `100-terres-du-sel-a-vie.sql`) sont **générés** par
`scripts/build_flavor.py` depuis `../content/<île>.json` : ne pas les modifier à la main (voir `docs/flavors.md`).
