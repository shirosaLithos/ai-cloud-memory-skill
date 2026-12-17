"""Offline dashboard and explicit, revision-checked synchronization."""
import argparse
import base64
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import quote
import memory as m

GROUPS = ['基本背景','常用环境','进行中的项目','学习和写作','文件和视觉','操作与排查']
FILES = m.PATHS[2:]
DEFAULT = dict(m.DEFAULT, owner="")
SECRET = re.compile(r'密码|口令|银行卡|身份证|私钥|验证码|密钥|病历|诊断书|password|api[_ -]?key|bearer\s|token\s*[:=]|gh[pousr]_|github_pat_|sk-[a-z\d]{10}|-----BEGIN|\b1[3-9]\d{9}\b|[\w.+-]+@[\w.-]+\.\w+', re.I)


def require(test, reason='数据格式异常'):
    if not test:
        raise ValueError(reason)


def digest(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8', newline='') as f:
        f.write(value if isinstance(value,str) else json.dumps(value, ensure_ascii=False, indent=2))


def validate(rows):
    require(isinstance(rows,list))
    for x in rows:
        require(set(x)=={'text','group','source','date'})
        require(type(x['group']) is int and 0<=x['group']<6)
        for key, limit in [('text',500),('source',100)]:
            t=x[key]
            require(isinstance(t,str) and t.strip() and len(t)<=limit and t.isprintable()
                    and not SECRET.search(t), '条目含敏感标记、控制字符或长度异常，请先核对')
        require(date.fromisoformat(x['date']).isoformat()==x['date'])


def config(cfg):
    require(cfg.keys()==DEFAULT.keys())
    require(not SECRET.search(cfg['display']))
    m.validate(dict(cfg,owner=cfg['owner'] or 'offline',display=cfg['display'] or 'offline'))


def parse(docs):
    rows, positions=[],[]
    for index,path in enumerate(FILES):
        group=index*3
        for no,line in enumerate(docs[path].splitlines()):
            if line.startswith('## ') and line[3:].strip() in GROUPS:
                candidate=GROUPS.index(line[3:].strip())
                if candidate//3==index:
                    group=candidate
            if line.startswith(('- ','* ')):
                match=re.fullmatch(r'[-*] (.+?)（智能体来源：(.+?) · 日期：(\d{4}-\d\d-\d\d)(?: · 原始来源：.*?)?）\s*',line)
                require(match,f'{path} 第 {no+1} 行缺少标准来源或日期，未进行同步')
                text,source,day=match.groups()
                rows.append(dict(text=text,source=source,date=day,group=group))
                positions.append((path,no))
    validate(rows)
    return rows,positions


def rewrite(docs, remove, additions):
    _,positions=parse(docs)
    deleted={positions[i] for i in remove}
    result={}
    for index,path in enumerate(FILES):
        lines=[line for i,line in enumerate(docs[path].splitlines(keepends=True)) if (path,i) not in deleted]
        for x in additions:
            g=x['group']
            if g//3!=index:
                continue
            heading='## '+GROUPS[g]
            start=next((i for i,l in enumerate(lines) if l.strip()==heading),None)
            if start is None:
                lines.extend(['\n',heading+'\n'])
                start=len(lines)-1
            if not lines[start].endswith('\n'):
                lines[start]+='\n'
            lines.insert(start+1,'- {text}（智能体来源：{source} · 日期：{date}）\n'.format(**x))
        result[path]=''.join(lines)
    expected=[x for i,x in enumerate(parse(docs)[0]) if i not in remove]+additions
    require(sorted(map(digest,parse(result)[0]))==sorted(map(digest,expected)), '无法无损合并，请检查来源标注')
    return result


def blank():
    return {p:(m.ASSETS/Path(p).name).read_text(encoding='utf8') for p in FILES}


def bundle(folder,state):
    config(state['config'])
    validate(state['items'])
    folder.mkdir(parents=True, exist_ok=False)
    payload=json.dumps(state,ensure_ascii=False).replace('<',r'\u003c')
    write(folder/'index.html',(m.ASSETS/'desk.html').read_text(encoding='utf8').replace('__STATE__',payload))
    write(folder/'memory-local.json',{k:state[k] for k in ['config','items','localOnly']})
    for p,s in rewrite(blank(),[],state['items']).items():
        write(folder/p,s)
    write(folder/'AGENTS.md',(m.ASSETS/'AGENTS.md').read_text(encoding='utf8'))
    print(folder.resolve()/'index.html')


def remote(target):
    require(target.count('/')==1)
    owner,repo=target.split('/')
    require(owner and repo)
    config(dict(DEFAULT,owner=owner,repo=repo))
    base='repos/'+target
    info=m.api(base)
    require(info['private'] is True and info['full_name'].lower()==target.lower(),'仅支持匹配的私有库')
    branch=quote(info['default_branch'],safe='')
    head=m.api(base+'/commits/'+branch)
    rev=head['sha']
    docs={}
    for path in FILES:
        data=m.api(f'{base}/contents/{path}?ref={rev}')
        require(data['type']=='file' and data['encoding']=='base64')
        docs[path]=base64.b64decode(data['content']).decode('utf8')
    return docs,rev,branch,head['commit']['tree']['sha']


def snapshot(label,rev,docs):
    return dict(label=label,rev=rev,items=parse(docs)[0])


def demo():
    def row(t,g,s,d):
        return dict(text=t,group=g,source=s,date=d)
    shared=row('导出图片时保留透明背景。',4,'Claude','2026-10-24')
    local=[shared,row('默认用英文回答。',3,'本人','2026-11-20'),row('写作时先列提纲。',3,'本人','2026-12-02')]
    docs=rewrite(blank(),[],[shared,row('默认用中文回答。',3,'ChatGPT','2026-12-03'),
        row('正在整理海岸观察项目的笔记。',2,'Gemini','2026-11-18'),
        row('修改文件前先备份。',5,'Codex','2026-09-12'),
        row('常用设备是 Windows 笔记本。',1,'Codex','2025-04-02')])
    return local,docs


def merge(plan, docs):
    a,b=plan['items'],parse(docs)[0]
    validate(a)
    require(b==plan['cloud']['items'],'云端内容已变化，请重新比较')
    removed=[set(),set()]
    seen=[set(),set()]
    add=[[],[]]
    require(plan['actions'],'未选择变更')
    for i,j,k in plan['actions']:
        require(all(type(v) is int for v in (i,j,k)) and -1<=i<len(a) and -1<=j<len(b)
                and max(i,j)>=0 and k in (1,2,3))
        for side,n in enumerate((i,j)):
            if n>=0:
                require(n not in seen[side],'同一条目不能重复处理')
                seen[side].add(n)
        if i<0 or j<0:
            require(k!=3)
            if k==1:
                if i<0: add[0].append(b[j])
                else: add[1].append(a[i])
            elif i<0: removed[1].add(j)
            else: removed[0].add(i)
        else:
            if k in (1,3): add[0].append(b[j])
            if k in (2,3): add[1].append(a[i])
            if k==1: removed[0].add(i)
            if k==2: removed[1].add(j)
    for side,rows in enumerate((a,b)):
        texts={x['text'] for i,x in enumerate(rows) if i not in removed[side]}
        for x in add[side]:
            require(x['text'] not in texts,'产生完全重复的内容，请改选覆盖或跳过')
            texts.add(x['text'])
        print(['本地','云端'][side], '移除',len(removed[side]),'新增',len(add[side]))
    return [x for i,x in enumerate(a) if i not in removed[0]]+add[0],rewrite(docs,removed[1],add[1])


def push(target,branch,tree,rev,docs):
    base='repos/'+target+'/git/'
    entries=[dict(path=p,mode='100644',type='blob',content=s) for p,s in docs.items()]
    new=m.api(base+'trees',dict(base_tree=tree,tree=entries))
    message=f'Merge selected memories\n\nAgent-Source: AI Cloud Memory / Sync\nMemory-Date: {date.today()}\nReason: user-reviewed sync plan'
    commit=m.api(base+'commits',dict(message=message,tree=new['sha'],parents=[rev]))
    m.api(base+'refs/heads/'+branch,dict(sha=commit['sha'],force=False),'PATCH')
    actual,version,*_=remote(target)
    require(version==commit['sha'] and actual==docs,'提交后版本已变化，请刷新核实')
    return version


def main():
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    p.add_argument('--data',type=Path)
    modes=p.add_mutually_exclusive_group()
    modes.add_argument('--local',action='store_true')
    modes.add_argument('--demo',action='store_true')
    modes.add_argument('--remote')
    modes.add_argument('--folder',type=Path)
    p.add_argument('--current',type=Path,help='latest exported local JSON for checking changes')
    p.add_argument('--plan',type=Path)
    p.add_argument('--apply',metavar='REVIEW_HASH')
    args=p.parse_args()
    require(not args.out.exists(),'请选择新的输出目录')
    require(not args.apply or args.plan)
    require(not args.plan or not args.data)
    require(not args.plan or args.plan.is_file())
    state=read(args.plan or args.data) if args.plan or args.data else dict(items=[],config=DEFAULT.copy(),localOnly=False)
    cfg=state['config']
    config(cfg)
    validate(state['items'])
    require(type(state['localOnly']) is bool)
    if args.plan:
        require(set(state)=={'items','config','localOnly','cloud','actions'} and isinstance(state['cloud'],dict))
    if not args.plan:
        require(set(state)=={'items','config','localOnly'})
        state['cloud']=None
    state['localOnly']=state['localOnly'] or args.local
    if args.plan and args.remote:
        require(args.current, '请指定最新本地数据 --current')
        current=read(args.current)
        require(current=={k:state[k] for k in ('config','items','localOnly')},'本地数据已变化，请重新比较')
    if args.demo:
        require(not args.data)
        sample,docs=demo()
        if not args.plan: state['items']=sample
        label='演示库 · 虚构数据'
        rev=digest(docs)
    elif args.folder:
        docs={p:(args.folder/p).read_bytes().decode('utf8') for p in FILES}
        label='离线快照 · '+args.folder.name
        rev=digest(docs)
    elif args.remote:
        require(not state['localOnly'],'仅本地模式禁止联网')
        label=args.remote
        require(not cfg['owner'] or label==cfg['owner']+'/'+cfg['repo'],'配置与请求的仓库不符')
        if args.plan:
            require(state['cloud']['label']==label and cfg['owner'],'方案目标不匹配')
        docs,rev,branch,tree=remote(label)
        cfg['owner'],cfg['repo']=label.split('/')
    else:
        require(not args.plan,'需指定原快照来源')
        bundle(args.out,state)
        return
    require(not state['localOnly'])
    cloud=snapshot(label,rev,docs)
    if args.plan:
        require(state['cloud']==cloud,'快照发生变化，请重新读取和选择')
        token=digest(state)
        newitems,newdocs=merge(state,docs)
        require(not args.apply or (args.remote and token==args.apply),'确认码失效或目标不是私有仓库')
        for name,value in docs.items():
            write(args.out/'backup'/name,value)
            write(args.out/'proposed'/name,newdocs[name])
        write(args.out/'backup'/'memory-local.json',{k:state[k] for k in ('config','items','localOnly')})
        state['items']=newitems
        state.pop('actions')
        if args.apply:
            if newdocs!=docs:
                rev=push(label,branch,tree,rev,newdocs)
            print('已核对远端版本',rev)
        else:
            print('仅预演，未写入远端。方案校验码',token)
            label='预演结果 · '+label
            rev=digest(newdocs)
        cloud=snapshot(label,rev,newdocs)
        args.out=args.out/'result'
    state['cloud']=cloud
    bundle(args.out,state)


if __name__=='__main__':
    try:
        main()
    except (ValueError,TypeError,KeyError,OSError,subprocess.CalledProcessError) as e:
        raise SystemExit(f'已停止，请检查数据与访问权限。{e}')

