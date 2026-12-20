"""Locate credited nature and food footage from a named contributor on Internet Archive."""
from __future__ import annotations
from core import *
from net import api,strip_tags
from urllib.parse import quote
CREATOR='Mário J.R. Matos'
ROOT='https://archive.org/'
DICTIONARY={
    'ca chep':'carp','chep koi':'koi','ca koi':'koi','ca chep nhat':'koi','ca chep koi':'koi',
    'ca trong ho':'fish','con ca':'fish','con ong':'bee','ong':'bee','ong mat':'bee','ong nghe':'bumblebee',
    'socola':'chocolate','so co la':'chocolate','banh so co la':'chocolate cake','dau tay':'strawberry',
    'xuc xich':'sausages','xuc xich nuong':'grilled sausages','pho mai':'cheese','phomai':'cheese',
    'hoa qua':'fruit','trai cay':'fruit','dia hoa qua':'fruit','thit nguoi':'ham plate','xa lat':'salad','rau tron':'salad',
    'bo rua':'ladybug','bo que':'stick insect','ga con':'chicks','ga me':'chicken and chicks','vit':'ducks',
    'chim non':'baby birds','to chim':'baby birds','rua nuoc ngot':'turtle','ngua':'horses','cho':'dog','meo':'cat',
    'sao bien':'starfish','bo hung':'dung beetle','dong co':'cows grazing','dau tay roi xuong nuoc':'strawberry',
    'ladybug':'ladybird','coccinellidae':'ladybird','phasmatodea':'stick insect',
    'tho con':'bunnies','tho':'bunnies','rabbit':'bunnies',
    'nong noc':'tadpole','kien lua':'fire ant','hai au':'seagull','mong bien':'seagull',
    'gull':'seagull','ga':'chicken','chu ga con':'chicks','ngua nau':'horses','horse':'horses','rua':'turtle',
    'partridge':'partridge','nhen':'spider','meo nha':'cat','ca chua':'tomato','banh ngot':'cake',
    'banh cupcake':'cupcake','tom hum tren dia':'lobster plate','banh socola':'chocolate cake',
    'sausage':'sausages','koi fish':'koi','common carp':'carp','honey bee':'bee','honeybee':'bee','sushi':'sushi',
}
def catalog():
    p=DATA/'kho-matos.json';d=read(p,{})
    if time.time()-d.get('saved',0)<24*3600 and d.get('rows'):return d['rows']
    query='mediatype:movies AND creator:("'+CREATOR+'") AND title:("stock footage")'
    try:
        response=api(ROOT+'advancedsearch.php',{'q':query,'rows':300,'fl[]':['identifier','title','licenseurl','creator'],'output':'json'},timeout=10)
        rows=[x for x in response['response']['docs'] if x.get('creator')==CREATOR and re.fullmatch(r'[A-Za-z0-9_.-]{5,160}',x.get('identifier',''))]
        if rows:write(p,dict(saved=time.time(),rows=rows))
        return rows
    except (Problem,OSError,KeyError,ValueError,sp.TimeoutExpired):return d.get('rows',[])
def legal(url):
    url=str(url or '').replace('http://','https://').rstrip('/')+'/'
    if url=='https://creativecommons.org/publicdomain/zero/1.0/':return 'CC0 1.0',url
    if re.fullmatch(r'https://creativecommons\.org/licenses/by/[34]\.0/',url):return 'CC BY '+url.split('/')[-2],url
def listings(term,rows=None):
    en=DICTIONARY.get(fold(term),fold(term))
    if not en or len(en.split())>5 or len(en)<3:return []
    if en not in set(DICTIONARY.values())|{'cat','dog','birds','chicks','chicken','koi','cheese','fruit','cake','cows','dung beetle','turtle','lake','strawberries','bees','chocolate','beach','insect','strawberry','fish','carp','starfish','waterfall','salad','horses','chocolate cake','sunset','tomato','cupcakes','ham plate','chocolate fountain','chocolate mix cake','grilled sausages','strawberries','waffle','grapes'}:return []
    def ok(title):
        t=fold(title)
        return all(re.search(r'\b'+re.escape(word)+r'(?:s|es)?\b',t) for word in en.split()) and not re.search(r'\b(?:toy|poster|bride|police|caricature|statue|computer|banan[a] with a duck)\b',t)
    return [d for d in (catalog() if rows is None else rows) if ok(d.get('title','')) and legal(d.get('licenseurl'))]
def candidates(term,original=False):
    found=listings(term)
    out=[]
    for d in found[:4]:
        ident=d['identifier']
        try:r=api(ROOT+'metadata/'+ident,timeout=12)
        except (OSError,sp.TimeoutExpired,Problem):continue
        m=r.get('metadata',{});rights=legal(m.get('licenseurl'))
        if not rights or m.get('mediatype')!='movies' or m.get('identifier')!=ident or m.get('creator')!=CREATOR or not listings(term,[m]):continue
        desc=strip_tags(m.get('description'),340)
        if 'stock footage' not in fold(m['title']) or re.search('not for commercial|rights reserved|noncommercial|non-commercial',desc,re.I):continue
        opts=[]
        for row in r.get('files',[]):
            n=row.get('name','')
            if not n.lower().endswith(('.mp4','.ogv','.webm')) or '/' in n or not re.fullmatch('[a-f0-9]{40}',row.get('sha1','')):continue
            try:sz,h,seconds=int(row['size']),int(row['height']),float(row['length'])
            except (TypeError,ValueError,KeyError):continue
            if not (300<=h<=4320 and 5<=seconds<=300 and 350_000<=sz<=1_000_000_000):continue
            url=ROOT+'download/'+ident+'/'+quote(n,safe='')
            path=CACHE/(key(url)+Path(n).suffix.lower())
            reused=path.is_file() and path.stat().st_size==sz
            if sz>=282_000_000 and not (original or reused):continue
            score=(44 if h>=720 else 2)+min(55,seconds)*.55+(9 if 'videos' in m['title'].lower() else 0)
            score+=min(22,h/98)+(9 if reused else 0)
            label=plain(m['title'],125)+' · '+str(h)+'p'
            opts.append(dict(url=url,name=label,license=rights[0],lurl=rights[1],author=CREATOR,page=ROOT+'details/'+ident,
                description=desc,duration=seconds,ext=Path(n).suffix.lower(),score=round(score,2),size=sz,sha1=row['sha1'],height=h,archive=ident))
        if opts:
            best=max(opts,key=lambda a:a['score']);out.append(best)
            # Keep a real alternate format available if the large transfer fails.
            if best['size']>=282_000_000:
                small=[x for x in opts if x['size']<282_000_000]
                if small:out.append(max(small,key=lambda a:a['score']))
    return sorted(out,key=lambda a:-a['score'])
