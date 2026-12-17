import json, subprocess, sys, tempfile, unittest, contextlib
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path('ai-cloud-memory/scripts').resolve()))
import app
import desk as d

class Workflow(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)
        self.server=app.Library(self.path,access="write")
        self.s=self.server
        self.api=patch.object(app.m,"api").start()
        self.addCleanup(patch.stopall)
    def op(self,op,**kw):
        return self.s.request(dict(op=op,rev=self.s.rev,**kw))
    def configure(self):
        data=dict(self.s.data,config=dict(d.DEFAULT,owner="sample-person"))
        self.op('save',data=data)
    def test_no_access(self):
        self.s.access='offline'
        for op in ['refresh','account','create']:
            with self.assertRaises(ValueError):self.op(op)
        self.api.assert_not_called()
    def test_create_target(self):
        self.configure()
        with self.assertRaises(ValueError):self.op("create",confirm="someone/ai-memory")
        self.api.assert_not_called()
    def test_new(self):
        self.configure()
        with patch.object(app.m,'publish') as publish, patch.object(d,'remote',return_value=(d.blank(),"abc","main","tree")):
            out=self.op("create",confirm="sample-person/ai-memory")
            self.assertEqual(out["cloud"]["items"],[])
            self.assertEqual(set(publish.call_args.args[1]),set(app.m.PATHS))
    def test_read_reject_write(self):
        self.configure()
        self.s.access="read"
        with patch.object(d,"remote",return_value=(d.demo()[1],"v","main","tree")):
            self.op("refresh")
            with self.assertRaises(ValueError):self.op("preview",snapshot="v",actions=[[-1,0,2]])
            preview=self.op("preview",snapshot="v",actions=[[-1,0,1]])
            self.op('apply',snapshot='v',actions=[[-1,0,1]],key=preview['key'])
            self.assertEqual(len(self.s.data['items']),1)
        self.api.assert_not_called()
    def test_changed_choices(self):
        self.s=app.Library(self.path/'demo',demo=True)
        rev=self.s.cloud['rev']
        plan=self.op('preview',snapshot=rev,actions=[[1,2,1]])
        with self.assertRaises(ValueError):self.op('apply',snapshot=rev,actions=[[1,2,2]],key=plan['key'])
    def test_agent(self):
        def cli(**req):
            result=subprocess.run([sys.executable,'-B','-X','utf8',str(Path(app.__file__)),'--demo','--root',str(self.path/'agent'),'--agent'],input=json.dumps(req),text=True,encoding='utf8',capture_output=True,check=True)
            return json.loads(result.stdout.splitlines()[-1])
        brief=cli(op='inspect')
        self.assertNotIn('items',brief)
        full=cli(op='status')
        args=dict(rev=brief['rev'],snapshot=full['cloud']['rev'],actions=[[1,2,1]])
        preview=cli(op='preview',**args)
        result=cli(op='apply',review=preview['review'],**args)
        self.assertEqual(result['data'],cli(op='status')['data'])
        self.assertNotEqual(result['rev'],brief['rev'])
    def test_stale(self):
        self.configure()
        with patch.object(d,'remote',side_effect=[(d.blank(),'v','main','tree'),(d.blank(),'new','main','tree')]):
            self.op('refresh')
            with self.assertRaisesRegex(ValueError,'版本'):self.op('preview',snapshot='v',actions=[[1,2,1]])
    def test_old_seed(self):
        old=self.path/'seed.json'
        d.write(old,dict(self.s.data,items=d.demo()[0]))
        self.assertEqual(len(app.Library(self.path/'import',seed=old).data['items']),3)
        with self.assertRaises(ValueError):app.Library(self.path,seed=old)
if __name__=='__main__':unittest.main()
