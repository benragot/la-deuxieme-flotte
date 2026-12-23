import Cocoa
// Test GitHub (en-ligne.yml), Mac : écrit le coin haut gauche du jeu (556 px de haut), puis joue les gestes lus sur l'entrée (test-launcher.py visee)
let windows = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as! [[String: Any]]
let window = windows.first { ($0["kCGWindowOwnerName"] as? String ?? "").contains("Flash") && ($0["kCGWindowLayer"] as! Int) == 0 }!
let box = window["kCGWindowBounds"] as! [String: Double]
NSRunningApplication(processIdentifier: window["kCGWindowOwnerPID"] as! Int32)?.activate(options: [.activateIgnoringOtherApps]); usleep(300000)
print(box["X"]!, box["Y"]! + box["Height"]! - 556); fflush(stdout)
let keys: [String: CGKeyCode] = ["a": 0, "b": 11, "c": 8, "d": 2, "e": 14, "f": 3, "q": 12, "t": 17, "shift": 56]
var point = CGPoint.zero, held = false, shift = false
func mouse(_ type: CGEventType, _ button: CGMouseButton) {
    let event = CGEvent(mouseEventSource: nil, mouseType: type, mouseCursorPosition: point, mouseButton: button)!
    if shift { event.flags = .maskShift }
    event.post(tap: .cghidEventTap)
}
while let line = readLine() {
    let args = line.split(separator: " ").map(String.init), right = args[1] == "3"
    switch args[0] {
    case "move": point = CGPoint(x: Double(args[1])!, y: Double(args[2])!); mouse(held ? .leftMouseDragged : .mouseMoved, .left)
    case "down": held = !right; mouse(right ? .rightMouseDown : .leftMouseDown, right ? .right : .left)
    case "up": held = false; mouse(right ? .rightMouseUp : .leftMouseUp, right ? .right : .left)
    default:
        if args[1] == "shift" { shift = args[0] == "keydown" }
        CGEvent(keyboardEventSource: nil, virtualKey: keys[args[1]]!, keyDown: args[0] == "keydown")!.post(tap: .cghidEventTap)
    }
    print("ok"); fflush(stdout)
}
