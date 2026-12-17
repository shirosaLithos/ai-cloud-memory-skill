"""Local UI and agent entrypoint. No network outside loopback unless explicitly enabled."""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import re
import tempfile
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock
import desk as d
import memory as m

require = d.require
ROOT = Path.home() / ".ai-cloud-memory"


def lock_file(root):
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    f = (root / ".lock").open("a+b")
    try:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        raise ValueError("此记忆库已打开，请回到原窗口，或先结束原会话。")
    return f


def local(data):
    keys = {"config", "items", "localOnly"}
    require(set(data) == keys and type(data["localOnly"]) is bool)
    d.config(data["config"])
    d.validate(data["items"])
    d.rewrite(d.blank(), [], data["items"])
    return data


class Library:
    def __init__(self, root, access="offline", demo=False, only=False, seed=None):
        self.root = root
        self.access = "offline" if demo else access
        self.demo = demo
        self.pending = None
        self.cloud = None
        self.docs = None
        self.path = root / "current.json"
        self.guard = Lock()
        root.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.fresh = not self.path.exists()
        if self.fresh:
            data = local(d.read(seed)) if seed else dict(config=d.DEFAULT.copy(), items=[], localOnly=only)
            if only:
                data["localOnly"] = True
            if demo:
                data["items"], self.docs = d.demo()
            self.commit(data, "初始化")
        else:
            require(not seed, "已有记忆库，不能重复导入初始化数据")
            record = d.read(self.path)
            self.data, self.rev = local(record["data"]), record["rev"]
            require(re.fullmatch(r"[0-9a-f-]{29}", self.rev))
            self.docs = record.get("demoDocs")
            require(demo == (self.docs is not None), "请为演示选择独立目录")
            if only and not self.data["localOnly"]:
                self.commit(dict(self.data, localOnly=True), "改为仅本地")
        if demo:
            self.cloud = d.snapshot("演示库 · 虚构数据", d.digest(self.docs), self.docs)

    def commit(self, data, reason):
        local(data)
        rev = datetime.now().strftime("%Y%m%d-%H%M%S-%f") + "-" + secrets.token_hex(3)
        record = dict(rev=rev, data=data, reason=reason, demoDocs=self.docs if self.demo else None)
        if self.path.exists():
            require(d.read(self.path)["rev"] == self.rev, "磁盘版本已改变，请重新打开")
            previous = self.root / "history" / (self.rev + ".json")
            if not previous.exists():
                d.write(previous, d.read(self.path))
        with tempfile.NamedTemporaryFile("w", dir=self.root, encoding="utf8", delete=False) as f:
            json.dump(record, f, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(f.name, self.path)
        self.data, self.rev, self.pending = data, rev, None

    def target(self):
        cfg = self.data["config"]
        require(not self.data["localOnly"] and self.access != "offline", "当前模式禁止访问 GitHub")
        require(cfg["owner"], "请先选择 GitHub 账号")
        return cfg["owner"] + "/" + cfg["repo"]

    def history(self):
        return [dict(id=p.stem, reason=(v:=d.read(p))["reason"], count=len(v["data"]["items"]))
                for p in sorted((self.root/"history").glob("*.json"), reverse=True)[:30]]

    def request(self, req):
        op = req["op"]
        require(req["rev"] == self.rev, "另一个窗口已修改记忆。请保存副本后刷新，再核对差异。")
        if op == "save":
            incoming = local(req["data"])
            if self.demo:
                require(not incoming["localOnly"], "演示库不切换模式，请另开正式库")
            if incoming != self.data:
                reset = incoming["config"] != self.data["config"] or incoming["localOnly"]
                self.commit(incoming, "本地编辑")
                if reset and not self.demo:
                    self.cloud = None
        elif op == "history":
            return dict(versions=self.history())
        elif op == "restore":
            require(req["id"] in {x["id"] for x in self.history()})
            old = d.read(self.root/"history"/(req["id"]+".json"))
            self.commit(dict(self.data, items=old["data"]["items"]), "恢复本地记忆")
        elif op == "account":
            require(self.access != "offline" and not self.data["localOnly"], "当前模式禁止访问 GitHub")
            return dict(owner=m.api("user")["login"])
        elif op in ("refresh","create"):
            target = self.target()
            if op == "create":
                require(self.access=="write" and req["confirm"]==target, "未授权创建")
                cfg = m.validate(self.data["config"].copy())
                m.publish(cfg, m.render(cfg), target)
            docs, rev, *_ = d.remote(target)
            self.cloud = d.snapshot(target, rev, docs)
            self.pending = None
        elif op in ("preview","apply"):
            require(self.cloud and req["snapshot"] == self.cloud["rev"], "请先刷新云端快照")
            if self.demo:
                docs, rev = self.docs, d.digest(self.docs)
                target = self.cloud["label"]
            else:
                target = self.target()
                docs, rev, branch, tree = d.remote(target)
            require(d.snapshot(target,rev,docs)==self.cloud, "云端版本已变化，请重新读取并选择")
            plan = dict(**self.data, cloud=self.cloud, actions=req["actions"])
            items, proposed = d.merge(plan, docs)
            updated = local(dict(self.data, items=items))
            writes = proposed != docs
            if writes and not self.demo:
                require(self.access=="write", "只读模式下可以下载，不能修改云端")
            if op == "preview":
                key = secrets.token_hex(24)
                self.pending = (key, d.digest(plan))
                return dict(key=key, target=target, writes=writes, count=len(items),
                            remote=len(d.parse(proposed)[0]))
            require(self.pending == (req["key"],d.digest(plan)), "方案已变动，请再次预演")
            self.pending = None
            if writes:
                backup = self.root/"sync-backups"/secrets.token_hex(10)
                for name, value in docs.items():
                    d.write(backup/name,value)
                d.write(backup/"local.json",self.data)
                if self.demo:
                    self.docs = proposed
                    rev = d.digest(proposed)
                else:
                    rev = d.push(target,branch,tree,rev,proposed)
            self.commit(updated, "模拟同步" if self.demo else "选择同步")
            self.cloud = d.snapshot(target,rev,proposed)
        elif op != "status":
            raise ValueError("未知操作")
        return dict(rev=self.rev, cloud=self.cloud, data=self.data, access=self.access,
                    demo=self.demo, fresh=self.fresh, cli=bool(shutil.which("gh")))


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def send(self, data, kind="application/json", code=200):
        if not isinstance(data,str):
            data=json.dumps(data,ensure_ascii=False)
        raw=data.encode()
        self.send_response(code)
        for k,v in {"Content-Type":kind+"; charset=utf-8","Content-Length":str(len(raw)),
                    "Cache-Control":"no-store","Referrer-Policy":"no-referrer",
                    "X-Frame-Options":"DENY","X-Content-Type-Options":"nosniff"}.items():
            self.send_header(k,v)
        self.end_headers()
        self.wfile.write(raw)

    def handle_api(self,post):
        s=self.server
        if self.headers.get("Host")!=s.host or self.path!=s.route:
            return self.send({},code=404)
        with s.lib.guard:
            if not post:
                state=dict(**s.lib.data,cloud=s.lib.cloud)
                html=(m.ASSETS/"desk.html").read_text(encoding="utf8")
                script="const pageRev="+json.dumps(s.lib.rev)+";\n"+(m.ASSETS/"live.js").read_text(encoding="utf8")
                html=html.replace("connect-src 'none'","connect-src 'self'").replace(
                    "</script></html>", "</script><script>"+script+"</script></html>")
                s.last=time.monotonic()
                return self.send(html.replace("__STATE__",json.dumps(state,ensure_ascii=False).replace("<",r"\u003c")),"text/html")
            if self.headers.get("Origin")!="http://"+s.host or self.headers.get("Content-Type")!="application/json":
                return self.send({},code=403)
            try:
                n=int(self.headers["Content-Length"])
                require(0<n<=4000000,"数据过大，请分批处理")
                req=json.loads(self.rfile.read(n))
                s.last=time.monotonic()
                if req["op"]=="stop":
                    s.done=True
                    result={}
                elif req["op"]=="init":
                    result=s.lib.request(dict(rev=req["rev"],op="status"))
                else:
                    result=s.lib.request(req)
                self.send(result)
            except subprocess.CalledProcessError:
                self.send(dict(error="GitHub 操作未能核实。请检查登录、权限或同名库。若已建仓请先刷新，勿重复提交。"))
            except FileNotFoundError:
                self.send(dict(error="缺少 GitHub CLI 或文件，请让智能体检查环境。"))
            except ValueError as e:
                self.send(dict(error=str(e)))
            except Exception:
                self.send(dict(error="操作未能核实，请检查本地文件和云端状态。"))


    def do_GET(self):
        self.handle_api(False)

    def do_POST(self):
        self.handle_api(True)


def serve(lib, launch):
    with ThreadingHTTPServer(("127.0.0.1",0),Handler) as s:
        s.lib=lib
        s.host="127.0.0.1:"+str(s.server_port)
        s.route="/"+secrets.token_urlsafe(32)
        url="http://"+s.host+s.route
        print(url,flush=True)
        if launch:
            webbrowser.open(url)
        s.last=time.monotonic()
        s.done=False
        s.timeout=.5
        while not s.done and time.monotonic()-s.last<3600:
            s.handle_request()
        with lib.guard:
            pass


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",type=Path)
    p.add_argument("--access",choices=["offline","read","write"],default="offline")
    p.add_argument("--no-browser",action="store_true")
    p.add_argument("--local",action="store_true")
    p.add_argument("--demo",action="store_true")
    p.add_argument("--seed",type=Path)
    p.add_argument("--agent",action="store_true",help="one JSON request on stdin, no UI")
    args=p.parse_args()
    require(not args.demo or not (args.seed or args.local))
    root=args.root or ROOT/("demo" if args.demo else "personal")
    if os.name!="nt":
        os.umask(0o077)
    with lock_file(root):
        lib=Library(root,args.access,args.demo,args.local,args.seed)
        if args.agent:
            op=json.load(sys.stdin)
            if op["op"]=="inspect":
                print(json.dumps(dict(rev=lib.rev,config=lib.data["config"],localOnly=lib.data["localOnly"],
                                      count=len(lib.data["items"]),cli=bool(shutil.which("gh")),fresh=lib.fresh)))
                return
            if op["op"]=="status":
                op["rev"]=lib.rev
            if op["op"] in ("preview","apply") and not args.demo:
                lib.request(dict(op="refresh",rev=op["rev"]))
            if op["op"]=="apply":
                expected=op.pop("review")
                check=dict(op,op="preview")
                require(d.digest(check)==expected,"请先预演相同方案")
                op["key"]=lib.request(check)["key"]
            result=lib.request(op)
            if op["op"]=="preview":
                result["review"]=d.digest(op)
            print(json.dumps(result,ensure_ascii=False))
        else:
            serve(lib,not args.no_browser)


if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,KeyError,TypeError,subprocess.CalledProcessError) as e:
        raise SystemExit(f"已停止。{e}")




