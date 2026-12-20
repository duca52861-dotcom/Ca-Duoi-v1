"""Check scale and currency claims in Vietnamese, including words spoken by TTS."""
import re,unicodedata
from vendor.vn_numbers import VietnameseTextProcessor
NUM=VietnameseTextProcessor()
INTEGER=r'(?:[0-9]{1,3}(?:[., ][0-9]{3})+|[0-9]{1,12})'
DIGITS=r'(?<![\w.,])'+INTEGER+r'(?:[,.][0-9]{1,2})?(?![0-9]|[,.][0-9])'
AMOUNT=re.compile(DIGITS+r'(?:\s*(?:%|đ|₫|vnd|usd|đồng|đô la|đô-la))?(?!\w)',re.I)
SCALE=r'(?:trăm|nghìn|triệu|tỷ)'
BASE=r'(?:không|một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười|mươi|mốt|tư|lăm|lẻ|phẩy)'
WORDS=r'(?:'+BASE+'|'+SCALE+')'
SIZE=re.compile(r'\b(?:'+WORDS+r'\s+){1,11}(?:nghìn|triệu|tỷ|trăm|phần trăm|đồng|đô la|ki lô gam|ki lô mét|mét|héc ta|độ c)\b')
def say(value):
    value=re.sub(r'(?<=[0-9])[., ](?=[0-9]{3}(?:[., ]|$))','',value)
    p=re.split(r'[,.]',value)
    return NUM.number_to_words(p[0])+(' phẩy '+' '.join(NUM.DIGITS[x] for x in p[1]) if len(p)==2 else '')
def shorthand(line):
    # Expand Vietnamese price abbreviations only after a numeric token.
    return re.sub(r'(?<=\d)\s*(k|tr)(?=\s|[,.!?]|$)',lambda m:' nghìn' if m[1].lower()=='k' else ' triệu',line,flags=re.I)
def normalize(line):
    line=shorthand(line)
    def part(m):
        q=m[0]
        a=re.match(DIGITS,q).group(0)
        u=q[len(a):].strip().casefold()
        unit={'%':'phần trăm','₫':'đồng','đ':'đồng','vnd':'đồng','usd':'đô la','đô-la':'đô la'}.get(u,u)
        return say(a)+(' '+unit if unit else '')
    return AMOUNT.sub(part,line)
POWERS={'nghìn':1000,'triệu':10**6,'tỷ':10**9}
def canonical(s):
    s=shorthand(unicodedata.normalize('NFC',s).casefold())
    s=re.sub(r'\b(?:đô-la|usd)\b','đô la',s)
    s=re.sub(r'\b(?:vnd)\b|₫','đồng',s)
    s=re.sub(r'\bngàn\b','nghìn',s)
    s=re.sub(r'\btỉ\b','tỷ',s)
    s=re.sub(r'\blinh\b','lẻ',s)
    # Integer arithmetic avoids rounding a fractional million into another price.
    def expand(m):
        major,minor,scale=m.groups()
        return str((int(major)*10**len(minor)+int(minor))*POWERS[scale]//10**len(minor))
    s=re.sub(r'(?<![\w.,])(\d{1,5})[.,](\d{1,2})\s+(nghìn|triệu|tỷ)\b',expand,s)
    small={word:int(i) for i,word in NUM.DIGITS.items()}
    def spoken(m):
        major,minor,scale=m.groups()
        return str((small[major]*10+small[minor])*POWERS[scale]//10)
    one='('+'|'.join(small)+')'
    s=re.sub(r'\b'+one+r' phẩy '+one+r' (nghìn|triệu|tỷ)\b',spoken,s)
    return s
def text(s):
    return ' '.join(normalize(canonical(s)).split())
def scaled(line):
    r=text(line)
    amounts=[]
    for m in SIZE.finditer(r):
        v=m[0].strip()
        if v.startswith('không ') and not v.startswith('không trăm '):v=v[6:]
        if v.startswith('năm ') and v.split()[1] in ('một','hai','ba','bốn','năm','sáu','bảy','tám','chín'):v=v[4:]
        if len(v.split())<2:continue
        if v.endswith(' đồng') and re.match(r'\s+(?:nghiệp|minh|đội|hương|chí|hồ|cỏ|bằng|phục|loạt|môn|bào|hành|âm|tình|ý)\b',r[m.end():]):continue
        if v.endswith(' trăm') and re.match(r'\s+(?:lẻ|mười|mươi|một|hai|ba|bốn|năm|sáu|bảy|tám|chín)\b',r[m.end():]):continue
        if v.endswith((' nghìn',' triệu',' tỷ',' trăm')) and r[m.end():].startswith(' đồng'):v+=' đồng'
        amounts.append(v)
    return set(amounts)
# Keep metric quantities paired with their own units. A match inside the
# spoken form of a larger number ("ba mươi" in 4735) is not evidence of 30 cm.
UNITS={
    'cm':r'cm|centimet(?:er|re)s?|xen(?: |-)?ti(?: |-)?mét|xăng(?: |-)?ti(?: |-)?mét',
    'mm':r'mm|millimet(?:er|re)s?|mi(?: |-)?li(?: |-)?mét',
    'km':r'km|kilomet(?:er|re)s?|ki(?: |-)?lô(?: |-)?mét',
    'kg':r'kg|kilograms?|ki(?: |-)?lô(?: |-)?gam',
    'm':r'm|mét|met(?:er|re)s?'}
METRIC=re.compile('('+DIGITS+r')\s*('+'|'.join(UNITS.values())+r')\b',re.I)
def metric_claims(s):
    def unit(raw):
        return next(k for k,v in UNITS.items() if re.fullmatch(v,raw,re.I))
    return {(say(number),unit(name)) for number,name in METRIC.findall(unicodedata.normalize('NFC',str(s)))}
def missing(line,corpus):
    evidence=text(corpus);supported=scaled(corpus)
    unknown=set()
    measured=metric_claims(line)
    if measured:
        for n,unit in measured-metric_claims(corpus):
            if not re.search(r'(?<!\w)'+re.escape(n)+r'\s+(?:'+UNITS[unit]+r')\b',canonical(corpus)):
                unknown.add(n+' '+unit)
    for amount in scaled(line):
        # Amount and unit are one claim. A bare number elsewhere is insufficient.
        if amount in supported:continue
        if amount+' đồng' in supported:continue
        if amount.endswith(' đồng') and amount[:-5] in supported and re.search(r'\b(?:giá|bán|trả|mua|tiền|đồng|vnd)\b',evidence):continue
        if amount.endswith(' mét') and ((amount[:-4],'m') in metric_claims(corpus) or re.search(r'(?<!\w)'+re.escape(amount[:-4])+r' (?:meters?|metres?)\b',evidence)):continue
        unknown.add(amount)
    for match in AMOUNT.finditer(canonical(line)):
        v=match[0];z=text(v)
        if not re.search(r'(?<!\w)'+re.escape(z)+r'(?!\w)',evidence) and not any(z in a or a in z for a in unknown):unknown.add(v.strip())
    return unknown
