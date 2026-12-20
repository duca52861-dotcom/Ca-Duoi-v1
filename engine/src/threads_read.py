"""Optional one-shot reader for Meta's documented API. No session access, posting or scheduling."""
from pathlib import Path
from datetime import datetime
from urllib.request import Request, build_opener, HTTPRedirectHandler, ProxyHandler
from urllib.parse import urlencode
from urllib.error import HTTPError,URLError
import argparse,json,os,re,sys,getpass
ROOT=Path(__file__).resolve().parent.parent
HOST='https://graph.threads.com/'
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def media_id(s):
    if not isinstance(s,str) or not re.fullmatch('[1-9][0-9]{0,29}',s):raise ValueError('Cần ID bài dạng số do API trả về. Không dùng đường dẫn hoặc tên tài khoản.')
    return s
def read_api(src,params,token):
    if not (src=='keyword_search' or re.fullmatch('[1-9][0-9]{0,29}(/conversation)?',src)):raise ValueError('Điểm truy cập không hỗ trợ.')
    req=Request(HOST+src+'?'+urlencode(params),headers={'Accept':'application/json','Authorization':'Bearer '+token},method='GET')
    op=build_opener(ProxyHandler({}),NoRedirect())
    try:
        with op.open(req,timeout=22) as response:
            obj=json.loads(response.read(6_000_000))
    except HTTPError as e:
        raise RuntimeError('Threads API từ chối hoặc tạm ngừng. HTTP '+str(e.code)+'. Kiểm tra quyền, chủ bài và thời hạn đăng nhập. Không thử đường truy cập khác.') from None
    except (URLError,ValueError,TimeoutError):raise RuntimeError('Không đọc được phản hồi hợp lệ từ Meta. Chưa lưu nội dung.') from None
    if not isinstance(obj,dict) or 'error' in obj:raise RuntimeError('Không có dữ liệu dùng được. Kiểm tra quyền trong ứng dụng Meta.')
    return obj
def slim(d):
    if not isinstance(d,dict):raise ValueError('Thẻ API không hợp lệ.')
    return {k:d[k] for k in ['id','text','timestamp','permalink','has_replies'] if k in d}
def search(phrase,sort,api,limit=15):
    if sort not in ('RECENT','TOP') or not 1<=limit<=50 or not 1<=len(phrase.strip())<=160:raise ValueError('Kiểm tra từ khoá và giới hạn.')
    obj=api('keyword_search',{'q':phrase.strip(),'search_type':sort,'limit':limit,'fields':'id,text,timestamp,permalink,has_replies'})
    return {'search_type':sort,'query':phrase,'data':[slim(r) for r in obj.get('data',[])[:limit]],'more':bool(obj.get('paging',{}).get('next'))}
def conversation(mid,api,pages=3):
    mid=media_id(mid)
    if not 1<=pages<=5:raise ValueError('Đọc tối đa 5 trang trong lượt thủ công.')
    post=slim(api(mid,{'fields':'id,text,permalink,timestamp'}))
    if str(post.get('id'))!=mid or not (post.get('text') or '').strip(): raise ValueError('Không thấy bài dạng chữ khớp ID.')
    params={'fields':'id,text,replied_to,root_post,timestamp,permalink,is_reply','reverse':'false','limit':50}
    replies=[];seen=set();cursors=set();more=False;skipped=0
    for step in range(pages):
        obj=api(mid+'/conversation',dict(params))
        for row in obj.get('data',[]):
            r=slim(row)
            if not r.get('id') or not isinstance(r.get('text'),str) or not r['text'].strip() or str(r['id']) in seen:skipped+=1;continue
            parent=row.get('replied_to')
            if isinstance(parent,dict):parent=parent.get('id')
            root=row.get('root_post')
            if isinstance(root,dict):root=root.get('id')
            if not parent or (root and str(root)!=mid):skipped+=1;continue
            r['parent_id']=str(parent);replies.append(r);seen.add(str(r['id']))
        pg=obj.get('paging',{});nxt=pg.get('cursors',{}).get('after');more=bool(pg.get('next'))
        if not more or not isinstance(nxt,str) or not nxt or nxt in cursors:break
        cursors.add(nxt);params['after']=nxt
    if not replies:raise ValueError('Không có câu trả lời dạng chữ kèm mã cha trong phạm vi quyền. Dùng ảnh hoặc nguồn được cấp.')
    return {'post':post,'replies':replies,'partial':more,'skipped':skipped,'read_pages':step+1,
            'meta':{'NGUON':'Trích thảo luận · bản nháp','GHI_CHU':'Dữ liệu do API trả về, có thể không đầy đủ. Không suy ra lượt tim từ thứ tự. Kiểm tra quyền sử dụng.'}}
def choice_rows(found):
    return [r for r in found['data'] if str(r.get('text') or '').strip() and r.get('has_replies') is not False and re.fullmatch(r'[1-9][0-9]{0,29}',str(r.get('id','')))]
def pick_one(found,auto=False,ask=input):
    eligible=choice_rows(found)
    if not eligible:raise ValueError('Chưa thấy bài có chữ và có thể có trả lời. Thử từ khoá khác.')
    for i,r in enumerate(eligible,1):
        txt=' '.join(str(r['text']).split())
        print(f"{i}.",''.join(c for c in txt if c.isprintable())[:142])
    n='1' if auto else ask('Chọn số thứ tự của một bài được phép dùng, hoặc Enter để dừng: ').strip()
    if not n.isdigit() or not 1<=int(n)<=len(eligible):raise ValueError('Chưa chọn bài nào.')
    return media_id(str(eligible[int(n)-1]['id']))
def draft(phrase,api,auto=False,pages=3,limit=15,ask=input):
    found=search(phrase,'TOP',api,limit)
    mid=pick_one(found,auto,ask)
    result=conversation(mid,api,pages)
    result['discovery']={'query':phrase,'search_type':'TOP','selected_id':mid,
            'selection':'first_text_candidate' if auto else 'manual','returned':len(found['data']),'more':found['more']}
    return result
def persist(data,mode,dst):
    dst.mkdir(exist_ok=True)
    path=dst/(mode+'-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.json')
    with os.fdopen(os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),'w') as f:json.dump(data,f,ensure_ascii=False,indent=2)
    return path
def launch_args(path,count,import_only,reveal):
    args=[str(ROOT/'tao-short'),'--json',str(path),'--count',str(count)]
    if import_only:args.append('--import-only')
    if reveal:args.append('--reveal')
    if (ROOT/'nen.mp4').is_file():args+=['--background',str(ROOT/'nen.mp4')]
    return args
def main():
    p=argparse.ArgumentParser(description='Đọc một lần qua Threads API chính thức. Không đăng, không lấy cookie.')
    act=p.add_subparsers(dest='cmd',required=True)
    s=act.add_parser('search');s.add_argument('keyword');s.add_argument('--sort',choices=['TOP','RECENT'],default='TOP');s.add_argument('--limit',type=int,default=15)
    c=act.add_parser('conversation');c.add_argument('id',type=media_id);c.add_argument('--pages',type=int,default=3)
    d=act.add_parser('draft',help='Tìm một bài, lấy phản hồi được cấp quyền và gọi bộ dựng trên Mac.')
    d.add_argument('keyword');d.add_argument('--pages',type=int,choices=range(1,6),default=3)
    d.add_argument('--limit',type=int,default=15);d.add_argument('--count',type=int,choices=range(1,9),default=3)
    d.add_argument('--first',action='store_true',help='Chọn bài chữ đầu tiên không bị đánh dấu là không có trả lời. Chỉ thử đúng một bài.')
    d.add_argument('--import-only',action='store_true',help='Dừng sau khi tạo bản văn bản để kiểm tra.')
    d.add_argument('--reveal',action='store_true',help='Hiện kết quả trong Finder.')
    args=p.parse_args()
    if not sys.stdin.isatty():sys.exit('Hãy chạy trên Terminal để nhập token OAuth ẩn. Không đặt token trong lệnh hoặc tệp.')
    token=getpass.getpass('Threads OAuth token (chỉ dùng trong lượt này, không lưu): ').strip()
    if not token or re.search(r'[^\x21-\x7E]',token):sys.exit('Chưa có token hợp lệ. Đã dừng mà không liên hệ Meta.')
    api=lambda s,p:read_api(s,p,token)
    if args.cmd=='draft':data=draft(args.keyword,api,args.first,args.pages,args.limit)
    elif args.cmd=='search':data=search(args.keyword,args.sort,api,args.limit)
    else:data=conversation(args.id,api,args.pages)
    del api,token
    path=persist(data,args.cmd,ROOT/'imports')
    print('Đã lưu',path,flush=True)
    if args.cmd=='search':
        for row in data['data']:
            txt=' '.join(str(row.get('text','')).split())
            print(str(row.get('id')),'·',''.join(c for c in txt if c.isprintable())[:100])
    else:
        print(len(data['replies']),'phản hồi nhận được. Còn trang sau:',data['partial'],flush=True)
        if args.cmd=='draft':
            argv=launch_args(path,args.count,args.import_only,args.reveal)
            os.execv(argv[0],argv)
        print('./tao-short --json '+str(path.relative_to(ROOT))+' --import-only')
if __name__=='__main__':
    try:main()
    except (ValueError,RuntimeError,KeyboardInterrupt,EOFError) as e:sys.exit('Đã dừng. '+str(e))
