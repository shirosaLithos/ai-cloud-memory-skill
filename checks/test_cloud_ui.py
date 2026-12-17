from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from queue import Queue
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path('ai-cloud-memory/scripts').resolve()))
import app
from playwright.sync_api import sync_playwright

with TemporaryDirectory() as temp, sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome")
    urls=Queue()
    lib=app.Library(Path(temp),access='write')
    with patch.object(app.webbrowser,'open',side_effect=urls.put),patch.object(app.shutil,'which',return_value='fake'),patch.object(app.m,'api',return_value={'login':'sample-person'}),patch.object(app.d,'remote',return_value=(app.d.blank(),"initial","main","tree")),patch.object(app.m,'publish') as publish:
        t=Thread(target=app.serve,args=(lib,True),daemon=True)
        t.start()
        p=b.new_page(viewport=dict(width=390,height=850))
        p.set_default_timeout(3000)
        p.on('dialog',lambda d:d.accept())
        p.on('pageerror',lambda e:print(e))
        p.goto(urls.get(timeout=3))
        def click(label):p.get_by_text(label,exact=True).first.click()
        p.wait_for_selector('main:not([inert])')
        assert p.evaluate("document.body.scrollWidth<=innerWidth")
        click('新建 GitHub 私有库')
        p.wait_for_selector('#acct')
        assert p.input_value('#acct')=='sample-person'
        publish.assert_not_called()
        click('确认新建私有库')
        p.wait_for_selector('#cloudList')
        publish.assert_called_once()
        click('开始引导')
        click('连接已有私有库')
        click('读取记忆')
        p.wait_for_selector('#cloudList')
        publish.assert_called_once()
        click('退出')
        t.join(timeout=2)
        assert not t.is_alive()
        b.close()
        print('Mock cloud UI passed')
