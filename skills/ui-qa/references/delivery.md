# Delivering the QA Report

Choose the delivery format based on the kind of QA pass.

## Big features (HTML report — default)

Prefer publishing the interactive HTML report so reviewers can browse recordings
and leave comments:

1. **Claude Artifacts (preferred)** — publish the whole `$QA/report/` folder
   (`index.html` plus `videos/`) and share the link.
2. **Cursor Canvas (second choice)** — when running in Cursor, present the
   report in a Canvas so people can inspect and discuss scenarios inline.
3. **Local fallback** — open `$QA/report/index.html` locally, or serve it with
   `python3 -m http.server --directory "$QA/report"` and open the address.

## Bug fixes or PR descriptions (GitHub Markdown)

When testing a bug fix, or when the user asks to put QA evidence in a PR
description, render a Markdown snippet and embed it inside the PR body (for
example under `### Showcase`) with inline MP4 attachments (`gh >= 2.103.0`, up
to 50 files per command):

```bash
python3 scripts/build_pr_report.py "$QA/scenarios.json" "$QA/qa-showcase.md" \
  --app <app> --branch <branch> --device "<device>"

# For an existing PR, fetch its current body first so `gh pr edit --body-file`
# does not wipe it, then insert or replace the showcase section inside
# $QA/pr-body.md (beside $QA/videos/):
gh pr view <pr> --json body -q .body > "$QA/pr-body.md"

# Repeat --attach once per file (gh takes one path per --attach flag):
ATTACH=()
for f in "$QA"/videos/*.mp4; do ATTACH+=(--attach "$f"); done

# New PR (write the full description with $QA/qa-showcase.md embedded to $QA/pr-body.md):
gh pr create --base <base> --title "<title>" --body-file "$QA/pr-body.md" "${ATTACH[@]}"

# Existing PR:
gh pr edit <pr> --body-file "$QA/pr-body.md" "${ATTACH[@]}"
```

- Relative video references (`![](videos/...)`) resolve against `--body-file`'s
  directory and are rewritten to inline GitHub video players automatically.
- Never write `#<number>` anywhere in the PR body (GitHub auto-links it to
  unrelated issues or pull requests).
- Keep private backend or internal tooling details out of public repositories.
