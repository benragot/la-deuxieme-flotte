import Cocoa
// Test GitHub (en-ligne.yml), Mac : clic <x> <y> droit|gauche|touche dans la fenêtre du lecteur, depuis le coin haut gauche du jeu (556 px de haut)
let args = CommandLine.arguments
let windows = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as! [[String: Any]]
let window = windows.first { ($0["kCGWindowOwnerName"] as? String ?? "").contains("Flash") && ($0["kCGWindowLayer"] as! Int) == 0 }!
let box = window["kCGWindowBounds"] as! [String: Double]
NSRunningApplication(processIdentifier: window["kCGWindowOwnerPID"] as! Int32)?.activate(options: [.activateIgnoringOtherApps]); usleep(200000)
let point = CGPoint(x: box["X"]! + Double(args[1])!, y: box["Y"]! + box["Height"]! - 556 + Double(args[2])!)
func post(_ type: CGEventType, _ button: CGMouseButton) {
    CGEvent(mouseEventSource: nil, mouseType: type, mouseCursorPosition: point, mouseButton: button)!.post(tap: .cghidEventTap); usleep(100000)
}
post(.mouseMoved, .left); usleep(500000)
switch args[3] {
case "droit": post(.rightMouseDown, .right); post(.rightMouseUp, .right)
case "gauche": post(.leftMouseDown, .left); post(.leftMouseUp, .left)
default: for down in [true, false] { CGEvent(keyboardEventSource: nil, virtualKey: 0, keyDown: down)!.post(tap: .cghidEventTap); usleep(100000) }   // A
}
