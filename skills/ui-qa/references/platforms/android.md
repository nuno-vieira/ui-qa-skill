# Android (emulator or device)

## Tools

Android SDK platform tools (`adb`) and emulator, Gradle (`./gradlew`),
`ffmpeg`. To drive the app, use the host's Android/mobile tool if available,
otherwise `adb shell input`, Maestro, Espresso, or UI Automator. `scrcpy` is
optional for longer clips or audio capture.

## Build and launch

```bash
emulator -list-avds; emulator -avd <name> &     # or connect a device
adb devices                                      # note the serial
QA=${QA:-/tmp/qa}; mkdir -p "$QA"
./gradlew :<app-module>:installDebug > "$QA/build.log" 2>&1 \
  || { tail -n 80 "$QA/build.log"; exit 1; }
adb -s <serial> shell monkey -p <package> -c android.intent.category.LAUNCHER 1
```

- Find the app module and `applicationId` in `settings.gradle(.kts)` and the
  module's `build.gradle(.kts)`.
- If the app depends on a local library module, verify Gradle built the local
  module rather than a published artifact.
- With multiple devices attached, pass `-s <serial>` to every `adb` command
  (or export `ANDROID_SERIAL`).

## Drive

- Dump the UI tree before tapping: `adb exec-out uiautomator dump /dev/tty`
  returns every node's text, resource id, content description, and bounds.
  Strip empty layout wrapper containers so large screens don't flood context
  (keeping every node with text, content-desc, or resource-id):

  ```bash
  adb exec-out uiautomator dump /dev/tty | python3 -c '
  import re, sys, xml.etree.ElementTree as ET
  m = re.search(r"<hierarchy.*</hierarchy>", sys.stdin.read(), re.S)
  for n in ET.fromstring(m.group(0)).iter("node"):
      t, d, r = n.get("text",""), n.get("content-desc",""), n.get("resource-id","")
      if t or d or r:
          b, c, rid = n.get("bounds",""), n.get("clickable",""), r.split("/")[-1]
          print(f"{b} id={rid} text={t!r} desc={d!r} click={c}")
  '
  ```

  Tap the center of a node's bounds with `adb shell input tap <x> <y>`. Take a
  screenshot (`adb exec-out screencap -p > shot.png`) to visually verify final
  states, theme contrast, and layout.
- Type with `adb shell input text "hello%sworld"` (`%s` is space) after
  confirming focus.
- Back: `adb shell input keyevent KEYCODE_BACK` (test system back gesture as
  well as in-app back buttons).
- Deep links: `adb shell am start -a android.intent.action.VIEW -d "<url>" <package>`.
- Permissions: `adb shell pm grant <package> android.permission.<NAME>`;
  `pm revoke` or `pm reset-permissions` to test prompts. Android 13+ requires
  `POST_NOTIFICATIONS`.
- Screenshots: `adb exec-out screencap -p > shot.png`.

## Record

`scripts/rec.sh` with `QA_PLATFORM=android` runs `adb shell screenrecord` on
the device, stops it cleanly, pulls `$QA/raw/<name>.mp4`, and removes the
temporary file from the device. `screenrecord` auto-stops after 3 minutes on
most Android versions: split longer scenarios or use
`scrcpy --no-window --record=$QA/raw/<name>.mp4`. Always run recordings through
`scripts/encode.sh` for constant frame rate. `adb shell screenrecord` does not
capture audio; for scenarios where audio matters (voice memos, calls, video
player), record with `scrcpy` (captures device audio on Android 11+) and pass
`--audio` to `scripts/encode.sh`.

## Check

- **UI:** `uiautomator` dump (text, content descriptions, bounds).
- **Logs:** `adb logcat -d -t 200 --pid=$(adb shell pidof -s <package>)` (or
  redirect full output to `$QA/logcat.log` and grep); crashes appear as
  `FATAL EXCEPTION` in `adb logcat -d -b crash`.
- **Backend:** verify writes via the app's API or local server logs.

## Variants

| Variant | How to set it | Reset |
| --- | --- | --- |
| Dark mode | `adb shell cmd uimode night yes` | `night no` |
| Font size | `adb shell settings put system font_scale 2.0` (Android 14+ allows 2.0; older 1.3) | `font_scale 1.0` |
| Display size | `adb shell wm density <dpi>` | `wm density reset` |
| Right to left | `adb shell settings put global debug.force_rtl 1`, then restart app | `debug.force_rtl 0` |
| Rotation | `adb shell settings put system accelerometer_rotation 0` and `settings put system user_rotation 1` | `user_rotation 0`, `accelerometer_rotation 1` |
| Offline | `adb shell svc wifi disable` and `svc data disable` | `enable` |
| Slow network (emulator) | `adb emu network speed gsm`, `adb emu network delay gprs` | `speed full`, `delay none` |

Devices: small phone, large phone, tablet/foldable when supported, and lowest
supported API level.

## Android edge cases

- Configuration changes (rotation, dark mode, font scale, split-screen resize)
  recreate the Activity: state, scroll position, and typed input must survive.
- Process death: background the app, `adb shell am kill <package>`, reopen from
  Recents and verify restoration.
- System back and predictive back from every screen, dialog, and bottom sheet.
- Keyboard (`adjustResize`) and Android 15+ edge-to-edge system bar insets.
- TalkBack content descriptions and focus order; 48 dp minimum touch targets.
- Notification deep-linking, including from a killed app state.

## Leave behind

Reset every device setting changed (night mode, font scale, density, RTL,
rotation, network) and report which test account is signed in on which device.
