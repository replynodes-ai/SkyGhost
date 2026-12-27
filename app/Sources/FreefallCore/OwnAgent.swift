import Foundation

/// "My own agent": Freefall with no model of its own. An agent the user runs
/// themselves (Claude Code, Codex, Cursor) plans, and works this Mac through
/// Freefall's MCP server, inside the same modes, safety checks and
/// confirmations as any task. No API key: that agent signs in to its own
/// company with its own account, and Freefall never sees, asks for or passes
/// on that sign-in (Anthropic, for one, does not let other apps use a Claude plan).
public enum OwnAgent {
    /// The name in BrainLaunch.providers.
    public static let providerName = "My own agent"

    /// Who receives the screen, for the disclosure and the menu bar. Freefall
    /// cannot know which agent connects, so it does not name a company.
    public static let recipient = "the agent you connect"

    public static let pickTitle = "No API key? Ask from your own agent, such as Claude Code"

    public static let explainer =
        "You ask in an agent you run yourself, such as Claude Code, and it works this Mac through Freefall. "
        + "It uses its own sign-in, so Freefall needs no API key. What it sees goes to the company behind it."

    public static let step = "Run this once in Terminal. Then keep Freefall open and ask Claude Code."

    /// The brain's own MCP command. The app in a disk image, or one macOS
    /// runs from a temporary copy, has a path that will not last: name the
    /// place it belongs instead.
    static func server(bundlePath: String, exists: (String) -> Bool) -> String {
        let temporary = bundlePath.hasPrefix("/Volumes/") || bundlePath.contains("/AppTranslocation/")
        guard temporary || exists(BrainLaunch.bundledPython(bundlePath: bundlePath)) else { return "freefall mcp --app" }
        let python = BrainLaunch.bundledPython(bundlePath: temporary ? "/Applications/Freefall.app" : bundlePath)
        return "\(shellQuoted(python)) -I -B -m freefall.cli mcp --app"
    }

    /// What to paste in Terminal: adds Freefall to Claude Code for every folder.
    public static func claudeCodeCommand(bundlePath: String, exists: (String) -> Bool) -> String {
        "claude mcp add --scope user freefall -- " + server(bundlePath: bundlePath, exists: exists)
    }

    static func shellQuoted(_ path: String) -> String {
        let plain = CharacterSet(charactersIn: "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/._-")
        if path.unicodeScalars.allSatisfy(plain.contains) { return path }
        return "'" + path.replacingOccurrences(of: "'", with: #"'\''"#) + "'"
    }
}
