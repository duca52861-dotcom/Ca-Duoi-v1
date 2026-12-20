import AppKit
import Foundation
let target=URL(fileURLWithPath:CommandLine.arguments[1],isDirectory:true)
try FileManager.default.createDirectory(at:target,withIntermediateDirectories:true)
func clr(_ x:Int,_ alpha:Double=1)->NSColor{NSColor(srgbRed:Double((x>>16)&255)/255,green:Double((x>>8)&255)/255,blue:Double(x&255)/255,alpha:alpha)}
func point(_ x:Double,_ y:Double)->NSPoint {NSPoint(x:x,y:1024-y)}
func draw(_ size:Int,_ name:String)throws{
    let rep=NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:size,pixelsHigh:size,bitsPerSample:8,samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0)!
    let ctx=NSGraphicsContext(bitmapImageRep:rep)!;NSGraphicsContext.saveGraphicsState();NSGraphicsContext.current=ctx
    ctx.cgContext.scaleBy(x:CGFloat(size)/1024,y:CGFloat(size)/1024)
    let rect=NSRect(x:70,y:70,width:884,height:884)
    let box=NSBezierPath(roundedRect:rect,xRadius:206,yRadius:206)
    NSGraphicsContext.saveGraphicsState()
    let shadow=NSShadow();shadow.shadowColor=clr(0x0B223D,0.4);shadow.shadowBlurRadius=26;shadow.shadowOffset=NSSize(width:0,height:-13);shadow.set()
    clr(0x0C2133).setFill();box.fill();NSGraphicsContext.restoreGraphicsState()
    box.addClip();NSGradient(starting:clr(0x0B2536),ending:clr(0x127377))!.draw(in:rect,angle:66)
    for i in 0..<5 {
        let arc=NSBezierPath();let x=Double(i)*41
        arc.move(to:point(20,580+x));arc.curve(to:point(1100,370+x),controlPoint1:point(498,885+x),controlPoint2:point(697,660+x))
        clr(0x9CE6D9,0.08).setStroke();arc.lineWidth=3;arc.stroke()
    }
    let tail=NSBezierPath();tail.move(to:point(505,516));tail.curve(to:point(726,829),controlPoint1:point(520,720),controlPoint2:point(570,835));tail.curve(to:point(701,781),controlPoint1:point(789,826),controlPoint2:point(756,765))
    clr(0x69DEBD).setStroke();tail.lineWidth=16;tail.lineCapStyle = .round;tail.stroke()
    let wing=NSBezierPath();wing.move(to:point(178,280))
    wing.curve(to:point(428,360),controlPoint1:point(229,352),controlPoint2:point(328,371))
    wing.curve(to:point(433,262),controlPoint1:point(461,332),controlPoint2:point(403,279))
    wing.curve(to:point(472,300),controlPoint1:point(465,236),controlPoint2:point(447,305))
    wing.curve(to:point(548,298),controlPoint1:point(488,289),controlPoint2:point(529,286))
    wing.curve(to:point(589,256),controlPoint1:point(576,303),controlPoint2:point(551,232))
    wing.curve(to:point(608,346),controlPoint1:point(615,272),controlPoint2:point(558,331))
    wing.curve(to:point(860,224),controlPoint1:point(711,344),controlPoint2:point(786,305))
    wing.curve(to:point(670,582),controlPoint1:point(870,371),controlPoint2:point(794,497))
    wing.curve(to:point(550,702),controlPoint1:point(597,625),controlPoint2:point(570,633))
    wing.curve(to:point(394,608),controlPoint1:point(517,654),controlPoint2:point(482,634))
    wing.curve(to:point(178,280),controlPoint1:point(260,541),controlPoint2:point(183,414));wing.close()
    NSGradient(starting:clr(0x4CD7C0),ending:clr(0xD6FFB9))!.draw(in:wing,angle:77)
    let play=NSBezierPath();play.move(to:point(474,388));play.curve(to:point(496,375),controlPoint1:point(473,377),controlPoint2:point(483,367))
    play.line(to:point(637,458));play.curve(to:point(637,483),controlPoint1:point(650,466),controlPoint2:point(649,477))
    play.line(to:point(497,565));play.curve(to:point(474,553),controlPoint1:point(482,575),controlPoint2:point(474,564));play.close()
    clr(0x0B4047).setFill();play.fill()
    clr(0xFFFFFF,0.22).setStroke();box.lineWidth=4;box.stroke()
    NSGraphicsContext.restoreGraphicsState()
    try rep.representation(using:.png,properties:[:])!.write(to:target.appendingPathComponent(name))
}
for n in [16,32,128,256,512] {
    try draw(n,"icon_\(n)x\(n).png")
    try draw(n*2,"icon_\(n)x\(n)@2x.png")
}

