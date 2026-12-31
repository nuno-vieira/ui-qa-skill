# ui-qa

**If the agent is already QAing the feature, why not record it and show it to you?**

https://github.com/user-attachments/assets/c829b76c-91f7-49b1-a7a0-4c213f7fc297

- **Cross-platform UI QA workflow** — Works across iOS, Android, Web, React Native, and Flutter.
- **Records every scenario and edge case** — Captures short video clips across user flows, modified code paths, and UI edge cases to catch visual bugs and regressions before merge.
- **Simulates hard-to-reproduce states** — Pairs with local backends, proxies, or route interception to test slow networks, timeouts, partial failures, and server errors.
- **Auto-fixes findings** — Iterates on UI bugs it detects and re-records until scenarios pass.
- **Flags issues when a human is needed** — Links every finding directly to the failing recording so you can inspect and decide.
- **Shareable reports anywhere** — Embed inline videos in GitHub PR descriptions, or publish a self-contained HTML report to Claude Artifacts, Cursor Canvas, or your own host.

When a feature is large and has plenty of use cases and edge cases, it is much easier to watch a handful of short recordings than to manually QA every scenario yourself.

`ui-qa` is an open [Agent Skill](https://agentskills.io) for running recorded, end-to-end UI QA passes on any platform (**iOS**, **Android**, **Web**, **React Native**, **Flutter**). Instead of handing you a text summary claiming *"tested and looks good"*, the agent:

1. Plans concrete scenarios and edge cases before touching the app.
2. Drives your running app on a simulator, emulator, device, or browser.
3. Records one short, 1.5× constant-frame-rate H.264 video per scenario (preserving audio at 1× when audio/video matters).
4. Verifies every expected outcome against the UI/accessibility tree, visual screenshots, logs, or API.
5. Builds verifiable evidence where every bug links directly to the recording that shows it failing:
   - **Interactive HTML report** (`report/index.html` + hashed `report/videos/`) for big feature passes — open locally or publish via Claude Artifacts / Cursor Canvas.
   - **GitHub PR description Markdown report** (`build_pr_report.py` + `gh pr create --attach` / `gh pr edit --attach`) for bug fixes and PR showcases, with inline video players and `#<number>` autolink protection.

Pair it with a local backend or fault-injection proxy (`references/faking-states.md`) to record edge states that staging rarely produces on demand (timeouts, partial failures, HTTP 500s, slow networks, empty states).

## Before & After

![Frontend QA Agent Loop: Before and After](assets/before-after.png)

## Average Costs

![UI QA Skill Average Costs](assets/average-costs.png)

## Install

Using the [skills.sh CLI](https://skills.sh) (works with Cursor, Claude Code, Codex, and other Agent Skills compatible tools):

```bash
npx skills add nuno-vieira/ui-qa-skill
```

To target a specific agent or install globally:

```bash
npx skills add nuno-vieira/ui-qa-skill --skill ui-qa -g
```

Or clone and symlink manually:

```bash
git clone https://github.com/nuno-vieira/ui-qa-skill.git
ln -s "$PWD/ui-qa-skill/skills/ui-qa" ~/.cursor/skills/ui-qa   # Cursor
ln -s "$PWD/ui-qa-skill/skills/ui-qa" ~/.claude/skills/ui-qa   # Claude Code
```

## Prerequisites

- `bash`, `python3` (standard library only), and `ffmpeg`
- Target platform toolchain:
  - **iOS:** Xcode (`xcodebuild`, `xcrun simctl`) + a simulator driver (e.g. `axe`, `idb`, or XCUITest)
  - **Android:** Android SDK (`adb`, Gradle, optional `scrcpy`)
  - **Web:** Node + Playwright
- **Optional (PR delivery):** GitHub CLI (`gh >= 2.103.0` for `--attach`)

## Usage

Ask your agent:

- **Feature QA (HTML report):**
  > "Run a `ui-qa` pass on this PR in the sample app, including dark mode, large text, and error states."
- **Bug QA (embedded in PR description):**
  > "Run `ui-qa` on this bug fix and attach the recorded QA report to PR #42."
- **Full regression:**
  > "Run a full `ui-qa` regression against the diff since the last release."

## Supported Platforms

| Platform | Reference |
| --- | --- |
| iOS (Simulator) | [`skills/ui-qa/references/platforms/ios.md`](skills/ui-qa/references/platforms/ios.md) |
| Android (Emulator / Device) | [`skills/ui-qa/references/platforms/android.md`](skills/ui-qa/references/platforms/android.md) |
| Web (Playwright) | [`skills/ui-qa/references/platforms/web.md`](skills/ui-qa/references/platforms/web.md) |
| React Native & Flutter | [`skills/ui-qa/references/platforms/cross-platform.md`](skills/ui-qa/references/platforms/cross-platform.md) |

## Repository Structure

```text
skills/ui-qa/
├── SKILL.md                               # Core workflow & verification contract
├── assets/
│   ├── report.html                        # Self-contained light/dark HTML report viewer
│   └── scenarios.example.json             # Valid example scenarios specification
├── references/
│   ├── delivery.md                        # Publishing HTML reports & GitHub PR uploads
│   ├── regression-and-edge-cases.md       # Regression sources & UI edge-case checklist
│   ├── faking-states.md                   # Faking backend/network states for QA
│   └── platforms/
│       ├── ios.md                         # iOS Simulator guide
│       ├── android.md                     # Android emulator/device guide
│       ├── web.md                         # Browser / Playwright guide
│       └── cross-platform.md              # React Native & Flutter notes
└── scripts/
    ├── rec.sh                             # Screen recorder for iOS & Android
    ├── encode.sh                          # 1.5x CFR H.264 encoder (+ --audio)
    ├── build_report.py                    # Strict validator & HTML report generator
    └── build_pr_report.py                 # GitHub PR description Markdown report generator
```

## License

[MIT](LICENSE)
