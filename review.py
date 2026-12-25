#!/usr/bin/env python3
"""Weekly review: this week's posts against your normal, and what works over time. No network, no login.

Run:   python3 review.py [path/to/posts.csv]    (default: me/posts.csv, or posts.csv beside this script)
       python3 review.py --chart me/chart.svg   (also draws your last 20 posts)
"""
import argparse
import csv
import datetime as dt
import html
import statistics
import sys
from pathlib import Path

NUMBERS = ("views_48h", "likes", "replies", "reposts", "quotes", "bookmarks", "profile_visits", "follows")
NEEDED = ("date", "url", "type", "topic", "test", "variant", "first_line") + NUMBERS
NORMAL_FROM, MIN_POSTS, HIT, MIN_PER_SIDE = 20, 10, 5, 8


def read(path):
    """Return (rows, problems). Empty cells become None: unknown is not zero."""
    rows, problems = [], []
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        missing = [c for c in NEEDED if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError("posts.csv has no column: " + ", ".join(missing))
        for line, row in enumerate(reader, 2):
            if None in row or None in row.values():
                problems.append(f"line {line}: wrong number of cells, so it was left out")
                continue
            try:
                row["day"] = dt.date.fromisoformat(row["date"].strip())
            except ValueError:
                problems.append(f"line {line}: date is not YYYY-MM-DD, so it was left out")
                continue
            for name in NUMBERS:
                text = row[name].strip().replace(",", "")
                row[name] = int(text) if text.isascii() and text.isdigit() else None
                if text and row[name] is None:
                    problems.append(f"line {line}: {name} is not a whole number, so it counts as unknown")
            rows.append(row)
    rows.sort(key=lambda r: r["day"])
    return rows, problems


def middle(rows, name):
    values = [r[name] for r in rows if r[name] is not None]
    return statistics.median(values) if values else None


def per_like(rows):
    both = [r for r in rows if r["bookmarks"] is not None and r["likes"]]
    return sum(r["bookmarks"] for r in both) / sum(r["likes"] for r in both) if both else None


def show(value, places=0):
    return "?" if value is None else f"{value:,.{places}f}"


def label(row):
    text = " ".join((row["first_line"] or row["topic"] or row["url"]).split()).replace("|", "/")
    return f"{row['day']:%d %b}: {text[:60]}"


def grouped(rows, name):
    groups = {}
    for row in rows:
        groups.setdefault(row[name].strip().lower() or "(empty)", []).append(row)
    return groups


def review(rows, problems, today):
    known = [r for r in rows if r["views_48h"] is not None]
    normal = middle(known[-NORMAL_FROM:], "views_48h")
    enough = len(known) >= MIN_POSTS
    out = [f"# Review, {today:%d %B %Y}", "",
           f"{len(rows)} posts logged, {len(known)} with 48-hour views."]
    if not known:
        out += ["", "No numbers yet. Log the 48-hour views first."]
    else:
        out += ["", f"**Middle post, last {min(len(known), NORMAL_FROM)}: {show(normal)} views.**"
                + ("" if enough else f" Only {len(known)} posts have numbers, so this is not your normal yet. Wait for {MIN_POSTS}.")]
        week = [r for r in rows if 0 <= (today - r["day"]).days < 7]
        out += ["", "## Last 7 days", ""]
        for r in week:
            views = r["views_48h"]
            times = f", {views / normal:.1f} times normal" if enough and normal and views is not None else ""
            out += [f"- {label(r)} ({show(views)} views{times})"]
        out += [] if week else ["No posts logged."]
        if enough and not normal:
            out += ["", "Your normal is 0 views, so nothing can be called a hit yet."]
        if enough and normal:
            hits = [r for r in known if r["views_48h"] >= HIT * normal]
            out += ["", f"## Hits ({HIT} times normal or more)", ""]
            out += [f"- {label(r)} ({r['views_48h']:,} views)" for r in hits] or ["None yet. That is common."]
        best = sorted(known, key=lambda r: r["views_48h"], reverse=True)
        out += ["", "## Best and worst", "", f"- Best: {label(best[0])} ({best[0]['views_48h']:,})"]
        if len(best) > 1:
            out += [f"- Worst: {label(best[-1])} ({best[-1]['views_48h']:,})"]
        out += ["", "## By type", "", f"Types with under {MIN_PER_SIDE} posts say very little.", "", "| Type | Posts | Middle views | Bookmarks per like | New follows |", "|---|---|---|---|---|"]
        for name, group in sorted(grouped(known, "type").items(), key=lambda g: -(middle(g[1], "views_48h") or 0)):
            follows = [r["follows"] for r in group if r["follows"] is not None]
            gained = show(sum(follows) if follows else None)
            if follows and len(follows) < len(group):
                gained += f" ({len(follows)} of {len(group)} known)"
            out += [f"| {name.replace('|', '/')} | {len(group)} | {show(middle(group, 'views_48h'))} | {show(per_like(group), 1)} | {gained} |"]
        for name, group in grouped([r for r in known if r["test"].strip()], "test").items():
            sides = grouped(group, "variant")
            out += ["", f"## Test: {name}", ""]
            out += [f"- {side}: {len(g)} posts, middle {show(middle(g, 'views_48h'))} views" for side, g in sorted(sides.items())]
            fair = len(sides) > 1 and min(len(g) for g in sides.values()) >= MIN_PER_SIDE
            out += ["- A hint, not proof. Run it again before you trust it." if fair
                    else f"- Too early to compare. Each side needs {MIN_PER_SIDE} posts."]
    late = [r for r in rows if r["views_48h"] is None and (today - r["day"]).days >= 3]
    if late:
        out += ["", "## Missing 48-hour views", ""] + [f"- {label(r)}" for r in late]
    if problems:
        out += ["", "## Problems in the file", ""] + [f"- {p}" for p in problems]
    return "\n".join(out) + "\n"


def chart(rows, note=""):
    """An SVG bar for each of the last 20 posts with 48-hour views. Hits are orange, the dashed line is normal."""
    rows = [r for r in rows if r["views_48h"] is not None][-NORMAL_FROM:]
    if not rows:
        raise ValueError("there are no posts with 48-hour views to draw yet")
    normal, enough = middle(rows, "views_48h"), len(rows) >= MIN_POSTS
    top, left, width, floor, tall = max(r["views_48h"] for r in rows) or 1, 60, 980, 430, 300
    step = width / len(rows)

    def words(x, y, text, size, fill, more=""):
        return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" {more}>{html.escape(text)}</text>'

    title = f"Last {len(rows)} posts: views after 48 hours"
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 520" width="1100" height="520" role="img" '
           f'aria-label="{title}. Middle post: {show(normal)} views." font-family="system-ui,-apple-system,Segoe UI,sans-serif">'
           '<rect width="1100" height="520" rx="20" fill="#0D0D0F"/>', words(left, 58, title, 28, "#F4F1EA", 'font-weight="700"')]
    for i, row in enumerate(rows):
        views = row["views_48h"]
        hit, height = enough and normal and views >= HIT * normal, max(tall * views / top, 2)
        x, y = left + i * step + step * 0.14, floor - height
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{step * 0.72:.1f}" height="{height:.1f}" rx="5" fill="{"#FF8A3D" if hit else "#6C675F"}">'
                   f'<title>{html.escape(label(row))} ({views:,} views)</title></rect>')
        if hit or views == top:
            out.append(words(x + step * 0.36, y - 12, f"{views:,}", 20, "#FF8A3D" if hit else "#F4F1EA", 'text-anchor="middle" font-weight="700"'))
    y = floor - tall * normal / top
    out.append(f'<path d="M{left} {y:.1f}H{left + width}" stroke="#F4F1EA" stroke-width="2" stroke-dasharray="7 7"/>')
    out.append(words(left, 466, f"{rows[0]['day']:%d %b}", 17, "#A39E94") + words(left + width, 466, f"{rows[-1]['day']:%d %b}", 17, "#A39E94", 'text-anchor="end"'))
    key = f"Dashed line: middle post, {show(normal)} views. " + (f"Orange: {HIT} times that or more." if enough else f"Too few posts to call hits: {MIN_POSTS} needed.")
    out.append(words(left, 498, " ".join((key, note)).strip(), 17, "#A39E94"))
    return "\n".join(out) + "</svg>\n"


def main(argv=None, today=None):
    args = argparse.ArgumentParser(description="This week's posts against your normal.")
    args.add_argument("path", nargs="?", help="your posts.csv")
    args.add_argument("--chart", metavar="FILE.svg", help="also draw the last 20 posts")
    args.add_argument("--note", default="", help="extra words under the chart")
    args = args.parse_args(argv)
    here = Path(__file__).resolve().parent
    own = here / "me" / "posts.csv"
    path = Path(args.path) if args.path else own if own.exists() else here / "posts.csv"
    try:
        rows, problems = read(path)
    except (OSError, ValueError, csv.Error) as err:
        print(f"Could not read {path}: {err}", file=sys.stderr)
        return 1
    print(review(rows, problems, today or dt.date.today()))
    if args.chart:
        try:
            if Path(args.chart).suffix.lower() != ".svg":
                raise ValueError("the file name must end in .svg")
            if Path(args.chart).exists() and 'aria-label="Last ' not in Path(args.chart).read_text(encoding="utf-8"):
                raise ValueError(f"{args.chart} is not one of these charts, so it was left alone")
            Path(args.chart).write_text(chart(rows, args.note), encoding="utf-8")
        except (OSError, ValueError) as err:
            print(f"No chart: {err}", file=sys.stderr)
            return 1
        print(f"Chart: {args.chart}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
