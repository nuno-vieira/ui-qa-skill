# Frontend QA in the Agentic Era

*“Trust, but verify.” Why your coding agent should video-record every UI scenario and edge case it tests.*

![Frontend QA in the Agentic Era banner](./01-banner.png)

Over the last year, AI coding agents have improved so much that many of us barely write code by hand anymore. We’ve moved from vibe coding to software factories with barely any humans in the loop.

Yet in any real, large-scale codebase, it is hard to argue that humans don’t need to review PRs or manually QA new features and bug fixes. The promise is that as long as you build good verifications that a feature works as intended or a bug is fixed, you should be good to go with no human required. We already know how that can be a bad idea: [Todoist’s CEO says AI review missed malicious PRs](https://ackuity.ai/rogue-pixel/todoist-ai-reviewer).

Security is an extreme case, but you run into the same verification gap in everyday product work — especially on the frontend.

For some codebases, adding reliable verifications is straightforward; in fact, they were probably already in place (unit tests, integration tests, E2E tests). For backend development, these checks can be very accurate because they are mostly text-based, which is a piece of cake for AI agents. For UI, it is a bit different. Sure, we have E2E UI tests and snapshot tests, and agents use those too, but they only verify that the end goal is achieved. Were there any UI glitches? Did scrolling feel smooth? Did an unrelated component break?

## The manual QA bottleneck

Right now, most frontend engineers’ workflows look like this:

1. Dev asks the agent to implement a new feature, or an agent picks up a new task automatically.
2. Agent implements the feature, runs it on a simulator or browser to confirm it works, adds tests, and opens a pull request.
3. Dev manually QAs the feature themselves and spots that scrolling does not feel right and that it also broke a component from another feature.
4. Dev tells the agent what they saw and asks it to fix it, and “make no mistakes.”
5. Repeat.

![Before and after comparison of the Frontend QA Agent Loop](./02-before-after.png)
*Moving recording and verification inside the agent loop lets the agent catch and fix regressions on its own — leaving the developer to review short clips once and merge.*

## If the agent already QAs it, make it record itself

If the agent is already QAing the feature, why not record it and show it to you? There’s no need for the developer to QA every scenario again. When a feature is big enough and has many use cases and edge cases, it is much easier to just watch a handful of videos than to test everything yourself. Of course, at the end, once the whole feature is done and you are happy with the videos, you should still test it yourself (or do you really?), but there is no need to manually QA every single scenario. It’s also much easier to communicate with the AI agent when you are not happy with how something works, since it can also just “watch” the video instead of testing it all over again.

![Demo walkthrough of the UI QA workflow](./03-demo-medium.gif)

*(Full HD video: [`03-demo.mp4`](./03-demo.mp4))*

## Testing edge cases nobody wants to reproduce by hand

If you’ve worked with great manual QA engineers in the past, you know they always find a way to break things and think of edge cases nobody else considered. AI agents are getting pretty good at that too, since they can analyze every branch in the codebase. Pair that with a local server and you can simulate states that are painful to reproduce on staging: errors, edge cases, slow networks, and empty states.

This way of working has been a game changer when building complex new features with lots of scenarios and edge cases for the SDK teams at [@getstream_io](https://x.com/getstream_io).

## Two ways we share the results

I’ve open-sourced a similar skill to what we use at Stream here: [github.com/nuno-vieira/ui-qa-skill](https://github.com/nuno-vieira/ui-qa-skill) — feel free to use it and adapt it to your needs. What really matters is the concept. For larger features, we publish the QA reports to Claude Artifacts so engineers and designers can comment directly on the scenarios and videos — letting designers review real interactions and edge cases before merge without ever having to check out a branch or build the app.

![HTML QA Report Overview](./04-report-overview.png)
*For larger features, a single self-contained HTML report surfaces findings at the top and summarizes every scenario pass/fail at a glance.*

![Scenario Drill-Down Modal](./05-report-modal.png)
*Clicking any scenario opens its checks alongside the 1.5× screen recording so engineers and designers can review real interactions without checking out the branch.*

For smaller features, putting the scenarios and videos straight into the GitHub PR description is enough; you can see an example in the “Showcase” section of this PR: [#1739](https://github.com/GetStream/stream-chat-swiftui/pull/1739).

![GitHub PR #1739 Showcase section](./06-pr-example.png)
*For smaller PRs, collapsible scenario checklists and inline clips live directly inside the GitHub PR description (stream-chat-swiftui#1739).*

## What does a full QA pass actually cost?

The first concern most teams have is speed, video bloat, and token spend. In practice, a full 6–7 scenario pass takes about 7 minutes, encodes to roughly 200 KB per clip, and costs around $0.37–$0.52.

![UI QA Skill Average Costs](./07-benchmarks.png)
*Measured across 59 recorded scenarios (H.264 Main, 540px, 30 fps) — well under GitHub’s per-clip upload limit even for 30-scenario suites.*

> As the old saying goes: “Trust, but verify.”

---

**Try the open-source UI QA skill:** [github.com/nuno-vieira/ui-qa-skill](https://github.com/nuno-vieira/ui-qa-skill)

```bash
npx skills add nuno-vieira/ui-qa-skill
```
