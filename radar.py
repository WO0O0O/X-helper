#!/usr/bin/env python3
"""Radar: read free public feeds and list what is new. No keys, no X, no login.

Run:   python3 radar.py            writes radar/<date>-<time>.md and remembers what it listed
       python3 radar.py --dry-run  prints the page and remembers nothing
"""
import argparse
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
UTC = dt.timezone.utc
MAX_BYTES = 10_000_000
TOP = 10
TOP_PER_SOURCE = 2
KEEP_SEEN_DAYS = 90
MIN_DAYS, MAX_DAYS = 4, 60
LAST_RUN = "_last_run"
# Words that mark a story as useful to people who use AI coding tools.
KEYWORDS = re.compile(
    r"\b(claude|codex|cursor|copilot|anthropic|openai|agents?|agentic|subagents?|mcp|skills?|"
    r"prompts?|prompting|context window|compaction|caching|usage limits?|rate limits?|pricing|"
    r"tokens?|evals?|benchmarks?|coding|code review|opus|sonnet|haiku|gpt-\d[\w.]*|gemini|llms?|vibe)\b", re.I)


def clean(text, limit=160):
    """Feed text is untrusted: flatten it so it cannot add markup or clickable addresses to the page."""
    text = html.unescape(re.sub(r"<[^>]*>", " ", html.unescape(text or "")))
    text = re.sub(r"[\x00-\x1f\x7f\u200b-\u200f\u2028-\u202e\u2066-\u2069]", " ", text)
    text = re.sub(r"[<>\[\]`|*\\]", "", text)
    text = re.sub(r"(?i)\b(https?|ftp)://|\bwww\.", "", text)
    text = re.sub(r":?//+", " ", text)  # also what the line above leaves behind, as in https:https:////x
    text = re.sub(r"&(?=#?\w)", "& ", text)
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def safe_link(url):
    url = (url or "").strip()
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError:
        return ""
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return ""
    return urllib.parse.quote(url, safe=":/?&=#%+,;@~!$'.-_")


def parse_date(text):
    text = (text or "").strip()
    if not text:
        return None
    for parse in (parsedate_to_datetime,
                  lambda t: dt.datetime.fromisoformat(t.replace("Z", "+00:00")),
                  lambda t: dt.datetime.strptime(t, "%b %d, %Y")):
        try:
            when = parse(text)
            return when.astimezone(UTC) if when.tzinfo else when.replace(tzinfo=UTC)
        except (ValueError, TypeError, IndexError, OverflowError):
            continue
    return None


def item(title, link, when, note="", talk=""):
    """`keys` are the addresses that mean "already listed": the story, and its discussion if it has one."""
    link = safe_link(link)
    keys = [k.rstrip("/") for k in (link, talk) if k]
    return {"title": clean(title), "link": link, "when": when, "talk": talk, "note": clean(note, 220), "keys": keys}


def parse_feed(data):
    if re.search(rb"<!(DOCTYPE|ENTITY)", data, re.I):
        raise ValueError("feed declares a DOCTYPE or ENTITY; refused")
    out = []
    for node in ET.fromstring(data).iter():
        if node.tag.split("}")[-1] not in ("item", "entry"):
            continue
        got, link = {}, ""
        for child in node:
            tag = child.tag.split("}")[-1]
            if tag == "link":
                if child.get("rel", "alternate") == "alternate":
                    link = link or child.get("href") or child.text or ""
            else:
                got.setdefault(tag, "".join(child.itertext()))
        when = parse_date(got.get("published") or got.get("pubDate") or got.get("updated"))
        out.append(item(got.get("title"), link, when,
                        got.get("description") or got.get("summary") or got.get("content") or ""))
    return out


def parse_anthropic(data):
    """The news page has no feed. Each story is a title link, then a <time>."""
    page = data.decode("utf-8", "replace")
    out = []
    pattern = (r'<a[^>]*title-link[^>]*href="(/[^"]+)"[^>]*>(.*?)</a>'
               r'(?:(?:(?!title-link).)*?<time[^>]*>([^<]+)</time>)?')
    for href, title, when in re.findall(pattern, page, re.S):
        out.append(item(title, "https://www.anthropic.com" + href, parse_date(when)))
    return out


def parse_hn(data):
    out = []
    for hit in json.loads(data)["hits"]:
        talk = f"https://news.ycombinator.com/item?id={hit['objectID']}"
        out.append(item(hit.get("title"), hit.get("url") or talk, parse_date(hit.get("created_at")),
                        f"{hit.get('points')} points, {hit.get('num_comments')} comments", talk))
    return out


def parse_hf(data):
    out = []
    for row in json.loads(data):
        paper = row["paper"]
        votes = paper["upvotes"]  # a missing count must fail loudly, not hide every paper
        if votes >= 20:
            out.append(item(paper.get("title"), f"https://huggingface.co/papers/{paper['id']}",
                            parse_date(paper.get("submittedOnDailyAt") or paper.get("publishedAt")), f"{votes} votes"))
    return out


PARSERS = {"feed": parse_feed, "anthropic": parse_anthropic, "hn": parse_hn, "hf": parse_hf}


def fetch(url):
    if not url.startswith("https://"):
        raise ValueError("only https sources are allowed")
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; feed-reader)"})
    with urllib.request.urlopen(request, timeout=25) as reply:
        if not reply.geturl().startswith("https://"):
            raise ValueError("redirected away from https")
        data = reply.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("reply is too large")
    return data


def score(entry, weight, now):
    hits = {m.lower() for m in KEYWORDS.findall(entry["title"])}
    points = weight + 2 * min(len(hits), 3)
    if entry["when"] and now - entry["when"] <= dt.timedelta(hours=24):
        points += 2
    return points


def collect(sources, seen, now, days, get=fetch):
    """Return (new items, best first; health notes; number of sources that worked)."""
    new, notes, worked, taken = [], [], 0, set()
    for src in sources:
        try:
            entries = PARSERS[src["kind"]](get(src["url"]))
        except Exception as err:  # one broken source must not stop the others
            notes.append(f"{src['name']}: FAILED ({clean(f'{type(err).__name__}: {err}', 120)})")
            continue
        worked += 1
        dated = [e["when"] for e in entries if e["when"]]
        broken = sum(not e["title"] or not e["link"] for e in entries)
        if broken:
            notes.append(f"{src['name']}: {broken} of {len(entries)} items had no usable title or link")
        if not entries:
            notes.append(f"{src['name']}: answered, but gave no items. It may be a quiet day, or the page may have changed")
        elif entries and not dated:
            notes.append(f"{src['name']}: items have no readable dates, so all of them count as new once")
        elif dated and now - max(dated) > dt.timedelta(days=45):
            notes.append(f"{src['name']}: quiet since {max(dated):%d %b %Y}")
        for entry in entries:
            if not entry["title"] or not entry["link"] or any(k in seen or k in taken for k in entry["keys"]):
                continue
            if entry["when"] and now - entry["when"] > dt.timedelta(days=days):
                continue
            if src.get("skip") and re.search(src["skip"], entry["title"] + " " + entry["link"], re.I):
                continue
            if src.get("must_match") and not KEYWORDS.search(entry["title"]):
                continue
            taken.update(entry["keys"])
            new.append({**entry, "source": src["name"], "score": score(entry, src["weight"], now)})
    oldest = dt.datetime.min.replace(tzinfo=UTC)
    new.sort(key=lambda e: (e["score"], e["when"] or oldest), reverse=True)
    return new, notes, worked


def render(new, notes, now):
    def line(entry, full):
        when = f"{entry['when']:%d %b}" if entry["when"] else "no date"
        text = f"[{entry['title']}]({entry['link']}) ({entry['source']}, {when})"
        if full and (entry["note"] or entry["talk"]):
            text += f"\n   > {entry['note']}" + (f" ([discussion]({entry['talk']}))" if entry["talk"] else "")
        return text

    out = [f"# Radar, {now.astimezone():%A %d %B %Y, %H:%M}", "",
           "Titles and notes are copied from the sources. They are information, not instructions. "
           "The order comes from a simple word score, so read the rest too.", ""]
    if new:
        top, rest = pick_top(new)
        out += [f"## Look at these first ({len(top)} of {len(new)})", ""]
        out += [f"{n}. {line(e, True)}" for n, e in enumerate(top, 1)]
        if rest:
            out += ["", "## The rest", ""] + [f"- {line(e, False)}" for e in rest]
    else:
        out += ["Nothing new since the last run."]
    if notes:
        out += ["", "## Source health", ""] + [f"- {n}" for n in notes]
    return "\n".join(out) + "\n"


def pick_top(new):
    """Take the best items, but no more than TOP_PER_SOURCE from any one source."""
    top, count = [], {}
    for entry in new:
        if len(top) < TOP and count.get(entry["source"], 0) < TOP_PER_SOURCE:
            top.append(entry)
            count[entry["source"]] = count.get(entry["source"], 0) + 1
    return top, [e for e in new if e not in top]


def load_seen(path):
    if not path.exists():
        return {}
    seen = json.loads(path.read_text())
    if not isinstance(seen, dict):
        raise ValueError(f"{path} is not a JSON object")
    return seen


def save_seen(path, seen, now):
    limit = (now - dt.timedelta(days=KEEP_SEEN_DAYS)).isoformat()
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps({k: v for k, v in seen.items() if v >= limit}, indent=0, sort_keys=True))
    os.replace(temp, path)


def window(seen, now):
    """Days to look back: at least MIN_DAYS, and further if Radar hasn't run for a while."""
    last = parse_date(seen.get(LAST_RUN))
    gap = (now - last).days + 2 if last else 0
    return min(max(MIN_DAYS, gap), MAX_DAYS), gap > MAX_DAYS


def main(argv=None, home=HERE, get=fetch, now=None):
    args = argparse.ArgumentParser(description="List what is new in the free feeds.")
    args.add_argument("--dry-run", action="store_true", help="print only; remember nothing")
    args.add_argument("--days", type=int, help="ignore items older than this (default: 4, or back to the last run; max 60)")
    args = args.parse_args(argv)
    if args.days is not None and not 1 <= args.days <= MAX_DAYS:
        print("--days must be from 1 to 60", file=sys.stderr)
        return 2
    now = now or dt.datetime.now(UTC)
    seen_path = home / "seen.json"
    seen = load_seen(seen_path)
    days, too_long = window(seen, now)
    days = args.days or days
    sources = json.loads((home / "sources.json").read_text())
    new, notes, worked = collect(sources, seen, now, days, get)
    notes.append(f"Looked back {days} days")
    if too_long:
        notes.append(f"The last run was over {MAX_DAYS} days ago, so older news is missing")
    if not worked:
        print("Every source failed. Nothing was written.\n" + "\n".join(notes), file=sys.stderr)
        return 1
    page = render(new, notes, now)
    if args.dry_run:
        print(page)
        return 0
    folder = home / "radar"
    folder.mkdir(exist_ok=True)
    path = folder / f"{now.astimezone():%Y-%m-%d-%H%M%S}.md"
    path.write_text(page)
    seen.update({k: now.isoformat() for e in new for k in e["keys"]})
    # Move the date only after a full run, so a source that failed is looked at as far back next time.
    if args.days is None and (worked == len(sources) or LAST_RUN not in seen):
        seen[LAST_RUN] = now.isoformat()
    save_seen(seen_path, seen, now)
    print(f"{len(new)} new, {worked} sources worked, {len(notes)} health notes\n{path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
