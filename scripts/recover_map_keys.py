#!/usr/bin/env python3
"""Récupération de clés de cartes Dofus 1.29 par cryptanalyse (XOR à clé répétée, texte clair prévisible).

Principe (cf. ArakneUtils XorCipher / Checksum) :
  clair[i] = chiffré[i] XOR clé[(i + off) % L], off = 2 * checksum(clé), checksum invariant par rotation.
  On estime donc d'abord la clé "tournée" R[t] = clé[(t + off) % L] pour chaque longueur L candidate,
  en maximisant la vraisemblance du clair avec des fréquences par position dans la cellule (i % 10),
  apprises sur les cartes dont la clé est connue ; puis clé = rotation de R d'un décalage off.

Une clé n'est acceptée que si le clair obtenu est entièrement valide (alphabet des cellules) et
statistiquement plausible ; l'auto-vérification se fait aussi dans scripts/convert_starloco.py.

Usage :
  python3 scripts/recover_map_keys.py --benchmark N   # mesure sur N cartes à clé connue
  python3 scripts/recover_map_keys.py                 # écrit data/map-keys-recovered.csv
  python3 scripts/recover_map_keys.py --only 1,2      # ces cartes seulement, les autres lignes du CSV sont gardées
  python3 scripts/recover_map_keys.py --self-check    # contrôle de la fusion de --only
Déterministe : aucune source d'aléa, cartes traitées par id croissant.
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import convert_starloco as conv  # noqa: E402

NEG = -1e9  # log-probabilité d'un caractère hors alphabet des cellules

OUT = conv.ROOT / "data" / "map-keys-recovered.csv"
KEY_MIN, KEY_MAX = 128, 256
CELL = 10
MIN_MARGIN = 20.0  # calibré par --benchmark : ~99 % des clés exactes au-dessus, la plupart des fausses en dessous
B64 = conv.B64


def build_stats(plains: list[str]) -> np.ndarray:
    """Table [position dans la cellule, octet] de log-probabilités (lissage de Laplace sur l'alphabet)."""
    counts = np.zeros((CELL, 256))
    for p in plains:
        arr = np.frombuffer(p.encode("ascii"), dtype=np.uint8)
        for k in range(CELL):
            np.add.at(counts[k], arr[k::CELL], 1)
    table = np.full((CELL, 256), NEG)
    alphabet = np.frombuffer(B64.encode(), dtype=np.uint8)
    for k in range(CELL):
        total = counts[k, alphabet].sum() + len(B64)
        table[k, alphabet] = np.log((counts[k, alphabet] + 1) / total)
    return table


CANDIDATES = np.arange(32, 128, dtype=np.uint8)  # 127 observé dans des clés réelles


def best_rotated_key(cipher: np.ndarray, L: int, table: np.ndarray) -> tuple[list[int], float, str]:
    n = len(cipher)
    pos = np.arange(n) % CELL
    lp = table[pos[None, :], cipher[None, :] ^ CANDIDATES[:, None]]  # (candidats, n)
    t = np.arange(n) % L
    sums = np.zeros((len(CANDIDATES), L))
    for row in range(len(CANDIDATES)):
        sums[row] = np.bincount(t, weights=lp[row], minlength=L)
    best = sums.argmax(axis=0)
    score = sums[best, np.arange(L)].sum()
    if score <= NEG / 2:
        return [], -math.inf
    return [int(CANDIDATES[b]) for b in best], float(score)


def build_bigrams(plains: list[str], lag: int = 1) -> np.ndarray:
    """Table [position, octet à i-lag, octet] de log P(caractère | contexte, position dans la cellule).
    lag=1 : caractère précédent ; lag=10 : même position dans la cellule précédente."""
    counts = np.zeros((CELL, 256, 256))
    for p in plains:
        arr = np.frombuffer(p.encode("ascii"), dtype=np.uint8)
        idx = np.arange(lag, len(arr))
        np.add.at(counts, (idx % CELL, arr[:-lag], arr[lag:]), 1)
    alphabet = np.frombuffer(B64.encode(), dtype=np.uint8)
    table = np.full((CELL, 256, 256), NEG)
    for k in range(CELL):
        for a in alphabet:
            row = counts[k, a, alphabet]
            table[k, a, alphabet] = np.log((row + 0.1) / (row.sum() + 0.1 * len(alphabet)))
    return table


def refine(cipher: np.ndarray, rk: list[int], models, rounds: int = 6) -> tuple[list[int], float, str]:
    """Ascension par coordonnées : réévalue chaque octet de clé avec le contexte des voisins
    (models = [(lag, table), ...], contexte avant et après pour chaque lag)."""
    n, L = len(cipher), len(rk)
    key = np.array(rk, dtype=np.uint8)
    plain = cipher ^ key[np.arange(n) % L]
    margins = np.zeros(L)
    for _ in range(rounds):
        changed = 0
        for t in range(L):
            idx = np.arange(t, n, L)
            cand = cipher[idx][None, :] ^ CANDIDATES[:, None]  # (candidats, k)
            score = np.zeros(cand.shape)
            for lag, table in models:
                ok = idx >= lag
                prev = plain[np.maximum(idx - lag, 0)]
                score += np.where(ok[None, :], table[(idx % CELL)[None, :], prev[None, :], cand], 0.0)
                ok = idx < n - lag
                nxt = np.minimum(idx + lag, n - 1)
                score += np.where(ok[None, :], table[(nxt % CELL)[None, :], cand, plain[nxt][None, :]], 0.0)
            totals = score.sum(axis=1)
            order = np.argsort(totals)
            margins[t] = totals[order[-1]] - totals[order[-2]]
            best = int(CANDIDATES[order[-1]])
            if best != key[t]:
                key[t] = best
                plain[idx] = cipher[idx] ^ best
                changed += 1
        if not changed:
            break
    return [int(b) for b in key], float(margins.min()), plain.tobytes().decode("latin-1")


def chain_refine(cipher: np.ndarray, rk: list[int], models, passes: int = 3) -> list[int]:
    """Cas L % 10 == 0 : les octets de clé d'une même position de cellule k (t = k, k+10, ...) forment un
    cycle couplé par le modèle lag-10. On résout chaque cycle exactement (Viterbi, nœud 0 fixé), les
    autres positions restant fixées pour les termes lag-1."""
    n, L = len(cipher), len(rk)
    lag1 = dict(models)[1]
    lag10 = dict(models)[CELL]
    key = np.array(rk, dtype=np.uint8)
    C = CANDIDATES
    nc = len(C)
    for _ in range(passes):
        plain = cipher ^ key[np.arange(n) % L]
        for k in range(CELL):
            nodes = list(range(k, L, CELL))
            m = len(nodes)
            unary = np.zeros((m, nc))
            pair = np.zeros((m, nc, nc))  # pair[j][a, b] : nœud j valeur a -> nœud j+1 valeur b
            for j, t in enumerate(nodes):
                idx = np.arange(t, n, L)
                cand = cipher[idx][None, :] ^ C[:, None]
                ok = idx >= 1
                prev = plain[np.maximum(idx - 1, 0)]
                unary[j] += np.where(ok[None, :], lag1[(idx % CELL)[None, :], prev[None, :], cand], 0).sum(1)
                ok = idx < n - 1
                nxt = np.minimum(idx + 1, n - 1)
                unary[j] += np.where(ok[None, :], lag1[(nxt % CELL)[None, :], cand, plain[nxt][None, :]], 0).sum(1)
                nidx = idx + CELL
                nidx = nidx[nidx < n]
                if len(nidx):
                    a = cipher[nidx - CELL][:, None] ^ C[None, :]   # (s, nc) valeurs au nœud j
                    b = cipher[nidx][:, None] ^ C[None, :]          # (s, nc) valeurs au nœud j+1
                    pos = (nidx % CELL)[:, None, None]
                    pair[j] = lag10[pos, a[:, :, None], b[:, None, :]].sum(0)
            best_total, best_assign = -math.inf, None
            for v0 in range(nc):
                score = np.full(nc, -math.inf)
                score[v0] = unary[0][v0]
                back = []
                for j in range(1, m):
                    tot = score[:, None] + pair[j - 1]
                    arg = tot.argmax(0)
                    back.append(arg)
                    score = tot[arg, np.arange(nc)] + unary[j]
                final = score + pair[m - 1][:, v0]
                last = int(final.argmax())
                if final[last] > best_total:
                    assign = [last]
                    for arg in reversed(back):
                        assign.append(int(arg[assign[-1]]))
                    best_total, best_assign = final[last], assign[::-1]
            for j, t in enumerate(nodes):
                key[t] = C[best_assign[j]]
            plain = cipher ^ key[np.arange(n) % L]
    return [int(b) for b in key]


def key_from_rotated(rk: list[int]) -> str:
    L = len(rk)
    off = (sum(b % 16 for b in rk) % 16) * 2
    key = [0] * L
    for t in range(L):
        key[(t + off) % L] = rk[t]
    return "".join(map(chr, key))


def encode_key(key: str) -> str:
    """Format de la colonne maps.key : hex de la clé où '%' et '+' sont échappés (comme StarLoco)."""
    escaped = key.replace("%", "%25").replace("+", "%2B")
    return "".join(f"{ord(c):02x}" for c in escaped)


def recover(cipher_hex: str, stats, bigrams) -> tuple[str, float] | None:
    """Retourne (clé, marge de confiance) ; marge -1 si le déchiffrement réel est incohérent."""
    cipher = np.frombuffer(bytes.fromhex(cipher_hex), dtype=np.uint8)
    # Une longueur multiple de 10 aligne chaque octet de clé sur une position de cellule fixe, ce qui
    # sur-ajuste le modèle par position : on garde donc le meilleur candidat de chaque famille
    # (L % 10 == 0 et L % 10 != 0) et on départage par la marge après affinage contextuel.
    best: dict[bool, tuple[list[int], float]] = {}
    for L in range(KEY_MIN, KEY_MAX + 1):
        if len(cipher) < 2 * L:
            break
        rk, score = best_rotated_key(cipher, L, stats)
        if not rk:
            continue
        fam = L % CELL == 0
        per_char = score / len(cipher)
        if fam not in best or per_char > best[fam][1] + 0.02:
            best[fam] = (rk, per_char)
    results = []
    for rk0, _ in best.values():
        if len(rk0) % CELL == 0:
            rk0 = chain_refine(cipher, rk0, bigrams)
        rk, margin, plain_r = refine(cipher, rk0, bigrams)
        key = key_from_rotated(rk)
        try:
            consistent = conv.decrypt_map_data(cipher_hex, encode_key(key)) == plain_r
        except (ValueError, UnicodeDecodeError):
            consistent = False
        results.append((margin if consistent else -1.0, key))
    if not results:
        return None
    margin, key = max(results, key=lambda r: (r[0], -len(r[1])))
    return key, margin


def merge_rows(lines: list[str], rows: list[tuple]) -> list[tuple]:
    """Lignes du CSV (sans l'en-tête) mises à jour par `rows`, triées par carte ; une carte sans nouvelle clé garde la sienne."""
    merged = {int(line.split(",")[0]): tuple(line.split(",")) for line in lines if line.strip()}
    merged.update({row[0]: row for row in rows})
    return [merged[mid] for mid in sorted(merged)]


def main() -> int:
    if "--self-check" in sys.argv:
        new = (3, "d", "new", "9")
        assert merge_rows(["10,d,a,1", "3,d,old,2", ""], [new]) == [new, ("10", "d", "a", "1")]
        assert merge_rows(["3,d,old,2"], []) == [("3", "d", "old", "2")]
        print("OK : fusion de --only")
        return 0
    client = conv.load_client_maps()
    if client is None:
        print("ERREUR: client absent", file=sys.stderr)
        return 1
    game = conv.load_dump(conv.GAME_SQL, {"maps"})
    known, unknown = [], []
    for r in sorted(game["maps"], key=lambda x: x[0]):
        mid, key = r[0], r[5]
        if mid not in client:
            continue
        data = conv.swf_map_data(client[mid][1])
        if not data or not re.fullmatch(r"[0-9a-fA-F]+", data):
            continue
        try:
            plain = conv.decrypt_map_data(data, key) if key else None
        except (ValueError, IndexError, ZeroDivisionError, UnicodeDecodeError):
            plain = None
        ok = plain and len(plain) % 10 == 0 and all(ch in conv.B64_INDEX for ch in plain) and not all(
            ch in "0123456789abcdefABCDEF" for ch in plain)
        (known if ok else unknown).append((mid, data, plain if ok else None))

    if "--benchmark" in sys.argv:
        n = int(sys.argv[sys.argv.index("--benchmark") + 1])
        train, test = known[n:], known[:n]
        stats = build_stats([p for _, _, p in train])
        bigrams = [(1, build_bigrams([p for _, _, p in train], 1)), (CELL, build_bigrams([p for _, _, p in train], CELL))]
        exact = 0
        scores = []
        for mid, data, plain in test:
            res = recover(data, stats, bigrams)
            if res is None:
                print(mid, "échec")
                continue
            key, sc = res
            got = conv.decrypt_map_data(data, encode_key(key))
            diff = sum(1 for a, b in zip(got, plain) if a != b)
            exact += got == plain
            scores.append((sc, got == plain))
            if got != plain:
                print(f"{mid}: {diff} caractères faux sur {len(plain)} (marge min {sc:.2f})")
        print(f"exact {exact}/{len(test)}")
        ok_m = sorted(m for m, e in scores if e)
        ko_m = sorted(m for m, e in scores if not e)
        print("marges min des clés exactes : p1=%.2f p5=%.2f médiane=%.2f" % (
            ok_m[len(ok_m) // 100], ok_m[len(ok_m) // 20], ok_m[len(ok_m) // 2]))
        print("marges min des clés fausses :", [round(m, 2) for m in ko_m])
        for th in (0, 10, 20, 30, 50):
            print(f"  seuil {th}: exactes acceptées {sum(m >= th for m in ok_m)}/{len(ok_m)}, "
                  f"fausses acceptées {sum(m >= th for m in ko_m)}/{len(ko_m)}")
        return 0

    stats = build_stats([p for _, _, p in known])
    bigrams = [(1, build_bigrams([p for _, _, p in known], 1)), (CELL, build_bigrams([p for _, _, p in known], CELL))]
    rows = []
    only = set()
    if "--only" in sys.argv:
        only = {int(x) for x in sys.argv[sys.argv.index("--only") + 1].split(",")}
    for mid, data, _ in unknown:
        if only and mid not in only:
            continue
        res = recover(data, stats, bigrams)
        if res is None:
            print(mid, "échec")
            continue
        key, sc = res
        plain = conv.decrypt_map_data(data, encode_key(key))
        valid = len(plain) % 10 == 0 and all(ch in conv.B64_INDEX for ch in plain) and sc >= MIN_MARGIN
        print(f"{mid}: L={len(key)} marge={sc:.2f} {'ACCEPTÉE' if valid else 'rejetée'}", flush=True)
        if valid:
            rows.append((mid, client[mid][0], encode_key(key), f"{sc:.4f}"))
    print(f"{len(rows)}/{len(only or unknown)} clés trouvées")
    if only and OUT.exists():
        rows = merge_rows(OUT.read_text(encoding="utf-8").splitlines()[1:], rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write("map_id,client_date,key,score\n")
        for row in rows:
            fh.write(",".join(map(str, row)) + "\n")
    print(f"{len(rows)} clés écrites dans {OUT.relative_to(conv.ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
