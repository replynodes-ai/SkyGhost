import CoreVideo
import Foundation
@preconcurrency import ScreenCaptureKit
import Testing
@testable import FreefallClient

/// The macOS 13 path for a fresh picture of a quiet screen. It runs on every
/// macOS, so it is tested on newer ones too, where Screen Recording is allowed.
@Suite struct StreamSnapshotTests {
    @Test(.enabled(if: ScreenCapturer.hasPermission)) func aShortStreamGivesOnePictureOfTheAskedSize() async throws {
        let content = try await SCShareableContent.excludingDesktopWindows(false, onScreenWindowsOnly: false)
        let display = try #require(content.displays.first)
        let cfg = SCStreamConfiguration()
        cfg.width = 320
        cfg.height = 200
        cfg.pixelFormat = kCVPixelFormatType_32BGRA
        let filter = SCContentFilter(display: display, excludingWindows: [])
        let size: [Int]? = await withCheckedContinuation { answer in
            StreamSnapshot.take(filter: filter, configuration: cfg) { pb in
                answer.resume(returning: pb.map { [CVPixelBufferGetWidth($0), CVPixelBufferGetHeight($0)] })
            }
        }
        #expect(size == [320, 200])
    }
}
