from core import *
import shorts
p=Path('ui/voices').resolve()
req=[dict(text="Bạn có để ý chi tiết vừa lướt qua không? Bí mật nằm ở đoạn cuối đấy.",voice=v,scale=.92,variation=.22,path=str(p/(str(i)+'.wav'))) for i,v in enumerate(VOICES)]
a=shorts.model_call([R/'models/vietnamese/runtime/bin/python','-B','-s','-u',R/'scripts/vi_voice_worker.py'],'\n'.join(json.dumps(q,ensure_ascii=False) for q in req)+'\n',Path('qa/voices.log'),200)
print(a)
for i,v in enumerate(VOICES):
 f=p/(str(i)+'.wav')
 if not f.is_file():print('MISSING',i,v);continue
 command(['ffmpeg','-nostdin','-loglevel','error','-y','-i',f,'-c:a','aac','-b:a','90k','-af','loudnorm=I=-15:TP=-2:LRA=8','-ar','48000',f.with_suffix('.m4a')])
 f.unlink()
