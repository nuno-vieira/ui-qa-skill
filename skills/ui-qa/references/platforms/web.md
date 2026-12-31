# Web (browser)

## Tools

Node and the repo's package manager, Playwright (`npx playwright`), `ffmpeg`.
Use the host's browser tool to explore, and Playwright to record: one browser
context per scenario produces one clean video per scenario.

## Build and run

- Start the app with its dev script (`npm run dev`, `pnpm dev`, `yarn start`,
  …) and note the local URL.
- If testing a UI library inside a sample app, verify the local workspace
  package is linked rather than a published version.
- Sign in with test credentials from the project's example config or local
  seeded backend.

## Drive and record

Run each scenario in its own Playwright context with video recording enabled:

```js
const context = await browser.newContext({
  viewport: { width: 1280, height: 800 },
  recordVideo: {
    dir: `${QA}/raw/s05-filter-empty`,
    size: { width: 1280, height: 800 },
  },
});
const page = await context.newPage();
// ... scenario steps ...
await context.close(); // video is flushed when context closes
```

- Pass the resulting `.webm` file to `scripts/encode.sh` with a wider width for
  desktop viewports (e.g. `1.5 0 960`).
- Prefer semantic locators (`getByRole`, `getByLabel`, `getByText`) over raw
  CSS selectors — they double as accessibility checks.
- Wait on visible UI assertions (`expect(locator).toBeVisible()`), not fixed
  sleeps. Pause briefly on the initial and final screens so they read clearly
  in the recording.
- `scripts/rec.sh` is for mobile simulators/emulators and is not used for web.

## Check

- **UI:** Playwright locators, accessibility snapshots, and `page.evaluate` for
  computed layout checks.
- **Console:** listen to `page.on('console')` and `page.on('pageerror')`; record
  only `error`/`warning` messages (or write full output to `$QA/console.log`)
  so dev-server noise stays out of context. Log unexpected errors as findings
  or notes even if the UI looks intact.
- **Network:** `page.on('response')` or `page.waitForResponse` to verify API
  requests and status codes; use `page.route` for faked error/slow states.
- **Accessibility:** run `@axe-core/playwright` on new or heavily changed views.

## Variants

| Variant | How to set it |
| --- | --- |
| Browsers | Chromium, Firefox, and WebKit projects in Playwright |
| Viewports | `375×812` (mobile), `768×1024` (tablet), `1280×800`, `1920×1080` |
| Dark mode | `colorScheme: 'dark'` on the browser context |
| Reduced motion | `reducedMotion: 'reduce'` |
| Locale & RTL | `locale: 'ar'` and `dir="rtl"` / app language toggle |
| Offline | `context.setOffline(true)` |
| Slow network | CDP `Network.emulateNetworkConditions` (Chromium) or delayed `page.route` |
| Zoom & text size | 200% browser zoom or enlarged root font size |

## Web edge cases

- Hard reload mid-flow and browser Back/Forward navigation: URL and UI state
  stay in sync.
- Two tabs signed in as the same user: mutations sync across tabs.
- Hidden tab (`visibilitychange`): reconnects and refreshes cleanly when
  returning to focus.
- Keyboard-only navigation: every interactive element reachable via `Tab`,
  visible focus ring, `Escape` closes modals and restores focus to trigger.
- Paste of rich text and very long strings, emoji, and IME composition input.
- Resizing across responsive breakpoints without losing form or scroll state.
- Expired or revoked session mid-flow.

## Leave behind

Stop any dev server you started (by pid/task id), close the browser, and list
any test data created.
