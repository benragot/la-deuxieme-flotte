"""Test des lanceurs du client (GitHub Actions seulement, .github/workflows/en-ligne.yml).
  test-launcher.py swf <fichier>      faux client : un SWF qui ouvre une connexion vers 127.0.0.1:4444, comme le vrai
  test-launcher.py attend oui|non     la connexion doit arriver (40 s au plus) / ne doit pas arriver (10 s)
"""
import socket
import struct
import sys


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
