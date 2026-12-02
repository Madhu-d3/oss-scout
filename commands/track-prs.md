---
description: Show the status of your GitHub pull requests (review state, CI, what changed since last check)
argument-hint: "[owner/name ...] [--state open|closed|all]"
---

Use the oss-scout skill to track my pull requests.

Arguments: $ARGUMENTS

- With repos given, limit to those; otherwise track my PRs across all of GitHub.
- Lead with PRs that need action from me (changes requested, failing CI, long silence), then list the rest.
- Call out anything marked new or changed since the last run.
