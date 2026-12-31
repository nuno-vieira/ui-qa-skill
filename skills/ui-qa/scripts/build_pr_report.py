#!/usr/bin/env python3
"""Builds a GitHub PR description Markdown QA report snippet from scenarios.json.

    build_pr_report.py <scenarios.json> <out.md> [options]

The Markdown snippet mirrors report/index.html: pass/fail/partial summary,
findings sorted by severity, and collapsible <details> scenario blocks with
checks and standalone video references (`![](videos/...)`) ready to embed inside
a PR description (for example under `### Showcase`) and upload with
`gh pr create` or `gh pr edit` (`--body-file ... --attach ...`).
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_report  # noqa: E402

MAX_BODY_CHARS_WARN = 65000
MAX_VIDEO_BYTES_WARN = 100 * 1024 * 1024
SEVERITY_ORDER = {"major": 0, "minor": 1, "note": 2}
STATUS_EMOJI = {"pass": "🟢", "partial": "🟡", "fail": "🔴"}
GITHUB_AUTOLINK_RE = re.compile(r"(?<![\w/`])(?<!\]\()#(\d+)\b(?!\]\()")


def sanitize_github_text(text):
    """Strip bare `#<number>` tokens so GitHub does not auto-link unrelated issues/PRs."""
    return GITHUB_AUTOLINK_RE.sub(r"\1", text)


def md_inline(value):
    text = str(value or "").replace("\r\n", "\n").replace("\n", " ").strip()
    return sanitize_github_text(text)


def format_meta_line(app, branch, device, speed=None):
    parts = []
    if app:
        parts.append(f"**App:** {md_inline(app)}")
    if branch:
        parts.append(f"**Branch:** `{md_inline(branch)}`")
    if device:
        parts.append(f"**Device:** {md_inline(device)}")
    if speed is not None:
        parts.append(f"**Recordings:** {speed:g}x")
    return " · ".join(parts)


def render_scenario_details(scenario, report_speed, video_rel_path, audio):
    num = build_report.number(scenario)
    status_emoji = STATUS_EMOJI[scenario["status"]]
    own_speed = scenario.get("speed", report_speed)
    meta_bits = []
    if scenario.get("area"):
        meta_bits.append(md_inline(scenario["area"]))
    if scenario.get("faked"):
        meta_bits.append("Faked")
    if own_speed != report_speed:
        meta_bits.append(f"{own_speed:g}x")
    if audio:
        meta_bits.append("Audio")

    summary = f"{status_emoji} {num}. {md_inline(scenario['name'])}"
    if meta_bits:
        summary = f"{summary} — {' · '.join(meta_bits)}"
    lines = [
        "<details>",
        f"<summary>{summary}</summary>",
        "",
        f"**Result:** {md_inline(scenario['result'])}",
        "",
    ]
    checks = scenario.get("checks", [])
    if checks:
        for c in checks:
            mark = "✓" if c["ok"] else "✗"
            lines.append(f"- {mark} **{md_inline(c['expect'])}** — {md_inline(c['seen'])}")
        lines.append("")
    # Standalone paragraph required by `gh pr create --attach` to render an inline video player.
    lines.extend([
        f"![]({video_rel_path})",
        "",
        "</details>",
    ])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Build GitHub PR description Markdown QA report")
    parser.add_argument("scenarios", help="Path to scenarios.json")
    parser.add_argument("output", help="Output Markdown path")
    parser.add_argument("--app", default="", help="App or scheme tested")
    parser.add_argument("--branch", default="", help="PR head branch name")
    parser.add_argument("--device", default="", help="Simulator, emulator, or browser tested")
    parser.add_argument("--videos-prefix", default="videos", help="Path prefix used inside ![](...) video embeds")
    args = parser.parse_args()

    spec = Path(args.scenarios).resolve()
    out_path = Path(args.output).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    data = build_report.load_spec(spec)
    videos_dir = spec.parent / "videos"
    errors = build_report.validate(data, videos_dir)
    if errors:
        sys.exit("PR report not built:\n  - " + "\n  - ".join(errors))

    scenarios = data["scenarios"]
    findings = data.get("findings", [])
    speed = data.get("speed", 1.5)
    unique_speeds = {s.get("speed", speed) for s in scenarios}
    report_speed = next(iter(unique_speeds)) if len(unique_speeds) == 1 else speed
    by_id = {s["id"]: s for s in scenarios}

    counts = {k: 0 for k in build_report.STATUSES}
    for s in scenarios:
        counts[s["status"]] += 1

    summary_bits = [
        f"{STATUS_EMOJI[k]} {counts[k]} {build_report.STATUSES[k].lower()}"
        for k in ("pass", "partial", "fail")
        if counts[k] or k == "pass"
    ]
    if findings:
        summary_bits.append(f"{len(findings)} finding{'' if len(findings) == 1 else 's'}")

    title = data.get("title", "QA Report")
    lines = [
        f"**QA Report — {md_inline(title)}**",
        "",
        f"**Summary:** {' · '.join(summary_bits)}",
    ]
    meta = format_meta_line(args.app, args.branch, args.device, report_speed if scenarios else None)
    if meta:
        lines.append(meta)
    links = data.get("links", [])
    if links:
        link_md = " · ".join(f"[{md_inline(l['label'])}]({l['url']})" for l in links)
        lines.append(f"**Design:** {link_md}")
    lines.extend(["", "#### Findings", ""])

    if findings:
        sorted_findings = sorted(findings, key=lambda f: SEVERITY_ORDER.get(f["severity"], 99))
        for f in sorted_findings:
            sev = build_report.SEVERITIES[f["severity"]]
            refs = ", ".join(
                f"{build_report.number(by_id[sid])}. {md_inline(by_id[sid]['name'])}"
                for sid in f["scenarios"]
            )
            lines.append(f"- **[{sev}] {md_inline(f['title'])}** — *Fails in: {refs}*")
            if f.get("details"):
                lines.append(f"  {md_inline(f['details'])}")
    else:
        lines.append("No findings.")

    lines.extend(["", "#### Scenarios"])

    prefix = args.videos_prefix.rstrip("/")
    scenario_blocks = []
    for s in scenarios:
        video_file = videos_dir / s["video"]
        if video_file.stat().st_size > MAX_VIDEO_BYTES_WARN:
            print(f"warning: {video_file.name} exceeds 100 MiB GitHub attachment limit", file=sys.stderr)
        audio = build_report.has_audio(video_file)
        video_rel = f"{prefix}/{s['video']}" if prefix else s["video"]
        scenario_blocks.append(render_scenario_details(s, report_speed, video_rel, audio))

    body = "\n\n".join(["\n".join(lines)] + scenario_blocks) + "\n"
    if len(body) > MAX_BODY_CHARS_WARN:
        print(f"warning: PR body snippet is {len(body)} chars (GitHub limit ~{MAX_BODY_CHARS_WARN})", file=sys.stderr)
    out_path.write_text(body)
    print(f"Built PR description snippet {out_path} ({len(scenarios)} scenarios, {len(findings)} findings)")


if __name__ == "__main__":
    main()
