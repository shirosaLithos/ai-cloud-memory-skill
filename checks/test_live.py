import sys, tempfile, subprocess, json, urllib.request, urllib.error
from pathlib import Path
from contextlib import contextmanager
from playwright.sync_api import sync_playwright

script=Path('ai-cloud-memory/scripts/app.py').resolve()
@contextmanager
def app(root,*args):
    proc=subprocess.Popen([sys.executable,'-B','-u',str(script),'--no-browser','--root',str(root),*args],stdout=subprocess.PIPE,encoding='utf8')
    try:
        url=proc.stdout.readline().strip()
        assert url.startswith("http://127.0.0.1:"),url
        yield url
    finally:
        if proc.poll() is None:proc.terminate()
        proc.wait()

with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
    b=pw.chromium.launch(channel='chrome')
    errors=[]
    def openpage(url):
        p=b.new_page(viewport={'width':1150,'height':850})
        p.set_default_timeout(3500)
        p.on("pageerror",lambda e: (errors.append(e),print(e)))
        p.on("dialog",lambda d:d.accept())
        p.on("console",lambda e:print(e.text) if e.type=="error" else None)
        p.goto(url)
        p.wait_for_selector("main:not([inert])")
        return p
    def click(t):p.get_by_text(t,exact=True).first.click()
    root=Path(temp)/'新手'
    with app(root) as url:
        p=openpage(url)
        p.screenshot(path=str(Path(temp)/'welcome.png'))
        click('新建 GitHub 私有库')
        assert '未启用联网' in p.inner_text('#onboard')
        click('仅在本机使用')
        p.wait_for_selector('#status:has-text("已自动保存")')
        other=openpage(url)
        p.fill('#input','默认用中文回答。')
        click('整理并预览')
        p.locator('article .check').check()
        click('加入已勾选的记忆')
        p.wait_for_selector('#status:has-text("已自动保存")')
        assert len(json.loads((root/'current.json').read_text(encoding='utf8'))['data']['items'])==1
        other.get_by_text('添加与迁移',exact=True).click()
        other.fill('#input','旧版本不能写入')
        other.get_by_text('整理并预览',exact=True).click()
        other.locator('article .check').check()
        other.get_by_text('加入已勾选的记忆',exact=True).click()
        other.wait_for_selector('#status:has-text("操作未完成")')
        assert '旧版本' not in (root/'current.json').read_text(encoding='utf8')
        other.close()
        with p.expect_download() as download:click('另存副本')
        download.value.save_as(Path(temp)/'copy.html')
        assert 'pageRev' not in (Path(temp)/'copy.html').read_text(encoding='utf8')
        try:
            urllib.request.urlopen(urllib.request.Request(url,data=b'{}',headers={'Origin':'http://evil.invalid','Content-Type':'application/json'}))
            raise RuntimeError('bad origin')
        except urllib.error.HTTPError as e:assert e.code==403
        click('退出');p.wait_for_selector('h2:has-text("会话已结束")')
    with app(root) as url:
        p=openpage(url)
        assert '默认用中文回答' in p.inner_text('article')
        click('移除');click('恢复版本');click('恢复')
        p.wait_for_selector('article')
        assert '默认用中文回答' in p.inner_text('article')
    with app(Path(temp)/'demo','--demo') as url:
        p=openpage(url)
        click('比较与同步')
        p.locator('select').first.select_option(index=1)
        p.locator('select').nth(1).select_option(index=1)
        click('模拟同步并保存')
        p.wait_for_selector('#cloudList')
        assert '写作时先列提纲' in p.inner_text('#cloudList')
        click('本地记忆')
        assert '默认用中文回答' in p.inner_text('body')
        assert list((Path(temp)/'demo/sync-backups').glob('*/local.json'))
    assert not errors,errors
    print('Live app checks passed')
    b.close()
