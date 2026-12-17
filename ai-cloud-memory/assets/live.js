'use strict';
let revision=pageRev,info=null,pending=Promise.resolve(),edits=0,locked=false;
const baseGo=go,baseChanged=changed,baseSave=save;
const localData=()=>({config:cfg,items,localOnly:state.localOnly});
const button=(text,action,primary=false)=>'<button '+(primary?'class="primary" ':'')+'onclick="'+action+'">'+text+'</button>';
const topbar=document.createElement('section');
topbar.style.marginTop='18px';
$('nav').before(topbar);
document.querySelector('header .tag').id='status';
document.querySelector('header button').textContent='另存副本';
document.querySelector('header .row').insertAdjacentHTML('beforeend',button('退出','exitApp()'));
document.querySelector('main').inert=true;
save=function(){const before=dirty;baseSave();dirty=before;if(dirty)status("本机仍未保存")}
function status(t){$('status').textContent=t}
async function api(op,extra={}){
 const response=await fetch(location.pathname,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({op,rev:revision,...extra})});
 if(!response.ok)throw Error('无法访问本地服务，请重新打开。');
 const x=await response.json();if(x.error)throw Error(x.error);
 if(x.rev)revision=x.rev;
 return x
}
function fail(e){status('操作未完成');$('foot').textContent=e.message;toast(e.message)}
function banner(){
 if(!info)return;
 const offline=info.access==='offline';
 const label=info.demo?'离线演示 · 不连接 GitHub':state.localOnly?'仅本地':offline?'离线使用 · 云端未启用':info.access==='read'?'云端只读':(state.cloud?'已连接 · 写入前确认':'云端待连接 · 写入前确认');
 topbar.innerHTML='<div class="row"><b class="grow">'+label+'</b>'+button('开始引导','guide()')+button('恢复版本','historyList()')+
 (!state.localOnly&&!offline?button('刷新云端','refreshCloud()'):'')+'</div>';
 if(!dirty)$('foot').textContent='已确认的记忆自动保存在本机。草稿和待选方案不会自动保存。闲置一小时后本地会话关闭。'
}
go=function(i){baseGo(i);banner();
 if(i===5){
 $('plan').textContent=info.demo?'模拟同步并保存':'核对并同步';
 $('plan').nextElementSibling.textContent='同步前会核对版本并备份。未选中的内容保持原样。';
 $('plan').onclick=syncNow;
 $('view').querySelector('p').textContent='默认跳过全部差异。请核对配对结果，覆盖会替换另一侧的内容。';
 }
 if(i===3&&info.demo){$('mode').disabled=true;$('mode').selectedIndex=0}
 if(i===4&&!state.cloud&&!state.localOnly&&!info.demo){
 $('view').insertAdjacentHTML('afterbegin','<div class="row">'+button('连接已有私有库','setup(false)',true)+button('新建私有库','setup(true)')+'</div>')
 }
};
changed=function(){
 baseChanged();const id=++edits;
 const data=JSON.parse(JSON.stringify(localData()));
 status('正在保存…');
 pending=pending.then(async()=>{
 const x=await api('save',{data});
 if(id===edits){state.cloud=x.cloud;dirty=false;status('已自动保存');banner()}
 }).catch(e=>{dirty=true;fail(e)})
};
async function work(fn){
 if(locked)return;
 locked=true;document.querySelector('main').inert=true;
 try{
 await pending;
 if(dirty)throw Error('本地修改未保存。请另存副本后检查错误。');
 await fn()
 }catch(e){fail(e)}
 finally{locked=false;document.querySelector('main').inert=false}
}
function replaceState(x,i){
 items.splice(0,items.length,...x.data.items);Object.assign(cfg,x.data.config);
 state.localOnly=x.data.localOnly;state.cloud=x.cloud;choices={};trash=null;selection.clear();
 query=term=from=until='';kind=filter='全部分类';agent='全部来源';
 status('已核对版本');go(i)
}
function guide(){
 banner();
 $('headline').textContent='先选一种开始方式';
 $('view').innerHTML='<div class="box"><div class="number">01 / 选择存放位置</div><h2>记忆要在哪里使用？</h2><p>想让不同 AI 共用，选择 GitHub 私有库。也可以先在本机整理，之后再连接。</p><div class="row">'+
 (info.demo?button('浏览演示库','go(4)',true)+button('试一次同步','go(5)'):
 button('新建 GitHub 私有库','setup(true)',true)+button('连接已有私有库','setup(false)')+button('仅在本机使用','useLocal()'))+
 '</div><div id="onboard"></div></div><div class="grid"><div class="box"><div class="number">02 / 选择内容</div><h2>从一条记忆开始</h2><p>写下偏好，或让旧 AI 整理清单。只保留你勾选的内容。</p>'+button('添加或迁移','go(1)')+'</div><div class="box"><div class="number">03 / 验证</div><h2>交给另一个 AI</h2><p>选择平台，复制接入指令。让它复述一条已知偏好并给出来源。</p>'+button('选择 AI','go(2)')+'</div></div>'
}
function useLocal(){
 if(state.cloud&&!confirm('切换后关闭当前云端视图，远端不变。继续吗？'))return;
 state.localOnly=true;state.cloud=null;changed();go(items.length?0:1);toast('仅本地模式已开启')
}
function setup(create){
 if(!$('onboard'))guide();
 if(info.access==='offline'||(create&&info.access!=='write')||!info.cli){
 const why=info.access==='offline'?'这次会话未启用联网。':!info.cli?'未检测到 GitHub CLI。':'这次会话只能读取。';
 $('onboard').innerHTML='<div class="warn">'+why+' 可以先在本地使用。要继续，请将下面的话发给智能体。</div><textarea readonly id="ask">'+(create?'请检查 GitHub 登录并打开新建私有记忆库向导，先让我确认目标。':'请打开只读模式，帮我连接已有的 GitHub 私有记忆库。')+'</textarea>'+button('复制给智能体',"copy('ask')");return
 }
 if(state.localOnly){
 if(!confirm('允许本次向导读取 GitHub 登录账号并退出仅本地模式吗？'))return;
 state.localOnly=false;changed()
 }
 work(async()=>{
 $('onboard').textContent='正在识别账号…';
 try{
 const x=await api('account');
 $('onboard').innerHTML='<div class="grid"><label>账号<input id="acct" value="'+esc(create?x.owner:cfg.owner||x.owner)+'" '+(create?'readonly':'')+'></label><label>私有库名称<input id="repoName" value="'+esc(cfg.repo)+'"></label></div><p>'+(create?'只创建空白模板，不会自动上传个人条目。':'只读取两个记忆文件，不会改动仓库。')+'</p>'+button(create?'确认新建私有库':'读取记忆','connectNow('+create+')',true)
 }catch(e){$('onboard').textContent='账号读取失败。请让智能体协助完成 GitHub 登录，无需发送密码。';throw e}
 })
}
function connectNow(create){
 const owner=$('acct').value.trim(),repo=$('repoName').value.trim();
 if(!/^(?!.*--)[a-z\d](?:[a-z\d-]{0,37}[a-z\d])?$/i.test(owner)||!/^[-\w]{1,100}$/.test(repo))return toast('请检查账号或仓库名');
 if(create&&!confirm('在 '+owner+'/'+repo+' 新建空白私有记忆库？'))return;
 if(owner!==cfg.owner||repo!==cfg.repo)state.cloud=null;
 Object.assign(cfg,{owner,repo});changed();
 work(async()=>{status('正在连接…');const x=await api(create?'create':'refresh',{confirm:owner+'/'+repo});replaceState(x,4);toast(create?'已建库并验证读取':'已读取最新版本')})
}
function refreshCloud(){
 if(!cfg.owner)return setup(false);
 if(Object.keys(choices).length&&!confirm('重新读取会清除尚未执行的选择。继续吗？'))return;
 work(async()=>{status('正在刷新…');replaceState(await api('refresh'),4)})
}
function syncNow(){
 const actions=compare().map(([i,j])=>[i,j,choices[i+','+j]||0]).filter(a=>a[2]);
 const payload={actions,snapshot:state.cloud.rev};
 const details=[...document.querySelectorAll('[data-pair]')].filter(x=>x.selectedIndex).map(x=>x.value);
 work(async()=>{
 const x=await api('preview',payload);
 if(!confirm(x.target+'\n'+details.join('、')+'\n预计本地 '+x.count+' 条，云端 '+x.remote+' 条。\n'+(info.demo?'仅在演示库模拟。':x.writes?'将写入远端私有库。':'仅更新本地。')+'确认执行？'))return;
 status('正在同步…');replaceState(await api('apply',{...payload,key:x.key}),4);toast('已备份并核对新版本')
 })
}
function historyList(){work(async()=>{
 const x=await api('history');
 $('view').innerHTML='<div class="box"><h2>恢复本地记忆</h2><p>显示最近 30 份记录。恢复前会保留当前版本，不会修改云端或账号设置。</p>'+
 (x.versions.map((v,i)=>'<div class="row"><span class="grow">'+esc(v.id.slice(0,15).replace(/^(\d{4})(\d\d)(\d\d)-(\d\d)(\d\d)(\d\d)$/,'$1-$2-$3 $4:$5:$6'))+' · '+esc(v.reason)+' · '+v.count+' 条</span>'+button('恢复','restoreAt('+i+')')+'</div>').join('')||'暂时没有旧版本。')+'</div>';
 window.restoreAt=i=>{if(confirm('用这份记录恢复本地记忆？'))work(async()=>replaceState(await api('restore',{id:x.versions[i].id}),0))}
})}
async function exitApp(){
 await pending;if((dirty||queue.length||raw||Object.keys(choices).length)&&!confirm('未保存的内容和草稿将丢失，确认退出？'))return;
 await api('stop');dirty=false;onbeforeunload=null;document.querySelector('main').innerHTML='<h2>会话已结束</h2><p>可以关闭此窗口。</p>'
}
api('init').then(x=>{
 info=x;status('本地已就绪');document.querySelector('main').inert=false;
 if(info.demo)go(4);else if(state.localOnly||items.length)go(0);else guide()
}).catch(e=>{fail(e);$('headline').textContent='请刷新窗口重新连接'})


