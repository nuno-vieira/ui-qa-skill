#!/usr/bin/env python3
"""Builds the QA report: summary ring, findings linked to scenarios, and a card
per scenario opening its screen recording and checks.

    build_report.py <scenarios.json> <report_dir>

Videos are read from a `videos/` folder beside scenarios.json and copied into
<report_dir>/videos/ with a content hash in their names so re-encoded clips
never play from a stale cache. The build fails when any contract rule is broken:
a scenario without a video, a finding without a scenario, an unknown scenario
id, a failed scenario that no finding points to, a passed scenario with a
failed check, a failed/partial scenario with no failed check, or scenarios out
of numeric order.
"""
import hashlib
import html
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

STATUSES = {"pass": "Pass", "fail": "Fail", "partial": "Partial"}
SEVERITIES = {"major": "Major", "minor": "Minor", "note": "Note"}


def esc(value):
    return html.escape(str(value), quote=True)


def probe_video(path):
    out = subprocess.run(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration:stream=codec_type,width,height",
            "-of", "json",
            str(path),
        ],
        capture_output=True, text=True, check=True,
    ).stdout
    info = json.loads(out)
    streams = info.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    if not video or "width" not in video or "height" not in video:
        raise ValueError(f"{path}: no video stream found")
    width, height = int(video["width"]), int(video["height"])
    seconds = round(float(info["format"]["duration"]))
    length = f"{seconds // 60}:{seconds % 60:02d}"
    audio = any(s.get("codec_type") == "audio" for s in streams)
    return width, height, length, audio


def has_audio(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return bool(out)


def number(scenario):
    if "number" in scenario:
        return str(scenario["number"])
    match = re.search(r"\d+", scenario.get("id", ""))
    return str(int(match.group())) if match else scenario.get("id", "")


def load_spec(spec_path):
    data = json.loads(spec_path.read_text())
    scenarios_dir = data.get("scenarios_dir")
    if scenarios_dir:
        if data.get("scenarios"):
            sys.exit("Report not built:\n  - scenarios_dir cannot be combined with inline scenarios")
        folder = (spec_path.parent / scenarios_dir).resolve()
        if not folder.is_dir():
            sys.exit(f"Report not built:\n  - scenarios_dir {folder} not found")
        files = sorted(folder.glob("*.json"))
        if not files:
            sys.exit(f"Report not built:\n  - scenarios_dir {folder} has no .json files")
        loaded = []
        for f in files:
            try:
                item = json.loads(f.read_text())
            except json.JSONDecodeError as exc:
                sys.exit(f"Report not built:\n  - {f.name}: invalid JSON ({exc})")
            if not isinstance(item, dict):
                sys.exit(f"Report not built:\n  - {f.name}: expected a JSON object for one scenario")
            loaded.append((f.name, item))

        def sort_key(pair):
            fname, item = pair
            num = number(item)
            return (0, int(num), fname) if num.isdigit() else (1, 0, fname)

        data["scenarios"] = [item for _, item in sorted(loaded, key=sort_key)]
    return data


def validate(data, videos_dir):
    errors = []
    scenarios = data.get("scenarios", [])
    findings = data.get("findings", [])
    ids = [s.get("id") for s in scenarios]
    if not scenarios:
        errors.append("there are no scenarios")
    if len(ids) != len(set(ids)):
        errors.append("scenario ids must be unique")
    for s in scenarios:
        label = s.get("id", "?")
        for key in ("id", "name", "status", "result", "video"):
            if not s.get(key):
                errors.append(f"scenario {label}: missing {key}")
        if s.get("status") and s["status"] not in STATUSES:
            errors.append(f"scenario {label}: status must be one of {', '.join(STATUSES)}")
        if s.get("video") and not (videos_dir / s["video"]).is_file():
            errors.append(f"scenario {label}: video {videos_dir / s['video']} not found")
        checks = s.get("checks", [])
        for i, c in enumerate(checks, 1):
            for key in ("expect", "seen"):
                if not c.get(key):
                    errors.append(f"scenario {label}: check {i} missing {key}")
            if not isinstance(c.get("ok"), bool):
                errors.append(f"scenario {label}: check {i} needs ok: true or false")
        failed = [c for c in checks if c.get("ok") is False]
        if s.get("status") == "pass" and failed:
            errors.append(f"scenario {label}: passed with a failed check")
        if s.get("status") in ("fail", "partial") and checks and not failed:
            errors.append(f"scenario {label}: {s['status']} but every check passed")
    numbers = [number(s) for s in scenarios]
    if all(n.isdigit() for n in numbers):
        for previous, current, s in zip(numbers, numbers[1:], scenarios[1:]):
            if int(current) < int(previous):
                errors.append(f"scenario {s.get('id')}: scenarios go in order of their number, but {current} comes after {previous}")
    if "not_recorded" in data:
        errors.append("not_recorded: the report lists only recorded scenarios; tell the user what wasn't recorded, and why, in chat")
    if data.get("intro"):
        errors.append("intro: the report has no description; tell the user the app, branch and devices in chat")
    for link in data.get("links", []):
        url = link.get("url", "")
        if not url or not link.get("label"):
            errors.append("links: each link needs a label and a url")
        elif not url.startswith(("https://", "http://")):
            errors.append(f"links: {url} must be an http(s) URL")
    referenced = set()
    for i, f in enumerate(findings, 1):
        label = f.get("title") or f"finding {i}"
        if f.get("severity") not in SEVERITIES:
            errors.append(f"{label}: severity must be one of {', '.join(SEVERITIES)}")
        if not f.get("title"):
            errors.append(f"finding {i}: missing title")
        if not f.get("scenarios"):
            errors.append(f"{label}: must name the scenario that shows it")
        for sid in f.get("scenarios", []):
            if sid not in ids:
                errors.append(f"{label}: unknown scenario {sid}")
            referenced.add(sid)
    for s in scenarios:
        if s.get("status") == "fail" and s.get("id") not in referenced:
            errors.append(f"scenario {s['id']} failed but no finding points to it")
    return errors


def ring(scenarios, findings_for, finding_count):
    """A ring of the scenarios split into passed, with findings and failed, with a labelled count for each."""
    groups = {"passed": 0, "findings": 0, "failed": 0}
    for s in scenarios:
        if s["status"] == "fail":
            groups["failed"] += 1
        elif s["status"] == "partial" or findings_for[s["id"]]:
            groups["findings"] += 1
        else:
            groups["passed"] += 1
    total = len(scenarios)
    labels = {"passed": "Passed", "findings": "With findings", "failed": "Failed"}
    radius, width = 52, 14
    circumference = 2 * math.pi * radius
    parts = [(key, n) for key, n in groups.items() if n]
    gap = 2 if len(parts) > 1 else 0
    offset = 0.0
    arcs = []
    for key, n in parts:
        length = circumference * n / total
        arcs.append(
            f'<circle class="arc {key}" r="{radius}" cx="64" cy="64" stroke-width="{width}" '
            f'stroke-dasharray="{max(length - gap, 0.5):.2f} {circumference:.2f}" stroke-dashoffset="{-offset:.2f}">'
            f'<title>{labels[key]}: {n} of {total}</title></circle>'
        )
        offset += length
    svg = (
        f'<svg class="ring" viewBox="0 0 128 128" role="img" aria-label="{groups["passed"]} of {total} scenarios passed">'
        f'<circle class="track" r="{radius}" cx="64" cy="64" stroke-width="{width}"/>'
        f'<g transform="rotate(-90 64 64)">{"".join(arcs)}</g>'
        f'<text x="64" y="62" class="ring-value">{groups["passed"]}</text>'
        f'<text x="64" y="82" class="ring-label">of {total} passed</text></svg>'
    )
    marks = {"passed": "✓", "findings": "!", "failed": "✗"}
    rows = "".join(
        f'<li><span class="swatch {key}" aria-hidden="true">{marks[key]}</span><span>{labels[key]}</span><b>{n}</b></li>'
        for key, n in groups.items()
    )
    note = f'<p class="ring-note">{finding_count} finding{"" if finding_count == 1 else "s"} in total</p>' if finding_count else ""
    return f'{svg}<div><ul class="legend">{rows}</ul>{note}</div>'


def copy_video(src, dest_dir):
    digest = hashlib.sha256(src.read_bytes()).hexdigest()[:8]
    name = f"{src.stem}-{digest}{src.suffix}"
    shutil.copyfile(src, dest_dir / name)
    return name


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    spec = Path(sys.argv[1]).resolve()
    out = Path(sys.argv[2]).resolve()
    data = load_spec(spec)
    videos_dir = spec.parent / "videos"

    errors = validate(data, videos_dir)
    if errors:
        sys.exit("Report not built:\n  - " + "\n  - ".join(errors))

    if (out / "videos").exists():
        shutil.rmtree(out / "videos")
    (out / "videos").mkdir(parents=True)

    speed = data.get("speed", 1.5)
    scenarios = data["scenarios"]
    findings = data.get("findings", [])
    by_id = {s["id"]: s for s in scenarios}
    findings_for = {s["id"]: [] for s in scenarios}
    for i, f in enumerate(findings, 1):
        for sid in f["scenarios"]:
            findings_for[sid].append(i)

    finding_cards = []
    for i, f in enumerate(findings, 1):
        links = ", ".join(
            f'<a href="#{esc(sid)}">{esc(number(by_id[sid]))}. {esc(by_id[sid]["name"])}</a>'
            for sid in f["scenarios"]
        )
        details = f'<p class="result">{esc(f["details"])}</p>' if f.get("details") else ""
        finding_cards.append(
            f'<div class="card finding" id="f{i}"><span class="chip {esc(f["severity"])}">{SEVERITIES[f["severity"]]}</span>'
            f'<span class="name">{esc(f["title"])}</span>{details}<p class="where">Fails in {links}</p></div>'
        )
    findings_html = (
        f'<div class="grid">{"".join(finding_cards)}</div>' if finding_cards else '<p class="none">No findings.</p>'
    )

    cards = []
    counts = {k: 0 for k in STATUSES}
    for s in scenarios:
        counts[s["status"]] += 1
        video = copy_video(videos_dir / s["video"], out / "videos")
        video_path = out / "videos" / video
        width, height, length, audio = probe_video(video_path)
        own_speed = s.get("speed", speed)
        status = f'<span class="chip {esc(s["status"])}">{STATUSES[s["status"]]}</span>'
        meta = "".join(
            part for part in (
                f'<span>{esc(s["area"])}</span>' if s.get("area") else "",
                '<span class="chip faked" title="Ran against a local backend or proxy faking this state">Faked</span>'
                if s.get("faked") else "",
                f'<span>{length}</span>',
            )
        )
        flags = "".join(
            f'<span class="chip {esc(findings[i - 1]["severity"])}">{esc(findings[i - 1]["title"])}</span>'
            for i in findings_for[s["id"]]
        )
        flags = f'<p class="flags">{flags}</p>' if flags else ""
        checks = "".join(
            f'<li class="{"ok" if c["ok"] else "bad"}"><span class="mark">{"✓" if c["ok"] else "✗"}</span>'
            f'<span><b>{esc(c["expect"])}</b><br><span class="seen">{esc(c["seen"])}</span></span></li>'
            for c in s.get("checks", [])
        )
        audio_attr = ' data-audio="true"' if audio else " muted"
        cards.append(
            f'<a class="card scenario" id="{esc(s["id"])}" href="#{esc(s["id"])}">'
            f'<span class="top"><span class="num">{esc(number(s))}</span>{status}</span>'
            f'<span class="name">{esc(s["name"])}</span><span class="meta">{meta}</span>'
            f'<span class="result">{esc(s["result"])}</span>{flags}</a>'
            f'<template id="sheet-{esc(s["id"])}"><div class="sheet-head"><div>'
            f'<span class="top"><span class="num">{esc(number(s))}</span>{status}</span>'
            f'<span class="name">{esc(s["name"])}</span><span class="result">{esc(s["result"])}</span></div>'
            f'<button class="close" type="button" aria-label="Close">×</button></div>'
            f'<div class="sheet-body{" landscape" if height < width * 1.6 else ""}"><ul class="checks">{checks}</ul>'
            f'<div class="player"><video controls playsinline{audio_attr} width="{width}" height="{height}" src="videos/{esc(video)}"></video>'
            f'<p class="speed">Plays at {own_speed:g}x{" · Audio" if audio else ""}</p></div></div></template>'
        )

    stats_html = ring(scenarios, findings_for, len(findings))
    links = "".join(f'<a href="{esc(l["url"])}" target="_blank" rel="noopener">{esc(l["label"])}</a>' for l in data.get("links", []))
    summary = ", ".join(f"{n} {STATUSES[k].lower()}" for k, n in counts.items() if n)
    template = (Path(__file__).resolve().parent.parent / "assets" / "report.html").read_text()
    page = (
        template.replace("{{TITLE}}", esc(data.get("title", "QA report")))
        .replace("{{LINKS}}", f'<p class="links">{links}</p>' if links else "")
        .replace("{{SUMMARY}}", stats_html)
        .replace("{{FINDINGS}}", findings_html)
        .replace("{{SCENARIOS}}", "\n".join(cards))
    )
    (out / "index.html").write_text(page)
    print(f"Built {out / 'index.html'}: {len(scenarios)} scenarios ({summary}), {len(findings)} findings")


if __name__ == "__main__":
    main()
