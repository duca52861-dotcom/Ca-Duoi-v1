"""35B SSD admission failures are retried only before the first output token."""
from test_engine import Case,writer,mock,Problem

DENIED='Qwen slab admission decision=deny\nQwen guarded cache froze at 0 expert slots\nQwen Metal batched prefill failed at position 0'
def state(a=6.1,pressure=1,swap=90,total=16):
    return dict(available=a,pressure=pressure,swap=swap,total=total)
class Admission(Case):
    def test_only_known_failure(self):
        self.assertTrue(writer.initial_cache_denied(1,'',DENIED))
        for data in [(1,'lời',DENIED),(0,'',DENIED),(-9,'',DENIED),(1,'','unrelated'),(1,'',DENIED.replace('at position 0','at position 5')),(1,'',DENIED.replace('0 expert','3 expert'))]:
            self.assertFalse(writer.initial_cache_denied(*data))
    def test_headroom_must_recover(self):
        with mock.patch('writer.time.sleep'),mock.patch('writer.room',return_value=True) as room:
            for x in [state(),state(6.9,2),state(6.9,1,157),state(6.8,1,80,0)]:
                with mock.patch('writer.sample',return_value=x) as sampled:
                    self.assertFalse(writer.recovered_for_retry(state()))
                    self.assertLessEqual(sampled.call_count,14)
            room.assert_not_called()
            with mock.patch('writer.sample',side_effect=[state(6.2),state(6.72)]):
                self.assertTrue(writer.recovered_for_retry(state()))
                room.assert_called_once_with('ssd')
    def test_retry_once_preserves_log(self):
        d=self.p/'decisions';d.mkdir()
        def fail(job,args,log,out,budget):
            log.write_text(DENIED)
            out.write_text('')
            return 1,''
        with mock.patch('writer.run_writer',side_effect=fail) as run,mock.patch('writer.recovered_for_retry',return_value=True),mock.patch('writer.step'):
            self.assertEqual(writer.write_with_retry(self.p,'concept',[],120),(1,'',2))
            self.assertEqual(run.call_count,2)
            self.assertEqual((d/'concept-initial-denial.log').read_text(),DENIED)
            self.assertEqual((d/'concept.log').read_text(),DENIED)
    def test_monitor_abort_propagates(self):
        with mock.patch('writer.run_writer',side_effect=Problem('Đã lưu')) as run,mock.patch('writer.recovered_for_retry') as wait:
            self.assertRaises(Problem,writer.write_with_retry,self.p,'concept',[],120)
            wait.assert_not_called()
            self.assertEqual(run.call_count,1)
    def test_decode_and_success_are_never_replayed(self):
        for ret in ((0,'câu'),(1,'dở dang')):
            with mock.patch('writer.run_writer',return_value=ret) as run,mock.patch('writer.recovered_for_retry') as wait:
                self.assertEqual(writer.write_with_retry(self.p,'concept',[],120),(*ret,1))
                wait.assert_not_called()
                self.assertEqual(run.call_count,1)

