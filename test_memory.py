import sys, json, unittest, tempfile, subprocess
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent / "ai-cloud-memory/scripts"))
import memory as m

class Cases(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cfg = dict(m.DEFAULT, owner="demo-person")
        self.target = "demo-person/ai-memory"
        self.path = Path(tmp.name) / "demo.json"
        self.files = m.render(self.cfg)
        self.mock = patch.object(m, "api").start()
        self.addCleanup(patch.stopall)
        self.repo = dict(full_name=self.target, private=True, default_branch="main")
        self.responses = [dict(login="demo-person"), self.repo,
            dict(sha="old", parents=[], commit=dict(tree=dict(sha="root"))),
            dict(sha="tree"),dict(sha="new"),{},dict(sha="new"),self.repo]

    def publish(self):
        self.mock.side_effect = self.responses
        m.publish(self.cfg, self.files, self.target)

    def test_private(self):
        self.publish()
        calls = self.mock.call_args_list
        self.assertTrue(calls[1].args[1]["private"])
        self.assertEqual({x["path"] for x in calls[3].args[1]["tree"]},set(m.PATHS))
        self.assertEqual(calls[5].args[1],dict(sha="new",force=False))

    def test_wrong_account(self):
        self.responses[0]["login"]="other"
        with self.assertRaises(ValueError): self.publish()
        self.assertEqual(self.mock.call_count,1)

    def test_public(self):
        self.repo["private"]=False
        with self.assertRaises(ValueError): self.publish()
        self.assertEqual(self.mock.call_count,2)

    def test_existing_or_conflict(self):
        for i in [1,5]:
            with self.subTest(i=i):
                self.mock.reset_mock()
                with patch.object(self, "responses", self.responses[:i]+[subprocess.CalledProcessError(1,"gh")]):
                    with self.assertRaises(subprocess.CalledProcessError): self.publish()
                self.assertEqual(self.mock.call_count,i+1)

    def test_config(self):
        for edit in [dict(owner="a/b"),dict(daily="25:00"),dict(display="a\nb"),dict(token="fake"),dict(repo="../a")]:
            self.path.write_text(json.dumps({**self.cfg,**edit}))
            with self.assertRaises(ValueError): m.load(self.path)
        self.path.write_text(json.dumps(dict(self.cfg,daily="21:00")))
        self.assertIn("21:00",m.render(m.load(self.path))["README.md"].decode())

    def test_local(self):
        folder = self.path.parent/"preview"
        self.path.write_text(json.dumps(self.cfg))
        with patch.object(sys,"argv",["memory.py","preview",str(self.path),str(folder)]):
            m.main()
            p = folder/"memory/profile.md"
            p.write_text("personal")
            with self.assertRaises(FileExistsError): m.main()
            self.assertEqual(p.read_text(),"personal")
            with self.assertRaises(ValueError): m.check(folder,self.files)
        self.mock.assert_not_called()

    def test_optional_name(self):
        self.path.write_text(json.dumps(self.cfg))
        self.assertEqual(m.load(self.path)["display"], self.cfg["owner"])

    def test_example(self):
        with self.assertRaises(ValueError): m.publish(m.DEFAULT,m.render(m.DEFAULT),"example-user/ai-memory")
        self.mock.assert_not_called()

if __name__ == "__main__": unittest.main()

