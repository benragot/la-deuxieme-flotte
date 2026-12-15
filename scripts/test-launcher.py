"""Test des lanceurs du client (GitHub Actions seulement, .github/workflows/en-ligne.yml).
  test-launcher.py swf <fichier>      faux client : un SWF qui ouvre une connexion vers 127.0.0.1:4444, comme le vrai
  test-launcher.py swf-clic <fichier>  faux client qui ouvre cette connexion à chaque clic droit capté par jeu.swf (LocalConnection)
  test-launcher.py sonde-swf          recompile scripts/test-data/sonde.swf (ffdec du dossier du projet)
  test-launcher.py journal <s>        affiche pendant <s> secondes les messages de la sonde
  test-launcher.py attend oui|non     la connexion doit arriver (40 s au plus) / ne doit pas arriver (10 s)
"""
import socket
import struct
import sys


def push(*values):
    data = b"".join(b"\x07" + struct.pack("<i", v) if isinstance(v, int) else b"\0" + v.encode() + b"\0" for v in values)
    return b"\x96" + struct.pack("<H", len(data)) + data


def swf(path, code):
    rect = int("01110" + "0" * 14 + f"{8000:014b}" + "0" * 14 + f"{8000:014b}" + "000", 2).to_bytes(8, "big")   # 400 x 400 px
    tags = struct.pack("<HI", 12 << 6 | 63, len(code)) + code + struct.pack("<H", 1 << 6) + b"\0\0"
    rest = rect + struct.pack("<HH", 20 << 8, 1) + tags
    open(path, "wb").write(b"FWS\x08" + struct.pack("<I", 8 + len(rest)) + rest)


CONNECT = push("s", 0, "XMLSocket") + b"\x40\x1d" + push(4444, "127.0.0.1", 2, "s") + b"\x1c" + push("connect") + b"\x52\x17"
if sys.argv[1] == "sonde-swf":
    import os
    from pathlib import Path
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import importlib.util
    spec = importlib.util.spec_from_file_location("mods", os.path.join(sys.path[0], "patch-client-mods.py"))
    mods = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mods)
    data = Path(sys.path[0]) / "test-data"
    main = Path(sys.path[0]).parent.parent.parent.parent if ".claude" in sys.path[0] else Path(sys.path[0]).parent
    jar = os.environ.get("FFDEC_JAR", str(main / "tools" / "ffdec" / "ffdec-cli.jar"))
    java = os.environ.get("JAVA", "/opt/homebrew/opt/openjdk@17/bin/java")
    code = mods.compile_as2((data / "sonde.as").read_text(encoding="utf-8"), jar, java, Path("/tmp") / "sonde", "sonde", b"_lddf_rc")
    bits = "01111" + "0" * 15 + f"{742 * 20:015b}" + "0" * 15 + f"{556 * 20:015b}"
    bits += "0" * (-len(bits) % 8)
    rect = int(bits, 2).to_bytes(len(bits) // 8, "big")
    tags = struct.pack("<HI", 69 << 6 | 4, 0)[:2] + struct.pack("<I", 0)        # FileAttributes 0, comme loader.swf
    tags += struct.pack("<H", 9 << 6 | 3) + b"\xff\xff\xff"
    tags += struct.pack("<HI", 12 << 6 | 63, len(code)) + code + struct.pack("<H", 1 << 6) + b"\0\0"
    rest = rect + struct.pack("<HH", 20 << 8, 1) + tags
    (data / "sonde.swf").write_bytes(b"FWS\x08" + struct.pack("<I", 8 + len(rest)) + rest)
elif sys.argv[1] == "journal":
    server = socket.create_server(("127.0.0.1", 4444))
    server.settimeout(float(sys.argv[2]))
    buffer = b""
    try:
        conn = server.accept()[0]
        conn.settimeout(float(sys.argv[2]))
        while True:
            chunk = conn.recv(4096)
            if not chunk:
                break
            buffer += chunk
    except OSError:
        pass
    for line in buffer.split(b"\0"):
        if line:
            print("SONDE", line.decode("utf-8", "replace"), flush=True)
elif sys.argv[1] == "swf-clic":
    # lc = new LocalConnection(); lc.rc = function () { <connexion> }; lc.connect("_lddf_rc");
    body = CONNECT
    function = b"\x9b" + struct.pack("<H", 5) + b"\0" + struct.pack("<HH", 0, len(body)) + body   # corps après l'en-tête
    swf(sys.argv[2], push("lc", 0, "LocalConnection") + b"\x40\x1d" + push("lc") + b"\x1c" + push("rc") + function + b"\x4f"
        + push("_lddf_rc", 1, "lc") + b"\x1c" + push("connect") + b"\x52\x17\0")
elif sys.argv[1] == "swf":
    # s = new XMLSocket(); s.connect("127.0.0.1", 4444);
    code = (push("s", 0, "XMLSocket") + b"\x40\x1d" + push(4444, "127.0.0.1", 2, "s") + b"\x1c" + push("connect") + b"\x52\x17\0")
    rect = int("01010" + "0" * 10 + f"{400:010b}" + "0" * 10 + f"{400:010b}" + "000", 2).to_bytes(6, "big")
    tags = struct.pack("<HI", 12 << 6 | 63, len(code)) + code + struct.pack("<H", 1 << 6) + b"\0\0"
    rest = rect + struct.pack("<HH", 20 << 8, 1) + tags
    open(sys.argv[2], "wb").write(b"FWS\x08" + struct.pack("<I", 8 + len(rest)) + rest)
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
