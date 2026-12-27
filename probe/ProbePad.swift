import AppKit
// A plain text window whose contents land in a file: proof that typing really arrived.
let app = NSApplication.shared
app.setActivationPolicy(.regular)
let screen = NSScreen.main!.frame
let w = NSWindow(contentRect: NSRect(x: 100, y: screen.height - 500, width: 700, height: 360), styleMask: [.titled], backing: .buffered, defer: false)
w.title = "ProbePad"
let scroll = NSTextView.scrollableTextView()
w.contentView = scroll
let text = scroll.documentView as! NSTextView
w.makeKeyAndOrderFront(nil)
w.makeFirstResponder(text)
try! "\(Int(screen.width)) \(Int(screen.height))".write(toFile: "/tmp/screen.txt", atomically: true, encoding: .utf8)
Timer.scheduledTimer(withTimeInterval: 0.5, repeats: true) { _ in
    try? text.string.write(toFile: "/tmp/pad.txt", atomically: true, encoding: .utf8)
}
app.run()
