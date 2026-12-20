import Foundation
import Vision
import CoreGraphics
import ImageIO
import CoreVideo

func vector(_ result: VNSaliencyImageObservation?) -> [String: Any] {
    guard let obs=result else {return [:]}
    let boxes=obs.salientObjects?.map { r->[Double] in
        let b=r.boundingBox
        return [b.minX,1.0-b.maxY,b.width,b.height,Double(r.confidence)]
    }
    let m=obs.pixelBuffer
    let w=CVPixelBufferGetWidth(m),h=CVPixelBufferGetHeight(m)
    guard CVPixelBufferGetPixelFormatType(m)==kCVPixelFormatType_OneComponent32Float && w>1 && h>1 else {return [:]}
    CVPixelBufferLockBaseAddress(m,.readOnly)
    defer {CVPixelBufferUnlockBaseAddress(m,.readOnly)}
    guard let base=CVPixelBufferGetBaseAddress(m) else{return [:]}
    let stride=CVPixelBufferGetBytesPerRow(m)
    var xsum=[Double](repeating:0,count:48)
    var ysum=[Double](repeating:0,count:32)
    var maxVal=0.0
    for y in 0..<h {
        let data=base.advanced(by:stride*y).assumingMemoryBound(to:Float.self)
        for x in 0..<w{
            let f=Double(max(0,data[x]))
            if !f.isFinite {continue}
            let val=f*f
            maxVal=max(f,maxVal)
            xsum[x*48/w]+=val
            ysum[y*32/h]+=val
        }
    }
    let total=xsum.reduce(0,+)
    if total<0.01{return [:]}
    func scaled(_ arr:[Double])->[Int] {arr.map{Int(round(10000*$0/total))}}
    return ["boxes":boxes ?? [],"x":scaled(xsum),"y":scaled(ysum),"mass":total/Double(w*h),"peak":maxVal]
}
// Extract geometry only when a hand action needs room. No face identifiers.
func measureHands(_ url: URL) throws -> [String:Any] {
    let hands=VNDetectHumanHandPoseRequest()
    hands.maximumHandCount=4
    let bodies=VNDetectHumanBodyPoseRequest()
    try VNImageRequestHandler(url:url,options:[:]).perform([hands,bodies])
    func xyz(_ pt: VNRecognizedPoint) -> [Double] {
        [Double(pt.location.x),1.0-Double(pt.location.y),Double(pt.confidence)]
    }
    var palms=[[[Double]]]()
    for hand in hands.results ?? [] {
        var points=[[Double]]()
        for joint in [VNHumanHandPoseObservation.JointName.wrist,.indexMCP,.middleMCP,.littleMCP,.thumbMP,.thumbTip,.indexTip] {
            if let p=try? hand.recognizedPoint(joint), p.confidence>0.16 {points.append(xyz(p))}
        }
        if points.count>=3 {palms.append(points)}
    }
    var arms=[[String:[Double]]]()
    for person in bodies.results ?? [] {
        var points=[String:[Double]]()
        for (joint,name) in [(VNHumanBodyPoseObservation.JointName.leftWrist,"l"),(.rightWrist,"r"),(.leftShoulder,"ls"),(.rightShoulder,"rs")] {
            if let p=try? person.recognizedPoint(joint),p.confidence>0.14 {points[name]=xyz(p)}
        }
        if !points.isEmpty {arms.append(points)}
    }
    return ["file":url.lastPathComponent,"hands":palms,"arms":arms]
}
let pose=CommandLine.arguments.dropFirst().first=="--hands"
let attn=VNGenerateAttentionBasedSaliencyImageRequest()
let fg=VNGenerateObjectnessBasedSaliencyImageRequest()
for file in CommandLine.arguments.dropFirst(pose ? 2 : 1) {
    autoreleasepool {
        let url=URL(fileURLWithPath:file)
        do {
            if pose {
                let item=try measureHands(url)
                FileHandle.standardOutput.write(try JSONSerialization.data(withJSONObject:item,options:[.sortedKeys]))
                FileHandle.standardOutput.write(Data([10]))
                return
            }
            let handler=VNImageRequestHandler(url:url,options:[:])
            try handler.perform([attn,fg])
            let item:[String:Any]=["file":url.lastPathComponent,"object":vector(fg.results?.first),"attention":vector(attn.results?.first)]
            let data=try JSONSerialization.data(withJSONObject:item,options:[.sortedKeys])
            FileHandle.standardOutput.write(data)
            FileHandle.standardOutput.write(Data([10]))
        } catch {FileHandle.standardError.write(Data((String(describing:error)+"\n").utf8))}
    }
}
