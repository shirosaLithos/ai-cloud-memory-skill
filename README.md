# 拾忆 · MemoLeaf

**简体中文** · [English](README.en.md)

把长期偏好和项目背景带到下一次 AI 对话。拾忆提供一个可对话操作的 Skill 和一个在本机运行的管理窗口，支持离线保存，也可以把选中的记忆同步到自己的 GitHub 私有库。

[![拾忆而不失忆 · 换个 AI，继续做自己。](docs/MemoLeaf-preview.gif)](docs/MemoLeaf.mp4)

**[▶ 下载完整宣传片（MP4）](https://github.com/shirosaLithos/ai-cloud-memory-skill/raw/refs/heads/main/docs/MemoLeaf.mp4)** · 42.5 s · 1080p · [英文字幕](docs/MemoLeaf.en.srt)

## 复制一句话，让 AI 帮你安装

打开能联网、读写本机文件并安装技能的 AI 助手（例如 Codex），复制下面这句话发给它。

```text
请从 https://github.com/shirosaLithos/ai-cloud-memory-skill/tree/main/ai-cloud-memory 安装拾忆（MemoLeaf）技能，检查 Python 3.9+ 并用离线演示验证安装，保留已有配置，不上传任何记忆。
```

演示只用虚构数据，无需登录 GitHub。安装后，如果助手提示需要重新加载技能，请按提示操作。准备好后对它说 **「用拾忆帮我建一个记忆库，先只保存在本机。」**

如果你的助手只能聊天，可以按下方步骤手动安装。

**[下载 v0.3 安装包](https://github.com/shirosaLithos/ai-cloud-memory-skill/raw/refs/heads/main/dist/ai-cloud-memory-v0.3.zip)** · [查看技能说明](ai-cloud-memory/SKILL.md) · [对话操作协议](ai-cloud-memory/references/agent.md)

> 这个公开仓库只分发工具。请将个人记忆存放在本地或另建的私有仓库中。提交问题时请隐去个人资料、账号令牌和会话地址。

![拾忆的本地引导窗口](docs/welcome.png)

## 手动安装与启动

准备好 [Python 3.9 或更高版本](https://www.python.org/downloads/)，解压下载的 ZIP。主程序只使用 Python 标准库。**想先看看效果？** Windows 用户双击解压目录中的 **体验演示.cmd**，用虚构数据试一次「比较与同步」，不需要 GitHub 账号。

| 我想做什么 | Windows 双击 | macOS / Linux 在解压后的 ai-cloud-memory 目录运行 |
| --- | --- | --- |
| 试用虚构数据 | 体验演示.cmd | `python3 -B scripts/app.py --demo` |
| 仅在这台设备上保存 | 离线使用.cmd | `python3 -B scripts/app.py --local` |
| 连接或创建私有库 | 打开拾忆.cmd | `python3 -B scripts/app.py --access write` |

浏览器打开后按页面引导操作。使用期间请保留启动窗口，结束时点右上角「退出」。本地服务仅监听回环地址，闲置一小时后关闭。

### 手动安装到智能体

将解压后的整个 `ai-cloud-memory` 文件夹放入支持 SKILL.md 的智能体技能目录。例如，Codex 可使用 `~/.codex/skills/ai-cloud-memory/`。重新加载技能后，可以直接说：

> 用 $ai-cloud-memory 帮我创建跨 AI 记忆库，先在本地保存，之后再选择同步到 GitHub 的条目。

对话与管理窗口共用个人库，切换入口时请先退出原窗口。

### 连接 GitHub

1. 安装 [GitHub CLI](https://cli.github.com/)，通过 `gh auth login` 登录 github.com，或请智能体引导完成登录。不要把密码或令牌发到聊天里。
2. 选择「新建 GitHub 私有库」或「连接已有私有库」。核对账号和仓库名。默认使用 `ai-memory`，新建只写空白模板。已有库需包含兼容的 [背景](ai-cloud-memory/assets/profile.md)、[偏好](ai-cloud-memory/assets/preferences.md) 和[条目格式](ai-cloud-memory/assets/AGENTS.md)。
3. 在「添加与迁移」中粘贴清单或选择 TXT、Markdown，核对日期、来源与分类，勾选后保存。云端可按月份、类型、智能体分组，也可以组合筛选和导出。
4. 打开「比较与同步」。每条差异默认跳过，可以单向复制、选择覆盖方向、两份都保留或移除。先看预演，再确认执行。版本变化时需要重新比较。
5. 在「接入 AI」选择 ChatGPT、Claude、Gemini、Codex 或其他 AI，将提示词交给目标平台。各平台需要分别授权。用一条已知偏好验证能否读到正确来源。缺少仓库访问能力时，可提供选中的 Markdown 片段。

## 数据与限制

- 个人数据默认存放在 `~/.ai-cloud-memory/personal/`，演示数据在独立的 `demo/`。确认后的条目自动保存，未确认草稿和待选方案不会保存。
- 本地数据、备份及导出均为明文。保存的 HTML 副本可能包含云端快照。可恢复最近 30 个本地旧版本，更早的记录仍可能留在磁盘上。删除当前条目不会清除历史版本或 Git 历史。
- 敏感内容、重复和冲突提示采用规则检测，需人工复核。请勿导入密钥、完整聊天记录或第三方隐私。
- 云端按需刷新和同步。选择时间只生成接入建议，不启动后台任务。各 AI 平台能否读取、写入和定时执行取决于其工具与授权。
- v0.3 的 GitHub 建库和双向同步使用模拟响应测试。首次接入建议用独立私有测试库验证，确认无误后再加入真实资料。

## 开发与验证

从项目根目录运行单元测试，无需 GitHub 凭据。

```sh
python -B -m unittest test_memory test_sync test_workflow
```

浏览器检查另需 Python Playwright 和本机 Chrome，测试使用临时目录和模拟数据。

```sh
python -B checks/test_browser.py
python -B checks/test_live.py
python -B checks/test_cloud_ui.py
```

安装包 SHA-256 为 `3288b7ef4c0df91c146ff92547e56486382185cab19c4632db8a1d78d1583180`。
