import sys, json, unittest, tempfile, base64
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent/'ai-cloud-memory/scripts'))
import desk as d

class SyncTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.api=patch.object(d.m,'api').start()
        self.addCleanup(patch.stopall)
        self.a,self.docs=d.demo()
        self.b=d.parse(self.docs)[0]
        self.target='example/ai-memory'
        self.local=dict(items=self.a,config=dict(d.DEFAULT,owner='example'),localOnly=False)
        self.plan=dict(**self.local,cloud=d.snapshot(self.target,'revision',self.docs),actions=[[1,2,2]])
        self.data=self.root/'local.json'
        self.file=self.root/'plan.json'
        d.write(self.data,self.local)
        d.write(self.file,self.plan)
    def runcli(self,*args):
        with patch.object(sys,'argv',['desk',str(self.root/'out'),*map(str,args)]):
            d.main()
    def test_local(self):
        self.runcli('--local')
        self.api.assert_not_called()
        with self.assertRaises(ValueError): self.runcli('--local')
    def test_no_network(self):
        path=self.root/'private'
        d.write(path,{**self.local,'localOnly':True})
        with self.assertRaises(ValueError):self.runcli('--data',path,'--remote',self.target)
        self.api.assert_not_called()
    def test_preserve(self):
        self.docs[d.FILES[1]]+='\n<!-- unrelated note -->\n'
        r=d.rewrite(self.docs,[2],[self.a[1]])
        self.assertIn('<!-- unrelated note -->',r[d.FILES[1]])
        self.assertEqual(self.docs[d.FILES[0]],r[d.FILES[0]])
        self.assertNotIn(self.b[2],d.parse(r)[0])
    def test_variants(self):
        for k in [1,2,3]:
            a,new=d.merge({**self.plan,'actions':[[1,2,k]]},self.docs)
            b=d.parse(new)[0]
            self.assertEqual(self.a[1] in a,k!=1)
            self.assertEqual(self.b[2] in b,k!=2)
            self.assertEqual(self.b[2] in a,k!=2)
            self.assertEqual(self.a[1] in b,k!=1)
        a,new=d.merge({**self.plan,'actions':[[1,-1,2],[-1,2,2]]},self.docs)
        self.assertNotIn(self.a[1],a)
        self.assertNotIn(self.b[2],d.parse(new)[0])
    def test_duplicates(self):
        with self.assertRaises(ValueError):d.merge({**self.plan,'actions':[[1,2,2],[1,-1,1]]},self.docs)
    def simulate(self,*extra):
        self.runcli('--remote',self.target,'--plan',self.file,'--current',self.data,*extra)
    def test_stale(self):
        with patch.object(d,'remote',return_value=(self.docs,'new','main','tree')):
            with self.assertRaises(ValueError):self.simulate('--apply',d.digest(self.plan))
        self.data.write_text('{}')
        with self.assertRaises(ValueError):self.simulate()
        self.api.assert_not_called()
    def test_preview(self):
        with patch.object(d,'remote',return_value=(self.docs,'revision','main','tree')):
            self.simulate()
        self.api.assert_not_called()
        self.assertTrue((self.root/'out/backup/memory-local.json').is_file())
        self.assertTrue((self.root/'out/result/index.html').is_file())
    def test_fake_github(self):
        def fetch(rev,docs):
            return [dict(private=True,full_name=self.target,default_branch="main"),
                dict(sha=rev,commit=dict(tree=dict(sha='tree'))),
                *[dict(type='file',encoding='base64',content=base64.b64encode(docs[p].encode())) for p in d.FILES]]
        expected=d.merge(self.plan,self.docs)[1]
        self.api.side_effect=fetch('revision',self.docs)+[dict(sha='updated'),dict(sha='head'),{}]+fetch('head',expected)
        self.simulate('--apply',d.digest(self.plan))
        self.assertEqual(self.api.call_args_list[6].args[1],dict(sha='head',force=False))
        self.assertEqual(self.api.call_args_list[5].args[1]['parents'],['revision'])
        self.assertEqual((self.root/'out/backup'/d.FILES[1]).read_bytes(),self.docs[d.FILES[1]].encode())
    def test_sensitive(self):
        with self.assertRaises(ValueError):d.validate([{**self.a[0],'text':'password: example'}])
    def test_malformed(self):
        self.docs[d.FILES[0]]+='\n- no source\n'
        with self.assertRaises(ValueError):d.parse(self.docs)
if __name__=='__main__':unittest.main()
