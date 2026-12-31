# Full regression and edge cases

Read this while planning. It defines what a full regression covers and gives a
checklist of UI edge cases that happy-path testing routinely misses.

## What a full regression covers

A full regression re-proves the entire feature on the current build, not only
the latest commit. Build the scenario list from these sources and mention in
chat which ones you used:

1. **The spec:** ticket, PRD, QA doc, and designs. Every requirement, copy
   string, and visual state gets at least one check.
2. **The diff since the last QA:** list every modified file and give each one
   at least one scenario that exercises it. Changes in shared code (navigation,
   list rows, shared components, banners/toasts, form inputs) also need a
   scenario in the *other* screens that use them.
3. **Earlier QA reports:** re-run applicable earlier scenarios and give every
   prior finding a scenario proving whether it is fixed on the final build.
4. **Entry points:** every way a user reaches the feature (button, tab, search
   mode, deep link, push notification, split-view / multi-window).
5. **Exits:** every way out, verifying the screen you return to kept its state
   (scroll position, filter/query, selection, tab bar).
6. **Configurations:** default vs customized config, feature flags on/off, and
   overridden themes or custom component slots.
7. **Devices and appearance:** small and large phone screens, tablet or desktop
   breakpoints, light and dark mode, largest system text size, and RTL. Record
   each variant at least once on the screens it affects.

Order scenarios by risk: new code paths and earlier findings first, unchanged
paths last.

## Finding edge cases

Walk through every category for each screen the feature adds or modifies. Note
which categories don't apply instead of silently skipping them.

**Input**
- empty, whitespace only, 1 character, exact max length, 1 past max length
- very long text, a long unbroken word/URL without spaces, multi-line text
- emoji (often multi-byte / multi-code-unit), accented and RTL text, mixed
  case, leading and trailing spaces
- pasted text vs typed text, rapid vs slow typing (debounce), clearing back to
  empty
- special characters a backend or parser may interpret (`*`, `"`, `-`, `@`, `#`, `?`, `&`)

**Data**
- 0 items (empty state), exactly 1 item, exact page size, multiple pages
- duplicate items across pages, items inserted/updated/deleted between pages
- missing optional fields: no title, no avatar/image, no subtitle, deleted or
  deactivated owner, restricted/inaccessible item
- very long names, labels, and descriptions in every row or card

**Backend and network**
- slow responses (loading/skeleton state appears cleanly without flicker)
- full request failure vs partial failure (one section or widget fails while
  others succeed)
- retry after failure, retry while another request is already in flight
- server validation errors (400/422), auth expiry (401), rate limits (429)
- out-of-order responses arriving after the user changed query or navigated
  away (stale response must not overwrite newer state)

**Timing and concurrency**
- acting while loading: tapping an item mid-load, changing filters mid-request,
  paginating while a retry is running
- rapid double taps on submit buttons and rows
- leaving the screen mid-request and immediately returning

**Navigation and lifecycle**
- entering and backing out repeatedly; previous screen keeps its state
- backgrounding and foregrounding mid-flow
- rotation and window/split-screen resizes
- reaching the same destination from two different entry points
- keyboard: initial focus, return key action, dismissal on scroll/navigation,
  content not obscured

**Layout and accessibility**
- largest system/accessibility text size: rows expand, key info isn't clipped,
  actions stay reachable
- dark mode and increased contrast
- screen reader labels, traits, and focus order on new controls; minimum touch
  target sizes (44 pt iOS / 48 dp Android)
- smallest and largest supported viewports

**Persistence and state after action**
- leave and return: verify changes persisted (or reset when expected)
- multi-session / other user view: verify synced state on another client or tab
- full app relaunch / page reload: verify what survives restart

## Making a check prove something

- **State change:** show both the new state and that the previous state is gone
  when both could plausibly appear together.
- **Save and cancel:** cross a screen boundary — leave and return before
  checking what was persisted.
- **Absence:** show the element on screen first, perform the action, then prove
  it is gone (in a scrollable list, scrolled off-screen is not gone: check item
  count, empty state, or end of list).
- **Dynamic data:** assert against data the test controls, and note in the
  result when a check relies on live environment data.
- **Timing-sensitive scenarios:** record twice; disagreement between runs is a
  flakiness finding.
