"""Versioned, offline editor handoff. Rendering never uploads anything."""
from core import *
from pathlib import Path
def left_ms(fr):return round(fr*1000/30)
class Invisible:
    def __init__(self,style):self.style=style
    def paint(self,*a):pass
def inspect_av(path):
    data=json.loads(command(['ffprobe','-v','error','-of','json','-show_entries','stream=codec_type,width,height,duration,nb_frames,avg_frame_rate,codec_name:format=duration',path]).stdout)
    v=next((s for s in data['streams'] if s['codec_type']=='video'),None)
    a=next((s for s in data['streams'] if s['codec_type']=='audio'),None)
    if not v or not a:raise Problem('Tệp so sánh cần cả hình và tiếng.')
    return dict(width=v['width'],height=v['height'],video_s=round(float(v.get('duration') or data['format']['duration']),4),audio_s=round(float(a.get('duration') or data['format']['duration']),4),fps=v['avg_frame_rate'],codec=v['codec_name'])
def ensure_source(b):
    for s in b.get('assets',[]):
        p=Path(s['path'])
        if not p.is_file() or file_sha(p)!=s.get('sha256'):raise Problem('Cần đúng bản tư liệu gốc để xuất lại hình sạch · '+s['name'])
def video_clean(job,root,b,script,timeline,cuts):
    from cut import encode,make_frames
    if not cuts:raise Problem('Chưa có danh sách dựng.')
    ensure_source(b)
    with tempfile.TemporaryDirectory(prefix='render-',dir=root) as d:
        tmp=Path(d);shutil.copy2(job/'mix.wav',tmp/'mix.wav')
        def create():
            with (tmp/'clips.log').open('wb') as log:yield from make_frames(job,b,timeline,cuts,Invisible(read(job/'look.json',{}).get('style')),log)
        encode(tmp,script,timeline[-1]['frame_out'],create)
        # Retain the original AAC packets so the A/B test has one audio source.
        command(['ffmpeg','-nostdin','-loglevel','error','-y','-i',tmp/'video.mp4','-i',job/'video.mp4','-map','0:v:0','-map','1:a:0','-c','copy','-map_metadata','-1','-movflags','+faststart',root/'hinh-sach.mp4'])
def export_new(job,root):
    b=read(job/'sources.json');s=read(job/'story.json');tl=read(job/'timeline.json')
    if not (s and tl and (job/'video.mp4').is_file() and read(job/'check.json',{}).get('ok')):raise Problem('Xuất bản MP4 hoàn chỉnh trước khi tách lớp.')
    if shutil.disk_usage(root).free<1_200_000_000:raise Problem('Cần thêm dung lượng SSD để tách lớp.')
    thread=b['kind']=='threads'
    cuts=read(job/'edit.json',[]);video=root/('the-threads.mp4' if thread else 'hinh-sach.mp4')
    if thread:shutil.copy2(job/'video.mp4',video)
    else:video_clean(job,root,b,s,tl,cuts)
    info=inspect_av(video);frames=tl[-1]['frame_out'];total=frames/30
    if abs(info['video_s']-total)>.035 or abs(info['audio_s']-total)>.085:raise Problem('Thời lượng hình sạch bị lệch.')
    step(96,'Tách âm thanh, mốc cắt và lớp chữ')
    command(['ffmpeg','-nostdin','-v','error','-y','-i',video,'-vn','-ac','2','-ar','48000','-af',f'apad,atrim=end_sample={frames*1600}',root/'tieng.wav'])
    for name in ('nguon.txt','subtitles.srt','loi-ke.txt','caption.txt'):
        if (job/name).is_file():shutil.copy2(job/name,root/name)
    cues=read(job/'captions.json',[])
    clean_cues=[dict(start=round(x['start'],4),end=round(x['end'],4),text=x['text'],style='narration') for x in cues if x['end']>x['start']]
    clips=[{'id':f'v{i+1}','source':'pic','in':v['frame_in']/30,'out':v['frame_out']/30,'audio':'mute'} for i,v in enumerate(tl)]
    timeline=dict(schema_version=3,meta=dict(title=s['title'],language='vi'),canvas=dict(width=1080,height=1920,fps='30'),sources={'pic':video.name},video=clips,audio={'narration':[dict(id='mix',at=0,file='tieng.wav',duration=total,gain=1)]},subtitles=clean_cues,subtitle_style={'font_name':'Arial','font_size':54,'safe_y':[.68,.77],'primary_color':'#FFFFFF','outline_color':'#152331','outline':3})
    write(root/'timeline.json',timeline)
    path=HERE/'vendor/recapexport/scripts/export_jianying.py'
    out=command([sys.executable,'-B','-s',path,root/'timeline.json','--out-dir',root,'--name','CaDuoi-'+job.name])
    draft=root/('CaDuoi-'+job.name);contents=read(draft/'draft_content.json',{})
    tracks=contents.get('tracks',[]);counts={k:sum(len(t['segments']) for t in tracks if t['type']==k) for k in ('video','audio','text')}
    if counts['video']!=len(tl) or counts['audio']<1 or counts['text']!=len(clean_cues):raise Problem('Bản dự án thiếu lớp hình, âm thanh hoặc chữ.')
    if not (draft/'Resources/local/video'/video.name).exists() or not (draft/'Resources/local/audio/tieng.wav').exists():raise Problem('Bản di động chưa gói đủ tệp.')
    manifest=dict(version=1,job=job.name,title=s['title'],edited=bool(s.get('edited')),visual=video.name,audio='tieng.wav',text='subtitles.srt',media=info,
        cutsMs=[left_ms(x['frame_in']) for x in tl]+[left_ms(frames)],cues=clean_cues,embeddedCards=thread,
        originalHash=file_sha(job/'video.mp4'),cleanHash=file_sha(video),portable=draft.name,tracks=counts,generated=now(),uploaded=False)
    if not thread:
        from typography import captions
        manifest['phraseCues']=[dict(start=x['start'],end=x['end'],text=x['text'],accent=x['scene'] in (tl[0]['id'],tl[-1]['id'])) for x in captions(tl,'capcut')]
    write(root/'dung.json',manifest)
    write(root/'HUONG-DAN.txt',
        'CÁ ĐUỐI V1 · '+s['title']+'\n\n'+('Thẻ và chữ gốc đã nằm trong hình. Tránh chồng thêm phụ đề trùng lời.\n' if thread else 'Hình sạch có sẵn tiếng của bản gốc. Kéo vào CapCut rồi nhập subtitles.srt nếu cần.\n')+
        'Nếu dùng tieng.wav, hãy tắt tiếng gốc trên video để tránh âm thanh lặp.\n'
        'Dự án trong '+draft.name+' có '+str(counts['video'])+' đoạn hình và '+str(counts['text'])+' lớp chữ. Dạng thử nghiệm cho Jianying, độ tương thích tùy phiên bản.\n'
        'dung.json ghi chính xác mốc hình, chữ và tên tệp để chuyển qua plugin chính thức.\n'
        'Dùng tên riêng trong lệnh Codex cho từng bản trả về. Nếu làm thủ công, dùng ban-doi-chieu.mp4 hoặc chọn một tệp MP4 riêng. Mở So sánh A/B sau khi tải xong.\n'
        'Chỉ có thao tác tải lên rõ ràng trong CapCut hoặc Codex mới gửi tư liệu ra ngoài. Xem nguon.txt trước khi đăng.\n')
    return manifest
def pack(job):
    from resources import shared_machine
    dst=job/'CapCut';d=read(dst/'dung.json',{})
    if d and d.get('originalHash')==file_sha(job/'video.mp4') and (dst/d.get('visual','')).is_file() and file_sha(dst/d['visual'])==d.get('cleanHash') and (dst/d['portable']/'draft_content.json').exists():
        return dict(id=job.name,folder=str(dst),tracks=d['tracks'],ready=True)
    if dst.exists():raise Problem('Thư mục CapCut đã thay đổi. Hãy giữ lại hoặc đổi tên thư mục đó trước khi tạo gói mới.')
    with runlock(),shared_machine(job):
        tmp=Path(tempfile.mkdtemp(prefix='.capcut-',dir=job))
        try:
            d=export_new(job,tmp)
            p=tmp/d['portable']/'draft_meta_info.json';meta=read(p);meta['draft_fold_path']=str(dst/d['portable']);write(p,meta)
            tmp.rename(dst)
        except BaseException:
            shutil.rmtree(tmp,ignore_errors=True);raise
    step(100,'Đã lưu bản tách lớp trên Mac')
    return dict(id=job.name,folder=str(dst),tracks=d['tracks'],ready=True)
if __name__=='__main__':print(pack(validated_job(sys.argv[1])))
