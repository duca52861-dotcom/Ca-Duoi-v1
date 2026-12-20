"""Small, private side-by-side previews of OCR sources. Never part of publication media."""
from core import *
import base64,io
from PIL import Image,ImageOps
ROWS={'open':'MO','main':'Y','reply':'DAP'}
def card_name(s):
    return bool(isinstance(s,str) and re.fullmatch(r'\d{1,3}(?:[-_.]\d{1,2})?\.(?:png|webp|heic|jpe?g)',s,re.I))
def attach(beats,rows):
    # Text identity rather than ordinal number. Reranking or rejecting a comment
    # can change its ordinal, and replies have separate original images.
    def norm(t):return ' '.join(unicodedata.normalize('NFC',str(t or '')).casefold().split())
    for z in beats:
        if z.get('ocrFile') or z.get('kind') not in ROWS:continue
        hits=[v for v in rows if v.get('kind')==ROWS[z['kind']] and norm(v['text'])==norm(z['text']) and card_name(v.get('file'))]
        if len(hits)==1:z['ocrFile']=hits[0]['file']
def preview(file):
    try:
        if file.is_symlink() or not file.is_file() or file.stat().st_size>25_000_000:return b''
        with Image.open(file) as src:
            if src.width*src.height>22_000_000:return b''
            src.draft('RGB',(940,1000))
            img=ImageOps.exif_transpose(src).convert('RGB')
            img.thumbnail((940,1000),Image.Resampling.LANCZOS)
            buf=io.BytesIO()
            img.save(buf,'JPEG',quality=86,optimize=True)
            if buf.tell()<=285_000:return buf.getvalue()
            buf=io.BytesIO();img.thumbnail((750,800));img.save(buf,'JPEG',quality=72)
            return buf.getvalue() if buf.tell()<285_000 else b''
    except (OSError,ValueError,Image.DecompressionBombError):return b''
def safe_dir(job,name):
    d=job/name
    return d.is_dir() and not d.is_symlink() and d.resolve().parent==job.resolve()
def proof_bytes(job,fn):
    if not card_name(fn):return b''
    if safe_dir(job,'doi-chieu'):
        p=job/'doi-chieu'/(fn+'.jpg')
        if p.is_file() and not p.is_symlink() and p.stat().st_size<=285_000:
            data=p.read_bytes()
            if data.startswith(b'\xff\xd8\xff'):return data
    if safe_dir(job,'the-nguon'):return preview(job/'the-nguon'/fn)
    return b''
def keep(job,beats,rows,folder=None,old=None):
    attach(beats,rows)
    for v in beats:
        fn=v.get('ocrFile')
        if not card_name(fn):continue
        data=proof_bytes(old,fn) if old else (preview(folder/fn) if folder else b'')
        if data:
            d=job/'doi-chieu';d.mkdir(exist_ok=True,mode=0o700)
            if not safe_dir(job,'doi-chieu'):continue
            target=d/(fn+'.jpg')
            if not target.exists() and not target.is_symlink():target.write_bytes(data)
def public(job,beats):
    rows=read(job/'ocr-body.json',[])
    if not rows:return {}
    attach(beats,rows)
    byfile={r['file']:r for r in rows if card_name(r.get('file'))}
    result={};remaining=3_500_000
    for v in beats:
        fn=v.get('ocrFile')
        if fn not in byfile or byfile[fn]['kind']!=ROWS.get(v['kind']):continue
        z=byfile[fn];data=proof_bytes(job,fn) if remaining>0 else b''
        remaining-=len(data)
        result[v['id']]=dict(file=fn,ocr=plain(z['text'],700),like=z.get('like_hint'),notes=[plain(a,185) for a in z.get('warnings',[])[:5]],image=('data:image/jpeg;base64,'+base64.b64encode(data).decode('ascii')) if data else '')
    return result
