"""Run: python3 -m unittest test_review   (no network)"""
import contextlib
import csv
import datetime as dt
import io
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

import review

HERE = Path(__file__).resolve().parent
HEADS = [p for p in (HERE / "posts.csv", HERE / "template" / "posts.csv") if p.exists()]
COLUMNS = list(review.NEEDED)
TODAY = dt.date(2027, 1, 31)


def post(day, views, **more):
    row = dict.fromkeys(COLUMNS, "")
    row.update(date=f"2027-01-{day:02d}", views_48h=str(views), first_line=f"post {day}", type="quote")
    row.update(more)
    return row


class Review(unittest.TestCase):
    def run_on(self, rows, raw=None):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "posts.csv"
            with open(path, "w", newline="") as handle:
                writer = csv.DictWriter(handle, COLUMNS)
                writer.writeheader()
                writer.writerows(rows)
                handle.write(raw or "")
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = review.main([str(path)], TODAY)
        return code, out.getvalue() + err.getvalue()

    def test_one_hit_does_not_move_normal(self):
        text = self.run_on([post(d, 100) for d in range(1, 11)] + [post(11, 5000)])[1]
        self.assertIn("last 11: 100 views", text)
        self.assertIn("post 11 (5,000 views)", text)

    def test_few_posts_give_no_normal_and_no_hits(self):
        text = self.run_on([post(1, 10), post(2, 900)])[1]
        self.assertIn("not your normal yet", text)
        self.assertNotIn("## Hits", text)

    def test_unknown_is_not_zero(self):
        text = self.run_on([post(1, ""), post(2, 50)])[1]
        self.assertIn("1 with 48-hour views", text)
        self.assertIn("last 1: 50 views", text)
        self.assertIn("## Missing 48-hour views\n\n- 01 Jan: post 1", text)

    def test_small_tests_are_not_compared(self):
        rows = [post(d, 100, test="hook", variant="ab"[d % 2]) for d in range(1, 7)]
        self.assertIn("Too early", self.run_on(rows)[1])
        rows = [post(d, 100, test="hook", variant="ab"[d % 2]) for d in range(1, 17)]
        self.assertIn("A hint, not proof", self.run_on(rows)[1])

    def test_bad_cells_are_reported(self):
        text = self.run_on([post(1, "lots"), post(2, "1,200"), post(3, 5, date="3 Jan")])[1]
        self.assertIn("views_48h is not a whole number", text)
        self.assertIn("1,200 views", text)
        self.assertIn("date is not YYYY-MM-DD", text)
        self.assertIn("wrong number of cells", self.run_on([post(1, 5)], "2027-01-02,only two\n")[1])

    def test_empty_and_missing_files(self):
        self.assertIn("No numbers yet", self.run_on([])[1])
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(review.main(["/nowhere/posts.csv"], TODAY), 1)

    def test_the_real_file_has_every_column(self):
        self.assertTrue(HEADS)
        for path in HEADS:
            with open(path, newline="") as handle:
                self.assertFalse(set(COLUMNS) - set(next(csv.reader(handle))))

    def test_unknown_follows_are_shown_as_unknown(self):
        text = self.run_on([post(1, 5, follows="5"), post(2, 5), post(3, 5)])[1]
        self.assertIn("5 (1 of 3 known)", text)

    def test_last_seven_days_only(self):
        rows = [post(d, 100) for d in range(1, 12)] + [post(25, 300), post(24, 100, first_line="too old")]
        week = self.run_on(rows)[1].split("## Last 7 days")[1].split("##")[0]
        self.assertIn("post 25 (300 views, 3.0 times normal)", week)
        self.assertNotIn("too old", week)

    def test_chart_marks_only_real_hits(self):
        rows = [dict(day=dt.date(2027, 1, d), views_48h=100, first_line="a <b> & c", topic="", url="") for d in range(1, 11)]
        rows.append(dict(rows[0], day=dt.date(2027, 1, 12), views_48h=900))
        drawing = review.chart(rows)
        ElementTree.fromstring(drawing)
        self.assertEqual(drawing.count('rx="5" fill="#FF8A3D"'), 1)
        self.assertIn("a &lt;b&gt; &amp; c", drawing)
        self.assertNotIn('fill="#FF8A3D"', review.chart(rows[-5:]))

    def test_chart_never_overwrites_the_numbers(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "posts.csv"
            path.write_text(",".join(COLUMNS) + "\n")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(review.main([str(path), "--chart", str(path)], TODAY), 1)
                self.assertEqual(review.main([str(path), "--chart", folder + "/a.svg"], TODAY), 1)
            self.assertEqual(path.read_text(), ",".join(COLUMNS) + "\n")

    def test_chart_replaces_only_its_own_charts(self):
        with tempfile.TemporaryDirectory() as folder:
            path, picture = Path(folder) / "posts.csv", Path(folder) / "a.svg"
            path.write_text(",".join(COLUMNS) + "\n" + ",".join(post(1, 50).values()) + "\n")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                picture.write_text("<svg>logo</svg>")
                self.assertEqual(review.main([str(path), "--chart", str(picture)], TODAY), 1)
                self.assertEqual(picture.read_text(), "<svg>logo</svg>")
                picture.unlink()
                for _ in range(2):
                    self.assertEqual(review.main([str(path), "--chart", str(picture)], TODAY), 0)

    def test_normal_of_zero_is_said(self):
        self.assertIn("normal is 0 views", self.run_on([post(d, 0) for d in range(1, 11)])[1])

    def test_excel_file_opens(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "posts.csv"
            path.write_text(",".join(COLUMNS) + "\n", encoding="utf-8-sig")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(review.main([str(path)], TODAY), 0)


if __name__ == "__main__":
    unittest.main()
