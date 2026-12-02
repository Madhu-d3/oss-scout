# oss-scout

A Claude plugin that finds beginner-friendly GitHub issues and tracks your pull requests.

- **Pick your projects**: `/find-issues encode/httpx pydantic/pydantic`
- **Or search with no project list**: `/find-issues --language python --min-stars 500`
- **See everything it can do**: `/oss-scout:help`
- **Track PRs**: `/track-prs` (all repos) or `/track-prs fastapi/fastapi`

It flags PRs that are new or changed since your last check, and tells you which ones need action (changes requested, failing CI).

## Requirements

- Python 3.10+ and `pip install httpx`
- A GitHub token: set `GITHUB_TOKEN`, or run `gh auth login` (without one, GitHub's rate limits are very low)

## Install

From GitHub (after you push this repo):

```
/plugin marketplace add <your-username>/oss-scout
/plugin install oss-scout@oss-scout-marketplace
```

Or load it locally while developing: `claude --plugin-dir ./oss-scout`

## Use the script directly

```
python skills/oss-scout/scripts/oss_helper.py issues --repo encode/httpx
python skills/oss-scout/scripts/oss_helper.py issues --language python
python skills/oss-scout/scripts/oss_helper.py labels --repo fastapi/fastapi
python skills/oss-scout/scripts/oss_helper.py prs --state open
python skills/oss-scout/scripts/oss_helper.py help
```

## Notes

Beginner labels vary by project ("good first issue", "help wanted", "docs"...). If a repo returns nothing, run `labels` and pass `--label`.

## License

MIT
