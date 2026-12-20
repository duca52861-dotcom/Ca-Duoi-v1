"""A small Vietnamese preflight for unattended topic selection and voice-over.

Use intact, accented words. Do not compare their unaccented forms: "buổi",
"lớn", "các" etc. are normal Vietnamese. Never censor the source or votes.
"""
from core import HERE,plain,re
from functools import lru_cache

@lru_cache(maxsize=1)
def pattern():
    names=(HERE/'vendor/offensive-vi.txt').read_text('utf8').splitlines()
    selected={s.strip() for s in names if s.strip() and not s.startswith('#')}
    selected.update(('đồ ngu','đồ chó','ngu như chó','chó đẻ','óc chó','đồ mất dạy','đồ súc vật','cái l*n','thằng đần'))
    return re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(s) for s in sorted(selected,key=lambda s:(-len(s),s)))+r'|đc?m{1,6}|đ[ịi]t [mM][ẹá]|con đ[ĩi]ếm)(?!\w)',re.I)
def flagged(s):
    return bool(pattern().search(plain(s,12000)))
def check(script):
    rows=script.get('beats',[])
    numbers=[str(i) for i,row in enumerate(rows,1) if flagged(row.get('text'))]
    meta=script.get('meta') or {}
    if not numbers and not any(flagged(x) for x in [script.get('title'),meta.get('MO'),meta.get('KET'),meta.get('HOI')]):return ''
    return 'Có từ ngữ thô tục hoặc xúc phạm cần duyệt'+(' ở câu '+', '.join(numbers) if numbers else ' ở phần tiêu đề hoặc thẻ')+'. Kiểm tra trước khi xuất video.'
