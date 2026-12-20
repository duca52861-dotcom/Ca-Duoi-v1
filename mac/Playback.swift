import Foundation
@preconcurrency import AVFoundation

/// A shared playhead for two local files. The view never commands either
/// player directly. A full seek must finish on both sides before playback.
final class PairTransport {
    let players:[AVPlayer]
    let total:Double
    private(set) var running=false
    private(set) var closed=false
    private(set) var target:Double?
    private var seekNumber=0
    var ready:Bool {
        !closed && players.allSatisfy { $0.currentItem?.status == .readyToPlay }
    }
    var failed:Bool { players.contains { $0.currentItem?.status == .failed } }
    var position:Double {
        if let t=target {return t}
        let t=players[0].currentTime().seconds
        return t.isFinite ? min(total,max(0,t)):0
    }
    var measuredSkew:Double {
        let a=players[0].currentTime().seconds,b=players[1].currentTime().seconds
        return (a.isFinite && b.isFinite) ? abs(a-b) : 0
    }
    init(files:[URL],seconds:Double) {
        precondition(files.count==2 && seconds.isFinite && seconds>0)
        total=seconds
        players=files.map { src in
            let p=AVPlayer(url:src)
            p.actionAtItemEnd = .pause
            p.automaticallyWaitsToMinimizeStalling=false
            p.isMuted=true
            return p
        }
    }
    func listen(_ side:Int) {
        guard !closed && (0...1).contains(side) else{return}
        // Mute first so two soundtracks never overlap, even during a switch.
        players[1-side].isMuted=true
        players[side].isMuted=false
    }
    private func bound(_ x:Double)->Double {
        max(0,min(total-1.0/60.0,x.isFinite ? x:0))
    }
    func play() {
        guard ready else{return}
        running=true
        if target != nil {return}
        if position>total-0.075 {seek(0,resume:true);return}
        let clock=CMClockGetTime(CMClockGetHostTimeClock()) + CMTime(seconds:0.085,preferredTimescale:600)
        let t=CMTime(seconds:position,preferredTimescale:600)
        for p in players {p.setRate(1,time:t,atHostTime:clock)}
    }
    func pause() {
        guard !closed else{return}
        running=false
        if target != nil {players.forEach{$0.pause()};return}
        // Resolve to the exact same frame on the two timelines.
        seek((position*30).rounded()/30,resume:false)
    }
    func toggle() {if running {pause()} else {play()}}
    func jump(_ delta:Double) {
        guard ready, delta.isFinite else{return}
        let t=position
        seek(((t+delta)*30).rounded()/30,resume:false)
    }
    func seek(_ x:Double,resume:Bool) {
        guard ready else{return}
        let x=bound(x)
        running=resume;target=x
        seekNumber+=1
        let serial=seekNumber
        players.forEach{$0.pause()}
        let at=CMTime(seconds:x,preferredTimescale:600)
        let done=DispatchGroup()
        for p in players {
            done.enter()
            p.seek(to:at,toleranceBefore:.zero,toleranceAfter:.zero) { _ in done.leave() }
        }
        done.notify(queue:.main){[weak self] in
            guard let self,!self.closed,self.seekNumber==serial else{return}
            self.target=nil
            if self.running {self.play()}
        }
    }
    func reconcile() {
        guard ready,running,target==nil else{return}
        let now=position
        if now>=total-0.085 {pause();return}
        if measuredSkew>0.085 {seek(now,resume:true)}
    }
    func close() {
        guard !closed else{return}
        closed=true;running=false;target=nil;seekNumber+=1
        for p in players {p.pause();p.replaceCurrentItem(with:nil)}
    }
}
