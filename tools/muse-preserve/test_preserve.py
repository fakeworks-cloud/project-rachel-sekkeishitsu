import sys, tempfile, unittest, zipfile, os, stat, json, subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import preserve as p
class Checks(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(t.cleanup)
        self.r=Path(t.name)
        self.s=self.r/'private'
        self.d=self.r/'dreams'
        self.m=self.r/'memory'
        self.d.mkdir()
        self.m.mkdir()
        self.f=self.m/'2026-12-15.md'
        self.f.write_text('記録',encoding='utf8')
    def snap(self,base=None):return p.snapshot(self.r,self.s,base)
    def daily(self,n):return self.d/('2026-11-%02d.md'%n if n<=30 else '2026-12-%02d.md'%(n-30))
    def test_partial(self):
        for i in range(1,33):self.daily(i).write_bytes(b'abc')
        base,_=self.snap()
        orig=base.read_bytes()
        self.d.rename(self.r/'old')
        self.d.mkdir()
        for n in (0,1,2):
            if n:self.daily(n).write_bytes(b'abc')
            a,m=self.snap(base)
            self.assertEqual(len(m['diff']['missing']),32-n)
            self.assertEqual(base.read_bytes(),orig)
        self.assertEqual(len(list(self.s.glob('*.zip'))),4)
    def test_same_count(self):
        self.daily(1).write_bytes(b'abc')
        a,_=self.snap()
        self.daily(1).write_bytes(b'abd')
        b,m=self.snap(a)
        self.assertEqual(m['diff']['changed'],['dreams/2026-11-01.md'])
        self.assertEqual(stat.S_IMODE(b.stat().st_mode),0o600)
        self.assertEqual(p.read_zip(b,True),m)
    def test_exclusions(self):
        self.daily(1).write_bytes(b'password=EXAMPLE')
        self.daily(2).write_bytes(b'\x00')
        self.daily(3).write_bytes(b'a'*(p.MAX_FILE+1))
        self.daily(4).symlink_to(self.f)
        (self.d/'other.md').write_bytes(b'other')
        a,m=self.snap()
        self.assertEqual(len(m['files']),1)
        self.assertEqual(sum('excluded' in i for i in m['issues']),4)
        with zipfile.ZipFile(a) as z:self.assertNotIn(b'EXAMPLE',z.read('manifest.json'))
    def test_legacy(self):
        base=self.r/'old.zip'
        with zipfile.ZipFile(base,'w') as z:
            z.writestr('dreams/2026-12-01.md','old')
            z.writestr('../../test','unrelated')
        self.assertEqual(self.snap(base)[1]['diff']['missing'],['dreams/2026-12-01.md'])
    def test_unreadable(self):
        a,_=self.snap()
        with zipfile.ZipFile(a,'w') as z:z.writestr('memory/2026-12-15.md','changed')
        with self.assertRaises(Exception):p.read_zip(a,True)
        self.assertIn('baseline-unreadable',self.snap(a)[1]['issues'])
    def test_empty(self):
        self.f.rename(self.m/'other')
        with self.assertRaises(ValueError):self.snap()
    def test_public_store(self):
        self.s.mkdir()
        self.s.chmod(0o755)
        with self.assertRaises(ValueError):self.snap()
    def test_cli(self):
        self.daily(1).write_bytes(b'abc')
        cmd=[sys.executable,'-IB',p.__file__]
        def run(*args):return subprocess.run(cmd+list(args),capture_output=True).returncode
        args=['--root',self.r,'--store',self.s]
        self.assertEqual(run(*args),2)
        a=next(self.s.glob('*.zip'))
        self.assertEqual(run('--verify',a),2)
        self.assertEqual(run(*args,'--baseline',a),0)
        self.assertEqual(run('--verify',self.r/'none'),1)
    def legacy_zip(self,paths):
        base=self.r/'previous.zip'
        with zipfile.ZipFile(base,'w') as z:
            for path in paths:z.writestr(path,b'old')
        return base
    def test_wrapped(self):
        root='muse-backup-2026-12-14/'
        a=self.legacy_zip([root+'dreams/2026-12-01.md',root+'memory/2026-12-15.md',root+'SOUL.md'])
        self.daily(1).write_bytes(b'abc')
        _,m=self.snap(a)
        self.assertEqual(m['issues'],[])
        self.assertEqual(m['diff'],dict(missing=['dreams/2026-12-01.md'],added=['dreams/2026-11-01.md'],changed=['memory/2026-12-15.md']))
    def test_ambiguity(self):
        for paths in [['a/dreams/2026-01-01.md','b/memory/2026-01-01.md'],
                      ['dreams/2026-01-01.md','a/dreams/2026-01-01.md'],
                      ['a/dreams/2026-01-01.md','memory/2026-01-02.md'],
                      ['a/b/dreams/2026-01-01.md','memory/2026-01-02.md'],
                      ['../dreams/2026-01-01.md']]:
            _,m=self.snap(self.legacy_zip(paths))
            self.assertIn('baseline-unreadable',m['issues'])
            self.assertFalse(m['diff'])
    def test_more_exclusions(self):
        for i,item in enumerate([b'ghp_'+b'x'*36,b'xoxb-'+b'0'*32,b'AIza'+b'X'*35,b'eyJfake.test.value'],1):
            self.daily(i).write_bytes(item)
        self.f.chmod(0o600)
        _,m=self.snap()
        self.assertEqual(len(m['files']),1)
        self.assertEqual(sum('excluded' in i for i in m['issues']),4)
    def test_date_parent(self):
        (self.d/'2026-99-99.md').write_bytes(b'bad')
        self.s=self.s/'more'/'inner'
        a,m=self.snap()
        self.assertIn('dreams/2026-99-99.md:invalid-date',m['issues'])
        self.assertEqual(stat.S_IMODE(a.parent.parent.stat().st_mode),0o700)
    def test_partial_write(self):
        from unittest.mock import patch
        with patch.object(p,'read_zip',side_effect=ValueError('synthetic')):
            with self.assertRaises(ValueError):self.snap()
        self.assertFalse(list(self.s.glob('*.zip')))
        self.assertEqual(len(list(self.s.glob('*.partial'))),1)
    def test_alerts(self):
        self.daily(1).write_bytes(b'old')
        base,_=self.snap()
        def check(label,path):
            result=subprocess.run([sys.executable,'-IB',p.__file__,'--root',self.r,'--store',self.s,'--baseline',base],capture_output=True,text=True)
            self.assertEqual(result.returncode,2)
            self.assertIn(label,result.stdout)
            self.assertIn(path,result.stdout)
        self.daily(2).write_bytes(b'new')
        check('CHANGES:', '2026-11-02.md')
        self.daily(1).write_bytes(b'updated')
        check('CHANGES:', '2026-11-01.md')
        self.d.rename(self.r/'moved')
        check('WARNING:', '2026-11-01.md')
if __name__=='__main__':unittest.main(verbosity=2)
