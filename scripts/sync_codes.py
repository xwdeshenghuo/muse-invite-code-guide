#!/usr/bin/env python3
"""从 open issues 提取社区提交的邀请码，生成 docs/codes.json。
标题含 [失效]/[expired] 的码会被剔除。码状态一律 unverified，不承诺可用。"""
import json, os, re, urllib.request
from datetime import date
from pathlib import Path

REPO = os.environ.get("GITHUB_REPOSITORY", "xwdeshenghuo/muse-invite-code-guide")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
CODE_RE = re.compile(r"\b[A-Z0-9]{6}\b")
SKIP = {"MUSE", "INVITE", "GITHUB"}

def fetch_issues():
    issues, page = [], 1
    while page <= 3:
        req = urllib.request.Request(
            f"https://api.github.com/repos/{REPO}/issues?state=open&per_page=100&page={page}",
            headers={"Accept": "application/vnd.github+json",
                     **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {})})
        with urllib.request.urlopen(req, timeout=30) as r:
            batch = json.load(r)
        if not batch:
            break
        issues += [i for i in batch if "pull_request" not in i]
        page += 1
    return issues

def main():
    codes, expired = {}, set()
    for i in fetch_issues():
        title = i["title"]
        found = [c for c in CODE_RE.findall(title) if c not in SKIP]
        if "[失效]" in title or "[expired]" in title.lower():
            expired.update(found)
            continue
        for c in found:
            if c not in codes:
                m = re.search(r"(\d+)\s*(?:次|uses|회)", title)
                codes[c] = {"code": c, "posted": i["created_at"][:10],
                            "issue": i["html_url"],
                            "claimed_left": int(m.group(1)) if m else None,
                            "status": "unverified"}
    live = [v for k, v in codes.items() if k not in expired]
    live.sort(key=lambda x: x["posted"], reverse=True)
    out = {"generated_at": date.today().isoformat(),
           "note": "Codes are community-submitted, unverified. Reward terms per Muse app.",
           "codes": live}
    Path("docs/codes.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(f"{len(live)} codes, {len(expired)} expired removed")

if __name__ == "__main__":
    main()
