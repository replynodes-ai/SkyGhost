import Foundation
import Testing
@testable import FreefallCore

@Suite struct OwnAgentTests {
    @Test func needsNoKeyAndIsARealSetup() {
        let p = BrainLaunch.provider(named: OwnAgent.providerName)
        #expect(p.keyAccount == nil && !p.scripted)
        #expect(BrainLaunch.spec(provider: OwnAgent.providerName, model: "") == "agent:mcp")
        // It may act (Demo may not), and Drive still needs the user's consent.
        #expect(BrainLaunch.effectiveMode(requested: .background, provider: p.name, driveConsent: false) == .background)
        #expect(BrainLaunch.effectiveMode(requested: .drive, provider: p.name, driveConsent: false) == .background)
        // Nothing nags for a key, and nobody lands on it without choosing it.
        #expect(!ModelChoice.needsRealModel(provider: p.name, keySaved: { _ in false }))
        #expect(ModelChoice.firstWorking(keySaved: { _ in false }, chatgpt: .missing, ollamaModels: []).provider == "Demo")
    }

    @Test func theDisclosureNamesTheAgentBeforeAnythingIsSent() {
        let named = Disclosure.recipients(provider: OwnAgent.providerName, liveProvider: nil, openAIKey: false,
                                          brainSpecs: ["agent:mcp", "local"])
        #expect(named == [OwnAgent.recipient])
        #expect(Disclosure.firstRun(recipients: named).contains("to the agent you connect"))
        #expect(!Disclosure.Consent(accepted: ["Anthropic"]).covers(named), "consent to a company is not consent to an agent")
    }

    @Test func theCommandRunsTheBundledBrain() {
        let installed = OwnAgent.claudeCodeCommand(bundlePath: "/Applications/Freefall.app", exists: { _ in true })
        #expect(installed == "claude mcp add --scope user freefall -- "
            + "/Applications/Freefall.app/Contents/Resources/brain/python/bin/python3 -I -B -m freefall.cli mcp --app")
        // A path that will not last is replaced by the place the app belongs.
        for path in ["/Volumes/Freefall/Freefall.app", "/private/var/folders/x/AppTranslocation/1/d/Freefall.app"] {
            #expect(OwnAgent.claudeCodeCommand(bundlePath: path, exists: { _ in true }) == installed)
        }
        #expect(OwnAgent.claudeCodeCommand(bundlePath: "/Applications/My Apps/Freefall.app", exists: { _ in true })
            .contains("-- '/Applications/My Apps/Freefall.app/Contents/Resources/brain/python/bin/python3' -I"))
        // A build from source has no bundled brain: the `freefall` on the user's PATH.
        #expect(OwnAgent.claudeCodeCommand(bundlePath: "/src/app/build/Freefall.app", exists: { _ in false })
            .hasSuffix("-- freefall mcp --app"))
    }
}
