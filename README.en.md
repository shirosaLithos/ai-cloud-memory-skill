# MemoLeaf · 拾忆

[简体中文](README.md) · **English**

Bring your preferences and project context into your next AI conversation. Use MemoLeaf to manage memories through an AI agent or a local browser window. Keep everything on your device, or sync selected entries to a private GitHub repository you control.

[![MemoLeaf · Different AIs. Same you.](docs/MemoLeaf-preview.gif)](docs/MemoLeaf.mp4)

**[▶ Download the full film (MP4)](https://github.com/shirosaLithos/ai-cloud-memory-skill/raw/refs/heads/main/docs/MemoLeaf.mp4)** · 42.5 s · 1080p · [English subtitles](docs/MemoLeaf.en.srt)

## Install with one prompt

Copy this prompt into an AI assistant such as Codex that can access GitHub, write local files, and install skills.

```text
Please install the MemoLeaf skill from https://github.com/shirosaLithos/ai-cloud-memory-skill/tree/main/ai-cloud-memory, check for Python 3.9+, and verify the installation with the offline demo while preserving existing settings and keeping all memories local.
```

The demo uses sample data and needs no GitHub sign-in. Reload skills if your assistant asks you to. When you're ready, say **“Use MemoLeaf to create a memory library on this device only.”**

If your assistant only supports chat, follow the manual setup steps below.

**[Download v0.3 (ZIP)](https://github.com/shirosaLithos/ai-cloud-memory-skill/raw/refs/heads/main/dist/ai-cloud-memory-v0.3.zip)** · [Skill instructions](ai-cloud-memory/SKILL.md) · [Agent protocol](ai-cloud-memory/references/agent.md)

> **Keep personal memories private.** This public repository distributes the tool. Store your memories locally or in a separate private repository. Remove personal details, tokens, and local session URLs before sharing an issue or screenshot.

![The local setup screen with options to create a private repository, connect an existing one, or work offline](docs/welcome.png)

## Manual setup

Install [Python 3.9 or later](https://www.python.org/downloads/) and extract the ZIP. The app uses only the Python standard library. The interface and bundled instructions are in Chinese, so this guide includes the exact labels to look for.

**Try the demo first.** On Windows, double-click `体验演示.cmd` in the extracted `ai-cloud-memory` folder. Choose **比较与同步** (Compare and sync) to practice merging sample memories without a GitHub account.

| Goal | Windows · double-click | macOS / Linux · run inside `ai-cloud-memory` |
| --- | --- | --- |
| Explore sample data | `体验演示.cmd` | `python3 -B scripts/app.py --demo` |
| Keep memories on this device | `离线使用.cmd` | `python3 -B scripts/app.py --local` |
| Connect or create a private repository | `打开拾忆.cmd` | `python3 -B scripts/app.py --access write` |

Follow the prompts in your browser. Keep the terminal window open while you work. When you finish, select **退出** (Exit) in the upper-right corner. The local service listens only on the loopback interface and shuts down after an hour of inactivity.

## Set up through an AI agent

If your agent supports `SKILL.md`, place the entire extracted `ai-cloud-memory` folder in its skills directory. For Codex, the resulting path can be `~/.codex/skills/ai-cloud-memory/`. Reload the skill and try this prompt:

> Use $ai-cloud-memory to set up a memory library I can share across AI assistants. Start locally and let me choose which entries to sync to GitHub later.

The agent and browser share the same personal library. Exit the browser session before switching to the agent.

## Connect GitHub and other AI assistants

1. **Sign in.** Install the [GitHub CLI](https://cli.github.com/) and run `gh auth login` for github.com, or ask your agent to guide you. Keep passwords and tokens out of chat.
2. **Choose a repository.** Select **新建 GitHub 私有库** (Create a private repository) or **连接已有私有库** (Connect an existing private repository). Check the account and repository name. The default name is `ai-memory`. A new repository starts with blank templates. An existing one needs compatible [profile](ai-cloud-memory/assets/profile.md) and [preferences](ai-cloud-memory/assets/preferences.md) files that follow the [entry format](ai-cloud-memory/assets/AGENTS.md).
3. **Review imported memories.** In **添加与迁移** (Add and import), paste a list or select a TXT or Markdown file. Check the date, source, and category of each entry, then select the ones to save. In the cloud view, group by month, category, or agent and combine filters to export a subset.
4. **Choose what to sync.** Open **比较与同步** (Compare and sync). Every difference starts as skipped. You can copy an entry in either direction, overwrite one version, keep both, or remove an entry. Review the preview before confirming. If a version changes, compare again.
5. **Connect another assistant.** In **接入 AI** (Connect an AI), choose ChatGPT, Claude, Gemini, Codex, or another assistant. Copy the prompt into that platform and authorize repository access separately. Ask it to recall a known preference and cite the source file. If it cannot access the repository, share selected Markdown excerpts instead.

## Storage and limitations

- Personal data lives in `~/.ai-cloud-memory/personal/` by default. The demo uses `~/.ai-cloud-memory/demo/`. Confirmed entries save automatically. Drafts and pending sync choices do not persist.
- Local data, backups, and exports are **unencrypted**. An HTML copy may include a cloud snapshot. You can restore the last 30 local versions through the interface. Older files may remain on disk. Deleting an entry leaves previous versions and Git history intact.
- Rule-based checks can miss sensitive information, duplicates, and conflicts. Review entries yourself. Avoid importing secrets, full chat logs, or private information about other people.
- Cloud refresh and sync run on demand. Selecting a time adds a scheduling suggestion to the connection prompt. Each AI platform needs its own tools and permissions to read, write, or schedule tasks.
- Tests for repository creation and two-way sync in v0.3 used simulated GitHub responses. Try a separate private test repository before adding personal data.

## Development and verification

Run the unit tests from the project root. They require no GitHub credentials.

```sh
python -B -m unittest test_memory test_sync test_workflow
```

The browser checks also require Python Playwright and a local installation of Chrome. They use temporary directories and sample data.

```sh
python -B checks/test_browser.py
python -B checks/test_live.py
python -B checks/test_cloud_ui.py
```

**v0.3 ZIP · SHA-256**

```text
3288b7ef4c0df91c146ff92547e56486382185cab19c4632db8a1d78d1583180
```
