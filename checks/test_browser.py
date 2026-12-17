from playwright.sync_api import sync_playwright
from pathlib import Path
import sys, tempfile, subprocess
script=Path('ai-cloud-memory/scripts/desk.py').resolve()
with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
 root=Path(folder)
 for name, options in [('demo',['--demo']),('blank',[])]:
  subprocess.run([sys.executable,'-B',str(script),str(root/name),*options],check=True)
 b=pw.chromium.launch(channel="chrome",headless=True)
 p=b.new_page(offline=True,viewport={"width":1250,"height":940})
 p.set_default_timeout(2500)
 errors=[]
 p.on('pageerror',lambda e: (print(e),errors.append(e)))
 def openpage(folder):p.goto((Path(folder)/'index.html').resolve().as_uri())
 def click(s):p.get_by_text(s,exact=True).first.click()
 def save(s,name):
  with p.expect_download() as d:click(s)
  d.value.save_as(root/name)
 openpage(root/'demo')

 assert p.locator('article').count()==5
 p.get_by_label('来源',exact=True).select_option(label='Codex')
 assert p.locator('article').count()==2
 p.locator('[type=date]').first.fill('2026-01-01')
 assert p.locator('article').count()==1
 p.get_by_label('类型',exact=True).select_option(label='常用环境')
 assert not p.locator('article').count()
 click("重置")
 for mode in ['按智能体','按类型','按月份']:
  p.get_by_label("分组方式").select_option(label=mode)
  assert p.locator('details').count()>=3
 click("比较与同步")
 p.locator('select').first.select_option(index=1)
 p.locator('select').nth(1).select_option(index=1)
 save("仅下载合并后的本地副本","merged.html")
 check=b.new_page(offline=True)
 check.goto((root/"merged.html").resolve().as_uri())
 check.get_by_text("本地记忆",exact=True).click()
 assert '默认用中文回答。' in check.locator('body').inner_text() and '默认用英文回答。' not in check.locator('body').inner_text()
 check.close()
 save("导出同步方案","test-plan.json")
 click('本地记忆')
 p.locator('article input').first.check()
 save("导出勾选项","selection.md")
 assert len((root/"selection.md").read_text(encoding="utf8").splitlines())==1
 click('添加与迁移')
 p.locator('#input').fill('偏好简洁回复\n偏好简洁回复。\n密码 abc\n</script><img src=x>\n- 测试（智能体来源：Claude · 日期：2025-01-01）')
 click('整理并预览');print(p.locator('#result').inner_text())
 assert p.locator('article').count()==3
 for c in p.locator('article input[type=checkbox]').all():c.check()
 click('加入已勾选的记忆')
 assert p.locator('article').count()==6
 click("编辑");p.locator('#edit').fill("测试编辑");click("确认修改")
 click("移除");click("撤销")
 click("接入 AI")
 for x in ['ChatGPT','Claude','Gemini','Codex','其他 AI']:p.locator('select').select_option(label=x)
 click("设置");p.locator('#mode').select_option(index=1);p.on('dialog',lambda d:d.accept());click('应用设置')
 save("保存副本","saved.html")
 p.goto((root/"saved.html").resolve().as_uri())
 assert p.locator('article').count()==6 and not p.locator("img").count()
 assert '测试编辑' in p.locator('body').inner_text()
 assert '演示库 · 虚构数据' not in (root/'saved.html').read_text(encoding="utf8")
 p.set_viewport_size(dict(width=390,height=844))
 openpage(root/'blank')
 for t in ["云端记忆","本地记忆","添加与迁移","接入 AI","设置"]:
  click(t)
  assert p.evaluate('document.body.scrollWidth<=innerWidth'),t
 assert not errors
 print('offline browser OK')
 b.close()
