#!/usr/bin/env python3
"""oss_helper: find beginner-friendly GitHub issues and track your PRs.

Auth (optional but strongly recommended): set GITHUB_TOKEN (or GH_TOKEN),
or log in with the GitHub CLI (`gh auth login`) and the token is picked up automatically.

Commands:
  issues  --repo owner/name [--repo ...]   search only the repos you pick
  issues  [--language python --min-stars 500]   no repo list: discover friendly repos first
  labels  --repo owner/name                 list a repo's actual labels
  prs     [--repo owner/name] [--user me]   track your PRs (all repos by default)
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import httpx

API = "https://api.github.com"
DEFAULT_LABELS = ["good first issue", "help wanted"]
STATE_FILE = Path.home() / ".oss_helper" / "pr_state.json"


def get_token() -> str | None:
    tok = os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")
    if tok:
        return tok
    try:
        out = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=5)
        return out.stdout.strip() or None
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None


def client() -> httpx.Client:
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if token := get_token():
        headers["Authorization"] = f"Bearer {token}"
    return httpx.Client(base_url=API, headers=headers, timeout=20)


def get(c: httpx.Client, path: str, **params):
    r = c.get(path, params=params)
    if r.status_code in (403, 429):
        sys.exit("GitHub rate limit hit. Set GITHUB_TOKEN (or run `gh auth login`) or wait a minute.")
    r.raise_for_status()
    return r.json()


# ---------- issues ----------
def print_issue(it: dict):
    tags = ", ".join(l["name"] for l in it["labels"])
    print(f"#{it['number']:<6} {it['title'][:72]}")
    print(f"        {it['comments']} comments | updated {it['updated_at'][:10]} | [{tags}]")
    print(f"        {it['html_url']}")


def issues_for_repo(c, repo: str, labels: list[str], limit: int) -> int:
    seen = set()
    for label in labels:
        q = f'repo:{repo} is:issue is:open no:assignee label:"{label}"'
        for it in get(c, "/search/issues", q=q, per_page=limit, sort="updated")["items"]:
            if it["number"] not in seen:
                seen.add(it["number"])
                print_issue(it)
    return len(seen)


def discover_repos(c, language: str | None, min_stars: int, max_repos: int) -> list[str]:
    """No repo list given: find active repos that actually have beginner issues."""
    q = f"good-first-issues:>=3 stars:>={min_stars} archived:false"
    if language:
        q += f" language:{language}"
    items = get(c, "/search/repositories", q=q, sort="updated", order="desc", per_page=max_repos)["items"]
    return [r["full_name"] for r in items]


def cmd_issues(a):
    labels = a.label or DEFAULT_LABELS
    with client() as c:
        repos = a.repo
        if not repos:
            repos = discover_repos(c, a.language, a.min_stars, a.max_repos)
            print(f"Discovered {len(repos)} repos (language={a.language or 'any'}, stars>={a.min_stars}).")
        for repo in repos:
            print(f"\n=== {repo} ===")
            if issues_for_repo(c, repo, labels, a.limit) == 0:
                print("  (no matches - run `labels --repo %s` and pass the right --label)" % repo)


def cmd_labels(a):
    if not a.repo:
        sys.exit("Pass at least one --repo owner/name.")
    with client() as c:
        for repo in a.repo:
            data = get(c, f"/repos/{repo}/labels", per_page=100)
            print(f"\n=== {repo} ===\n" + ", ".join(l["name"] for l in data))


# ---------- PR tracking ----------
def pr_status(c, repo: str, number: int) -> str:
    pr = get(c, f"/repos/{repo}/pulls/{number}")
    if pr.get("merged"):
        return "MERGED"
    if pr["state"] == "closed":
        return "CLOSED (not merged)"
    latest = {}
    for rv in get(c, f"/repos/{repo}/pulls/{number}/reviews"):
        if rv["state"] in ("APPROVED", "CHANGES_REQUESTED", "COMMENTED"):
            latest[rv["user"]["login"]] = rv["state"]
    states = set(latest.values())
    if "CHANGES_REQUESTED" in states:
        review = "changes requested"
    elif "APPROVED" in states:
        review = "approved"
    elif states:
        review = "commented"
    else:
        review = "awaiting review"
    ci = get(c, f"/repos/{repo}/commits/{pr['head']['sha']}/status").get("state", "unknown")
    draft = "DRAFT, " if pr.get("draft") else ""
    return f"OPEN ({draft}{review}, CI: {ci})"


def cmd_prs(a):
    with client() as c:
        user = a.user or os.getenv("GITHUB_USER")
        if not user:
            if not get_token():
                sys.exit("Pass --user, or set GITHUB_USER / GITHUB_TOKEN.")
            user = get(c, "/user")["login"]
        scope = " ".join(f"repo:{r}" for r in a.repo or [])
        state = "" if a.state == "all" else f"is:{a.state}"
        q = f"is:pr author:{user} {state} {scope}".strip()
        items = get(c, "/search/issues", q=q, per_page=50, sort="updated")["items"]
        if not items:
            print("No PRs found. Go open your first one!")
            return
        old = json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else {}
        new = {}
        for it in items:
            repo = it["repository_url"].split("repos/")[1]
            key = f"{repo}#{it['number']}"
            new[key] = pr_status(c, repo, it["number"])
            flag = "  <-- new" if key not in old else ("  <-- changed" if old[key] != new[key] else "")
            print(f"{key:<30} {new[key]}{flag}\n    {it['title'][:72]}\n    {it['html_url']}")
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        STATE_FILE.write_text(json.dumps({**old, **new}, indent=2))


HELP_TEXT = """oss-scout: what you can do

SLASH COMMANDS (in Claude)
  /find-issues [repos] [flags]   find beginner-friendly issues
      /find-issues encode/httpx pydantic/pydantic     pick your own projects
      /find-issues --language python --min-stars 500  no list: discover repos
  /track-prs [repos] [flags]     status of your PRs (review, CI, changes since last run)
      /track-prs                                      all your PRs on GitHub
      /track-prs fastapi/fastapi --state open         one repo, open PRs only
  /oss-scout:help                      show this help

SCRIPT COMMANDS (python oss_helper.py <command>)
  issues   --repo R (repeatable)  search only repos you pick; omit to discover
           --label L              label to search (default: "good first issue", "help wanted")
           --language X           discovery: repo language, e.g. python
           --min-stars N          discovery: minimum stars (default 500)
           --max-repos N          discovery: repos to scan (default 8)
           --limit N              issues per repo per label (default 5)
  labels   --repo R               list the labels a repo really uses
  prs      --repo R (repeatable)  limit to repos; omit for all of GitHub
           --user U               GitHub username (default: from token / GITHUB_USER)
           --state open|closed|all  (default all)
  help                            show this help

NATURAL LANGUAGE also works, e.g. "find me a first issue in httpx" or "how are my PRs doing?"

SETUP: pip install httpx, plus GITHUB_TOKEN (or `gh auth login`) to avoid rate limits.
TIP: if a repo shows no issues, run `labels --repo owner/name` and pass the right --label.
"""


def cmd_help(a):
    print(HELP_TEXT)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    pi = sub.add_parser("issues")
    pi.add_argument("--repo", action="append", help="owner/name (repeatable). Omit to discover repos.")
    pi.add_argument("--label", action="append")
    pi.add_argument("--language", help="discovery mode: e.g. python")
    pi.add_argument("--min-stars", type=int, default=500, help="discovery mode")
    pi.add_argument("--max-repos", type=int, default=8, help="discovery mode")
    pi.add_argument("--limit", type=int, default=5, help="issues per repo per label")
    pi.set_defaults(fn=cmd_issues)

    pl = sub.add_parser("labels")
    pl.add_argument("--repo", action="append")
    pl.set_defaults(fn=cmd_labels)

    pp = sub.add_parser("prs")
    pp.add_argument("--repo", action="append", help="limit to these repos; omit for all")
    pp.add_argument("--user")
    pp.add_argument("--state", choices=["open", "closed", "all"], default="all")
    pp.set_defaults(fn=cmd_prs)

    ph = sub.add_parser("help", help="list all functionality")
    ph.set_defaults(fn=cmd_help)

    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
