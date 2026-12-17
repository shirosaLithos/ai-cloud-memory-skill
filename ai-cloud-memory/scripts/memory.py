"""Generate locally. Only publish invokes gh."""
import argparse
import json
import re
import subprocess
from pathlib import Path
from string import Template
from urllib.parse import quote
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ASSETS = Path(__file__).resolve().parents[1] / "assets"
DEFAULT = dict(owner="example-user", repo="ai-memory", display="",
               daily=None, timezone="Asia/Shanghai")
PATHS = ("README.md", "AGENTS.md", "memory/profile.md", "memory/preferences.md")


def load(path):
    cfg = json.loads(path.read_text(encoding="utf-8-sig"))
    return validate(cfg)


def validate(cfg):
    if not isinstance(cfg, dict) or cfg.keys() != DEFAULT.keys():
        raise ValueError("配置字段应为 " + ", ".join(DEFAULT))
    if cfg["display"] in ("", None):
        cfg["display"] = cfg["owner"]
    for key, pattern in {
        "owner": r"(?!.*--)[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?",
        "repo": r"[A-Za-z0-9_-]{1,100}",
        "display": r"[\w .·-]{1,40}",
        "timezone": r"[A-Za-z][A-Za-z0-9_+/-]{0,63}",
    }.items():
        value = cfg[key]
        if not isinstance(value, str) or not re.fullmatch(pattern, value) or not value.strip():
            raise ValueError("请检查配置字段 " + key)
    if cfg["daily"] is not None:
        if not isinstance(cfg["daily"], str) or not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", cfg["daily"], re.ASCII):
            raise ValueError("daily 应为 null 或 HH:MM")
        try:
            ZoneInfo(cfg["timezone"])
        except ZoneInfoNotFoundError:
            if cfg["timezone"] not in ("Asia/Shanghai", "UTC"):
                raise ValueError("无法验证时区，请检查 IANA 名称或安装 tzdata")
    return cfg


def render(cfg):
    url = "https://github.com/{owner}/{repo}".format(**cfg)
    mode = "手动同步"
    sync = "仅当我明确要求写入、更正或撤回时才更新仓库，不创建定时任务。"
    if cfg["daily"]:
        mode = "每天 {daily}（{timezone}）".format(**cfg)
        sync = (f"请先检查是否已有同一仓库的同步任务，避免重复创建。若支持调度，请设置{mode}同步。"
                "只合并本平台自上次成功同步以来我明确确认的长期信息，按 AGENTS.md 处理。"
                "无变更不提交、不通知。报告任务名、时区和下次执行时间。"
                "若缺少历史访问、写权限或调度能力，说明缺项，保留可用的读取功能。")
    return {name: Template((ASSETS / Path(name).name).read_text(encoding="utf-8"))
            .substitute(**cfg, url=url, mode=mode, sync=sync).encode("utf-8") for name in PATHS}


def check(folder, files):
    for name, data in files.items():
        p = folder / name
        if p.is_symlink() or not p.is_file() or p.read_bytes() != data:
            raise ValueError(f"{name} 缺失或已修改，请保留原件并另建预览")
    print("校验通过，仅使用四个模板文件。")


def api(path, body=None, method="POST"):
    cmd = ["gh", "api", "--hostname", "github.com", path]
    if body is not None:
        cmd.extend(["--method", method, "--input", "-"])
    result = subprocess.run(cmd, input=json.dumps(body).encode() if body is not None else None,
                            stdout=subprocess.PIPE, check=True)
    return json.loads(result.stdout)


def publish(cfg, files, confirm):
    target = "{owner}/{repo}".format(**cfg)
    if confirm != target or cfg["owner"].lower() == DEFAULT["owner"]:
        raise ValueError("请替换示例账号并核对 --confirm OWNER/REPO")
    if api("user")["login"].lower() != cfg["owner"].lower():
        raise ValueError("当前 GitHub 登录账号与目标不一致")
    print("开始创建私有仓库", target, flush=True)
    repo = api("user/repos", {"name": cfg["repo"], "private": True, "auto_init": True})
    if repo["private"] is not True or repo["full_name"].lower() != target.lower():
        raise ValueError("仓库身份或可见性异常，停止写入")
    print("已建仓，正在初始化文件", flush=True)
    base = f"repos/{target}"
    branch = quote(repo["default_branch"], safe="")
    head = api(f"{base}/commits/{branch}")
    if head["parents"]:
        raise ValueError("仓库已出现其他提交，停止初始化")
    tree = api(base + "/git/trees", {
        "base_tree": head["commit"]["tree"]["sha"],
        "tree": [{"path": name, "mode": "100644", "type": "blob", "content": data.decode()}
                 for name, data in files.items()]})
    commit = api(base + "/git/commits", {"message": "Initialize AI memory templates",
                                        "tree": tree["sha"], "parents": [head["sha"]]})
    api(f"{base}/git/refs/heads/{branch}", {"sha": commit["sha"], "force": False}, "PATCH")
    print("已更新分支，正在核对版本", flush=True)
    if api(f"{base}/commits/{branch}")["sha"] != commit["sha"] or api(base)["private"] is not True:
        raise ValueError("无法确认最终版本或私有状态")
    print("已验证 https://github.com/" + target, commit["sha"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("init", "preview", "check", "publish"):
        p = sub.add_parser(action)
        p.add_argument("config", type=Path)
        if action != "init":
            p.add_argument("folder", type=Path)
        if action == "publish":
            p.add_argument("--confirm", required=True)
    args = parser.parse_args()
    if args.action == "init":
        with args.config.open("x", encoding="utf-8") as f:
            json.dump(DEFAULT, f, ensure_ascii=False, indent=2)
        print(args.config.resolve())
        return
    cfg = load(args.config)
    files = render(cfg)
    if args.action == "preview":
        args.folder.mkdir(parents=True, exist_ok=False)
        (args.folder / "memory").mkdir()
        for name, data in files.items():
            with (args.folder / name).open("xb") as f:
                f.write(data)
        print((args.folder / "README.md").resolve())
    check(args.folder, files)
    if args.action == "publish":
        publish(cfg, files, args.confirm)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"已停止，请检查配置、路径或 gh 状态。{error}")


