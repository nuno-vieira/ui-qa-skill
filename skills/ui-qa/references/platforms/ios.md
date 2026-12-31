# iOS (Simulator)

## Tools

`xcodebuild` and `xcrun simctl` (Xcode), `ffmpeg`. To drive the app, use the
host's iOS Simulator tool if it has one, otherwise XCUITest or a CLI such as
`idb` or `axe`.

## Build and launch

```bash
xcrun simctl list devices available            # pick a device
xcrun simctl boot <udid>; open -a Simulator
DD="/tmp/qa-dd-$(basename "$PWD")"             # persistent per-repo DerivedData
QA=${QA:-/tmp/qa}; mkdir -p "$QA"
xcodebuild -project <App>.xcodeproj -scheme <AppScheme> \
  -destination "id=<udid>" -derivedDataPath "$DD" build \
  > "$QA/build.log" 2>&1 || { tail -n 80 "$QA/build.log"; exit 1; }
xcrun simctl install <udid> "$DD/Build/Products/Debug-iphonesimulator/<App>.app"
xcrun simctl launch <udid> <bundle id>
```

- Use `-workspace` when the repo has an `.xcworkspace`. Keeping a persistent
  per-repo DerivedData folder outside Xcode's default keeps the user's own
  builds untouched while avoiding cold rebuilds across QA runs (clean `$DD` if
  a build looks stale). Redirecting `xcodebuild` output to `$QA/build.log`
  keeps compiler noise out of context while preserving the full log on failure.
- If the app depends on a local package, verify the build resolved the local
  checkout rather than a remote pin.
- If another session or the user is using a simulator, boot a separate one and
  pass its UDID to every command.

## Drive

- Prefer the accessibility tree for mid-scenario navigation and coordinate
  lookups, and take a screenshot (downscaled to 540 px wide when saved
  locally, e.g. `sips --resampleWidth 540 shot.png`) to visually verify final
  states, theme contrast, alignment, and images.
- A tap during a push/pop transition or sheet presentation is often dropped.
  Wait for the screen to settle and re-check before repeating.
- Type only into a field confirmed to have focus, and wait for typing to finish
  before submitting.
- Deep links: `xcrun simctl openurl <udid> "<scheme>://…"`.
- Push notifications: `xcrun simctl push <udid> <bundle id> payload.json`.
- Permissions: `xcrun simctl privacy <udid> grant photos <bundle id>` (also
  `camera`, `microphone`, `location`, `contacts`); `reset all` to test the
  first-run prompt.

## Record

`scripts/rec.sh` with `QA_PLATFORM=ios` wraps
`xcrun simctl io <udid> recordVideo --codec=h264` and writes
`$QA/raw/<name>.mov`. Without a UDID it records the single booted simulator.
Simulator recordings use a variable frame rate, so always run them through
`scripts/encode.sh`. Because the simulator only writes frames when pixels
change, stop recording briefly after the final state has settled (or add a
small trailing interaction and trim). `simctl io recordVideo` does not capture
audio; for scenarios where audio matters (voice memos, calls, video player),
record with system audio capture and pass `--audio` to `scripts/encode.sh`.

## Check

- **UI:** the accessibility tree (labels, identifiers, traits, frames) is the
  most reliable check of text and layout; frames show wrapping and truncation.
- **Logs:** redirect `xcrun simctl spawn <udid> log stream --style compact --level debug --predicate 'process == "<App>"' > "$QA/app.log" 2>&1 & LOG_PID=$!`, grep `$QA/app.log` for errors or expected events, and stop it with `kill "$LOG_PID"` when done (or use `log show --last 2m` for one-shot checks).
- **Performance:** `top -l 1 -pid <pid>` for lingering CPU after an animation
  or dismissed screen.
- **Backend:** verify writes via the app's API or local server logs.

## Variants

| Variant | How to set it | Reset |
| --- | --- | --- |
| Dark mode | `xcrun simctl ui <udid> appearance dark` | `appearance light` |
| Text size | `xcrun simctl ui <udid> content_size accessibility-extra-extra-extra-large` (also `extra-extra-extra-large`, `large`) | `content_size large` |
| Right to left | `xcrun simctl launch <udid> <bundle id> -AppleLanguages "(ar)" -AppleLocale ar` | launch without the arguments |
| Increased contrast, reduce motion, bold text | Settings › Accessibility in the simulator | turn back off |
| Clean status bar | `xcrun simctl status_bar <udid> override --time 9:41` | `status_bar <udid> clear` |
| Slow or offline network | Network Link Conditioner on macOS (applies to simulator) or a local proxy | turn back off |

Devices: smallest supported iPhone, a Pro Max size, and an iPad in portrait,
landscape, and Split View (1/3 and 1/2 width) when iPad is supported.

## iOS edge cases

- Dynamic Type at accessibility sizes (`extra-extra-extra-large` and
  `accessibility-*` often take different layout branches): rows grow, key text
  isn't clipped, buttons remain reachable.
- VoiceOver labels and focus order on new controls; 44 pt minimum hit targets.
- iPad size-class transitions mid-flow (rotate, resize Split View) keep state.
- Swipe-to-dismiss sheets and interactive back-swipe gestures in addition to
  buttons.
- Keyboard: return key action, dismissal on scroll, content not obscured.
- Background/foreground mid-request and cold relaunch
  (`xcrun simctl terminate <udid> <bundle id>`) for persistence.
- Safe areas: home indicator and Dynamic Island clearance.

## Leave behind

Reset appearance and text size, clear status bar overrides, and report which
test account is signed in on which simulator.
