import CoreMedia
import CoreVideo
import Foundation
@preconcurrency import ScreenCaptureKit

/// One fresh picture on macOS 13, which has no SCScreenshotManager: a short
/// stream with the caller's filter and configuration, stopped after its first
/// complete frame. A new stream always delivers one, also on a quiet screen.
final class StreamSnapshot: NSObject, SCStreamOutput, SCStreamDelegate {
    /// How long the first frame may take before the answer is nil.
    static let timeout = 2.0

    private let queue = DispatchQueue(label: "freefall.snapshot")
    private var stream: SCStream?
    private var done: ((CVPixelBuffer?) -> Void)?

    /// Calls `done` exactly once, on a private queue.
    static func take(filter: SCContentFilter, configuration: SCStreamConfiguration, _ done: @escaping (CVPixelBuffer?) -> Void) {
        let shot = StreamSnapshot()
        shot.queue.async { shot.start(filter, configuration, done) }
    }

    private func start(_ filter: SCContentFilter, _ cfg: SCStreamConfiguration, _ done: @escaping (CVPixelBuffer?) -> Void) {
        self.done = done
        let s = SCStream(filter: filter, configuration: cfg, delegate: self)
        stream = s
        do { try s.addStreamOutput(self, type: .screen, sampleHandlerQueue: queue) } catch { return finish(nil) }
        s.startCapture { error in
            if error != nil { self.queue.async { self.finish(nil) } }
        }
        // Holds `self` until the answer is due, so the stream's delegate lives as long as it is needed.
        queue.asyncAfter(deadline: .now() + Self.timeout) { self.finish(nil) }
    }

    /// Runs on `queue`. Only the first answer counts.
    private func finish(_ pb: CVPixelBuffer?) {
        guard let done else { return }
        self.done = nil
        let s = stream
        stream = nil
        s?.stopCapture { _ in }
        done(pb)
    }

    func stream(_ stream: SCStream, didOutputSampleBuffer sb: CMSampleBuffer, of type: SCStreamOutputType) {
        guard type == .screen, sb.isValid, let pb = sb.imageBuffer else { return }
        let info = (CMSampleBufferGetSampleAttachmentsArray(sb, createIfNecessary: false) as? [[SCStreamFrameInfo: Any]])?.first
        guard (info?[.status] as? Int).flatMap({ SCFrameStatus(rawValue: $0) }) == .complete else { return }
        finish(pb)
    }

    func stream(_ stream: SCStream, didStopWithError error: Error) {
        queue.async { self.finish(nil) }
    }
}
