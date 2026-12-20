import Foundation
import Vision
import CoreGraphics
import ImageIO

let request = VNRecognizeTextRequest()
request.recognitionLevel = .accurate
let languages = try request.supportedRecognitionLanguages()
let selected = ["vi-VN","vi-VT","en-US"].filter{ languages.contains($0) }
FileHandle.standardError.write(Data(("Available " + languages.joined(separator:", ") + "\n").utf8))
request.recognitionLanguages = selected
request.usesLanguageCorrection = true
request.minimumTextHeight = 0.006
for file in CommandLine.arguments.dropFirst() {
    let url = URL(fileURLWithPath:file)
    let handler = VNImageRequestHandler(url:url, options:[:])
    try handler.perform([request])
    let results: [[String: Any]] = (request.results ?? []).compactMap { item in
        guard let c = item.topCandidates(1).first else {return nil}
        let b = item.boundingBox
        return ["text":c.string,"confidence":c.confidence,"left":b.minX,"top":1.0-b.maxY,"w":b.width,"h":b.height]
    }
    let data = try JSONSerialization.data(withJSONObject: ["file":url.lastPathComponent,"items":results],options:[.sortedKeys,.withoutEscapingSlashes])
    print(String(data:data, encoding:.utf8)!)
}
