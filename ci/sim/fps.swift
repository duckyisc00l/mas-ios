// On-screen frame rate from a simulator recording, for any engine: swift fps.swift <video>
// Decodes every frame, compares each with the one before (a 64x64 grey thumbnail), and counts the frames per second
// in which the picture changed. Prints one line per second and a summary ("fps: median N, p10 N over S seconds of motion").
// The simulator on GitHub's Macs draws without a GPU, so these numbers are a floor, not what an iPhone shows.
import AVFoundation
import CoreImage
let url = URL(fileURLWithPath: CommandLine.arguments[1])
let asset = AVURLAsset(url: url)
guard let track = asset.tracks(withMediaType: .video).first, let reader = try? AVAssetReader(asset: asset) else { print("fps: no video"); exit(0) }
let out = AVAssetReaderTrackOutput(track: track, outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA])
reader.add(out); reader.startReading()
let ctx = CIContext(options: [.useSoftwareRenderer: true])
var prev: [UInt8]? = nil
var perSecond: [Int: Int] = [:]
var total = 0
while let sb = out.copyNextSampleBuffer() {
    guard let pb = CMSampleBufferGetImageBuffer(sb) else { continue }
    let t = CMTimeGetSeconds(CMSampleBufferGetPresentationTimeStamp(sb))
    let img = CIImage(cvPixelBuffer: pb)
    let s = CGAffineTransform(scaleX: 64 / img.extent.width, y: 64 / img.extent.height)
    var px = [UInt8](repeating: 0, count: 64 * 64 * 4)
    ctx.render(img.transformed(by: s), toBitmap: &px, rowBytes: 64 * 4, bounds: CGRect(x: 0, y: 0, width: 64, height: 64), format: .RGBA8, colorSpace: nil)
    total += 1
    if let p = prev {
        var diff = 0
        for i in stride(from: 0, to: px.count, by: 4) {
            let a: Int = Int(px[i]) - Int(p[i])
            let b: Int = Int(px[i + 1]) - Int(p[i + 1])
            if abs(a) + abs(b) > 6 { diff += 1 }
        }
        if diff > 2 { perSecond[Int(t), default: 0] += 1 }
    }
    prev = px
}
let secs = perSecond.keys.sorted()
for k in secs { print("second \(k): \(perSecond[k]!) new frames") }
let moving = secs.map { perSecond[$0]! }.filter { $0 >= 3 }.sorted()
if moving.isEmpty { print("fps: no motion seen (\(total) frames decoded)"); exit(0) }
let med = moving[moving.count / 2], p10 = moving[max(0, moving.count / 10)]
print("fps: median \(med), p10 \(p10), best \(moving.last!) over \(moving.count) seconds of motion (\(total) frames decoded)")
