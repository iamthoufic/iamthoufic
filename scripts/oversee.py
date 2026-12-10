"""Check a fresh render before it goes live on the profile.

    python scripts/oversee.py     # run after generate.py, before committing

Two layers:
  1. Hard checks in plain Python: the SVGs are valid, the numbers are sane, and
     nothing dropped suspiciously against the last published data.
  2. AI oversight (when ANTHROPIC_API_KEY is set): Claude compares the old and new
     numbers and approves or holds the update, with a one-line reason.

Exit code 0 = publish, 1 = hold. The report is written to data/oversight.md and,
inside GitHub Actions, to the job summary.
"""
import datetime as dt, json, os, subprocess, sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NEW = json.loads((ROOT / "data" / "stats.json").read_text(encoding="utf-8"))


def previous():
    """The stats that are live right now (last commit), or None on the first run."""
    try:
        out = subprocess.run(["git", "show", "HEAD:data/stats.json"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout
        return json.loads(out)
    except (subprocess.CalledProcessError, json.JSONDecodeError):
        return None


def hard_checks(old):
    problems = []
    for name in ("neofetch.svg", "terminal.svg"):
        path = ROOT / "assets" / name
        try:
            ET.parse(path)
        except ET.ParseError as e:
            problems.append(f"{name} is not valid SVG: {e}")
            continue
        size = path.stat().st_size
        if not 50_000 < size < 1_500_000:
            problems.append(f"{name} is {size:,} bytes, outside the expected range")
    n = NEW
    if any(n[k] < 0 for k in ("total", "streak", "best", "prs", "commits", "repos", "stars")):
        problems.append("a counter is negative")
    if n["streak"] > n["best"]:
        problems.append(f"current streak {n['streak']} is longer than the best streak {n['best']}")
    if not 360 <= n["days"] <= 372:
        problems.append(f"heatmap has {n['days']} days, expected about a year")
    age = (dt.date.today() - dt.date.fromisoformat(n["last_day"])).days
    if age > 2:
        problems.append(f"heatmap ends on {n['last_day']}, {age} days ago")
    if abs(sum(p for _, p in n["langs"]) - 100) > 2:
        problems.append("language percentages do not add up to 100")
    if old:
        # the calendar is a rolling year, so it can dip a little; a big drop means a bad token or API hiccup
        if old["total"] and n["total"] < old["total"] * 0.7:
            problems.append(f"contributions fell from {old['total']} to {n['total']}")
        for k in ("prs", "repos"):
            if n[k] < old[k] - 2:
                problems.append(f"{k} fell from {old[k]} to {n[k]}")
    return problems


VERDICT_SCHEMA = {
    "type": "object",
    "properties": {
        "approve": {"type": "boolean"},
        "reason": {"type": "string"},
    },
    "required": ["approve", "reason"],
    "additionalProperties": False,
}

PROMPT = """You are the reviewer for an automated job that refreshes the stats cards on a GitHub profile README.
Each run fetches fresh numbers from the GitHub API and re-renders the cards. Decide whether the new
numbers are safe to publish over the ones currently live.

Normal changes: contributions and commits rise, or dip slightly as old days leave the rolling 12-month
window; the current streak grows by a day or resets to 0 or 1; the best streak never falls unless the
day it happened left the window; pull requests, repos and stars change by small amounts; language
percentages shift by a few points.

Hold the update if the numbers look like an API failure, a token with the wrong permissions, or data
from a different user: large unexplained drops, everything zeroed, impossible combinations.

Live now:
{old}

New render:
{new}

Hard checks already run in code: {checks}

Answer with approve (true or false) and one short sentence of reason."""


def ai_review(old, problems):
    """Claude's verdict as (approve, reason), or None when the review could not run."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    import anthropic

    client = anthropic.Anthropic()
    prompt = PROMPT.format(old=json.dumps(old, indent=1) if old else "(first run, nothing live yet)",
                           new=json.dumps(NEW, indent=1),
                           checks="; ".join(problems) if problems else "all passed")
    try:
        response = client.beta.messages.create(
            model="claude-opus-5-5",
            max_tokens=2000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": VERDICT_SCHEMA}},
            messages=[{"role": "user", "content": prompt}],
        )
    except anthropic.APIStatusError as e:
        print(f"AI review unavailable ({e.status_code}); relying on hard checks", file=sys.stderr)
        return None
    except anthropic.APIConnectionError:
        print("AI review unreachable; relying on hard checks", file=sys.stderr)
        return None
    if response.stop_reason == "refusal":
        return None
    text = next((b.text for b in response.content if b.type == "text"), "")
    verdict = json.loads(text)
    return verdict["approve"], verdict["reason"]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    old = previous()
    problems = hard_checks(old)
    review = ai_review(old, problems)
    ok = not problems and (review is None or review[0])

    rows = [("contributions", "total"), ("current streak", "streak"), ("best streak", "best"),
            ("pull requests", "prs"), ("commits", "commits"), ("public repos", "repos"), ("stars", "stars")]
    lines = [f"## Profile refresh: {'published' if ok else 'HELD'}", "",
             "| | live | new |", "|---|---|---|"]
    lines += [f"| {label} | {old[k] if old else '—'} | {NEW[k]} |" for label, k in rows]
    lines += ["", "**Hard checks:** " + ("all passed" if not problems else ""), *[f"- {p}" for p in problems], ""]
    if review is None:
        lines.append("**AI review:** skipped (no ANTHROPIC_API_KEY, or the API was unavailable)")
    else:
        lines.append(f"**AI review:** {'approve' if review[0] else 'hold'} — {review[1]}")
    report = "\n".join(lines) + "\n"

    (ROOT / "data" / "oversight.md").write_text(report, encoding="utf-8")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(report)
    print(report)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
