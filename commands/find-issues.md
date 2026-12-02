---
description: Find beginner-friendly GitHub issues in repos you pick, or discover repos automatically
argument-hint: "[owner/name ...] [--language python] [--min-stars 500]"
---

Use the oss-scout skill to find beginner-friendly issues.

Arguments: $ARGUMENTS

- If the arguments include repos (owner/name, or well-known names like httpx, FastAPI, Pydantic), search only those.
- If no repos are given, use discovery mode and honor any --language or --min-stars flags.
- Shortlist the 3-5 best issues for a beginner and explain why each fits.
