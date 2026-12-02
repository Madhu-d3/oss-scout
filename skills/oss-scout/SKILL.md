---
name: oss-scout
description: Find beginner-friendly open source issues on GitHub and track the status of the user's pull requests. Use whenever the user wants a first or next open source contribution, asks for "good first issues", wants to browse issues in specific projects (e.g. httpx, FastAPI, Pydantic) or discover projects with no list, or asks about the status of their PRs, reviews, or CI, even if they don't mention GitHub explicitly.
---

# OSS Scout

Helps a newer open source contributor pick a good issue and follow their PRs. The GitHub API work is done by `scripts/oss_helper.py` (needs `pip install httpx`; auth via `GITHUB_TOKEN`, `GH_TOKEN`, or a logged-in `gh` CLI).

Run it as: `python "${CLAUDE_PLUGIN_ROOT}/skills/oss-scout/scripts/oss_helper.py" <command>`

## Choosing repos

- **User names projects** ("httpx and Pydantic") -> convert to `owner/name` (encode/httpx, pydantic/pydantic, fastapi/fastapi) and pass each as `--repo`.
- **User names none** -> run `issues` with no `--repo`; the script discovers active repos that have beginner issues. Pass `--language` (e.g. python) and `--min-stars` if the user stated a preference. Do not invent a default project list.

## Commands

- `issues [--repo R ...] [--label L ...] [--language X] [--min-stars N] [--max-repos N] [--limit N]`
- `labels --repo R`  (label names differ by repo; if `issues` returns nothing, run this and retry with the right `--label`)
- `prs [--repo R ...] [--user U] [--state open|closed|all]`  (flags new/changed PRs since the last run)

## Workflow

1. Run the command that fits the request. If the script exits with a rate-limit message, tell the user to set a token or log in with `gh`.
2. For issues, don't just dump the output. Shortlist 3-5 that suit a beginner: low comment count, recently updated, clear title, no one else already working on it. Say briefly why each fits.
3. Before recommending an issue, read it (`gh issue view` or fetch the URL if available) and check for linked or competing PRs and whether maintainers have said it's open to contributors. Skip stale or claimed issues.
4. For PRs, summarise what needs the user's action (changes requested, failing CI, no response in a long time) before listing the rest.
5. If the user wants to start an issue, offer step-by-step guidance: fork, clone, branch, make the change, run the project's tests, open the PR following CONTRIBUTING.md.
6. Be honest about limits: labels are maintainer-applied and inconsistent, so absence of results doesn't mean a repo is unfriendly.
