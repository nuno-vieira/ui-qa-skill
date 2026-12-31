# React Native and Flutter

These apps run on iOS and Android, so driving, recording, verification, and
device variants come from [ios.md](ios.md) and [android.md](android.md). This
file covers what is specific to cross-platform frameworks.

## Build and run

- **React Native:** install dependencies with the repo's package manager, run
  `pod install` inside `ios/` for iOS, then `npx react-native run-ios --udid <udid>`
  or `run-android --deviceId <serial>` (for Expo: `npx expo run:ios` /
  `run:android`). Keep Metro running in its own process and stop it cleanly
  when finished.
- **Flutter:** run `flutter devices`, then `flutter run -d <device id>`, or
  build manually via `flutter build ios --simulator` / `flutter build apk --debug`.
- Verify the sample app resolves the local package (`workspace:`, path
  dependency, or `dependency_overrides`) rather than a published release.

## Which platforms to cover

- Run the full scenario list on one primary platform, and run scenarios whose
  behaviour diverges by OS (keyboard handling, back navigation, permissions,
  notifications, native modules, media/file pickers, audio/video) on **both**
  iOS and Android.
- Name the platform in each scenario's `area`, or split ids as `s05-ios` and
  `s05-android`.

## Gotchas

- Record on a fresh build, not after a hot reload or hot restart: leftover
  state from reload can mask or cause bugs.
- Debug builds are slower than release builds — only judge frame rate or
  performance on a release/profile build, and note which build was tested.
- Development overlays (React Native red/yellow boxes, Flutter debug error
  screens) are findings when triggered, not noise to dismiss.
- Flutter renders its own widget tree: the OS accessibility tree only exposes
  what `Semantics` widgets declare. Missing labels there are an accessibility
  finding.
- React Native text scaling follows system font size unless `allowFontScaling`
  is disabled; test the largest system text size on both iOS and Android.
