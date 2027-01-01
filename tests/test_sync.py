"""Local Git repositories exercise sync without a network or write token."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest
import subprocess

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
from sync import LOCK, git, synchronize, plan_update, fingerprint
from upstream import project


def write(root,name,data):
    file=root/name
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(data)


def save(root):
    git(root,'add','-A')
    git(root,'commit','-qm','fixture')
    return git(root,'rev-parse','HEAD').decode().strip()


class SyncTests(unittest.TestCase):
    def setUp(self):
        directory=TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.local=Path(directory.name,'models')
        self.source=Path(directory.name,'upstream')
        for root in (self.source,self.local):
            root.mkdir()
            git(root,'init','-q','-b','main')
            git(root,'config','user.name','Fixture')
            git(root,'config','user.email','test@example.invalid')
            git(root,'config','core.autocrlf','false')
        self.body=b'function carve52(T){\n  const x=1;\n  const y=2;\n  const z=3;\n  return x+y+z;\n}\n'
        write(self.source,'src/figure.js',self.body)
        write(self.source,'assets/ao.bin',b'a\x00b')
        write(self.source,'assets/forms.sculta',b'units("m")\npart = box(1,1,1)\n')
        write(self.source,'index.html',b'old site')
        self.base=save(self.source)
        write(self.local,LOCK,(self.base+'\n').encode())
        write(self.local,'model/main/figure.js',self.body.replace(b'z=3',b'z=5'))
        write(self.local,'model/forms.sculta',(self.source/'assets/forms.sculta').read_bytes())
        write(self.local,'model/ao.bin',b'a\x00b')
        write(self.local,'model/site.js',b'custom dorms and courts')
        save(self.local)

    def change(self,old=b'x=1',new=b'x=4'):
        write(self.source,'src/figure.js',self.body.replace(old,new))
        return save(self.source)

    def test_no_web_files_or_noise(self):
        for path in ('index.html','src/community.js','server/api.js','.github/workflows/deploy.yml','README.md'):
            write(self.source,path,b'ignore this')
        save(self.source)
        self.assertFalse(synchronize(self.local,self.source))
        self.assertFalse(git(self.local,'status','--porcelain'))

    def test_clean_merge_is_idempotent(self):
        write(self.source,'src/style.css',b'must not appear')
        write(self.source,'index.html',b'new page')
        tip=self.change()
        proposed=synchronize(self.local,self.source,check=True)
        self.assertFalse(git(self.local,'status','--porcelain'))
        self.assertEqual(set(proposed),{'model/main/figure.js',LOCK})
        synchronize(self.local,self.source,tip,fingerprint(proposed))
        self.assertEqual((self.local/'model/main/figure.js').read_bytes(),self.body.replace(b'z=3',b'z=5').replace(b'x=1',b'x=4'))
        self.assertEqual((self.local/'model/site.js').read_bytes(),b'custom dorms and courts')
        self.assertFalse((self.local/'src').exists() or (self.local/'index.html').exists())
        save(self.local)
        self.assertFalse(synchronize(self.local,self.source))

    def test_conflict_is_atomic(self):
        write(self.source,'assets/forms.sculta',b'changed\n')
        self.change(b'z=3',b'z=6')
        with self.assertRaisesRegex(ValueError,'conflicting'):
            synchronize(self.local,self.source)
        self.assertFalse(git(self.local,'status','--porcelain'))

    def test_binary_conflict(self):
        write(self.local,'model/ao.bin',b'local');save(self.local)
        write(self.source,'assets/ao.bin',b'incoming');self.change()
        with self.assertRaisesRegex(ValueError,'binary'):
            synchronize(self.local,self.source)
        self.assertFalse(git(self.local,'status','--porcelain'))

    def test_no_modified_worktree_overwrite(self):
        self.change();write(self.local,'model/main/figure.js',b'unsaved')
        with self.assertRaisesRegex(ValueError,'uncommitted'):
            synchronize(self.local,self.source)
        self.assertEqual((self.local/'model/main/figure.js').read_bytes(),b'unsaved')

    def test_only_verified_commit_can_land(self):
        tip=self.change()
        with self.assertRaisesRegex(ValueError,'differs'):
            synchronize(self.local,self.source,tip,'0'*64)
        write(self.source,'src/figure.js',self.body.replace(b'x=1',b'x=7'));save(self.source)
        synchronize(self.local,self.source,tip)
        self.assertIn(b'x=4',(self.local/'model/main/figure.js').read_bytes())
        with self.assertRaises(subprocess.CalledProcessError):
            plan_update(self.local,self.source,self.base)

    def test_unknown_model_dependency_fails_closed(self):
        write(self.source,'assets/new.sculta',b'unknown');save(self.source)
        with self.assertRaisesRegex(ValueError,'placement'):
            synchronize(self.local,self.source)
        self.assertFalse(git(self.local,'status','--porcelain'))

    def test_missing_model_source(self):
        (self.source/'src/figure.js').unlink();save(self.source)
        with self.assertRaisesRegex(ValueError,'ordinary file'):
            synchronize(self.local,self.source)

    def test_runtime_in_projection_stops(self):
        self.change(b'const x=1',b'document.getElementById("view")')
        with self.assertRaisesRegex(ValueError,'runtime dependency'):
            synchronize(self.local,self.source)

    def test_mixed_source_projection(self):
        text=b'function start(){document.body.remove()}\n'+self.body
        self.assertEqual(project('src/figure.js',text),self.body)
        with self.assertRaisesRegex(ValueError,'boundary'):
            project('src/figure.js',b'function renamed(){}')


if __name__=='__main__':
    unittest.main()
