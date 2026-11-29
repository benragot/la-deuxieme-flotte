"""Sorts lus dans la table SPELL (format SpellTemplateLevelTransformer, 20 champs `|`)."""
from __future__ import annotations

from dataclasses import dataclass

from . import db

FLECHE_MAGIQUE = 161
FLECHE_ENFLAMMEE = 165
MAX_UPGRADE_LEVEL = 5  # le niveau 6 exige le niveau 100 du personnage


@dataclass
class SpellLevel:
    ap: int
    range_min: int
    range_max: int
    line_only: bool
    line_of_sight: bool
    free_cell: bool
    boost_range: bool
    per_turn: int
    per_target: int
    min_player_level: int


def parse_level(raw: str) -> SpellLevel | None:
    p = raw.split("|")
    if len(p) < 20:
        return None
    i = lambda v: int(v) if v else 0  # noqa: E731
    b = lambda v: v == "true"  # noqa: E731
    return SpellLevel(i(p[2]), i(p[3]), i(p[4]), b(p[7]), b(p[8]), b(p[9]), b(p[10]), i(p[12]), i(p[13]), i(p[18]))


def load(spell_ids) -> dict[int, list[SpellLevel | None]]:
    ids = ",".join(str(int(s)) for s in spell_ids)
    out = {}
    for row in db.query(f"SELECT SPELL_ID, SPELL_LVL_1, SPELL_LVL_2, SPELL_LVL_3, SPELL_LVL_4, SPELL_LVL_5, "
                        f"SPELL_LVL_6 FROM SPELL WHERE SPELL_ID IN ({ids})"):
        out[int(row[0])] = [parse_level(r) for r in row[1:]]
    return out
