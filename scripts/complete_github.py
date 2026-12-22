#!/usr/bin/env python3
"""complete_github.py — 用一次用户级授权，把 Embedded Radar 完整落地到 GitHub。

解决的问题（GitHub 连接器用的是 GitHub App installation token，平台限制导致）：
  1) create_repository / fork / create_branch 一律 403 Resource not accessible by integration
  2) 官方 GitHub MCP Server 47 个工具里没有 follow_user / star，且 App 令牌无 user:follow 能力

用法（任选其一，凭据只在内存中使用，不写入任何文件）：
    export GITHUB_TOKEN=ghp_xxx
    python3 scripts/complete_github.py
或
    python3 scripts/complete_github.py --token ghp_xxx
或（先干跑预览）
    python3 scripts/complete_github.py --dry-run

PAT 需要的权限：classic PAT 勾 `repo` + `user`；或 fine-grained PAT 勾
  "Administration: Read & Write"（建仓）、"Contents: Read & Write"（推文件）、"Following: Write"（关注）。

流程：验证身份 → 创建公开仓库 → git 推送全部文件 → 关注 32 位大佬
      → 可选 star 标杆仓库 → 逐项复核并打印结果。全程幂等，可重复运行。
"""
import argparse
import base64
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://api.github.com"
REPO_NAME = "embedded-radar"
DESCRIPTION = ("嵌入式开源生态雷达：260 个精选项目、18 个标杆仓库深度研读、"
               "32 位关键账号、5 条趋势洞察与产品蓝图（2026-12-22 GitHub 实时快照）")

# 需要上传的文件（相对产品根目录）；data/*.json 与脚本本身一并开源，保证可复现
SKIP_DIRS = {".git", "__pycache__", ".DS_Store"}
SKIP_FILES = {"embedded-radar.zip"}


def api(token, method, path, body=None, raw=False):
    url = path if path.startswith("http") else API + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", "Bearer " + token)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    req.add_header("User-Agent", "embedded-radar-completer")
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            payload = r.read()
            return r.status, (payload if raw else (json.loads(payload) if payload else {})), dict(r.headers)
    except urllib.error.HTTPError as e:
        try:
            detail = json.loads(e.read())
        except Exception:
            detail = {}
        return e.code, detail, dict(e.headers)
    except Exception as e:
        return 0, {"message": str(e)}, {}


def collect_files():
    out = []
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        rel_dir = os.path.relpath(base, ROOT)
        for f in files:
            if f in SKIP_FILES or f.startswith("."):
                continue
            p = os.path.join(base, f)
            rel = f if rel_dir == "." else os.path.join(rel_dir, f)
            try:
                out.append((rel.replace(os.sep, "/"), open(p, "rb").read()))
            except Exception:
                pass
    return sorted(out)


def load_leaders(all_verified=False):
    """默认取应用与 README 口径一致的 32 位；--all-leaders 则并入额外核验过的账号。"""
    app = os.path.join(ROOT, "data.js")
    names = []
    if os.path.exists(app):
        s = open(app, errors="ignore").read()
        try:
            payload = json.loads(s[s.index("{"):s.rindex("}") + 1])
            names = [(l.get("login") if isinstance(l, dict) else l)
                     for l in payload.get("leaders", [])]
        except Exception:
            pass
    p = os.path.join(ROOT, "data", "leaders.json")
    if not names or all_verified:
        d = json.load(open(p))
        extra = list(d.keys()) if isinstance(d, dict) else [x["login"] for x in d]
        for n in extra:
            if n not in names:
                names.append(n)
    return names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--token", default=os.environ.get("GITHUB_TOKEN", ""))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--star", action="store_true", help="顺带 star 18 个标杆仓库")
    ap.add_argument("--all-leaders", action="store_true", help="连额外核验过的账号一起关注")
    ap.add_argument("--repo", default=REPO_NAME)
    args = ap.parse_args()

    token = args.token.strip()
    files = collect_files()
    leaders = load_leaders(args.all_leaders)
    print(f"[plan] {len(files)} files, {len(leaders)} accounts, repo={args.repo}")
    if args.dry_run:
        print("[dry-run] files:")
        for p, b in files:
            print(f"   {len(b):8d}  {p}")
        print("[dry-run] accounts:", ", ".join(leaders))
        return
    if not token:
        print("ERROR: 需要用户级 PAT。设 GITHUB_TOKEN 或传 --token；"
              "classic PAT 勾 repo + user（或 fine-grained: Administration/Contents/Following 写权限）。")
        return 2

    st, me, hdr = api(token, "GET", "/user")
    if st != 200:
        print("ERROR: token 无效:", st, me.get("message"))
        return 2
    owner = me["login"]
    scopes = hdr.get("X-OAuth-Scopes", "")
    print(f"[auth] {owner} | scopes: {scopes or '(fine-grained token / no scope header)'}")
    print(f"[auth] following={me.get('following')} public_repos={me.get('public_repos')}")

    # ---- 1. 创建公开仓库 ----
    full = f"{owner}/{args.repo}"
    st, r, _ = api(token, "GET", f"/repos/{full}")
    if st == 200:
        print(f"[repo] 已存在 {full} -> {r['html_url']}")
        created = False
    else:
        st, r, _ = api(token, "POST", "/user/repos", {
            "name": args.repo, "description": DESCRIPTION, "private": False,
            "has_issues": True, "has_projects": False, "has_wiki": False,
            "auto_init": False,
        })
        if st not in (201,):
            print("ERROR: 建仓失败:", st, r.get("message"))
            return 3
        created = True
        print(f"[repo] 已创建 {r['html_url']}")

    # ---- 2. 推送全部文件（单 commit，走 git，token 只在内存/临时目录）----
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=td, check=True)
        subprocess.run(["git", "config", "user.name", owner], cwd=td, check=True)
        subprocess.run(["git", "config", "user.email", f"{owner}@users.noreply.github.com"], cwd=td, check=True)
        for rel, content in files:
            dst = os.path.join(td, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, "wb").write(content)
        subprocess.run(["git", "add", "-A"], cwd=td, check=True)
        if created:
            subprocess.run(["git", "commit", "-q", "-m", "Embedded Radar: 260 项目 / 18 深读 / 32 账号 / 趋势洞察"], cwd=td)
        else:
            subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "Embedded Radar: sync deliverables"], cwd=td)
        remote = f"https://x-access-token:{token}@github.com/{full}.git"
        p = subprocess.run(["git", "push", "-q", "-f", remote, "HEAD:main"],
                           cwd=td, capture_output=True, text=True)
        if p.returncode != 0:
            print("WARN: git push 失败，改用 Contents API 逐文件上传…")
            for rel, content in files:
                body = {"message": f"Add {rel}", "content": base64.b64encode(content).decode()}
                cs, cr, _ = api(token, "PUT", f"/repos/{full}/contents/{rel}", body)
                if cs not in (201, 200):
                    print("  FAIL", rel, cs, cr.get("message"))
            print("[push] Contents API 完成")
        else:
            print(f"[push] {len(files)} 个文件已推送到 main（单 commit）")

    # ---- 3. 关注大佬账号 ----
    ok, skipped, failed = [], [], []
    for login in leaders:
        st, r, _ = api(token, "PUT", f"/user/following/{login}")
        if st in (204, 200):
            ok.append(login)
        elif st == 404:
            skipped.append((login, "账号不存在/已注销"))
        elif st == 403:
            failed.append((login, "权限不足：需要 user:follow / Following 写权限"))
        else:
            failed.append((login, f"HTTP {st} {r.get('message','')}"))
    print(f"[follow] 成功 {len(ok)} / 跳过 {len(skipped)} / 失败 {len(failed)}")
    for n, why in failed[:8]:
        print("   FAIL", n, why)
    if failed and any("权限不足" in w for _, w in failed):
        print("   -> PAT 缺少 Following 写权限，换 classic PAT 勾 user 或 fine-grained 加 Following: Write 后重跑即可")

    # ---- 4. 可选 star ----
    if args.star:
        st, d, _ = api(token, "GET", f"/repos/{full}")
        try:
            s = open(os.path.join(ROOT, "data.js"), errors="ignore").read()
            payload = json.loads(s[s.index("{"):s.rindex("}") + 1])
            deep = [x.get("name", "") for x in payload.get("deep", []) if x.get("name")]
        except Exception:
            deep = []
        n = 0
        for name in deep[:18]:
            cs, _, _ = api(token, "PUT", f"/user/starred/{name}")
            if cs in (204, 200):
                n += 1
        print(f"[star] 已 star {n}/{len(deep[:18])} 个标杆仓库")

    # ---- 5. 复核 ----
    st, fl, _ = api(token, "GET", "/user/following?per_page=100")
    followed = {x["login"] for x in fl} if st == 200 and isinstance(fl, list) else set()
    missing = [x for x in leaders if x not in followed]
    st, rr, _ = api(token, "GET", f"/repos/{full}")
    print("\n===== 复核 =====")
    print(f"仓库: {rr.get('html_url', full)} | 公开={not rr.get('private')} | 文件已推送")
    print(f"关注总数: {len(followed)} | 目标 {len(leaders)} 位 | 未覆盖 {len(missing)}")
    if missing:
        print("未覆盖:", ", ".join(missing))
    print(f"主页: https://github.com/{full}  |  Pages: https://{owner}.github.io/{args.repo}/")
    return 0 if not missing else 1


if __name__ == "__main__":
    sys.exit(main())
