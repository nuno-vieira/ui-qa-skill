---
name: ui-qa
description: Run a full, recorded QA pass or regression of a feature or bug fix in any UI app on any platform (iOS, Android, web, React Native, Flutter). Every scenario is screen recorded, saved at 1.5x speed and attached to its scenario in a self-contained HTML report or GitHub PR description, and every finding links to the scenario that shows it failing. Use when asked to QA, regression test, verify, or demo a feature, pull request, or bug fix in a running app on a simulator, emulator, device, or browser.
license: MIT
compatibility: Requires bash, python3 (stdlib only), ffmpeg, and the target platform toolchain (Xcode/simctl for iOS, adb/Gradle for Android, Node/Playwright for web; gh >= 2.103.0 for GitHub PR video attachments).
metadata:
  author: nuno-vieira
  version: "1.0.0"
---

# UI QA

## Overview

Use this skill to QA a feature or bug fix end to end in the running app and hand
back verifiable evidence — not just a text verdict. The output is a portable
report folder:

- one screen recording per scenario, at 1.5x speed (or 1x with audio when audio matters), attached to that scenario
- a `pass`, `fail`, or `partial` result for every scenario, backed by explicit checks
- a findings section at the top where every bug links directly to the scenario that shows it failing

The report is plain HTML with its videos beside it, so it opens in any browser
or can be published as a static folder.

## Platforms

This file is the workflow, and it is the same on every platform. How to build,
run, drive, record, and inspect the app lives in one reference per platform.
Read the one for the app under test before setting up:

| Platform | Reference |
| --- | --- |
| iOS (Simulator) | [references/platforms/ios.md](references/platforms/ios.md) |
| Android (emulator or device) | [references/platforms/android.md](references/platforms/android.md) |
| Web (browser) | [references/platforms/web.md](references/platforms/web.md) |
| React Native, Flutter | [references/platforms/cross-platform.md](references/platforms/cross-platform.md), then the iOS or Android reference |

Each reference covers building and launching, choosing the device, driving the
app, recording, checking results (UI tree, logs, network), variants to cover
(appearance, text size, screen sizes, language), and platform-specific edge
cases. For a platform with no reference yet, work out the same things first and
document them as a new reference.

## Portability

Keep this skill portable across Cursor, Claude Code, Codex, and other agents:

- `SKILL.md` is the workflow contract; the scripts in `scripts/` handle the
  mechanical parts and need only `bash`, `ffmpeg`, and `python3`, plus the
  platform's own tools. Paths like `scripts/rec.sh` are relative to this
  skill's folder, not the target repo: run them by their full path. Treat
  `scripts/*` as black-box CLIs — invoke them directly without reading their
  source unless debugging an error, and load `references/delivery.md` (Step 7)
  or `assets/scenarios.example.json` only when needed.
- Drive the app with whatever the host offers: a simulator/device MCP tool, a
  browser tool, a UI test framework, or a CLI. If the host cannot drive the
  app, record while the user drives it, and say so.
- Publishing is optional: if the host can publish a static folder, publish
  `report/`; otherwise open `report/index.html` locally.

## Inputs

Ask only for what you cannot discover from the repository:

- **What to test:** a pull request, branch, ticket, spec, or bug report. Read
  it fully before planning.
- **The app:** usually the repo's sample, demo, or main app. Find how it is
  built, launched, and signed in to.
- **The platform and device:** inferred from the repo; ask only if the repo has
  several apps and the request doesn't say which.
- **Scenarios:** from an existing QA doc if there is one (keeping its
  numbering); otherwise author them in step 1.

## Rules

- **Never sign in with real credentials.** Use test accounts, seeded local
  users, or credentials from the project's own sample config.
- **One scenario, one recording.** Never combine two scenarios in one video,
  and never attach a video that doesn't show the scenario's outcome on screen.
- **Speed is 1.5x.** Only a scenario that is mostly waiting (a timer, a
  countdown, a scheduled event) may go faster, and its result says so.
  Scenarios where audio playback or timing matters (voice memos, calls, video
  player, sound effects) may stay at `1x`.
- **Keep audio when audio matters.** Audio is stripped by default; pass
  `--audio` to `scripts/encode.sh` whenever the product is audio/video focused
  or the scenario exercises an audio/video feature. The audio track is
  preserved as AAC (time-stretched to match speed) and played unmuted in the
  report.
- **A bug needs a failing scenario.** Every finding names at least one
  scenario, and every scenario marked `fail` is named by a finding. The report
  builder refuses anything else.
- **Verify, don't assume.** Confirm every result on screen, and where the
  feature writes or fetches data, verify through its API or logs too. Note how
  each check was verified.
- **Every expected outcome is a check.** Write what you expect before running,
  then what you observed and how (UI/accessibility tree, on-screen text, API
  response, log line). The video illustrates the check; it does not replace it.
- **Report test mistakes as test mistakes.** If a step failed because of how
  the app was driven (a tap mid-transition, typing before focus), re-record;
  never file it as a product bug.
- **A recovered run is not proof.** If you had to repair app state by hand
  mid-scenario, re-record the scenario cleanly from its start state.
- **Never weaken a check to get a pass.** If the app disagrees with the
  expectation, keep the expectation and mark the scenario `fail` or `partial`.
  If the expectation itself was wrong, explain why in the result.
- **Separate environment failures from product failures.** A broken simulator,
  emulator, browser, or local server is an environment issue: fix it, rerun,
  and note it. An app that fails to build, launch, or sign in is a product
  failure: report it.
- **Never write `#` followed by a number** (for example `#2`, `item #2`,
  `step #3`) in `scenarios.json` or GitHub PR text. GitHub auto-links
  `#<number>` to unrelated issues or pull requests in the repository; write
  `item 2` or `step 3` instead (`build_pr_report.py` also strips bare
  `#<number>` tokens as a safety net).
- **Restore device settings.** Reset appearance, text size, language, network
  conditions, and permissions changed during QA, and state that you did.
- **Leave the repo and shared data clean.** Don't commit, push, or mutate
  shared environments beyond what scenarios need, and list any test data left
  behind.

## Workflow

### 1. Plan

Write the scenario list before touching the app. Read
[references/regression-and-edge-cases.md](references/regression-and-edge-cases.md)
first, then add the edge cases from the platform reference.

For each scenario write a compact contract:

- an id (`s01`, `s02`, …, or the QA doc's numbers), a short name, and an `area`
  (screen, entry point, or device variant)
- the **start state**, explicit and checkable (e.g. *"signed in as test user,
  home screen, search empty"*); verify it on screen before the first action
- the ordered **steps**
- the **checks**: one per expected outcome, persistence rule, or absence claim,
  each naming how it will be verified
- the **data** required and anything left behind

Choose the pass scope:

- **Feature QA:** happy path, each variant (inputs, media, edits, empty states),
  limits and errors, multi-user or sync views, and terminal states (deleted,
  failed, offline).
- **Full regression:** everything in feature QA, plus every file in the diff
  since the last QA, other screens that share modified code, applicable earlier
  scenarios, and re-verification of every previous finding.
- **Bug QA:** one scenario following the bug report's exact repro steps, plus
  nearby paths the fix could regress. With the fix, the repro passes; when
  asked to confirm an unfixed bug, record the repro failing and mark it `fail`.

When a requirement is ambiguous, test the strictest reading verifiable in the UI
and state which reading you used. Ask only when the choice changes what the
scenario tests.

List scenarios you cannot run (e.g. needs two physical devices, unavailable
hardware) with the reason and report them in chat — never skip them silently.

#### Faking hard-to-reproduce states

Error and edge states that a real backend cannot reliably produce on demand (a
failed section, HTTP 500, dropped connection, empty list, slow response, failed
pagination) should be tested against a local backend or fault-injection proxy
when available and agreed with the user. See
[references/faking-states.md](references/faking-states.md). Mark every such
scenario with `"faked": true` (the report badges it), cite the proxy/server log
line in the check, and disable all fault rules when done.

### 2. Set up

1. Create a QA scratch folder outside the repo, e.g. `QA=/tmp/qa-<feature>; mkdir -p "$QA"`.
2. Check out the target branch and build the app per the platform reference.
3. Start one device (simulator, emulator, device, or browser) and record its id.
4. Launch the app, sign in as a test user, and seed any required state through
   the app or local API.

### 3. Record each scenario

For iOS or Android, `scripts/rec.sh` handles screen recording (`QA_PLATFORM` is
`ios` or `android`):

```bash
export QA_PLATFORM=<platform> QA_DIR=$QA
scripts/rec.sh start s05-filter-empty    # optional device id as 3rd arg
# ... drive the scenario ...
scripts/rec.sh stop                      # prints the raw recording path
```

Raw recordings land in `$QA/raw/<name>.<ext>`. For web browsers, record per
[references/platforms/web.md](references/platforms/web.md) and save into
`$QA/raw/`.

While recording:

- verify the start state before starting the recording
- pause ~1 second on the start screen and on the final result so both read
  clearly in the video
- after every navigation or modal transition, confirm you reached the expected
  screen and that animations/loading have settled before acting
- don't submit while text is still being typed
- make checks discriminating: show the new state *and* that the old one is
  gone; for save/cancel, navigate away and come back; for disappearance, show
  the item first, then prove it is gone (off-screen in a scrolled list is not
  gone)
- if a driving mistake happens, stop, delete the raw file, and re-record
- run timing-sensitive scenarios (debounce, races, late responses) twice; if
  runs disagree, file flakiness as a finding
- reset the app to the start state expected by the next scenario

After each scenario, write its result and checks (`expect`, `seen`, `ok`)
immediately while fresh as a single JSON object in `$QA/results/<id>.json`, so
you don't hold every scenario's checks in memory until Step 5.

### 4. Encode recordings

```bash
scripts/encode.sh <raw file> $QA/videos/s05-filter-empty.mp4
scripts/encode.sh <raw file> $QA/videos/s13-countdown.mp4 4             # mostly waiting
scripts/encode.sh <raw file> $QA/videos/s03-checkout.mp4 1.5 2.5        # trim 2.5s from start
scripts/encode.sh --audio <raw file> $QA/videos/s06-audio-clip.mp4 1    # keep audio at 1x
```

`encode.sh` reads any format `ffmpeg` supports (`.mov`, `.mp4`, `.webm`),
adjusts speed, resamples to constant 30 fps (required so web players handle
sped-up screen recordings reliably), scales to 540 px wide (pass a 5th
positional width such as `1.5 0 960` for wide desktop browsers), and encodes
H.264 Main. To overlap encoding with driving, run `encode.sh` in the
background after each recording (`encode.sh ... & ENC_PIDS+=($!)`) and wait on
those PIDs (`wait "${ENC_PIDS[@]}"`, never bare `wait` if a log stream is
running) before Step 6, or batch-encode in parallel with `xargs -P 4`.

### 5. Write `scenarios.json`

Write `$QA/scenarios.json` (see `assets/scenarios.example.json` for a full
example). Point `"scenarios_dir": "results"` at your per-scenario JSON files in
`$QA/results/`, or list `"scenarios"` inline:

```json
{
  "title": "Feature QA",
  "links": [{ "label": "Figma", "url": "https://www.figma.com/design/..." }],
  "speed": 1.5,
  "findings": [
    { "severity": "major|minor|note", "title": "...", "details": "actual vs expected", "scenarios": ["s05"] }
  ],
  "scenarios_dir": "results"
}
```

Each scenario object (in `$QA/results/<id>.json` or inline in `"scenarios"`)
has `id`, `name`, `status` (`pass`, `fail`, `partial`), a one-sentence `result`
stating what the app currently does, `video` (filename in `$QA/videos`),
optional `area`, optional `"faked": true`, optional `speed`, and `checks`
(`{ "expect": …, "seen": …, "ok": true|false }`). Rules:

- scenarios go in ascending numeric order (`scenarios_dir` sorts automatically;
  the builder rejects out-of-order scenarios)
- a `pass` cannot have a failed check; a `fail` or `partial` needs at least one
  failed check (enforced by the builder whenever `checks` are provided)
- list `findings` most severe first; the builder enforces that every `fail`
  scenario is named by a finding and every finding names at least one scenario
- `links` holds optional design links; keep ticket keys, PR URLs, run history,
  re-recording notes, commit hashes, and unrecorded scenarios in chat (the
  builder rejects `intro` and `not_recorded`)

### 6. Build the report

```bash
python3 scripts/build_report.py $QA/scenarios.json $QA/report
```

The builder validates every contract rule above, copies videos into
`report/videos/` with content-hashed filenames (preventing stale browser
caches), inspects video metadata with `ffprobe`, and generates
`report/index.html` with a pass/findings/fail ring, finding cards linking
straight to failing scenarios, and an interactive dialog per scenario
(deep-linkable via `#s05`).

### 7. Deliver

Read [references/delivery.md](references/delivery.md) for the exact publishing
and GitHub PR upload commands:

- **Big features (default):** publish the interactive HTML report (Claude
  Artifacts → Cursor Canvas → local `report/index.html`).
- **Bug fixes (or when requested):** build a GitHub PR description Markdown
  snippet with `scripts/build_pr_report.py` and attach `$QA/videos/*.mp4` via
  `gh pr create` / `gh pr edit`.
- Verify that a few clips play smoothly, including the longest one and any
  clip with audio.

Summarize for the user in this order:
1. Report link or local path
2. App, branch, and device(s) tested
3. Findings (most severe first, with scenario ids)
4. What passed
5. What wasn't recorded and why
6. What was left behind (test data, signed-in account, device state)
