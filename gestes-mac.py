import subprocess, sys, time
import Quartz
app, swf = sys.argv[1], sys.argv[2]
subprocess.run(["open", "-n", "-a", app, swf]); time.sleep(6)
wins = [w for w in Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionOnScreenOnly, 0) if "Flash" in str(w.get("kCGWindowOwnerName"))]
b = max(wins, key=lambda w: w["kCGWindowBounds"]["Width"])["kCGWindowBounds"]; print("fenetre", dict(b), flush=True)
x0, y0 = b["X"], b["Y"] + b["Height"] - 556   # zone du film en bas de la fenêtre (barre de titre en haut)
def clic(x, y, down, up, button):
    p = (x0 + x, y0 + y)
    for t in (Quartz.kCGEventMouseMoved, down, up):
        e = Quartz.CGEventCreateMouseEvent(None, t, p, button); Quartz.CGEventPost(Quartz.kCGHIDEventTap, e); time.sleep(0.15)
    time.sleep(1)
clic(300, 200, Quartz.kCGEventLeftMouseDown, Quartz.kCGEventLeftMouseUp, Quartz.kCGMouseButtonLeft)
clic(400, 300, Quartz.kCGEventRightMouseDown, Quartz.kCGEventRightMouseUp, Quartz.kCGMouseButtonRight)
for k in (0, 11):   # a, b
    for down in (True, False):
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, Quartz.CGEventCreateKeyboardEvent(None, k, down)); time.sleep(0.1)
subprocess.run(["screencapture", "-x", "ecran-mac.png"])
time.sleep(4); subprocess.run(["pkill", "-x", "Flash Player"])
