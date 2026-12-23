"""Test des lanceurs du client (GitHub Actions seulement, .github/workflows/en-ligne.yml).
  test-launcher.py swf <fichier>      faux client : un SWF qui ouvre une connexion vers 127.0.0.1:4444, comme le vrai
  test-launcher.py journal <s>        reçoit pendant <s> secondes les messages de scripts/test-data/sonde.swf et les affiche
  test-launcher.py sonde-swf          recompile sonde.swf, visee.swf (avec les réparations de 00-core.as) et icone.swf (FFDEC_JAR, JAVA : ffdec et Java 17)
  test-launcher.py visee avec|sans    sonde visee.swf (27-self-cast.as, 28-cell-aim.as), avec ou sans jeu.swf : vrais clics dans le lecteur lancé juste après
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
            *lines, buffer = (buffer + chunk).split(b"\0")
            for line in filter(None, lines):
                print("SONDE", line.decode("utf-8", "replace"), flush=True)
    except OSError:
        pass
elif sys.argv[1] == "visee":
    import ctypes
    import re
    import subprocess
    import threading
    launcher = sys.argv[2] == "avec"
    server = socket.create_server(("127.0.0.1", 4444))
    server.settimeout(30)
    conn, log = server.accept()[0], bytearray()
    conn.settimeout(None)

    def read():
        while chunk := conn.recv(4096):
            log.extend(chunk)
    threading.Thread(target=read, daemon=True).start()

    def lines():
        return log.decode().split("\0")[:-1]
    end = time.monotonic() + 30
    while "PRET" not in lines():
        assert time.monotonic() < end, "la sonde ne démarre pas"
        time.sleep(0.2)
    # send(geste, …) : move x y | down 1 | up 1 | keydown a | keyup a, bouton 3 = droit ; x0, y0 : coin du jeu, sous la barre de menus
    if sys.platform == "darwin":
        tool = subprocess.Popen(["./souris"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        x0, y0 = map(float, tool.stdout.readline().split())

        def send(*args):
            print(*args, file=tool.stdin, flush=True)
            tool.stdout.readline()
    elif sys.platform == "win32":
        user, found = ctypes.windll.user32, []
        user.SetProcessDPIAware()

        @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        def visit(handle, _):
            title = ctypes.create_unicode_buffer(99)
            user.GetWindowTextW(ctypes.c_void_p(handle), title, 99)
            if user.IsWindowVisible(ctypes.c_void_p(handle)) and "Flash Player" in title.value:
                found.append(ctypes.c_void_p(handle))
            return True
        user.EnumWindows(visit, None)
        point = (ctypes.c_long * 2)()
        user.SetForegroundWindow(found[0])
        user.ClientToScreen(found[0], point)
        x0, y0 = point

        def send(what, value, y=0):
            if what == "move":
                user.SetCursorPos(value, y)
                user.mouse_event(1, 0, 0, 0, 0)
            elif what in ("down", "up"):
                user.mouse_event({("down", 1): 2, ("up", 1): 4, ("down", 3): 8, ("up", 3): 16}[what, value], 0, 0, 0, 0)
            else:
                user.keybd_event(16 if value == "shift" else ord(value.upper()), 0, 2 * (what == "keyup"), 0)
    else:
        def send(what, *args):
            command = {"move": "mousemove", "down": "mousedown", "up": "mouseup"}.get(what, what)
            return subprocess.run(["xdotool", command, *map(str, args)], check=True, capture_output=True, text=True).stdout
        window = send("search", "--onlyvisible", "--name", ".").split()[-1]
        subprocess.run(["xdotool", "windowfocus", window], stderr=subprocess.DEVNULL)
        x0, y0, height = (int(re.search(rf"{k}=(-?\d+)", send("getwindowgeometry", "--shell", window))[1]) for k in ("X", "Y", "HEIGHT"))
        y0 += height - 556
    errors = []

    def move(place, dx=0, dy=0):
        """place : numéro d'une case de la carte, ou « s1 », « s2 » pour une case de sort"""
        x, y = (155 + 60 * int(place[1:]), 435) if isinstance(place, str) else (80 + place % 11 * 53 + place // 11 % 2 * 26, 180 + place // 11 * 13.5)
        send("move", int(x0 + 10 + 1.05 * x + dx), int(y0 + 1.05 * y + dy))

    def key(name):
        send("keydown", name)
        time.sleep(0.03)
        send("keyup", name)
        time.sleep(0.1)

    def check(what, start, expected):
        got = [t for t in lines()[start:] if not t.startswith("CLIC")]
        if got != expected:
            errors.append(what)
        print("ok   " if got == expected else "ÉCHEC", f"{what} : attendu {expected}, reçu {got}", flush=True)

    def click(what, aim, place, dx=0, dy=0, still=False, expected=None, button=1, pause=0.08):
        """touche de visée, souris au point (dx, dy) de la case, clic avec un petit mouvement ; still : souris immobile depuis le clic d'avant"""
        start = len(lines())
        if aim:
            key(aim)
        if not still:
            move(place, dx + 2, dy)
            time.sleep(pause)
            move(place, dx, dy)
            time.sleep(pause)
        send("down", button)
        time.sleep(0.05)
        if not still:
            move(place, dx + 1, dy)
            time.sleep(0.03)
        send("up", button)
        time.sleep(0.4 if isinstance(place, str) else 0.12)
        check(what, start, expected if isinstance(expected, list) else [expected or f"LANCE {3 if aim == 'c' else 2} {place}"])
    # Prêt : la fenêtre est devant et répond vite, trois fois de suite (machine lente au lancement)
    ready, end = 0, time.monotonic() + 40
    while ready < 3:
        assert time.monotonic() < end, "le clavier n'arrive pas au jeu"
        if not ready:
            move(5, 0, -120)                               # clic hors de la carte
            send("down", 1)
            send("up", 1)
            time.sleep(0.5)
        start = len(lines())
        key("q")
        ready = ready + 1 if any(t.startswith("BULLE") for t in lines()[start:]) else 0
    time.sleep(0.5)
    corners = {"centre": (0, 0), "gauche": (-20, 0), "droite": (20, 0), "haut": (0, -9), "bas": (0, 9)}
    for aim, action in (("a", "sort"), ("c", "corps à corps")):
        for who, num in (("petit monstre", 49), ("gros monstre", 125), ("soi-même", 45), ("allié", 130), ("case derrière le gros monstre", 81), ("case vide", 90)):
            for corner, (dx, dy) in corners.items():
                click(f"{action}, {who}, {corner}", aim, num, dx, dy)
    key("b")
    click("monstre qui vient de bouger", "a", 51)
    click("case qu'il a quittée", "a", 49)
    key("a")
    key("d")                                               # invocation posée pendant la visée
    time.sleep(0.5)
    click("invocation", None, 106)
    click("invocation, visée suivante", "a", 106)
    for i in range(3):
        click(f"lancer {i + 1} de suite, souris immobile", "a", 106, still=True)
    move(90)
    click("hors visée, corps du gros monstre", None, 81, expected="FICHE gros")
    click("hors visée, case vide", None, 90, expected="MARCHE 90")
    # Barre de sorts et visée ensemble. free : la visée est finie, les dessins des monstres reçoivent de nouveau les clics

    def free(what):
        click(f"{what}, puis corps du gros monstre", None, 81, expected="FICHE gros")
        click(f"{what}, puis case vide", None, 90, expected="MARCHE 90")
    for who, num in (("monstre", 51), ("case vide", 90)):
        for pause in (0.08, 0.04):   # sous 0,04 s, le clic peut se perdre : le jeu n'est pas encore rendu à la souris
            click("clic sur un sort", None, "s1", expected=[])
            click(f"sort de la barre sur {who}, {pause} s après la case", None, num, expected=f"LANCE 2 {num} boost", pause=pause)
    click("clic sur un sort", None, "s1", expected=[])
    click("clic sur un autre sort pendant la visée", None, "s2", expected=[])
    click("le second sort part", None, 51, expected="LANCE 2 51 feu")
    free("après un sort")
    send("keydown", "shift")
    click("Maj + clic sur un sort", None, "s1", expected="LANCE 2 45 boost")
    click("Maj + clic pendant une autre visée", "a", "s1", expected="LANCE 2 45 boost")
    send("keyup", "shift")
    free("après Maj + clic")
    start = len(lines())
    move("s2")
    time.sleep(0.4)
    key("q")
    move(90)
    time.sleep(0.4)
    key("q")
    check("bulle d'aide", start, ["BULLE feu", "BULLE "])
    start = len(lines())
    move("s1")
    time.sleep(0.4)
    send("down", 1)
    time.sleep(0.1)
    for dy in (-30, -60):
        move("s1", 0, dy)
        time.sleep(0.15)
    send("up", 1)
    time.sleep(0.4)
    check("sort glissé hors de sa case", start, ["GLISSE boost"])
    free("après le glisser")
    if launcher:
        click("clic droit sur un sort", None, "s1", button=3, expected=["clic droit (jeu.swf) : boost", "LANCE 2 45 boost"])
        free("après un clic droit")
        click("clic droit pendant une autre visée", "a", "s1", button=3, expected=["clic droit (jeu.swf) : boost", "LANCE 2 45 boost"])
        free("après un clic droit en visée")
        click("clic sur un sort", None, "s2", expected=[])
        click("clic droit sur un boost, l'autre sort en visée", None, "s1", button=3, expected=["clic droit (jeu.swf) : boost", "LANCE 2 45 boost"])
        free("après un clic droit, un sort en visée")
    click("clic sur un sort", None, "s1", expected=[])
    key("e")                                               # souris encore sur la case de sort
    if launcher:
        click("clic droit hors de son tour", None, "s1", button=3, expected=["clic droit (jeu.swf) : boost"])
    free("fin de tour en visée")
    key("t")
    click("sort suivant", None, "s1", expected=[])
    key("f")
    free("fin de combat en visée")
    key("t")
    if not launcher:
        click("clic droit sans jeu.swf : le menu s'ouvre, le sort part", None, "s1", button=3, expected=["clic droit (menu) : boost", "LANCE 2 45 boost"])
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
    mouse = "".join((here.parent / "mods/client/as2" / f).read_text(encoding="utf-8") for f in ("27-self-cast.as", "28-cell-aim.as"))
    rect = bytes.fromhex("7800073f000015b800")       # 742 x 556 px, comme loader.swf
    for name in ("sonde", "visee"):
        code = mods.compile_as2((here / f"test-data/{name}.as").read_text(encoding="utf-8").replace("//NOYAU", core).replace("//MOD", mouse),
                                os.environ["FFDEC_JAR"], os.environ.get("JAVA", "java"), Path("/tmp/sonde"), name, b"_root")
        tags = bytes.fromhex("4411000000004302ffffff")   # FileAttributes 0 (AS2), fond blanc
        tags += struct.pack("<HI", 12 << 6 | 63, len(code)) + code + struct.pack("<H", 1 << 6) + b"\0\0"
        rest = rect + struct.pack("<HH", (20 if name == "sonde" else 60) << 8, 1) + tags   # le client joue à 60 images par seconde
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
    rest = (rect + struct.pack("<HH", 20 << 8, 1) + tag(99, bytes(3_000_000)) + tag(2, square) + tag(12, push("V", 1) + b"\x1d" + push("gac") + push("GAC") + b"\x1c\x44\x1d\0")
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
