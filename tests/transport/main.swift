import Foundation
@preconcurrency import AVFoundation

// A direct AVFoundation test for the same transport used in the comparison panel.
// It runs silently, without launching the app, changing preferences or casting a vote.
func require(_ value:Bool,_ message:String) {
    if !value { FileHandle.standardError.write(Data(("FAIL " + message + "\n").utf8)); exit(1) }
}
let args=CommandLine.arguments
require(args.count==3,"usage: playback-test <pair-directory> <seconds>")
let base=URL(fileURLWithPath:args[1],isDirectory:true)
let duration=Double(args[2]) ?? 0
require(duration>4,"pair duration must exceed four seconds")
let files=["A.mp4","B.mp4"].map{base.appendingPathComponent($0)}
require(files.allSatisfy{FileManager.default.fileExists(atPath:$0.path)},"expected A.mp4 and B.mp4")
let transport=PairTransport(files:files,seconds:duration)
let players=transport.players
func cycle(_ seconds:Double=0.01) {
    RunLoop.main.run(until:Date(timeIntervalSinceNow:seconds))
}
func until(_ condition:()->Bool, _ label:String, timeout:Double=8) {
    let limit=Date().addingTimeInterval(timeout)
    while !condition() && !transport.failed && Date()<limit {cycle()}
    require(condition(),"timeout at \(label), now \(transport.position), skew \(transport.measuredSkew)")
}
func settled(_ demand:Double?=nil) {
    until({transport.target==nil && players.allSatisfy{$0.rate==0}},"matching seek")
    require(!transport.running,"paused")
    require(transport.measuredSkew<1.0/60.0,"frame mismatch after seek \(transport.measuredSkew)")
    if let t=demand {require(abs(transport.position-t)<0.016,"expected \(t), got \(transport.position)")}
}
until({transport.ready},"opening")
require(players.allSatisfy{$0.isMuted},"start silent")
players.forEach{$0.volume=0}
for side in [0,1,0,1] {
    transport.listen(side)
    require(players[1-side].isMuted && !players[side].isMuted,"one audible track")
}
transport.listen(2)
require(players[0].isMuted && !players[1].isMuted,"invalid side")
transport.toggle()
var worst=0.0, checks=0
until({
    if transport.position>0.1 && transport.target==nil {
        worst=max(worst,transport.measuredSkew)
        transport.reconcile()
        checks+=1
    }
    return transport.position>=0.64 && transport.target==nil
},"playback")
require(checks>=2 && worst<0.086,"live skew \(worst), observations \(checks)")
transport.toggle();settled()
let stopped=transport.position
cycle(0.32);settled(stopped)
transport.jump(1.0/30);settled(stopped+1.0/30)
transport.jump(-1.0/30);settled(stopped)
for delta in [1,1,-1,1,1.0/30,1.0/30,-1.0/30] {transport.jump(delta)}
settled(stopped+2.0+1.0/30)
transport.seek(2,resume:true);transport.pause();settled(2)
transport.jump(-900);settled(0)
transport.jump(900);settled(duration-1.0/60)
transport.toggle()
until({transport.running && transport.target==nil && transport.position>0.18 && transport.position<1.0},"restart")
transport.pause();settled()
transport.seek(duration-0.25,resume:true)
until({transport.reconcile();return !transport.running && transport.target==nil},"end")
require(transport.position>duration-0.15,"end clamp")
transport.seek(2,resume:true);transport.close();transport.close()
cycle(0.15)
require(transport.closed && !transport.running && !transport.ready && transport.target==nil && players.allSatisfy{$0.currentItem == nil},"cancellation")
print("PASS · \(checks) samples · peak live skew \(String(format:"%.2f",worst*1000)) ms · pause, rapid seeks, frame steps, audio switch, replay, end, close")
