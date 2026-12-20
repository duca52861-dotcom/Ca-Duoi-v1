import AppKit
import AVKit
import AVFoundation
import Foundation

private final class ComparePanel:NSPanel {
    var chooseMode:((Int)->Void)?
    var playPause:(()->Void)?
    var movePlayhead:((Double)->Void)?
    override func sendEvent(_ event:NSEvent) {
        // Receive transport shortcuts once, even after a slider or mode has focus.
        if event.type == .keyDown && event.modifierFlags.intersection([.command,.control,.option]).isEmpty {
            switch event.keyCode {
            case 49: if !event.isARepeat {playPause?()};return
            case 123,124:
                let jump=event.modifierFlags.contains(.shift) ? (1.0/30.0) : 1.0
                movePlayhead?(event.keyCode==123 ? -jump : jump);return
            default:break
            }
            if let k=event.charactersIgnoringModifiers?.lowercased(),let index=["a","s","b"].firstIndex(of:k){
                chooseMode?(index);return
            }
        }
        super.sendEvent(event)
    }
}
/// A passive picture surface. AVPlayerView's keyboard and menu shortcuts would
/// otherwise allow pausing one side independently, breaking a blind comparison.
private final class ComparisonPicture:NSView {
    var clicked:(()->Void)?
    override func makeBackingLayer()->CALayer { AVPlayerLayer() }
    override var acceptsFirstResponder:Bool { false }
    override func mouseDown(with event:NSEvent) { clicked?() }
}
/// One clock for both views. No filename or application name is displayed while judging.
final class SplitReview:NSObject,NSWindowDelegate {
    let transport:PairTransport
    let win:NSPanel
    let total:Double
    var selected=0, ready=false
    var timer:Timer?
    let slider=NSSlider()
    let pauseButton=NSButton()
    let audio=NSSegmentedControl()
    private let modes=NSSegmentedControl()
    private var screens:[ComparisonPicture]=[]
    let time=NSTextField(labelWithString:"")
    let labels=[NSTextField(labelWithString:"A"),NSTextField(labelWithString:"B")]
    var finish:((Double)->Void)?
    var closed=false
    init(files:[URL],seconds:Double,screen:NSScreen?) {
        total=seconds
        transport=PairTransport(files:files,seconds:seconds)
        let visible=screen?.visibleFrame ?? NSRect(x:0,y:0,width:1360,height:870)
        let ph=min(840,max(380,visible.height-188),floor((visible.width-130)*8/9))
        let pw=floor(ph*9/16);let width=pw*2+56, height=ph+131
        win=ComparePanel(contentRect:NSRect(x:0,y:0,width:width,height:height),styleMask:[.titled,.closable,.miniaturizable],backing:.buffered,defer:false)
        super.init()
        win.title="Chấm ẩn tên  ·  Cá Đuối v1"
        win.delegate=self;win.isReleasedWhenClosed=false
        win.backgroundColor=NSColor(srgbRed:0.049,green:0.10,blue:0.127,alpha:1)
        win.appearance=NSAppearance(named:.darkAqua)
        let view=NSView(frame:NSRect(x:0,y:0,width:width,height:height));win.contentView=view
        for k in 0...1 {
            let x=18+CGFloat(k)*(pw+20)
            let v=ComparisonPicture(frame:NSRect(x:x,y:88,width:pw,height:ph))
            v.wantsLayer=true
            if let surface=v.layer as? AVPlayerLayer {
                surface.player=transport.players[k];surface.videoGravity = .resizeAspect
                surface.cornerRadius=10;surface.masksToBounds=true
            }
            v.clicked={ [weak self] in self?.toggle() }
            v.toolTip="Bấm để phát hoặc dừng cả hai. Dùng ← → để tua, giữ Shift để đi từng khung ở 30 fps."
            view.addSubview(v)
            let l=labels[k];l.font = .systemFont(ofSize:15,weight:.bold)
            screens.append(v)
            let labelWidth=min(pw,(width-228)/2)
            l.frame=NSRect(x:k==0 ? 18 : width-18-labelWidth,y:ph+96,width:labelWidth,height:23)
            l.alignment = k==0 ? .left : .right;view.addSubview(l)
        }
        modes.frame=NSRect(x:(width-188)/2,y:ph+92,width:188,height:30)
        modes.segmentCount=3;modes.trackingMode = .selectOne
        for (j,name) in ["Chỉ A","Cả hai","Chỉ B"].enumerated(){modes.setLabel(name,forSegment:j)}
        modes.selectedSegment=1;modes.target=self;modes.action = #selector(changeLayout)
        modes.toolTip="Phím A hoặc B để xem riêng, S để trở lại song song."
        (win as? ComparePanel)?.chooseMode={ [weak self] index in
            self?.modes.selectedSegment=index
            self?.changeLayout()
        }
        (win as? ComparePanel)?.playPause={ [weak self] in self?.toggle() }
        (win as? ComparePanel)?.movePlayhead={ [weak self] delta in
            guard let self,self.ready else{return}
            self.transport.jump(delta);self.tick()
        }
        view.addSubview(modes)
        slider.frame=NSRect(x:18,y:55,width:width-142,height:22)
        slider.minValue=0;slider.maxValue=seconds;slider.target=self;slider.action = #selector(scrub);slider.isContinuous=true;view.addSubview(slider)
        time.font = .monospacedDigitSystemFont(ofSize:12,weight:.medium);time.frame=NSRect(x:width-124,y:55,width:106,height:20);time.alignment = .right;view.addSubview(time)
        func button(_ b:NSButton,_ x:CGFloat,_ w:CGFloat,_ t:String,_ a:Selector){
            b.bezelStyle = .rounded;b.frame=NSRect(x:x,y:13,width:w,height:32)
            b.title=t;b.target=self;b.action=a;view.addSubview(b)
        }
        button(pauseButton,14,97,"Đang mở",#selector(toggle))
        button(NSButton(),111,80,"Từ đầu",#selector(restart))
        audio.frame=NSRect(x:196,y:15,width:154,height:28);audio.segmentCount=2;audio.setLabel("Tiếng A",forSegment:0);audio.setLabel("Tiếng B",forSegment:1)
        audio.selectedSegment=0;audio.target=self;audio.action = #selector(switchAudio);view.addSubview(audio);switchAudio()
        button(NSButton(),width-125,110,"Chấm điểm",#selector(rate))
        win.center();win.makeKeyAndOrderFront(nil)
        timer=Timer.scheduledTimer(withTimeInterval:0.12,repeats:true){[weak self] _ in self?.tick()}
    }
    @objc func toggle(){transport.toggle();tick()}
    @objc func restart(){transport.seek(0,resume:true);tick()}
    @objc func scrub(){transport.seek(slider.doubleValue,resume:transport.running)}
    @objc private func changeLayout(){
        guard let content=win.contentView,screens.count==2 else{return}
        let mode=modes.selectedSegment, both=mode==1, width=content.bounds.width
        let single = mode==2 ? 1 : 0
        for k in 0...1 {
            let v=screens[k], w=v.frame.width
            v.isHidden = !both && k != single
            labels[k].isHidden = v.isHidden
            v.setFrameOrigin(NSPoint(x:both ? 18+CGFloat(k)*(w+20) : (width-w)/2, y:v.frame.origin.y))
        }
        audio.isEnabled=both
        if !both{audio.selectedSegment=single;switchAudio()}
    }
    @objc func switchAudio(){
        selected=max(0,audio.selectedSegment)
        transport.listen(selected)
        for k in 0...1{
            labels[k].stringValue=(k==0 ? "A":"B")+(k==selected ? "  ·  Đang nghe":"")
            labels[k].textColor=k==selected ? NSColor(srgbRed:0.6,green:0.96,blue:0.82,alpha:1):.white
        }
    }
    @objc func rate(){let mark=transport.position;win.close();finish?(mark)}
    func tick(){
        if closed{return}
        if transport.failed {time.stringValue="Lỗi phát video";pauseButton.isEnabled=false;transport.close();return}
        if !ready {
            guard transport.ready else{return}
            ready=true;transport.play()
        }
        transport.reconcile()
        let now=transport.position,running=transport.running
        pauseButton.title=running ? "Tạm dừng":"Phát"
        func stamp(_ t:Double)->String {return String(format:"%d:%02d",Int(t)/60,Int(t)%60)}
        time.stringValue=running ? stamp(now)+" / "+stamp(total) : String(format:"%.2f / %.2f",now,total)
        if slider.currentEditor()==nil {slider.doubleValue=now}
    }
    func windowWillClose(_ notification:Notification){closed=true;timer?.invalidate();timer=nil;transport.close()}
}
