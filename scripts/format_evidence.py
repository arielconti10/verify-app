"""Prepare a PR body and attachment list from freshly checked managed evidence.

With --pr and --repo, fetch the existing description, merge the evidence section, and with
--publish update the PR. The existing description is never printed: it can contain text
written by other people, so it stays inside this script."""

import argparse
from contextlib import ExitStack
import html
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
import evidence

START = "<!-- verify-app:evidence:start -->"
END = "<!-- verify-app:evidence:end -->"


def text(value):
    evidence.require(isinstance(value, str) and value.strip(), "Labels must be nonempty strings")
    evidence.require(not any(ord(c) < 32 for c in value), "Labels must use one line")
    value = html.escape(value)
    for char in "\\`*_[]|":
        value = value.replace(char, f"&#{ord(char)};")
    return value


def replace_section(body, section):
    counts = body.count(START), body.count(END)
    if counts == (0, 0):
        separator = (
            "" if not body or body.endswith("\n\n") else "\n" if body.endswith("\n") else "\n\n"
        )
        return body + separator + section + "\n"
    evidence.require(counts == (1, 1), "Evidence markers are incomplete or duplicated")
    start, end = body.index(START), body.index(END)
    evidence.require(start < end, "Evidence markers are reversed")
    return body[:start] + section + body[end + len(END) :]


def asset(value, base):
    evidence.require(isinstance(value, str), "Media paths must be strings")
    path = Path(value)
    if not path.is_absolute():
        path = base / path
    # Preserve the filename for the validator's symbolic-link check.
    path = path.parent.resolve() / path.name
    evidence.require(
        not re.search(r"[\s#<>()[\]|]", str(path)),
        "Use media paths without whitespace or #<>()[ ]|",
    )
    evidence.require(path.suffix in (".png", ".mp4"), "Managed evidence supports PNG and MP4")
    return path


def merge_metadata(label, manifest_value, before_value, after_value, validator):
    values = []
    if manifest_value is not None:
        values.append(validator(manifest_value))
    if before_value is not None:
        values.append(validator(before_value))
    if after_value is not None:
        values.append(validator(after_value))
    if not values:
        return None
    evidence.require(
        len(set(values)) == 1,
        f"Conflicting {label} metadata across manifest and captured assets",
    )
    return values[0]


def is_png_file(path):
    if not path.is_file():
        return False
    try:
        with path.open("rb") as source:
            return source.read(8) == b"\x89PNG\r\n\x1a\n"
    except OSError:
        return False


def compare_png_pixels(before, after):
    if not (is_png_file(before) and is_png_file(after)):
        return None
    left = evidence.sample_rgb(before, "screenshot")
    right = evidence.sample_rgb(after, "screenshot")
    if len(left) != evidence.SAMPLE_BYTES or len(right) != evidence.SAMPLE_BYTES:
        return None
    if left == right:
        return {"identical": True, "changed_percent": 0.0}
    pixels = evidence.SAMPLE_SIZE[0] * evidence.SAMPLE_SIZE[1]
    changed = 0
    for i in range(0, evidence.SAMPLE_BYTES, 3):
        if (
            abs(left[i] - right[i]) > 8
            or abs(left[i + 1] - right[i + 1]) > 8
            or abs(left[i + 2] - right[i + 2]) > 8
        ):
            changed += 1
    return {"identical": False, "changed_percent": round(100.0 * changed / pixels, 1)}


def prepare(manifest, base, body, checkout=None):
    pairs = manifest.get("comparisons")
    evidence.require(isinstance(pairs, list) and pairs, "Provide a nonempty comparisons list")
    rows, paths = [], []
    for pair in pairs:
        kind = pair.get("kind")
        evidence.require(
            kind in ("action", "change", "preview"), "Kind must be action, change, or preview"
        )
        before = asset(pair["before"], base) if pair.get("before") else None
        after = asset(pair["after"], base)
        evidence.require((before is None) == (kind == "preview"), "Only preview omits before")
        evidence.require(
            before is None or before.suffix == after.suffix, "Pair media types must match"
        )
        expect_identical = pair.get("expect_identical", False)
        evidence.require(isinstance(expect_identical, bool), "expect_identical must be a boolean")
        evidence.require(
            not (expect_identical and before is None),
            "expect_identical requires both before and after media",
        )
        feature = evidence.check_feature_id(pair["feature"]) if pair.get("feature") is not None else None
        entry = evidence.check_entry_label(pair["entry"]) if pair.get("entry") is not None else None
        title = text(pair["label"])
        left = text(pair["before_label"]) if before else None
        right = text(pair["after_label"])
        rows.append((kind, title, before, after, left, right, expect_identical, feature, entry))
        paths.extend([before, after] if before else [after])
    paths = list(dict.fromkeys(paths))
    evidence.require(len(paths) <= 50, "GitHub accepts at most 50 attachments per command")
    current_dirs = {after.parent for _, _, _, after, *_ in rows} | {
        before.parent for kind, _, before, *_ in rows if before is not None and kind != "change"
    }
    asset_records = {}
    checkouts = {}
    warnings = []
    with ExitStack() as stack:
        for folder in sorted({p.parent for p in paths}):
            lock = stack.enter_context((folder / ".capture.lock").open("a"))
            evidence.fcntl.flock(lock, evidence.fcntl.LOCK_EX | evidence.fcntl.LOCK_NB)
            if checkout is not None and folder in current_dirs:
                result = evidence.validate(folder, checkout=checkout)
            else:
                result = evidence.validate(folder)
            by_name = {item["path"]: item for item in result["assets"]}
            evidence.require(
                all(p.name in by_name for p in paths if p.parent == folder), "Unaccepted media"
            )
            for name_key, item in by_name.items():
                asset_records[(folder, name_key)] = item
            if "checkout" in result:
                checkouts[folder] = result["checkout"]
            for warning in result.get("warnings", []):
                if warning not in warnings:
                    warnings.append(warning)
        lines = [START, "## Verification evidence", ""]
        for kind, title, before, after, left, right, expect_identical, feature, entry in rows:
            before_meta = asset_records[(before.parent, before.name)] if before else {}
            after_meta = asset_records[(after.parent, after.name)]
            if before is not None:
                before_sha = before_meta.get("sha256")
                after_sha = after_meta.get("sha256")
                if before_sha is not None and after_sha is not None:
                    if before_sha == after_sha and not expect_identical:
                        raise ValueError(
                            f"Before and after media are byte-identical ({before.name} and "
                            f"{after.name}); set expect_identical to true if unchanged output "
                            "is expected"
                        )
                    if before_sha != after_sha and expect_identical:
                        raise ValueError(
                            f"Expected identical media, but {before.name} and {after.name} differ"
                        )
                if after.suffix == ".png":
                    diff_stats = compare_png_pixels(before, after)
                    if diff_stats is not None:
                        if diff_stats["identical"] and not expect_identical:
                            raise ValueError(
                                f"Before and after screenshots are visually identical ({before.name} "
                                f"and {after.name}); set expect_identical to true if unchanged output "
                                "is expected"
                            )
                        if diff_stats["changed_percent"] >= 85.0:
                            warnings.append(
                                f"Before and after differ across {diff_stats['changed_percent']}% of "
                                f"the frame ({before.name} vs {after.name}); verify matching route, "
                                "viewport, and scroll position"
                            )
                if kind == "change":
                    b_scroll, a_scroll = before_meta.get("scroll"), after_meta.get("scroll")
                    if (
                        isinstance(b_scroll, list)
                        and isinstance(a_scroll, list)
                        and len(b_scroll) == 2
                        and len(a_scroll) == 2
                        and (abs(b_scroll[0] - a_scroll[0]) > 20 or abs(b_scroll[1] - a_scroll[1]) > 20)
                    ):
                        warnings.append(
                            f"Scroll position differs between {before.name} ({b_scroll}) and "
                            f"{after.name} ({a_scroll})"
                        )
                    b_path, a_path = before_meta.get("pathname"), after_meta.get("pathname")
                    if b_path is not None and a_path is not None and b_path != a_path:
                        warnings.append(
                            f"Page pathname differs between {before.name} ({b_path}) and "
                            f"{after.name} ({a_path})"
                        )
            resolved_feature = merge_metadata(
                "feature",
                feature,
                before_meta.get("feature"),
                after_meta.get("feature"),
                evidence.check_feature_id,
            )
            resolved_entry = merge_metadata(
                "entry",
                entry,
                before_meta.get("entry"),
                after_meta.get("entry"),
                evidence.check_entry_label,
            )
            name = {"action": "User action", "change": "Code change", "preview": "Preview"}[kind]
            lines.extend([f"### {name}: {title}", ""])
            meta_parts = []
            if resolved_feature is not None:
                meta_parts.append(f"Feature: `{text(resolved_feature)}`")
            if resolved_entry is not None:
                meta_parts.append(f"Entry: {text(resolved_entry)}")
            if expect_identical:
                meta_parts.append("Expected identical output verified")
            if meta_parts:
                lines.extend(["; ".join(meta_parts), ""])
            if after.suffix == ".png" and before:
                lines.extend(
                    [
                        f"| Before: {left} | After: {right} |",
                        "| --- | --- |",
                        f"| ![Before: {left}]({before}) | ![After: {right}]({after}) |",
                        "",
                    ]
                )
            else:
                for label, path in ([(left, before)] if before else []) + [(right, after)]:
                    lines.extend([f"**{label}**", "", f"![{label}]({path})", ""])
        unique_checkouts = []
        for info in checkouts.values():
            marker = (info["commit"], info["dirty"])
            if marker not in unique_checkouts:
                unique_checkouts.append(marker)
        if unique_checkouts:
            rendered = ", ".join(
                f"`{commit[:12]}`{' (dirty)' if dirty else ''}"
                for commit, dirty in unique_checkouts
            )
            lines.extend([f"Checkout: {rendered}", ""])
        lines.append(END)
        output = {
            "body": replace_section(body, "\n".join(lines)),
            "attachments": [str(p) for p in paths],
        }
        if checkouts:
            output["checkouts"] = [
                {"commit": commit, "dirty": dirty} for commit, dirty in unique_checkouts
            ]
        if warnings:
            output["warnings"] = warnings
        return output


def outside(body):
    if START in body and END in body:
        return body[: body.index(START)], body[body.index(END) + len(END) :]
    return body, ""


def section(body):
    return body[body.index(START) : body.index(END) + len(END)]


def gh(*args):
    return evidence.subprocess.run(
        ["gh", *args], capture_output=True, text=True, check=False, timeout=600
    )


def fetch(pr, repo):
    result = gh("pr", "view", pr, "--repo", repo, "--json", "body,url")
    evidence.require(result.returncode == 0, f"gh pr view failed: {result.stderr.strip()[:300]}")
    data = json.loads(result.stdout)
    return data["body"], data["url"]


def publish(manifest, base, pr, repo, apply, checkout=None):
    body, url = fetch(pr, repo)
    plan = prepare(manifest, base, body, checkout=checkout)
    summary = {"pr": url, "attachments": plan["attachments"], "section": section(plan["body"])}
    if "checkouts" in plan:
        summary["checkouts"] = plan["checkouts"]
    if "warnings" in plan:
        summary["warnings"] = plan["warnings"]
    if not apply:
        return dict(summary, status="ready"), 0
    with evidence.tempfile.NamedTemporaryFile("wb", suffix=".md", delete=False) as handle:
        handle.write(plan["body"].encode("utf-8"))
    try:
        command = ["pr", "edit", pr, "--repo", repo, "--body-file", handle.name]
        for path in plan["attachments"]:
            command.extend(["--attach", path])
        edit = gh(*command)
    finally:
        Path(handle.name).unlink()
    published, _ = fetch(pr, repo)
    unchanged = outside(published) == outside(plan["body"])
    unresolved = [p for p in plan["attachments"] if p in published]
    status = "published" if edit.returncode == 0 and unchanged and not unresolved else "incomplete"
    summary.update(
        status=status,
        section=section(published) if START in published and END in published else None,
        outside_unchanged=unchanged,
        unresolved=unresolved,
        gh_error=edit.stderr.strip()[:300] if edit.returncode else None,
    )
    return summary, 0 if status == "published" else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--body-file", type=Path, help="Body you wrote for a new PR")
    parser.add_argument("--pr", help="Existing PR number; requires --repo")
    parser.add_argument("--repo", help="OWNER/REPO of the existing PR")
    parser.add_argument(
        "--checkout",
        type=Path,
        help="Local git checkout directory to verify current captures against",
    )
    parser.add_argument("--publish", action="store_true", help="Update the existing PR")
    args = parser.parse_args()
    try:
        manifest = json.loads(args.manifest.read_text())
        base = args.manifest.resolve().parent
        if args.pr or args.repo or args.publish:
            evidence.require(args.pr and args.repo, "--pr and --repo are both required")
            evidence.require(not args.body_file, "--body-file is only for new PRs")
            summary, code = publish(
                manifest, base, args.pr, args.repo, args.publish, checkout=args.checkout
            )
            print(json.dumps(summary, indent=2))
            return code
        body = args.body_file.read_bytes().decode("utf-8") if args.body_file else ""
        print(json.dumps(prepare(manifest, base, body, checkout=args.checkout), indent=2))
        return 0
    except (
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        OSError,
        evidence.subprocess.SubprocessError,
    ) as error:
        print(f"Cannot prepare evidence: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
