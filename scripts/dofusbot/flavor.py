"""Jeu actif (flavor) et sa base, comme scripts/env.sh : FLAVOR, sinon fichier .flavor, sinon « dofus ».

La base vient de DB_NAME (environnement) sinon de la ligne `: "${DB_NAME:=…}"` de flavors/<nom>/flavor.env.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def active_flavor() -> str:
    name = os.environ.get("FLAVOR", "").strip()
    if not name:
        try:
            name = (ROOT / ".flavor").read_text(encoding="utf-8").strip()
        except FileNotFoundError:
            name = ""
    return name or "dofus"


def active_db() -> str:
    if os.environ.get("DB_NAME", "").strip():
        return os.environ["DB_NAME"].strip()
    name = active_flavor()
    env = ROOT / "flavors" / name / "flavor.env"
    if not env.is_file():
        raise SystemExit(f"flavor inconnue « {name} » : {env} absent")
    m = re.search(r'^:\s*"\$\{DB_NAME:=([A-Za-z0-9_]+)\}"', env.read_text(encoding="utf-8"), re.M)
    if not m:
        raise SystemExit(f"{env} : ligne DB_NAME absente")
    return m.group(1)
