import AppKit
@preconcurrency import WebKit
import AVKit
import UniformTypeIdentifiers
import Foundation
import Darwin

typealias Dict = [String: Any]
let home = FileManager.default.homeDirectoryForCurrentUser
let resources = Bundle.main.resourceURL!
let engine = resources.appendingPathComponent("engine")
let runtime = home.appendingPathComponent("Library/Application Support/SubVox/Runtime")
let movies = home.appendingPathComponent("Movies/Cá Đuối v1")
let modelData = home.appendingPathComponent("Library/Application Support/CaDuoi")
let heavy: Set<String> = ["auto","topic","link","query","local","revise","retry","compare","pack","alternative","study","direction"]
let allowed: Set<String> = heavy.union(["scan","cached","library","detail","shots","previewSource","setup","lessons","saveLesson","comparisons","vote","unvote"])
final class Run {
    var task = Process()
    let request: String, action: String
    var job = "", cancelled = false
    var hasTerminal = false
    init(_ id: String, _ command: String) { request=id; action=command }
    func stop() {
        cancelled = true
        let p = task.processIdentifier
        guard p > 1, task.isRunning else {return}
        if getpgid(p)==p { kill(-p,SIGTERM) } else {task.terminate()}
        DispatchQueue.main.asyncAfter(deadline:.now()+3.0) { [self] in
            guard task.isRunning, task.processIdentifier==p else {return}
            if getpgid(p)==p {kill(-p,SIGKILL)} else {kill(p,SIGKILL)}
        }
    }
}

final class App: NSObject, NSApplicationDelegate, WKScriptMessageHandler, WKNavigationDelegate, NSWindowDelegate {
    var window:NSWindow!
    var web:WKWebView!
    var jobs=[String:Run]()
    var player:AVPlayer?
    var panel:NSPanel?
    var token:String?
    var selectedFiles=Set<String>()
    var manualQuit=false
    var comparison:SplitReview?
    func applicationDidFinishLaunching(_ notification: Notification) {
        NSApp.setActivationPolicy(.regular)
        let menu=NSMenu();let appItem=NSMenuItem();menu.addItem(appItem)
        let app=NSMenu();appItem.submenu=app
        app.addItem(withTitle:"Giới thiệu Cá Đuối v1", action:#selector(NSApplication.orderFrontStandardAboutPanel(_:)), keyEquivalent:"")
        app.addItem(.separator());app.addItem(withTitle:"Ẩn Cá Đuối v1",action:#selector(NSApplication.hide(_:)),keyEquivalent:"h")
        app.addItem(withTitle:"Thoát Cá Đuối v1",action:#selector(NSApplication.terminate(_:)),keyEquivalent:"q")
        let edit=NSMenu(title:"Sửa");let editItem=NSMenuItem();menu.addItem(editItem);editItem.submenu=edit
        for (title,sel,key) in [("Hoàn tác","undo:","z"),("Làm lại","redo:","Z"),("Cắt","cut:","x"),("Sao chép","copy:","c"),("Dán","paste:","v"),("Chọn tất cả","selectAll:","a")] {
            edit.addItem(withTitle:title,action:Selector(sel),keyEquivalent:key)
        }
        let view=NSMenu(title:"Cửa sổ");let item=NSMenuItem();menu.addItem(item);item.submenu=view
        view.addItem(withTitle:"Thu nhỏ",action:#selector(NSWindow.performMiniaturize(_:)),keyEquivalent:"m")
        view.addItem(withTitle:"Đóng",action:#selector(NSWindow.performClose(_:)),keyEquivalent:"w")
        NSApp.mainMenu=menu
        let config=WKWebViewConfiguration()
        config.websiteDataStore = .nonPersistent()
        config.userContentController.add(self,name:"caDuoi")
        config.preferences.javaScriptCanOpenWindowsAutomatically=false
        config.mediaTypesRequiringUserActionForPlayback=[]
        web=WKWebView(frame:.zero,configuration:config);web.navigationDelegate=self
        web.setValue(false,forKey:"drawsBackground")
        let rect=NSScreen.main?.visibleFrame ?? NSRect(x:0,y:0,width:1440,height:900)
        let size=NSSize(width:min(1360,rect.width-48),height:min(880,rect.height-34))
        window=NSWindow(contentRect:NSRect(origin:.zero,size:size),styleMask:[.titled,.resizable,.miniaturizable,.closable,.fullSizeContentView],backing:.buffered,defer:false)
        window.title="Cá Đuối v1";window.titlebarAppearsTransparent=true;window.titleVisibility = .hidden
        window.appearance=NSAppearance(named:.aqua);window.delegate=self
        window.minSize=NSSize(width:min(970,size.width),height:min(650,size.height));window.isReleasedWhenClosed=false
        window.backgroundColor=NSColor(srgbRed:0.97,green:0.973,blue:0.967,alpha:1)
        window.contentView=web;window.isMovableByWindowBackground=false
        window.center();window.setFrameAutosaveName("CaDuoiV1Window")
        window.makeKeyAndOrderFront(nil)
        let site=resources.appendingPathComponent("ui")
        web.loadFileURL(site.appendingPathComponent("index.html"),allowingReadAccessTo:site)
        NSApp.activate(ignoringOtherApps:true)
    }
    func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        if let u=navigationAction.request.url,u.isFileURL,u.lastPathComponent=="index.html",u.standardizedFileURL.path.hasPrefix(resources.appendingPathComponent("ui").path+"/") {decisionHandler(.allow)}
        else {decisionHandler(.cancel)}
    }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender:NSApplication)->Bool { true }
    func applicationShouldHandleReopen(_ sender:NSApplication,hasVisibleWindows flag:Bool)->Bool {
        window.makeKeyAndOrderFront(nil);return true
    }
    func confirmStop()->Bool {
        if manualQuit || !jobs.values.contains(where:{heavy.contains($0.action)}) {return true}
        let alert=NSAlert();alert.messageText="Đang dựng video"
        alert.informativeText="Thoát bây giờ sẽ dừng lượt đang chạy. Các bản xuất trước vẫn được giữ."
        alert.addButton(withTitle:"Tiếp tục dựng");alert.addButton(withTitle:"Dừng và thoát")
        if alert.runModal() == .alertSecondButtonReturn {manualQuit=true;return true}
        return false
    }
    func windowShouldClose(_ sender:NSWindow)->Bool {sender !== window || confirmStop()}
    func applicationShouldTerminate(_ sender:NSApplication)->NSApplication.TerminateReply {
        if !confirmStop(){return .terminateCancel}
        for j in jobs.values {j.stop()}
        player?.pause();return .terminateNow
    }
    func send(_ id:String,_ object:Dict) {
        var msg=object;msg["request"]=id
        guard JSONSerialization.isValidJSONObject(msg) else{return}
        web.callAsyncJavaScript("window.receive(message)",arguments:["message":msg],in:nil,in:.page,completionHandler:nil)
    }
    func success(_ id:String,_ data:Any){send(id,["event":"result","data":data])}
    func failure(_ id:String,_ message:String){send(id,["event":"error","message":message])}
    func jobURL(_ name:String)->URL? {
        guard name.range(of:"^[0-9]{8}-[0-9]{6}-[a-f0-9]{4}$",options:.regularExpression) != nil else{return nil}
        let u=movies.appendingPathComponent(name).resolvingSymlinksInPath()
        guard u.deletingLastPathComponent().standardizedFileURL.path.precomposedStringWithCanonicalMapping==movies.resolvingSymlinksInPath().standardizedFileURL.path.precomposedStringWithCanonicalMapping else{return nil}
        return u
    }
    func choose(_ id:String,_ type:String) {
        let op=NSOpenPanel();op.prompt="Chọn";op.canChooseDirectories=false;op.allowsMultipleSelection=false
        op.canCreateDirectories=false;op.resolvesAliases=true
        let exts:[String]
        switch type {
        case "media":op.title="Chọn phim, clip hoặc ảnh";op.allowsMultipleSelection=true;op.canChooseDirectories=true
            exts=["mp4","m4v","webm","mkv","avi","mov","ogv","mpg","mpeg","mts","jpg","jpeg","heic","avif","png","webp","tiff","bmp"]
        case "comic":op.title="Chọn ảnh, thư mục trang truyện hoặc CBZ";op.allowsMultipleSelection=true;op.canChooseDirectories=true
            exts=["png","jpg","jpeg","webp","heic","avif","tiff","bmp","cbz"]
        case "threads":op.title="Chọn video thẻ dọc, JSON, TXT hoặc thư mục ảnh";op.canChooseDirectories=true;exts=["json","txt","mp4","mov","m4v","mkv","webm"]
        case "background":op.title="Video nền cho thẻ";exts=["mp4","mov","m4v"]
        case "reference":op.title="Chọn một video mẫu để đo nhịp";exts=["mp4","m4v","mov","mkv","webm"]
        case "review":op.title="Bản đã xuất từ CapCut";exts=["mp4","m4v","mov"]
        case "subtitle":op.title="Lời thoại có thời gian";exts=["srt"]
        default:failure(id,"Loại tệp chưa được hỗ trợ.");return
        }
        op.allowedContentTypes=exts.compactMap{UTType(filenameExtension:$0)}
        op.beginSheetModal(for:window){[weak self] result in
            guard let self else{return}
            let paths=result == .OK ? op.urls.map{$0.path} : []
            self.selectedFiles.formUnion(paths);self.success(id,paths)
        }
    }
    func showMovie(_ id:String,folder:URL) {
        let file=folder.appendingPathComponent("video.mp4")
        guard FileManager.default.fileExists(atPath:file.path) else {failure(id,"Chưa có MP4 ở bản này.");return}
        playFile(id,file:file,title:"Xem bản dựng  •  Cá Đuối v1",portrait:true)
    }
    func playFile(_ id:String,file:URL,title:String,portrait:Bool) {
        comparison?.win.close();panel?.close();player?.pause();let ply=AVPlayer(url:file);player=ply
        let h=min((window.screen?.visibleFrame.height ?? 850)-115,840)
        let landscapeWidth=min((window.screen?.visibleFrame.width ?? 1200)-98,h*16/9,1130)
        let box=AVPlayerView(frame:NSRect(x:0,y:0,width:portrait ? h*9/16 : landscapeWidth,height:portrait ? h : landscapeWidth*9/16))
        box.videoGravity = .resizeAspect;box.controlsStyle = .floating;box.showsFullScreenToggleButton=true;box.player=ply
        let movie=NSPanel(contentRect:box.frame,styleMask:[.titled,.closable,.resizable],backing:.buffered,defer:false)
        movie.title=title;movie.contentView=box;movie.isReleasedWhenClosed=false
        movie.delegate=self;movie.contentAspectRatio=box.frame.size;movie.center();movie.makeKeyAndOrderFront(nil);panel=movie;ply.play();success(id,true)
    }
    func windowWillClose(_ notification:Notification) {
        if let active=panel,let sender=notification.object as? NSWindow,sender===active {player?.pause();player=nil;panel=nil}
    }
    func auth(_ id:String) {
        let a=NSAlert();a.messageText="Đọc qua Threads API"
        a.informativeText="Nhập token của tài khoản được Meta cấp quyền. Ứng dụng chỉ giữ trong bộ nhớ tới khi thoát hoặc ngắt kết nối. Không lấy cookie. Quyền đọc phản hồi phụ thuộc tài khoản."
        let field=NSSecureTextField(frame:NSRect(x:0,y:0,width:320,height:26));field.placeholderString="Threads access token"
        a.accessoryView=field;a.window.initialFirstResponder=field
        a.addButton(withTitle:"Dùng trong phiên");a.addButton(withTitle:"Hủy")
        a.beginSheetModal(for:window){[weak self] result in
            if result == .alertFirstButtonReturn {
                let v=field.stringValue.trimmingCharacters(in:.whitespacesAndNewlines)
                if v.isEmpty || v.count>5000 || !v.unicodeScalars.allSatisfy({$0.value>=33 && $0.value<=126}) { self?.failure(id,"Chuỗi vừa nhập chưa đúng định dạng.");return }
                self?.token=v
            }
            field.stringValue="";self?.success(id,self?.token != nil)
        }
    }
    func capCutComposer(_ id:String,job:String,direction:Bool,copyOnly:Bool) {
        guard let target=jobURL(job),target.lastPathComponent==job else {failure(id,"Mã bản dựng không hợp lệ.");return}
        DispatchQueue.global(qos:.userInitiated).async { [weak self] in
            let result=Result {try CapCutHandoff.prepare(job:target,id:job,direction:direction)}
            DispatchQueue.main.async { [weak self] in
                guard let self=self else {return}
                do {
                    let draft=try result.get()
                    if copyOnly {
                        let board=NSPasteboard.general
                        board.clearContents()
                        guard board.setString(draft.prompt,forType:.string) else {self.failure(id,"Chưa chép được vào bộ nhớ tạm.");return}
                        self.success(id,["returnName":draft.returnName]);return
                    }
                    guard let app=CapCutHandoff.receiver(for:draft.link) else {throw CapCutHandoff.Issue.noApp}
                    let config=NSWorkspace.OpenConfiguration()
                    config.activates=true
                    NSWorkspace.shared.open([draft.link],withApplicationAt:app,configuration:config) { [weak self] running,error in
                        DispatchQueue.main.async {
                            guard error==nil,running != nil else {self?.failure(id,CapCutHandoff.Issue.noApp.localizedDescription);return}
                            self?.success(id,["returnName":draft.returnName])
                        }
                    }
                } catch {self.failure(id,error.localizedDescription)}
            }
        }
    }
    func userContentController(_ controller:WKUserContentController,didReceive message:WKScriptMessage) {
        guard message.frameInfo.isMainFrame,let body=message.body as? Dict,let id=body["request"] as? String,let action=body["action"] as? String,id.count<80 else{return}
        var req=body;req.removeValue(forKey:"request");req.removeValue(forKey:"token")
        if action=="ready" {success(id,["token":token != nil,"settings":UserDefaults.standard.dictionary(forKey:"preferences") ?? [:]] as Dict);return}
        if action=="save" {
            var clean:Dict=[:];let values=req["settings"] as? Dict ?? [:]
            for k in ["speed","seconds","count","voice","channel","framing","music","transcribe","motionOnly","requireReplies","original","order","style","writer","source","coach","guides","rhythm","storyMode","useLessons"] {if let x=values[k],(x is NSNumber || ((x as? String)?.count ?? 201) < 200){clean[k]=x}}
            UserDefaults.standard.set(clean,forKey:"preferences");success(id,true);return
        }
        if action=="pick" {choose(id,req["kind"] as? String ?? "media");return}
        if action=="auth" {auth(id);return}
        if action=="forget" {token=nil;success(id,false);return}
        if action=="capCutDraft" || action=="capCutCopy" {
            capCutComposer(id,job:body["job"] as? String ?? "",direction:body["direction"] as? Bool ?? false,copyOnly:action=="capCutCopy");return
        }
        if action=="copy" {
            let t=(body["text"] as? String) ?? "";NSPasteboard.general.clearContents()
            NSPasteboard.general.setString(String(t.prefix(20000)),forType:.string);success(id,true);return
        }
        if action=="playSource" {
            guard let name=body["job"] as? String, let u=jobURL(name),let key=body["key"] as? String,
                  key.range(of:"^[0-9a-f]{20}$",options:.regularExpression) != nil else {failure(id,"Mốc hình không hợp lệ.");return}
            let file=u.appendingPathComponent("Xem-lai.noindex").appendingPathComponent(key+".mp4")
            guard file.resolvingSymlinksInPath().path.precomposedStringWithCanonicalMapping==file.standardizedFileURL.path.precomposedStringWithCanonicalMapping,
                  FileManager.default.fileExists(atPath:file.path) else {failure(id,"Chưa có đoạn gốc để xem.");return}
            let t=max(0, min(15000, body["start"] as? Double ?? 0))
            let stamp=String(format:"%02d:%02d",Int(t)/60,Int(t)%60)
            playFile(id,file:file,title:"Cảnh gốc từ "+stamp+"  •  Cá Đuối v1",portrait:body["portrait"] as? Bool ?? false)
            return
        }
        if action=="openSamples" {
            let file=movies.appendingPathComponent("Xem mẫu.html")
            guard file.resolvingSymlinksInPath().path.precomposedStringWithCanonicalMapping==file.standardizedFileURL.path.precomposedStringWithCanonicalMapping,
                  let attrs=try? FileManager.default.attributesOfItem(atPath:file.path),
                  attrs[.type] as? FileAttributeType == .typeRegular,
                  let size=attrs[.size] as? NSNumber, size.intValue<2_000_000,
                  let page=try? String(contentsOf:file,encoding:.utf8),
                  page.contains("<title>Cá Đuối · Phòng xem</title>"),
                  NSWorkspace.shared.open(file) else {failure(id,"Không mở được phòng xem. Bạn vẫn có thể chọn video trong Thư viện.");return}
            success(id,true);return
        }
        if action=="openLibrary" {try? FileManager.default.createDirectory(at:movies,withIntermediateDirectories:true);NSWorkspace.shared.open(movies);success(id,true);return}
        if action=="guide" {NSWorkspace.shared.open(resources.appendingPathComponent("Huong-dan.html"));success(id,true);return}
        if action=="sourceLink" {
            guard let raw=body["url"] as? String,let u=URL(string:raw),u.scheme=="https",u.user==nil,u.password==nil,let h=u.host,
                ["archive.org","oceanexplorer.noaa.gov","morevnaproject.org","blender.org","threads.com","threads.net","google.com","wikipedia.org","wikimedia.org","flickr.com","peppercarrot.com","creativecommons.org","support.google.com","developers.facebook.com","github.com","nasa.gov","openverse.org","capcut.com","news.ncsu.edu","doc.govt.nz","maff.go.jp","loc.gov","nationalzoo.si.edu","nps.gov","doi.gov"].contains(where:{h==$0 || h.hasSuffix("."+$0)}) else {failure(id,"Liên kết này cần được kiểm tra.");return}
            NSWorkspace.shared.open(u);success(id,true);return
        }
        if ["showPack","showVote","pairPlay"].contains(action) {
            guard let name=body["job"] as? String,let u=jobURL(name) else {failure(id,"Mã bản dựng không hợp lệ.");return}
            if action=="showPack" {
                let dest=u.appendingPathComponent("CapCut")
                guard FileManager.default.fileExists(atPath:dest.appendingPathComponent("dung.json").path) else{failure(id,"Chưa có gói tách lớp.");return}
                NSWorkspace.shared.open(dest);success(id,true);return
            }
            guard let key=body["pair"] as? String,key.range(of:"^[a-f0-9]{16}$",options:.regularExpression) != nil else {failure(id,"Mã cặp chưa đúng.");return}
            let folder=u.appendingPathComponent("So-sanh").appendingPathComponent(key)
            let files=["A.mp4","B.mp4"].map{folder.appendingPathComponent($0)}
            guard files.allSatisfy({$0.resolvingSymlinksInPath().path.precomposedStringWithCanonicalMapping==$0.standardizedFileURL.path.precomposedStringWithCanonicalMapping && FileManager.default.fileExists(atPath:$0.path)}) else{failure(id,"Không thấy đủ hai bản trong thư mục so sánh.");return}
            if action=="showVote",let pick=body["pick"] as? String,["A","B"].contains(pick){
                NSWorkspace.shared.activateFileViewerSelecting([files[pick=="A" ? 0:1]]);success(id,true);return
            }
            guard let sec=body["seconds"] as? Double,sec>0,sec<190 else{failure(id,"Thiếu độ dài cặp dựng.");return}
            player?.pause();comparison?.win.close()
            let ab=SplitReview(files:files,seconds:sec,screen:window.screen)
            ab.finish={[weak self] t in
                self?.window.makeKeyAndOrderFront(nil)
                self?.web.callAsyncJavaScript("window.reviewMark(pair,at)",arguments:["pair":key,"at":t],in:nil,in:.page,completionHandler:nil)
            }
            comparison=ab;success(id,true);return
        }
        if action=="show" || action=="play" {
            guard let name=body["job"] as? String,let u=jobURL(name) else {failure(id,"Mã bản dựng không hợp lệ.");return}
            if action=="play" {showMovie(id,folder:u);return}
            let target=u.appendingPathComponent("video.mp4")
            if FileManager.default.fileExists(atPath:target.path) {NSWorkspace.shared.activateFileViewerSelecting([target])} else {NSWorkspace.shared.open(u)}
            success(id,true);return
        }
        if action=="cancel" {
            if let rid=body["target"] as? String,let running=jobs[rid] {running.stop();success(id,true)} else {success(id,false)}
            return
        }
        guard allowed.contains(action) else{failure(id,"Thao tác chưa hỗ trợ.");return}
        if heavy.contains(action) && jobs.values.contains(where:{heavy.contains($0.action)}) {failure(id,"Đang có một lượt dựng trên máy.");return}
        var paths=(body["files"] as? [String]) ?? []
        for key in ["subtitle","background"] {if let p=body[key] as? String,!p.isEmpty {paths.append(p)}}
        guard paths.allSatisfy({selectedFiles.contains($0)}) else{failure(id,"Hãy chọn tệp bằng cửa sổ trên máy.");return}
        if let key=token,(req["useMeta"] as? Bool)==true,["scan","topic","auto"].contains(action){req["token"]=key}
        execute(id,action,req)
    }
    func execute(_ id:String,_ action:String,_ request:Dict) {
        let run=Run(id,action);let proc=run.task
        let python=runtime.appendingPathComponent(".venv/bin/python")
        guard FileManager.default.isExecutableFile(atPath:python.path) else{failure(id,"Không tìm thấy môi trường Python của SubVox trên máy này.");return}
        proc.executableURL=python;proc.arguments=["-B","-s","-u",engine.appendingPathComponent("main.py").path]
        proc.currentDirectoryURL=engine
        proc.environment=["HOME":home.path,"SHORTS_RUNTIME":runtime.path,"PATH":"/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin","PYTHONUTF8":"1","TMPDIR":NSTemporaryDirectory(),"LC_ALL":"en_US.UTF-8","CADUOI_HOST":"1"]
        let output=Pipe(),input=Pipe();proc.standardOutput=output;proc.standardInput=input;proc.standardError=FileHandle.nullDevice
        guard let data=try? JSONSerialization.data(withJSONObject:request),data.count<=1_999_980 else{failure(id,"Yêu cầu này quá dài.");return}
        do{try proc.run()}catch{failure(id,"Không khởi động được bộ dựng. "+error.localizedDescription);return}
        jobs[id]=run
        DispatchQueue.global(qos:.userInitiated).async {
            try? input.fileHandleForWriting.write(contentsOf:data);try? input.fileHandleForWriting.close()
            let stream=output.fileHandleForReading;var buffer=Data()
            while true {
                let chunk=stream.availableData
                if chunk.isEmpty {break}
                buffer.append(chunk)
                while let end=buffer.firstIndex(of:10) {
                    let line=buffer.prefix(upTo:end)
                    if let obj=try? JSONSerialization.jsonObject(with:line) as? Dict {
                        DispatchQueue.main.async { [weak self] in
                            guard let self else{return}
                            let event=obj["event"] as? String
                            if event=="job" {run.job=obj["id"] as? String ?? ""}
                            if event=="result" || event=="error" {run.hasTerminal=true;self.jobs.removeValue(forKey:id)}
                            if !run.cancelled {self.send(id,obj)}
                        }
                    }
                    buffer.removeSubrange(...end)
                }
            }
            proc.waitUntilExit()
            DispatchQueue.main.async { [weak self] in
                guard let self else{return}
                self.jobs.removeValue(forKey:id)
                if run.cancelled {
                    if !run.job.isEmpty {self.execute("internal-"+id,"cancelled",["action":"cancelled","job":run.job])}
                    self.send(id,["event":"cancelled","id":run.job])
                } else if !run.hasTerminal {self.failure(id,"Bộ xử lý đã dừng. Mở Thư viện để kiểm tra bản vừa lưu.")}
            }
        }
    }
}
let app=NSApplication.shared
let delegate=App()
app.delegate=delegate
app.run()

