import Foundation
import CryptoKit

// Dry run only. Never opens a composer, reads the pasteboard or contacts CapCut.
func require(_ ok:Bool,_ reason:String) {
    guard ok else {FileHandle.standardError.write(Data(("FAIL "+reason+"\n").utf8));exit(1)}
}
func roundTrip(_ draft:CapCutHandoff) {
    let parts=URLComponents(url:draft.link,resolvingAgainstBaseURL:false)!
    let items=parts.queryItems!
    require(parts.scheme=="codex" && parts.host=="new" && parts.fragment==nil,"route")
    require(items.map{$0.name} == ["path","prompt"],"unsent composer fields only")
    require(items[0].value==draft.folder.path && items[1].value==draft.prompt,"URL round trip")
    require(draft.prompt.hasPrefix("[@CapCut](plugin://CapCut@CapCut) "),"plugin mention")
    require(!draft.prompt.contains("ATTACHED_TEXT") && !draft.prompt.contains("EVIL_URL"),"no source instructions")
    require(!draft.prompt.contains(NSHomeDirectory()+"/") && !draft.prompt.contains("file://"),"no user name in prompt")
    require(draft.prompt.contains("Dừng nếu cần thanh toán") && draft.prompt.contains("Không đăng"),"no spending / publishing")
    require(!draft.link.absoluteString.contains("+"),"plus escaped")
}
func hash(_ data:Data)->String { SHA256.hash(data:data).map{String(format:"%02x",$0)}.joined() }
func fixture() throws {
    let fm=FileManager.default
    let name="20260101-132359-12cc"
    let root=fm.temporaryDirectory.resolvingSymlinksInPath().appendingPathComponent("CapCut thử +?#&% \(UUID().uuidString)",isDirectory:true)
    let job=root.appendingPathComponent(name,isDirectory:true)
    let folder=job.appendingPathComponent("CapCut",isDirectory:true)
    try fm.createDirectory(at:folder,withIntermediateDirectories:true)
    defer {try? fm.removeItem(at:root)}
    let original=job.appendingPathComponent("video.mp4")
    let clean=folder.appendingPathComponent("hinh-sach.mp4")
    let raw=Data("original test bytes".utf8), bytes=Data(repeating:21,count:1_049_025)
    try raw.write(to:original);try bytes.write(to:clean)
    let manifest=folder.appendingPathComponent("dung.json")
    var d:[String:Any]=["job":name,"version":1,"visual":"hinh-sach.mp4","embeddedCards":false,
                         "originalHash":hash(raw),"cleanHash":hash(bytes),"title":"ATTACHED_TEXT",
                         "phraseCues":[["text":"EVIL_URL"]]]
    func writeManifest() throws {try JSONSerialization.data(withJSONObject:d).write(to:manifest)}
    try writeManifest()
    func make(_ direction:Bool=false)throws->CapCutHandoff {try CapCutHandoff.prepare(job:job,id:name,direction:direction)}
    let simple=try make()
    roundTrip(simple)
    require(simple.returnName.hasPrefix("capcut-chu-") && simple.prompt.contains("phraseCues") && !simple.prompt.contains("direction=true"),"new clean clip")
    require((try? CapCutHandoff.prepare(job:job,id:"../"+name,direction:false))==nil,"invalid path")
    require((try? CapCutHandoff.prepare(job:job,id:name+"\n",direction:false))==nil,"invalid suffix")
    require((try? make(true))==nil,"missing plan")
    let plan=folder.appendingPathComponent("chi-dao.json")
    var p:[String:Any]=["job":name,"version":1,"cleanHash":"stale","events":[["reason":"ATTACHED_TEXT"]]]
    try JSONSerialization.data(withJSONObject:p).write(to:plan)
    require((try? make(true))==nil,"stale plan")
    p["cleanHash"]=hash(bytes)
    try JSONSerialization.data(withJSONObject:p).write(to:plan)
    try raw.write(to:folder.appendingPathComponent("ban-doi-chieu.mp4"))
    let accents=try make(true)
    roundTrip(accents)
    require(accents.prompt.contains("direction=true") && accents.prompt.contains("1 đoạn nhấn"),"local accents")
    require(accents.returnName.hasPrefix("capcut-hinh-") && accents.prompt.contains(accents.returnName) && accents.prompt.contains("tên mới"),"preserve previous return")
    let repeatRequest=try make(true)
    require(accents.returnName != repeatRequest.returnName,"concurrent drafts have unique filenames")
    try raw.write(to:clean)
    require((try? make())==nil,"changed footage")
    try bytes.write(to:clean)
    try bytes.write(to:original)
    require((try? make())==nil,"changed reference")
    try raw.write(to:original)
    try fm.removeItem(at:clean)
    try fm.createSymbolicLink(at:clean,withDestinationURL:original)
    d["cleanHash"]=hash(raw)
    try writeManifest()
    require((try? make())==nil,"symbolic link rejected")
    d["visual"]="../video.mp4"
    try writeManifest()
    require((try? make())==nil,"relative path rejected")
    d["visual"]="the-threads.mp4";d["embeddedCards"]=true
    try raw.write(to:folder.appendingPathComponent("the-threads.mp4"))
    try writeManifest()
    let cards=try make()
    roundTrip(cards)
    require(cards.returnName.hasPrefix("capcut-the-") && cards.prompt.contains("the-threads.mp4") && !cards.prompt.contains("phraseCues"),"cards keep text")
    require((try? make(true))==nil,"no picture accents added to cards")
    require(CapCutHandoff.receiver(for:URL(string:"https://example.org/")!)==nil,"unrelated URLs rejected")
}
do {
    try fixture()
    for arg in CommandLine.arguments.dropFirst() {
        let job=URL(fileURLWithPath:arg,isDirectory:true)
        let plan=job.appendingPathComponent("CapCut/chi-dao.json")
        let data=try Data(contentsOf:plan)
        let obj=try JSONSerialization.jsonObject(with:data) as! [String:Any]
        let accents=(obj["events"] as! [[String:Any]]).count
        let draft=try CapCutHandoff.prepare(job:job,id:job.lastPathComponent,direction:accents>0)
        roundTrip(draft)
        let target=CapCutHandoff.receiver(for:draft.link)
        require(target != nil,"registered desktop app")
        print("Verified installed handler, package hashes, \(accents) accents, \(draft.link.absoluteString.utf8.count) URL bytes. Nothing opened or sent.")
    }
    print("PASS · CapCut composer, URL encoding, media integrity, clips and Threads.")
} catch {print(error.localizedDescription);exit(1)}
