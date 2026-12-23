"""Test des lanceurs du client (GitHub Actions seulement, .github/workflows/en-ligne.yml).
  test-launcher.py swf <fichier>      faux client : un SWF qui ouvre une connexion vers 127.0.0.1:4444, comme le vrai
  test-launcher.py journal <s>        reçoit pendant <s> secondes les messages de scripts/test-data/sonde.swf et les affiche
  test-launcher.py sonde-swf          recompile sonde.swf, visee.swf (avec les réparations de 00-core.as) et icone.swf (FFDEC_JAR, JAVA : ffdec et Java 17)
  test-launcher.py visee <lecteur> <swf>   sonde visee.swf (28-cell-aim.as) avec de vrais clics (Linux, xdotool) : chaque clic doit lancer sur sa case
  test-launcher.py attend oui|non     la connexion doit arriver (40 s au plus) / ne doit pas arriver (10 s)
"""
import socket
import struct
import sys
import time
import zlib


def push(*values):
    data = b"".join(b"\x07" + struct.pack("<i", v) if isinstance(v, int) else b"\0" + v.encode() + b"\0" for v in values)
    return b"\x96" + struct.pack("<H", len(data)) + data


if sys.argv[1] == "swf":
    # s = new XMLSocket(); s.connect("127.0.0.1", 4444);
    code = (push("s", 0, "XMLSocket") + b"\x40\x1d" + push(4444, "127.0.0.1", 2, "s") + b"\x1c" + push("connect") + b"\x52\x17\0")
    rect = int("01010" + "0" * 10 + f"{400:010b}" + "0" * 10 + f"{400:010b}" + "000", 2).to_bytes(6, "big")
    tags = struct.pack("<HI", 12 << 6 | 63, len(code)) + code + struct.pack("<H", 1 << 6) + b"\0\0"
    rest = rect + struct.pack("<HH", 20 << 8, 1) + tags
    open(sys.argv[2], "wb").write(b"FWS\x08" + struct.pack("<I", 8 + len(rest)) + rest)
elif sys.argv[1] == "journal":
    server = socket.create_server(("127.0.0.1", 4444))
    server.settimeout(float(sys.argv[2]))
    end = time.monotonic() + float(sys.argv[2])
    buffer = b""
    try:
        conn = server.accept()[0]
        conn.settimeout(float(sys.argv[2]))
        while time.monotonic() < end and (chunk := conn.recv(4096)):   # sur Mac, la sonde ne se ferme pas toujours
            buffer += chunk
    except OSError:
        pass
    for line in filter(None, buffer.split(b"\0")):
        print("SONDE", line.decode("utf-8", "replace"), flush=True)
elif sys.argv[1] == "visee":
    import re
    import subprocess
    import threading
    server = socket.create_server(("127.0.0.1", 4444))
    player = subprocess.Popen(sys.argv[2:])
    conn, log = server.accept()[0], bytearray()

    def read():
        while chunk := conn.recv(4096):
            log.extend(chunk)
    threading.Thread(target=read, daemon=True).start()

    def lines():
        return log.decode().split("\0")[:-1]

    def xdo(*args):
        return subprocess.run(["xdotool", *map(str, args)], check=True, capture_output=True, text=True).stdout
    while "PRET" not in lines():
        time.sleep(0.2)
    window = xdo("search", "--pid", player.pid).split()[-1]
    subprocess.run(["xdotool", "windowfocus", window], stderr=subprocess.DEVNULL)
    x0, y0, height = (int(re.search(rf"{k}=(-?\d+)", xdo("getwindowgeometry", "--shell", window))[1]) for k in ("X", "Y", "HEIGHT"))
    y0 += height - 556                                     # sous la barre de menus
    errors = []

    def click(what, key, num, dx=0, dy=0, still=False, expected=None):
        """touche de visée, souris au point (dx, dy) de la case, clic avec un petit mouvement ; still : souris immobile depuis le clic d'avant"""
        x, y = x0 + 80 + num % 11 * 53 + num // 11 % 2 * 26 + dx, y0 + 180 + num // 11 * 13.5 + dy
        start = len(lines())
        if key:
            xdo("key", key, "sleep", 0.1)
        if not still:
            xdo("mousemove", int(x) + 2, int(y), "sleep", 0.08, "mousemove", int(x), int(y), "sleep", 0.08)
        xdo("mousedown", 1, "sleep", 0.05, *([] if still else ["mousemove", int(x) + 1, int(y), "sleep", 0.03]), "mouseup", 1, "sleep", 0.12)
        got = [t for t in lines()[start:] if not t.startswith("CLIC")]
        expected = expected or f"LANCE {3 if key == 'c' else 2} {num}"
        if got != [expected]:
            errors.append(what)
        print("ok   " if got == [expected] else "ÉCHEC", f"{what} : attendu {expected}, reçu {got}", flush=True)
    corners = {"centre": (0, 0), "gauche": (-20, 0), "droite": (20, 0), "haut": (0, -9), "bas": (0, 9)}
    for key, action in (("a", "sort"), ("c", "corps à corps")):
        for who, num in (("petit monstre", 49), ("gros monstre", 125), ("soi-même", 45), ("allié", 130), ("case derrière le gros monstre", 81), ("case vide", 90)):
            for corner, (dx, dy) in corners.items():
                click(f"{action}, {who}, {corner}", key, num, dx, dy)
    xdo("key", "b", "sleep", 0.1)
    click("monstre qui vient de bouger", "a", 51)
    click("case qu'il a quittée", "a", 49)
    xdo("key", "a", "key", "d", "sleep", 0.5)              # invocation posée pendant la visée
    click("invocation", None, 106, expected="LANCE 2 106")
    click("invocation, visée suivante", "a", 106)
    for i in range(3):
        click(f"lancer {i + 1} de suite, souris immobile", "a", 106, still=True)
    click("hors visée, corps du gros monstre", None, 81, expected="FICHE gros")
    click("hors visée, case vide", None, 90, expected="MARCHE 90")
    player.kill()
    print(f"{len(errors)} échec(s)")
    sys.exit(bool(errors))
elif sys.argv[1] == "sonde-swf":
    import importlib.util
    import os
    from pathlib import Path
    here = Path(__file__).resolve().parent
    sys.path.insert(0, str(here))
    spec = importlib.util.spec_from_file_location("mods", here / "patch-client-mods.py")
    mods = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mods)
    core = (here.parent / "mods/client/as2/00-core.as").read_text(encoding="utf-8")
    core = core[core.index("if (_level0 == undefined)"):core.index("if (_global.LDDF == undefined)")]
    aim = (here.parent / "mods/client/as2/28-cell-aim.as").read_text(encoding="utf-8")
    rect = bytes.fromhex("7800073f000015b800")       # 742 x 556 px, comme loader.swf
    for name in ("sonde", "visee"):
        code = mods.compile_as2((here / f"test-data/{name}.as").read_text(encoding="utf-8").replace("//NOYAU", core).replace("//MOD", aim),
                                os.environ["FFDEC_JAR"], os.environ.get("JAVA", "java"), Path("/tmp/sonde"), name, b"_root")
        tags = bytes.fromhex("4411000000004302ffffff")   # FileAttributes 0 (AS2), fond blanc
        tags += struct.pack("<HI", 12 << 6 | 63, len(code)) + code + struct.pack("<H", 1 << 6) + b"\0\0"
        rest = rect + struct.pack("<HH", 20 << 8, 1) + tags
        (here / f"test-data/{name}.swf").write_bytes(b"FWS\x08" + struct.pack("<I", 8 + len(rest)) + rest)

    def bits(*fields):
        text = "".join(format(value & (1 << size) - 1, f"0{size}b") for value, size in fields)
        return int(text + "0" * (-len(text) % 8), 2).to_bytes((len(text) + 7) // 8, "big")

    def tag(code, data):
        return struct.pack("<HI", code << 6 | 63, len(data)) + data
    x, y, side = -20 * 20, -10 * 20, 60 * 20             # twips
    edges = [(0, 1), (0b00101, 5), (16, 5), (x, 16), (y, 16), (1, 1)]
    for dx, dy in ((side, 0), (0, side), (-side, 0), (0, -side)):
        edges += [(0b11, 2), (14, 4), (1, 1), (dx, 16), (dy, 16)]
    square = struct.pack("<H", 1) + bits((16, 5), (x, 16), (x + side, 16), (y, 16), (y + side, 16)) + b"\1\0\xff\xe0\x20\0\x10" + bits(*edges, (0, 6))
    rest = (rect + struct.pack("<HH", 20 << 8, 1) + tag(99, bytes(3_000_000)) + tag(2, square) + tag(12, push("V", 1) + b"\x1d\0")
            + tag(26, b"\x06" + struct.pack("<HHB", 1, 1, 0)) + struct.pack("<HH", 1 << 6, 0))
    (here / "test-data/icone.swf").write_bytes(b"CWS\x06" + struct.pack("<I", 8 + len(rest)) + zlib.compress(rest, 9))
else:
    expected = sys.argv[2] == "oui"
    server = socket.create_server(("127.0.0.1", 4444))
    server.settimeout(40 if expected else 10)
    try:
        server.accept()
        connected = True
    except socket.timeout:
        connected = False
    print("connexion du client :", "reçue" if connected else "aucune")
    sys.exit(connected != expected)
