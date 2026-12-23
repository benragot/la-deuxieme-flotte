#!/usr/bin/env python3
"""Fabrique jeu.swf : un lanceur AS3 de quelques centaines d'octets qui charge le jeu (loader.swf, AS2) et capte le clic droit.

Le menu du lecteur Flash (clic droit) ne peut pas être supprimé en AS2. En AS3 (Flash Player 11.2+), écouter l'événement
« rightClick » sur la scène le supprime. Ce lanceur l'écoute, puis prévient le jeu par LocalConnection « _lddf_rc » (méthode
« rc ») ; le mod 27-self-cast.as regarde alors ce qui est sous la souris. Le nom de la LocalConnection est tiré au hasard
(« _lddf_rc0.123… ») et passé au jeu dans l'adresse (loader.swf?rc=…, variable _root.rc) : deux fenêtres ouvertes ne se
volent pas leurs clics. Un clic droit sur un bouton AS2 n'arrive jamais ici et ouvre le menu, sauf si le jeu est rendu insensible à la
souris (Loader.mouseChildren) : le jeu le demande par « <nom>m », méthode « souris », tant que la souris est sur une case de sort. Le jeu n'utilise son adresse que pour en déduire son dossier.
Le compilateur AS3 d'Adobe n'étant pas disponible, le bytecode (ABC) est écrit ici directement.

  python3 -I scripts/patch-client-rightclick.py <loader.swf> <jeu.swf>    dimensions, cadence et fond copiés de loader.swf
"""
import struct
import sys
import zlib


def u30(n):
    out = b""
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out += bytes([b | 0x80])
        else:
            return out + bytes([b])


def s(text):
    data = text.encode()
    return u30(len(data)) + data


class Pool:
    """Constantes de l'ABC : index 0 réservé partout."""
    def __init__(self):
        self.strings, self.namespaces, self.multinames = [], [], []

    def string(self, text):
        if text not in self.strings:
            self.strings.append(text)
        return self.strings.index(text) + 1

    def ns(self, kind, name):
        key = (kind, self.string(name))
        if key not in self.namespaces:
            self.namespaces.append(key)
        return self.namespaces.index(key) + 1

    def qname(self, package, name):
        key = (0x07, self.ns(0x16, package), self.string(name))   # QName, espace de noms public du paquet
        if key not in self.multinames:
            self.multinames.append(key)
        return self.multinames.index(key) + 1

    def encode(self):
        out = u30(0) + u30(0) + u30(0)   # int, uint, double
        out += u30(len(self.strings) + 1) + b"".join(s(t) for t in self.strings)
        out += u30(len(self.namespaces) + 1) + b"".join(bytes([k]) + u30(n) for k, n in self.namespaces)
        out += u30(0)                    # ns_set
        out += u30(len(self.multinames) + 1) + b"".join(bytes([k]) + u30(a) + u30(b) for k, a, b in self.multinames)
        return out


def abc():
    p = Pool()
    Q = p.qname
    flash = {"Sprite": "flash.display", "Loader": "flash.display", "URLRequest": "flash.net", "LocalConnection": "flash.net",
             "Object": "", "Math": "", "EventDispatcher": "flash.events", "DisplayObject": "flash.display",
             "InteractiveObject": "flash.display", "DisplayObjectContainer": "flash.display"}
    cls = {k: Q(v, k) for k, v in flash.items()}
    main, on_rc = Q("", "LddfMain"), Q("", "onRightClick")
    prop = {k: Q("", k) for k in ("stage", "addEventListener", "addChild", "load", "send", "random", "rcName", "loader", "mouseChildren", "receiver", "client",
                                "connect", "souris")}
    rc_event, url, lc_name = p.string("rightClick"), p.string("loader.swf?rc="), p.string("_lddf_rc")
    rc_method = p.string("rc")

    def op(code, *args):
        return bytes([code]) + b"".join(u30(a) for a in args)

    getlocal0, getlocal1, pushscope, returnvoid, popscope = b"\xd0", b"\xd1", b"\x30", b"\x47", b"\x1d"
    # Méthodes : 0 initialisation du script, 1 constructeur de classe, 2 constructeur d'instance, 3 onRightClick(event), 4 souris(active)
    methods = [(0, b""), (0, b""), (0, b""), (1, b""), (1, b"")]
    bodies = []
    script = (getlocal0 + pushscope + op(0x65, 0)            # getscopeobject 0
              + b"".join(op(0x60, cls[c]) + pushscope for c in ("Object", "EventDispatcher", "DisplayObject",
                                                              "InteractiveObject", "DisplayObjectContainer", "Sprite"))
              + op(0x60, cls["Sprite"]) + op(0x58, 0)        # getlex Sprite ; newclass 0
              + popscope * 6 + op(0x68, main) + returnvoid)  # initproperty LddfMain
    bodies.append((0, 3, 1, 1, 8, script))
    bodies.append((1, 1, 1, 8, 9, getlocal0 + pushscope + returnvoid))
    ctor = (getlocal0 + pushscope + getlocal0 + op(0x49, 0)                       # super()
            + getlocal0 + op(0x2c, lc_name) + op(0x60, cls["Math"]) + op(0x46, prop["random"], 0) + b"\xa0"
            + op(0x61, prop["rcName"])                                            # rcName = "_lddf_rc" + Math.random()
            + getlocal0 + op(0x66, prop["stage"]) + op(0x2c, rc_event)            # stage.addEventListener("rightClick", onRightClick)
            + getlocal0 + op(0x66, on_rc) + op(0x4f, prop["addEventListener"], 2)
            + op(0x5d, cls["Loader"]) + op(0x4a, cls["Loader"], 0) + b"\xd5"      # var l = new Loader()
            + getlocal0 + getlocal1 + op(0x4f, prop["addChild"], 1)               # addChild(l)
            + getlocal0 + getlocal1 + op(0x61, prop["loader"])                    # loader = l
            + getlocal0 + op(0x5d, cls["LocalConnection"]) + op(0x4a, cls["LocalConnection"], 0) + op(0x61, prop["receiver"])
            + getlocal0 + op(0x66, prop["receiver"]) + getlocal0 + op(0x61, prop["client"])   # receiver.client = this
            + getlocal0 + op(0x66, prop["receiver"]) + getlocal0 + op(0x66, prop["rcName"]) + op(0x2c, p.string("m")) + b"\xa0"
            + op(0x4f, prop["connect"], 1)                                        # receiver.connect(rcName + "m")
            + getlocal1 + op(0x5d, cls["URLRequest"]) + op(0x2c, url) + getlocal0 + op(0x66, prop["rcName"]) + b"\xa0"
            + op(0x4a, cls["URLRequest"], 1) + op(0x4f, prop["load"], 1) + returnvoid)   # l.load(new URLRequest("loader.swf?rc=" + rcName))
    bodies.append((2, 4, 2, 9, 10, ctor))
    handler = (getlocal0 + pushscope + op(0x5d, cls["LocalConnection"]) + op(0x4a, cls["LocalConnection"], 0)
               + getlocal0 + op(0x66, prop["rcName"]) + op(0x2c, rc_method) + op(0x4f, prop["send"], 2) + returnvoid)
    bodies.append((3, 3, 2, 9, 10, handler))
    bodies.append((4, 2, 2, 9, 10, getlocal0 + pushscope + getlocal0 + op(0x66, prop["loader"]) + getlocal1
                   + op(0x61, prop["mouseChildren"]) + returnvoid))              # loader.mouseChildren = active

    out = struct.pack("<HH", 16, 46) + p.encode()
    out += u30(len(methods)) + b"".join(u30(n) + u30(0) + u30(0) * n + u30(0) + b"\0" for n, _ in methods)
    out += u30(0)   # métadonnées
    out += u30(1)   # une classe : LddfMain extends Sprite, méthodes onRightClick et souris
    out += u30(main) + u30(cls["Sprite"]) + b"\x00" + u30(0) + u30(2) + u30(2) + u30(on_rc) + b"\x01" + u30(0) + u30(3)
    out += u30(prop["souris"]) + b"\x01" + u30(0) + u30(4)
    out += u30(1) + u30(0)                                      # class_info : cinit, pas de trait
    out += u30(1) + u30(0) + u30(1) + u30(main) + b"\x04" + u30(1) + u30(0)   # script : trait classe LddfMain
    out += u30(len(bodies))
    for m, stack, local, init, maxs, code in bodies:
        out += u30(m) + u30(stack) + u30(local) + u30(init) + u30(maxs) + u30(len(code)) + code + u30(0) + u30(0)
    return out


def tag(code, data):
    if len(data) < 0x3F:
        return struct.pack("<H", code << 6 | len(data)) + data
    return struct.pack("<HI", code << 6 | 0x3F, len(data)) + data


def header_of(path):
    """Rectangle, cadence et couleur de fond d'un SWF (compressé ou non)."""
    raw = open(path, "rb").read()
    body = zlib.decompress(raw[8:]) if raw[:3] == b"CWS" else raw[8:]
    nbits = body[0] >> 3
    rect_len = (5 + 4 * nbits + 7) // 8
    pos, background = rect_len + 4, b"\0\0\0"
    while pos < len(body):
        code_len = struct.unpack_from("<H", body, pos)[0]
        code, length, pos = code_len >> 6, code_len & 0x3F, pos + 2
        if length == 0x3F:
            length, pos = struct.unpack_from("<I", body, pos)[0], pos + 4
        if code == 9:
            background = body[pos:pos + 3]
            break
        if code in (0, 1):
            break
        pos += length
    return body[:rect_len + 4], background


def build(header, background):
    tags = (tag(69, struct.pack("<I", 0x08))                     # FileAttributes : AS3
            + tag(9, background)
            + tag(82, struct.pack("<I", 1) + b"\0" + abc())     # DoABC
            + tag(76, struct.pack("<H", 1) + struct.pack("<H", 0) + b"LddfMain\0")   # classe du document
            + tag(1, b"") + tag(0, b""))
    body = header + tags
    return b"FWS" + bytes([15]) + struct.pack("<I", 8 + len(body)) + body


if __name__ == "__main__":
    open(sys.argv[2], "wb").write(build(*header_of(sys.argv[1])))
