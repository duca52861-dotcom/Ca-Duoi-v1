"""Summarise shot and silence candidates locally. Never send or copy source pixels."""
from core import *
from vendor.study import study
import statistics as stats
def learn(src,tag):
    d=study(src,threshold=.235)
    flags=[0]
    for v in d['change_candidates_s']:
        if v-flags[-1]>.3:flags.append(v)
    flags.append(d['duration_s'])
    spans=[round(b-a,3) for a,b in zip(flags,flags[1:]) if b-a>.25]
    result={'role':tag,'duration':round(d['duration_s'],2),'cuts':len(flags)-2,'median':round(stats.median(spans),2),'q13':[round(x,2) for x in stats.quantiles(spans,n=4)[::2]] if len(spans)>4 else [], 'fractionSilent':round(sum(z-a for a,z in (d['quiet_intervals_s'] or []))/d['duration_s'],3)}
    print(result);write(Path(__file__).parent/'references'/(tag+'.json'),dict(result=result,cuts=flags[1:-1],silence=d['quiet_intervals_s'],settings=d['settings']))
if __name__=='__main__':
    for tag,f in zip(['fishing','food','threads'],sys.argv[1:]):learn(Path(f),tag)
