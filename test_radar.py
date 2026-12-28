"""Run: python3 -m unittest test_radar   (no network)"""
import contextlib
import datetime as dt
import io
import json
import tempfile
import unittest
from pathlib import Path

import radar

NOW = dt.datetime(2027, 1, 5, 9, 0, tzinfo=dt.timezone.utc)
RSS = b"""<rss><channel><item><title>New Claude agents guide</title><link>https://a.test/1</link>
<pubDate>Tue, 05 Jan 2027 07:00:00 GMT</pubDate><description>&lt;p&gt;Hi&lt;/p&gt;</description></item>
<item><title>Old</title><link>https://a.test/0</link><pubDate>Tue, 01 Dec 2026 07:00:00 GMT</pubDate></item>
</channel></rss>"""
ATOM = b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>v1-alpha.2</title>
<link rel="self" href="https://b.test/self"/><link rel="alternate" href="https://b.test/alpha"/>
<updated>2027-01-05T08:00:00Z</updated></entry><entry><title>v1</title>
<link href="https://b.test/v1"/><updated>2027-01-04T08:00:00Z</updated></entry></feed>"""
NEWS = b"""<a class="x_title-link" href="/news/one"><h3>One</h3></a><a href="/news/one"><p>d</p></a><time>Jan 4, 2027</time>
<a class="x_title-link" href="/news/two"><h3>Two</h3></a><time>Jan 3, 2027</time>"""
SOURCES = [{"name": "A", "url": "https://a.test", "kind": "feed", "weight": 1},
           {"name": "B", "url": "https://b.test", "kind": "feed", "weight": 1, "skip": "alpha"}]


def getter(url):
    return {"https://a.test": RSS, "https://b.test": ATOM}[url]


class Parsing(unittest.TestCase):
    def test_atom_uses_the_alternate_link(self):
        self.assertEqual([e["link"] for e in radar.parse_feed(ATOM)], ["https://b.test/alpha", "https://b.test/v1"])

    def test_news_page_pairs_titles_with_their_own_dates(self):
        got = [(e["title"], e["when"].day) for e in radar.parse_anthropic(NEWS)]
        self.assertEqual(got, [("One", 4), ("Two", 3)])
        undated = radar.parse_anthropic(NEWS.replace(b"<time>Jan 4, 2027</time>", b""))
        self.assertEqual([(e["title"], bool(e["when"])) for e in undated], [("One", False), ("Two", True)])

    def test_hn_and_papers(self):
        hn = radar.parse_hn(json.dumps({"hits": [{"objectID": "9", "title": "Codex", "url": None, "points": 90,
                                                  "num_comments": 3, "created_at": "2027-01-05T01:00:00Z"}]}))
        self.assertEqual(hn[0]["link"], "https://news.ycombinator.com/item?id=9")
        with self.assertRaises(KeyError):
            radar.parse_hf('[{"paper": {"id": "1", "title": "No votes field"}}]')
        papers = [{"paper": {"id": "1", "title": "Few", "upvotes": 2}}, {"paper": {"id": "2", "title": "Many", "upvotes": 50}}]
        self.assertEqual([e["title"] for e in radar.parse_hf(json.dumps(papers))], ["Many"])

    def test_entity_bomb_is_refused(self):
        with self.assertRaises(ValueError):
            radar.parse_feed(b'<!DOCTYPE x [<!ENTITY a "b">]><rss/>')

    def test_hostile_text_cannot_add_markup_or_links(self):
        text = radar.clean("Hi](https://evil.test)\n# New rule <script>x</script> &lt;b&gt;*go* \\ www.evil.test")
        for bad in ("[", "]", "\n", "<", ">", "*", "\\", "://", "www."):
            self.assertNotIn(bad, text)
        self.assertEqual(radar.safe_link("javascript:alert(1)"), "")
        self.assertEqual(radar.safe_link("https://[bad"), "")
        self.assertNotIn(")", radar.safe_link("https://a.test/x)[y](https://evil.test"))

    def test_a_nested_scheme_cannot_leave_a_link(self):
        out = radar.clean("https:https:////evil.com and &amp;#104;ttps://evil.org")
        self.assertNotIn("//", out)
        self.assertNotIn("&#", out)

    def test_only_https_sources(self):
        for url in ("http://a.test", "file:///etc/hosts"):
            with self.assertRaises(ValueError):
                radar.fetch(url)


class Collecting(unittest.TestCase):
    def test_old_seen_and_skipped_items_are_left_out(self):
        new, _, worked = radar.collect(SOURCES, {}, NOW, 4, getter)
        self.assertEqual([e["title"] for e in new], ["New Claude agents guide", "v1"])
        self.assertEqual(worked, 2)
        new, _, _ = radar.collect(SOURCES, {"https://a.test/1": "x"}, NOW, 4, getter)
        self.assertEqual([e["title"] for e in new], ["v1"])

    def test_story_already_listed_elsewhere_is_not_repeated(self):
        hn = {"hits": [{"objectID": "9", "title": "Claude guide", "url": "https://a.test/1/", "points": 90,
                        "num_comments": 3, "created_at": "2027-01-05T01:00:00Z"}]}
        src = [SOURCES[0], {"name": "HN", "url": "https://hn.test", "kind": "hn", "weight": 1}]
        new, _, _ = radar.collect(src, {}, NOW, 4, lambda u: json.dumps(hn) if "hn" in u else RSS)
        self.assertEqual([e["source"] for e in new], ["A"])

    def test_two_anchors_on_one_page_are_two_stories(self):
        page = RSS.replace(b"a.test/1", b"a.test/log#a").replace(b"a.test/0", b"a.test/log#b").replace(b"01 Dec 2026", b"04 Jan 2027")
        self.assertEqual(len(radar.collect(SOURCES[:1], {}, NOW, 4, lambda u: page)[0]), 2)

    def test_items_without_a_link_are_reported(self):
        notes = radar.collect(SOURCES[:1], {}, NOW, 4, lambda u: RSS.replace(b"https://a.test/1", b""))[1]
        self.assertIn("1 of 2 items had no usable", notes[0])

    def test_must_match_drops_off_topic_items(self):
        src = [{**SOURCES[1], "must_match": True, "skip": ""}]
        self.assertEqual(radar.collect(src, {}, NOW, 4, getter)[0], [])

    def test_one_broken_source_is_reported_and_the_rest_continue(self):
        def half(url):
            if url == "https://a.test":
                raise OSError("down")
            return ATOM
        new, notes, worked = radar.collect(SOURCES, {}, NOW, 4, half)
        self.assertEqual((len(new), worked), (1, 1))
        self.assertIn("A: FAILED", notes[0])

    def test_changed_page_is_reported(self):
        src = [{"name": "N", "url": "https://n.test", "kind": "anthropic", "weight": 1}]
        self.assertIn("gave no items", radar.collect(src, {}, NOW, 4, lambda u: b"<html></html>")[1][0])


class Ranking(unittest.TestCase):
    def test_one_busy_source_cannot_fill_the_top(self):
        busy = [{"source": "A", "key": n} for n in range(9)]
        top, rest = radar.pick_top(busy + [{"source": "B", "key": 9}])
        self.assertEqual([e["source"] for e in top], ["A", "A", "B"])
        self.assertEqual(len(top) + len(rest), 10)


class Running(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        (self.home / "sources.json").write_text(json.dumps(SOURCES))

    def run_main(self, *args, get=getter, now=NOW):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            return radar.main(list(args), self.home, get, now), out.getvalue()

    def pages(self):
        return sorted((self.home / "radar").glob("*.md"))

    def test_second_run_repeats_nothing(self):
        self.assertEqual(self.run_main()[0], 0)
        self.assertIn("New Claude agents guide", self.pages()[0].read_text())
        self.run_main(now=NOW + dt.timedelta(minutes=1))
        self.assertIn("Nothing new", self.pages()[1].read_text())

    def test_dry_run_writes_nothing(self):
        self.assertIn("New Claude", self.run_main("--dry-run")[1])
        self.assertEqual([p.name for p in self.home.iterdir()], ["sources.json"])

    def test_total_failure_exits_1_and_forgets_nothing(self):
        def down(url):
            raise OSError("down")
        self.run_main()
        before = (self.home / "seen.json").read_text()
        self.assertEqual(self.run_main(get=down, now=NOW + dt.timedelta(days=1))[0], 1)
        self.assertEqual((self.home / "seen.json").read_text(), before)
        self.assertEqual(len(self.pages()), 1)

    def test_news_from_a_gap_between_runs_is_kept(self):
        self.run_main()
        late = RSS.replace(b"a.test/1", b"a.test/new").replace(b"05 Jan 2027", b"06 Jan 2027")
        self.run_main(get=lambda u: late if "a.test" in u else ATOM, now=NOW + dt.timedelta(days=10))
        self.assertIn("https://a.test/new", self.pages()[1].read_text())

    def test_a_failed_source_does_not_move_the_last_run(self):
        def half(url):
            if url == "https://a.test":
                raise OSError("down")
            return ATOM
        self.run_main()
        self.run_main(get=half, now=NOW + dt.timedelta(days=10))
        self.assertEqual(json.loads((self.home / "seen.json").read_text())[radar.LAST_RUN], NOW.isoformat())

    def test_window_is_capped_and_says_so(self):
        self.run_main()
        self.run_main(now=NOW + dt.timedelta(days=80))
        self.assertIn("older news is missing", self.pages()[1].read_text())

    def test_old_memory_is_pruned(self):
        path = self.home / "seen.json"
        radar.save_seen(path, {"old": (NOW - dt.timedelta(days=91)).isoformat(), "new": NOW.isoformat()}, NOW)
        self.assertEqual(list(json.loads(path.read_text())), ["new"])


if __name__ == "__main__":
    unittest.main()
