# SQL de la flavor « flotte »

Appliqués par `scripts/reset-db.sh` **après** le seed StarLoco et `mods/sql/*.sql`, en ordre lexical,
uniquement quand la flavor active est `flotte` (`make use F=flotte`).
Mêmes règles que `mods/sql/` : idempotents, jamais `ACCOUNT` ni `PLAYER*`.
