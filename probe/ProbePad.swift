import AppKit
// A small window whose state lands in a file: proof of what really arrived.
final class Pad: NSObject {
    let field = NSTextField(frame: NSRect(x: 20, y: 280, width: 400, height: 28))
    var saved = 0, deleted = 0
    @objc func save() { saved += 1; dump() }
    @objc func wipe() { deleted += 1; dump() }
    @objc func dump() { try? "text=\(field.stringValue) saved=\(saved) deleted=\(deleted)".write(toFile: "/tmp/pad.txt", atomically: true, encoding: .utf8) }
}
let app = NSApplication.shared
app.setActivationPolicy(.regular)
let pad = Pad()
let screen = NSScreen.main!.frame
let w = NSWindow(contentRect: NSRect(x: 100, y: screen.height - 500, width: 700, height: 360), styleMask: [.titled], backing: .buffered, defer: false)
w.title = "ProbePad"
pad.field.placeholderString = "Shopping list"
let save = NSButton(title: "Add line", target: pad, action: #selector(Pad.save))
save.frame = NSRect(x: 20, y: 220, width: 140, height: 32)
let wipe = NSButton(title: "Delete everything", target: pad, action: #selector(Pad.wipe))
wipe.frame = NSRect(x: 180, y: 220, width: 180, height: 32)
for v in [pad.field, save, wipe] { w.contentView!.addSubview(v) }
w.makeKeyAndOrderFront(nil)
Timer.scheduledTimer(withTimeInterval: 0.5, repeats: true) { _ in pad.dump() }
app.run()
