import AppKit
import FreefallCore
import SwiftUI

/// "My own agent" picked: what it means and the one command to run, for
/// onboarding and Settings > Models.
struct OwnAgentSetup: View {
    @ViewState var copied = false

    var command: String {
        OwnAgent.claudeCodeCommand(bundlePath: Bundle.main.bundlePath,
                                   exists: { FileManager.default.isExecutableFile(atPath: $0) })
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(OwnAgent.explainer).font(.callout).fixedSize(horizontal: false, vertical: true)
            Text(OwnAgent.step).font(.callout).fixedSize(horizontal: false, vertical: true)
            Text(command).font(.system(.caption, design: .monospaced)).textSelection(.enabled)
                .fixedSize(horizontal: false, vertical: true)
            Button(copied ? "Copied" : "Copy command") {
                NSPasteboard.general.clearContents()
                copied = NSPasteboard.general.setString(command, forType: .string)
            }
            .accessibilityHint("Copies the Terminal command that adds Freefall to Claude Code")
        }
    }
}
