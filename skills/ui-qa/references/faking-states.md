# Faking backend and network states for QA

Real staging and production backends rarely produce specific error or edge
states on demand: a single timed-out section inside a 200 response, a failing
second page of pagination, a 6-second response for checking loading skeletons,
a dropped socket mid-request, or a 429 rate limit.

Pairing `ui-qa` with a **local backend** and/or a **local fault-injection
proxy** lets the agent record and prove every error, empty, loading, and retry
UI state deterministically.

## How to wire it up

Pick whichever fits your stack:

- **Web (Playwright):** intercept requests directly with `page.route(...)` (for
  delays, 500s, partial JSON edits, or `route.abort()`), or point the dev
  server at a local proxy.
- **Mobile (iOS Simulator / Android Emulator):** point a Debug build at a local
  HTTP proxy (e.g. a small script, `mitmproxy`, or Charles/Proxyman) running on
  `127.0.0.1` (iOS Simulator shares loopback; Android Emulator reaches host
  loopback via `10.0.2.2` or `adb reverse tcp:<port> tcp:<port>`), backed by a
  local server or staging upstream.

## Recommended fault capabilities

A minimal local proxy or route interceptor only needs five primitives to cover
almost every UI edge case:

| Capability | UI state it lets you verify |
| --- | --- |
| **Delay (`delay_ms`)** | Loading skeletons, spinners, cancelling in-flight requests by typing or navigating away |
| **Drop connection** | Offline/network error banners, retry buttons, preserving unsent user input |
| **Synthetic error response (`status` + JSON body)** | 500 server error, 400/422 validation errors, 401 session expiry, 429 rate-limit UX |
| **Partial response mutation** | One widget/section errors while sibling sections render real data; empty results; removing a `next` cursor |
| **One-shot count (`times: 1`)** | "Fail once, tap Retry, verify recovery on the second request" in a single recording |

## Rules for faked scenarios

1. **Ask or confirm first** when faking states rather than hitting the real
   backend, unless the QA plan explicitly calls for error/edge-state coverage.
2. **Match narrowly** (specific HTTP method, path, and request body/query) so
   unrelated requests in the app stay real.
3. **Tag every faked scenario** with `"faked": true` in `scenarios.json`. The
   report builder automatically badges the card so reviewers never mistake a
   faked state for real backend behaviour.
4. **Log every fault that fires** and cite that log line (plus the subsequent
   un-faked request line on retry) in the scenario's `checks`.
5. **Reset all fault rules** as soon as the scenario finishes so leftover rules
   don't poison later scenarios or the developer's next session.
